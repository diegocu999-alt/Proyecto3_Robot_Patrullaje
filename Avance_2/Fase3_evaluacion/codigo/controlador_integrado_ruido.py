#!/usr/bin/env python3

import math
import time
from collections import deque

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist

from motor_difuso_skfuzzy  import MotorDifusoSkfuzzy
from supervisor_seguridad import SupervisorSeguridad


class ControladorIntegrado(Node):

    def __init__(self):
        super().__init__('controlador_integrado')

        self.motor = MotorDifusoSkfuzzy()
        self.seguridad = SupervisorSeguridad()

        self.objetivo = 0.30
        self.velocidad = 0.15
        self.lado = "derecha"

        # Inicio seguro: no publicar movimiento.
        self.movimiento_habilitado = False

        self.historial = deque(maxlen=3)
        self.error_anterior = None
        self.tiempo_anterior = None

        self.frontal = None
        self.frontal_original = None
        self.ultimo_scan_original = None
        self.derecha = None
        self.izquierda = None
        self.ultimo_scan = None
        self.nueva_lectura = False

        self.create_subscription(
            LaserScan, '/scan_ruidoso', self.recibir_scan, 10
        )

        self.create_subscription(
            LaserScan,
            "/scan",
            self.recibir_scan_original,
            10
        )

        self.publicador = self.create_publisher(
            Twist, '/cmd_vel', 10
        )

        self.create_timer(0.1, self.controlar)

        self.get_logger().info(
            'Controlador integrado iniciado: movimiento deshabilitado'
        )

    @staticmethod
    def medir(msg, grados):
        centro = math.radians(grados)
        valores = []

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
                    valores.append(distancia)

        return min(valores) if valores else None

    @staticmethod
    def medir_frente_seguro(msg):
        centro = 0.0
        lecturas = []

        for i, distancia in enumerate(msg.ranges):
            angulo = msg.angle_min + i * msg.angle_increment

            diferencia = math.atan2(
                math.sin(angulo - centro),
                math.cos(angulo - centro)
            )

            if abs(diferencia) <= math.radians(10):
                lecturas.append(distancia)

        if not lecturas:
            return None

        # Una lectura invalida impide considerar
        # seguro el sector frontal.
        for distancia in lecturas:
            if math.isnan(distancia):
                return None

            if distancia == float("-inf"):
                return None

            if math.isfinite(distancia):
                if not (
                    msg.range_min <= distancia <= msg.range_max
                ):
                    return None

        # Si hay obstaculos validos, escoger
        # el mas cercano.
        validas = [
            d for d in lecturas
            if math.isfinite(d)
        ]

        if validas:
            return min(validas)

        # Todas las lecturas son +inf:
        # no hay obstaculos detectados.
        if all(d == float("inf") for d in lecturas):
            return msg.range_max

        return None

    def recibir_scan_original(self, msg):
        self.frontal_original = self.medir_frente_seguro(msg)
        self.ultimo_scan_original = time.monotonic()

    def recibir_scan(self, msg):
        self.derecha = self.medir(msg, -90)
        self.izquierda = self.medir(msg, 90)

        self.ultimo_scan = time.monotonic()
        self.nueva_lectura = True

    def cambiar_lado(self, nuevo_lado):

        if nuevo_lado not in ("derecha", "izquierda"):
            raise ValueError(
                "El lado debe ser derecha o izquierda"
            )

        # Evitar reinicios innecesarios
        if nuevo_lado == self.lado:
            return

        # Detener el robot antes del cambio
        self.detener()

        # Deshabilitar movimiento hasta nueva validacion
        self.movimiento_habilitado = False

        # Actualizar lado de seguimiento
        self.lado = nuevo_lado

        # Eliminar mediciones del lado anterior
        self.historial.clear()

        # Reiniciar calculo del error y su variacion
        self.error_anterior = None
        self.tiempo_anterior = None

        # Exigir una nueva lectura
        self.nueva_lectura = False

        self.get_logger().info(
            f"Cambio de seguimiento a pared {nuevo_lado}. "
            "Historial reiniciado y movimiento deshabilitado."
        )

    def detener(self):
        self.publicador.publish(Twist())

    def controlar(self):
        # Mantener parada por defecto.
        if not self.movimiento_habilitado:
            self.detener()
            return

        if (
            self.ultimo_scan_original is None
            or time.monotonic() - self.ultimo_scan_original > 0.5
            or self.frontal_original is None
        ):
            self.detener()
            return

        self.frontal = self.frontal_original

        if (
            self.ultimo_scan is None
            or time.monotonic() - self.ultimo_scan > 0.5
        ):
            self.seguridad.actualizar(None)
            self.detener()
            return

        # Seguridad frontal: datos invalidos -> parada total
        if self.frontal is None:
            self.seguridad.actualizar(None)
            self.detener()
            return

        # Histéresis de seguridad: 0.35 m / 0.50 m
        if self.seguridad.actualizar(self.frontal):

            orden = Twist()
            orden.linear.x = 0.0

            # Giro de emergencia segun el lado
            if self.lado == "derecha":
                orden.angular.z = 0.60
            else:
                orden.angular.z = -0.60

            self.publicador.publish(orden)

            self.get_logger().warning(
                f"EMERGENCIA FRONTAL: {self.frontal:.3f} m",
                throttle_duration_sec=1.0
            )
            return

        if not self.nueva_lectura:
            return

        self.nueva_lectura = False

        distancia = (
            self.derecha
            if self.lado == "derecha"
            else self.izquierda
        )

        if distancia is None:
            self.detener()
            return

        self.historial.append(distancia)

        if len(self.historial) < 3:
            self.detener()
            return

        filtrada = sum(self.historial) / 3.0
        error = max(-0.30, min(0.30, filtrada - self.objetivo))

        # Derivada discreta segun la rubrica
        DT = 0.1

        if self.error_anterior is None:
            variacion = 0.0
        else:
            variacion = (
                error - self.error_anterior
            ) / DT

        # Saturacion entre -0.15 y +0.15 m/s
        variacion = max(
            -0.15,
            min(0.15, variacion)
        )

        self.error_anterior = error
        self.tiempo_anterior = time.monotonic()

        omega = self.motor.calcular(error, variacion)

        if self.lado == "izquierda":
            omega = -omega

        orden = Twist()
        orden.linear.x = self.velocidad
        orden.angular.z = omega

        self.publicador.publish(orden)

        self.get_logger().info(
            f'Lado={self.lado} | '
            f'Distancia={filtrada:.3f} | '
            f'Error={error:+.3f} | '
            f'Variacion={variacion:+.3f} | '
            f'Omega={omega:+.3f}',
            throttle_duration_sec=1.0
        )


def main():
    rclpy.init()
    nodo = ControladorIntegrado()

    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            try:
                nodo.detener()
            except Exception as error:
                nodo.get_logger().warning(
                    f'No se pudo publicar parada: {error}'
                )


if __name__ == '__main__':
    main()
