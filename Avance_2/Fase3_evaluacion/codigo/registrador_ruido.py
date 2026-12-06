#!/usr/bin/env python3

import argparse
import csv
import math
import time
from pathlib import Path

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist


class RegistradorMision(Node):

    def __init__(self, escenario, repeticion, velocidad):
        super().__init__('registrador_mision')

        self.escenario = escenario
        self.repeticion = repeticion
        self.velocidad_objetivo = velocidad

        base = (
            Path.home()
            / "Proyecto3_robot_patrullaje"
            / "Avance_2"
            / "Fase3_evaluacion"
            / "datos"
        )
        base.mkdir(parents=True, exist_ok=True)

        nombre = (
            f"{escenario}_rep{repeticion:02d}_"
            f"v{round(velocidad * 100):03d}_"
            f"{time.strftime('%Y%m%d_%H%M%S')}.csv"
        )

        self.ruta = base / nombre
        self.archivo = self.ruta.open(
            "w", newline="", encoding="utf-8"
        )
        self.escritor = csv.writer(self.archivo)

        self.escritor.writerow([
            "escenario",
            "repeticion",
            "velocidad_objetivo_m_s",
            "tiempo_s",
            "distancia_derecha_m",
            "distancia_izquierda_m",
            "distancia_frontal_m",
            "error_derecha_m",
            "posicion_x_m",
            "posicion_y_m",
            "velocidad_lineal_cmd",
            "velocidad_angular_cmd"
        ])

        self.inicio = time.monotonic()

        self.derecha = None
        self.izquierda = None
        self.frente = None
        self.x = None
        self.y = None
        self.v = None
        self.omega = None

        self.create_subscription(
            LaserScan, "/scan_ruidoso", self.recibir_scan, 10
        )
        self.create_subscription(
            Odometry, "/odom", self.recibir_odom, 10
        )
        self.create_subscription(
            Twist, "/cmd_vel", self.recibir_cmd, 10
        )

        self.create_timer(0.1, self.registrar)

        self.get_logger().info(
            f"Registrando mision: {self.ruta}"
        )

    @staticmethod
    def medir(msg, grados):
        objetivo = math.radians(grados)
        valores = []

        for i, distancia in enumerate(msg.ranges):
            angulo = msg.angle_min + i * msg.angle_increment

            diferencia = math.atan2(
                math.sin(angulo - objetivo),
                math.cos(angulo - objetivo)
            )

            if abs(diferencia) <= math.radians(10):
                if (
                    math.isfinite(distancia)
                    and msg.range_min <= distancia <= msg.range_max
                ):
                    valores.append(distancia)

        return min(valores) if valores else None

    def recibir_scan(self, msg):
        self.derecha = self.medir(msg, -90)
        self.izquierda = self.medir(msg, 90)
        self.frente = self.medir(msg, 0)

    def recibir_odom(self, msg):
        self.x = msg.pose.pose.position.x
        self.y = msg.pose.pose.position.y

    def recibir_cmd(self, msg):
        self.v = msg.linear.x
        self.omega = msg.angular.z

    def registrar(self):
        tiempo = time.monotonic() - self.inicio

        error = (
            self.derecha - 0.30
            if self.derecha is not None
            else None
        )

        self.escritor.writerow([
            self.escenario,
            self.repeticion,
            self.velocidad_objetivo,
            round(tiempo, 3),
            self.derecha,
            self.izquierda,
            self.frente,
            error,
            self.x,
            self.y,
            self.v,
            self.omega
        ])

        self.archivo.flush()

    def cerrar(self):
        if not self.archivo.closed:
            self.archivo.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--escenario", default="recto"
    )
    parser.add_argument(
        "--repeticion", type=int, default=1
    )
    parser.add_argument(
        "--velocidad", type=float, default=0.10
    )

    args = parser.parse_args()

    if args.repeticion < 1:
        parser.error("La repeticion debe ser positiva")

    if args.velocidad <= 0:
        parser.error("La velocidad debe ser positiva")

    rclpy.init()

    nodo = RegistradorMision(
        args.escenario,
        args.repeticion,
        args.velocidad
    )

    try:
        rclpy.spin(nodo)
    except (
        KeyboardInterrupt,
        rclpy.executors.ExternalShutdownException,
    ):
        pass
    finally:
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
