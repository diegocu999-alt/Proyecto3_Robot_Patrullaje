#!/usr/bin/env python3

import csv
import time
from pathlib import Path

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState


class MedidorDescarga(Node):

    def __init__(self):
        super().__init__("medidor_descarga_ros2")

        base = Path(__file__).resolve().parents[2]
        self.archivo = base / "resultados" / "descarga_real_ros2.csv"
        self.archivo.parent.mkdir(parents=True, exist_ok=True)

        self.f = self.archivo.open("w", newline="", buffering=1)
        self.csv = csv.writer(self.f)
        self.csv.writerow([
            "tiempo_s", "soc", "voltaje_v", "corriente_a"
        ])

        self.inicio = None
        self.terminado = False
        self.ultima_info = 0

        self.create_subscription(
            BatteryState, "/battery_state", self.recibir, 10
        )

        print("REGISTRADOR LISTO", flush=True)

    def recibir(self, msg):
        ahora = time.monotonic()

        if self.inicio is None:
            self.inicio = ahora
            print(
                f"INICIO | SoC={msg.percentage * 100:.2f}%",
                flush=True
            )

        tiempo = ahora - self.inicio

        self.csv.writerow([
            round(tiempo, 2),
            round(float(msg.percentage), 6),
            round(float(msg.voltage), 5),
            round(float(msg.current), 5),
        ])

        if ahora - self.ultima_info >= 30:
            print(
                f"TIEMPO={tiempo:.1f}s | "
                f"SoC={msg.percentage * 100:.2f}%",
                flush=True
            )
            self.ultima_info = ahora

        if msg.percentage <= 0.1001:
            print("\nDESCARGA FINALIZADA", flush=True)
            print(f"TIEMPO MEDIDO: {tiempo:.2f} segundos", flush=True)
            print(f"ARCHIVO: {self.archivo}", flush=True)
            self.terminado = True

    def cerrar(self):
        self.f.close()


def main():
    rclpy.init()
    nodo = MedidorDescarga()

    try:
        while rclpy.ok() and not nodo.terminado:
            rclpy.spin_once(nodo, timeout_sec=0.5)
    except KeyboardInterrupt:
        print("MEDICION INTERRUMPIDA", flush=True)
    finally:
        nodo.cerrar()
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
