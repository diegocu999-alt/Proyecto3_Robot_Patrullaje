#!/usr/bin/env python3

import math
import rclpy

from rclpy.node import Node
from sensor_msgs.msg import LaserScan


class ControladorPared(Node):

    def __init__(self):
        super().__init__('controlador_pared')

        self.distancia_objetivo = 0.30
        self.frecuencia = 10.0

        self.frontal = None
        self.derecha = None
        self.izquierda = None

        self.suscriptor = self.create_subscription(
            LaserScan,
            '/scan',
            self.recibir_lidar,
            10
        )

        self.timer = self.create_timer(
            1.0 / self.frecuencia,
            self.actualizar_control
        )

        self.get_logger().info(
            'Controlador iniciado. Esperando datos LiDAR.'
        )

    def medir_sector(self, msg, angulo_central):

        distancias = []
        centro = math.radians(angulo_central)

        for i, distancia in enumerate(msg.ranges):

            angulo = (
                msg.angle_min
                + i * msg.angle_increment
            )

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

        if not distancias:
            return None

        return min(distancias)

    def recibir_lidar(self, msg):

        # Calcular las distancias medidas
        frontal = self.medir_sector(msg, 0)
        derecha = self.medir_sector(msg, -90)
        izquierda = self.medir_sector(msg, 90)

        # Si no hay obstáculo frontal dentro del alcance,
        # utilizar el alcance máximo del LiDAR.
        if frontal is None:
            frontal = msg.range_max

        self.frontal = frontal
        self.derecha = derecha
        self.izquierda = izquierda

    def actualizar_control(self):

        if (
            self.frontal is None
            or self.derecha is None
            or self.izquierda is None
        ):
            self.get_logger().info(
                f'DIAGNOSTICO | '
                f'Frente: {self.frontal} | '
                f'Derecha: {self.derecha} | '
                f'Izquierda: {self.izquierda}',
                throttle_duration_sec=2.0
            )
            return

        error = self.derecha - self.distancia_objetivo

        self.get_logger().info(
            f'Frente: {self.frontal:.3f} m | '
            f'Derecha: {self.derecha:.3f} m | '
            f'Izquierda: {self.izquierda:.3f} m | '
            f'Error: {error:+.3f} m',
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
