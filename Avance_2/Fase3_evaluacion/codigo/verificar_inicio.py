#!/usr/bin/env python3

import math
import time
import rclpy

from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry


class VerificarInicio(Node):

    def __init__(self):
        super().__init__("verificar_inicio")

        self.scan = None
        self.odom = None

        self.create_subscription(
            LaserScan, "/scan", self.recibir_scan, 10
        )

        self.create_subscription(
            Odometry, "/odom", self.recibir_odom, 10
        )

    def recibir_scan(self, msg):
        self.scan = msg

    def recibir_odom(self, msg):
        self.odom = msg

    def medir(self, grados):
        msg = self.scan
        objetivo = math.radians(grados)
        valores = []

        for i, distancia in enumerate(msg.ranges):
            angulo = msg.angle_min + i * msg.angle_increment

            diferencia = math.atan2(
                math.sin(angulo - objetivo),
                math.cos(angulo - objetivo)
            )

            if (
                abs(diferencia) <= math.radians(10)
                and math.isfinite(distancia)
                and msg.range_min <= distancia <= msg.range_max
            ):
                valores.append(distancia)

        return min(valores) if valores else None

    def comprobar(self):

        if self.count_publishers("/cmd_vel") != 0:
            print("NO CUMPLE: otro controlador publica movimiento")
            return False

        limite = time.monotonic() + 8.0

        while time.monotonic() < limite:
            rclpy.spin_once(self, timeout_sec=0.2)
            if self.scan is not None and self.odom is not None:
                break

        if self.scan is None or self.odom is None:
            print("NO CUMPLE: faltan lecturas LiDAR u odometria")
            return False

        derecha = self.medir(-90)
        frente = self.medir(0)

        p = self.odom.pose.pose.position
        q = self.odom.pose.pose.orientation

        yaw = math.atan2(
            2 * (q.w * q.z + q.x * q.y),
            1 - 2 * (q.y * q.y + q.z * q.z)
        )

        pruebas = {
            "Posicion X": abs(p.x) <= 0.10,
            "Posicion Y": abs(p.y + 0.43) <= 0.10,
            "Orientacion": abs(yaw) <= 0.15,
            "Distancia derecha": (
                derecha is not None
                and 0.30 <= derecha <= 0.60
            ),
            "Frente despejado": (
                frente is not None
                and frente > 1.50
            )
        }

        print("\nVERIFICACION AUTOMATICA")
        print("-" * 45)
        print(f"X: {p.x:.3f} m")
        print(f"Y: {p.y:.3f} m")
        print(f"Orientacion: {math.degrees(yaw):.2f} grados")
        print(f"Derecha: {derecha} m")
        print(f"Frente: {frente} m")

        for nombre, cumple in pruebas.items():
            print(
                f"{nombre}: "
                f"{'CUMPLE' if cumple else 'NO CUMPLE'}"
            )

        correcto = all(pruebas.values())

        if correcto:
            print("\nROBOT LISTO PARA EVALUACION")
        else:
            print("\nEVALUACION BLOQUEADA")

        return correcto


def main():
    rclpy.init()
    nodo = VerificarInicio()

    try:
        correcto = nodo.comprobar()
    finally:
        nodo.destroy_node()
        rclpy.shutdown()

    if not correcto:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
