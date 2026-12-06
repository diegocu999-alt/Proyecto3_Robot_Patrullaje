#!/usr/bin/env python3

import math
import time
from collections import deque

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from motor_difuso import MotorDifuso


class ControladorPared(Node):

    def __init__(self):
        super().__init__('controlador_pared')

        self.distancia_objetivo = 0.30
        self.motor_difuso = MotorDifuso()
        self.frecuencia = 10.0
        self.dt_nominal = 0.1

        self.frontal = None
        self.derecha = None
        self.izquierda = None

        self.historial = deque(maxlen=3)
        self.error_anterior = None
        self.tiempo_anterior = None

        self.nueva_lectura = False
        self.ultima_lectura = None

        self.suscriptor = self.create_subscription(
            LaserScan,
            '/scan',
            self.recibir_lidar,
            10
        )

        self.timer = self.create_timer(
            self.dt_nominal,
            self.actualizar_control
        )

        self.get_logger().info(
            'Controlador con filtro iniciado a 10 Hz.'
        )

    @staticmethod
    def saturar(valor, minimo, maximo):
        return max(minimo, min(valor, maximo))

    def medir_sector(self, msg, angulo_central):
        distancias = []
        centro = math.radians(angulo_central)

        for i, distancia in enumerate(msg.ranges):
            angulo = msg.angle_min + i * msg.angle_increment

            diferencia = math.atan2(
                math.sin(angulo - centro),
                math.cos(angulo - centro)
            )

            if abs(diferencia) <= math.radians(10):
                if (
                    math.isfinite(distancia)
                    and msg.range_min <= distancia <= msg.range_max
                ):
                    distancias.append(distancia)

        return min(distancias) if distancias else None

    def recibir_lidar(self, msg):
        frontal = self.medir_sector(msg, 0)

        # Sin detección frontal: usar alcance máximo
        self.frontal = (
            frontal if frontal is not None
            else msg.range_max
        )

        self.derecha = self.medir_sector(msg, -90)
        self.izquierda = self.medir_sector(msg, 90)

        self.ultima_lectura = time.monotonic()
        self.nueva_lectura = True

    def actualizar_control(self):
        if self.ultima_lectura is None:
            return

        if time.monotonic() - self.ultima_lectura > 0.5:
            self.get_logger().warning(
                'LiDAR sin datos recientes',
                throttle_duration_sec=2.0
            )
            return

        if not self.nueva_lectura:
            return

        self.nueva_lectura = False

        # Se necesita una distancia lateral válida
        if self.derecha is None:
            self.get_logger().warning(
                'Distancia derecha no disponible',
                throttle_duration_sec=2.0
            )
            return

        # 1. Promedio móvil
        self.historial.append(self.derecha)

        if len(self.historial) < 3:
            return

        distancia_filtrada = sum(self.historial) / 3.0

        # 2. Error lateral
        error = self.saturar(
            distancia_filtrada - self.distancia_objetivo,
            -0.30,
            0.30
        )

        # 3. Variación con tiempo real entre cálculos
        ahora = time.monotonic()

        if self.error_anterior is None:
            variacion = 0.0
        else:
            dt = ahora - self.tiempo_anterior

            if dt > 0:
                variacion = (
                    error - self.error_anterior
                ) / dt
            else:
                variacion = 0.0

        variacion = self.saturar(
            variacion, -0.15, 0.15
        )

        omega = self.motor_difuso.calcular(
            error,
            variacion
        )

        self.error_anterior = error
        self.tiempo_anterior = ahora

        # 4. Mostrar resultados
        self.get_logger().info(
            f'Derecha: {self.derecha:.3f} m | '
            f'Filtrada: {distancia_filtrada:.3f} m | '
            f'Error: {error:+.3f} m | '
            f'Variacion: {variacion:+.3f} m/s | '
            f'Omega: {omega:+.4f} rad/s',
            throttle_duration_sec=1.0
        )


def main(args=None):
    rclpy.init(args=args)
    nodo = ControladorPared()

    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
