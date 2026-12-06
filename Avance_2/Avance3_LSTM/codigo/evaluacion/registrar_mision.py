#!/usr/bin/env python3

import argparse
import csv
import math
import time
from pathlib import Path

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from sensor_msgs.msg import BatteryState
from nav_msgs.msg import Odometry
from std_msgs.msg import Float32, Bool


class Registrador(Node):

    def __init__(self, archivo):
        super().__init__("registrador_mision")

        self.archivo = archivo
        self.archivo.parent.mkdir(parents=True, exist_ok=True)

        self.f = open(self.archivo, "w", newline="", buffering=1)
        self.csv = csv.writer(self.f)

        self.csv.writerow([
            "tiempo_s",
            "soc",
            "autonomia_predicha_s",
            "orden_retorno",
            "x_m",
            "y_m",
        ])

        self.inicio = time.monotonic()

        self.soc = None
        self.autonomia = None
        self.retorno = False
        self.x = None
        self.y = None

        self.filas = 0
        self.recibio_bateria = False
        self.recibio_autonomia = False
        self.recibio_odom = False

        self.create_subscription(
            BatteryState, "/battery_state",
            self.cb_bateria, 10
        )

        self.create_subscription(
            Float32, "/autonomia_restante",
            self.cb_autonomia, 10
        )

        self.create_subscription(
            Bool, "/orden_retorno",
            self.cb_retorno, 10
        )

        self.create_subscription(
            Odometry, "/odom",
            self.cb_odom,
            10
        )

        self.create_timer(1.0, self.guardar)

        self.get_logger().info(
            f"REGISTRANDO MISION: {self.archivo}"
        )

    def cb_bateria(self, msg):
        if math.isfinite(msg.percentage):
            self.soc = float(msg.percentage)
            self.recibio_bateria = True

    def cb_autonomia(self, msg):
        if math.isfinite(msg.data):
            self.autonomia = float(msg.data)
            self.recibio_autonomia = True

    def cb_retorno(self, msg):
        self.retorno = bool(msg.data)

        if self.retorno:
            self.get_logger().warn(
                "ORDEN DE RETORNO DETECTADA"
            )

    def cb_odom(self, msg):
        self.x = float(msg.pose.pose.position.x)
        self.y = float(msg.pose.pose.position.y)
        self.recibio_odom = True

    def guardar(self):
        tiempo = time.monotonic() - self.inicio

        self.csv.writerow([
            round(tiempo, 2),
            self.soc if self.soc is not None else "",
            self.autonomia if self.autonomia is not None else "",
            int(self.retorno),
            self.x if self.x is not None else "",
            self.y if self.y is not None else "",
        ])

        self.filas += 1

        if self.filas % 10 == 0:
            self.get_logger().info(
                f"MUESTRAS={self.filas} | "
                f"SoC={self.soc} | "
                f"AUTONOMIA={self.autonomia} | "
                f"RETORNO={self.retorno}"
            )

    def cerrar(self):
        self.f.close()

        print("\n=== REGISTRO FINALIZADO ===", flush=True)
        print("ARCHIVO:", self.archivo, flush=True)
        print("MUESTRAS:", self.filas, flush=True)
        print("BATERIA RECIBIDA:", self.recibio_bateria, flush=True)
        print("LSTM RECIBIDA:", self.recibio_autonomia, flush=True)
        print("ODOMETRIA RECIBIDA:", self.recibio_odom, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--modo", choices=["fijo", "lstm"], required=True)
    parser.add_argument("--rep", type=int, required=True)
    args = parser.parse_args()

    if not 1 <= args.rep <= 5:
        parser.error("--rep debe estar entre 1 y 5")

    base = Path(__file__).resolve().parents[2]

    archivo = (
        base / "resultados" / "misiones"
        / f"{args.modo}_rep{args.rep:02d}_datos.csv"
    )

    rclpy.init()
    nodo = Registrador(archivo)

    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.cerrar()
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
