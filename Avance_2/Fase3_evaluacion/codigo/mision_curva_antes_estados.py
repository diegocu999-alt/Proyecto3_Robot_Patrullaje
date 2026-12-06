#!/usr/bin/env python3
import sys
import time
import math
from nav_msgs.msg import Odometry
from pathlib import Path

import rclpy

BASE = Path.home() / "Proyecto3_robot_patrullaje" / "Avance_2"
sys.path.insert(0, str(BASE / "Fase3_evaluacion" / "codigo"))

from controlador_curva_autonoma import ControladorIntegrado


class MisionCurvaAutonoma(ControladorIntegrado):
    def __init__(self):
        super().__init__()

        self.lado = "derecha"
        self.velocidad = 0.08
        self.movimiento_habilitado = False

        self.inicio = time.monotonic()
        self.terminado = False

        self.yaw_inicial = None
        self.yaw_actual = None

        self.create_subscription(
            Odometry, "/odom", self.recibir_odom, 10
        )

        self.create_timer(0.1, self.supervisar)

        self.get_logger().info(
            "CURVA: aproximacion autonoma con Mamdani"
        )

    def recibir_odom(self, msg):
        q = msg.pose.pose.orientation

        yaw = math.atan2(
            2 * (q.w*q.z + q.x*q.y),
            1 - 2 * (q.y*q.y + q.z*q.z)
        )

        self.yaw_actual = yaw

        if self.yaw_inicial is None:
            self.yaw_inicial = yaw

    def supervisar(self):
        if self.terminado:
            return

        if self.yaw_inicial is None or self.yaw_actual is None:
            self.movimiento_habilitado = False
            self.detener()
            return

        desviacion = math.atan2(
            math.sin(self.yaw_actual - self.yaw_inicial),
            math.cos(self.yaw_actual - self.yaw_inicial)
        )

        if abs(desviacion) > math.radians(15):
            self.finalizar("DESVIACION ANGULAR EXCESIVA")
            return

        # Verificar que los sensores tengan datos recientes
        sensores_listos = (
            self.ultimo_scan is not None
            and time.monotonic() - self.ultimo_scan <= 0.5
            and self.frontal is not None
            and self.derecha is not None
        )

        if not sensores_listos:
            self.movimiento_habilitado = False
            self.detener()
            return

        if time.monotonic() - self.inicio >= 20:
            self.finalizar("TIEMPO MAXIMO ALCANZADO")
            return

        if self.frontal is None:
            return

        if (
            self.ultimo_scan is None
            or time.monotonic() - self.ultimo_scan > 0.5
        ):
            self.finalizar("LIDAR SIN DATOS")
            return

        if self.frontal <= 0.55:
            self.finalizar("ESQUINA DETECTADA")
            return

        self.movimiento_habilitado = True

    def finalizar(self, mensaje):
        self.movimiento_habilitado = False
        self.terminado = True
        self.detener()
        self.get_logger().info(mensaje)


def main():
    rclpy.init()
    nodo = MisionCurvaAutonoma()

    try:
        while rclpy.ok() and not nodo.terminado:
            rclpy.spin_once(nodo, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.movimiento_habilitado = False
        nodo.detener()
        nodo.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
