#!/usr/bin/env python3
import argparse
import csv
import json
import math
import time
from pathlib import Path

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist
from std_msgs.msg import Float32, Bool


class Registrador(Node):
    def __init__(self, modo, rep):
        super().__init__("registrador_mision_v2")

        base = Path(__file__).resolve().parents[2]
        carpeta = base / "resultados" / "misiones"
        carpeta.mkdir(parents=True, exist_ok=True)

        nombre = f"{modo}_rep{rep:02d}"
        self.csv_path = carpeta / f"{nombre}_datos.csv"
        self.resumen_path = carpeta / f"{nombre}_resumen.json"

        if self.csv_path.exists() or self.resumen_path.exists():
            raise FileExistsError(
                f"Ya existen resultados de {nombre}. "
                "No se sobrescribiran."
            )

        self.f = self.csv_path.open("w", newline="", buffering=1)
        self.writer = csv.writer(self.f)
        self.writer.writerow([
            "tiempo_s", "soc", "autonomia_s",
            "orden_retorno", "x", "y",
            "velocidad_lineal", "velocidad_angular"
        ])

        self.modo = modo
        self.rep = rep
        self.inicio_registro = time.monotonic()
        self.inicio_movimiento = None
        self.fin = False
        self.salio_base = False
        self.retorno_ordenado = False
        self.soc_inicial = None

        self.soc = None
        self.autonomia = None
        self.x = None
        self.y = None
        self.v = 0.0
        self.w = 0.0
        self.ultimo_cmd = None
        self.filas = 0

        self.create_subscription(
            BatteryState, "/battery_state", self.cb_bateria, 10
        )
        self.create_subscription(
            Float32, "/autonomia_restante", self.cb_autonomia, 10
        )
        self.create_subscription(
            Bool, "/orden_retorno", self.cb_retorno, 10
        )
        self.create_subscription(
            Odometry, "/odom", self.cb_odom, 10
        )
        self.create_subscription(
            Twist, "/cmd_vel", self.cb_velocidad, 10
        )

        self.create_timer(1.0, self.registrar)
        print(f"REGISTRADOR LISTO: {nombre}", flush=True)

    def cb_bateria(self, msg):
        if math.isfinite(msg.percentage):
            self.soc = float(msg.percentage)

    def cb_autonomia(self, msg):
        if math.isfinite(msg.data):
            self.autonomia = float(msg.data)

    def cb_retorno(self, msg):
        if msg.data:
            self.retorno_ordenado = True

    def cb_odom(self, msg):
        self.x = float(msg.pose.pose.position.x)
        self.y = float(msg.pose.pose.position.y)

    def cb_velocidad(self, msg):
        self.v = float(msg.linear.x)
        self.w = float(msg.angular.z)
        self.ultimo_cmd = time.monotonic()

        if (
            self.inicio_movimiento is None
            and self.soc is not None
            and (abs(self.v) > 0.001 or abs(self.w) > 0.001)
        ):
            self.inicio_movimiento = time.monotonic()
            self.soc_inicial = self.soc
            print(
                f"MOVIMIENTO INICIADO | SoC={self.soc*100:.2f}%",
                flush=True
            )

    def registrar(self):
        if self.fin:
            return

        ahora = time.monotonic()
        tiempo = ahora - self.inicio_registro

        self.writer.writerow([
            round(tiempo, 2),
            self.soc if self.soc is not None else "",
            self.autonomia if self.autonomia is not None else "",
            int(self.retorno_ordenado),
            self.x if self.x is not None else "",
            self.y if self.y is not None else "",
            self.v, self.w
        ])
        self.filas += 1

        if self.x is None or self.y is None:
            return

        distancia = math.hypot(self.x - 1.0, self.y - 0.4)

        if self.inicio_movimiento is not None and distancia > 1.0:
            self.salio_base = True

        if (
            self.salio_base
            and distancia < 0.035
            and self.soc is not None
        ):
            resumen = {
                "estrategia": self.modo,
                "repeticion": self.rep,
                "soc_inicio_movimiento": self.soc_inicial,
                "soc_llegada_base": self.soc,
                "autonomia_ultima": self.autonomia,
                "retorno_ordenado": self.retorno_ordenado,
                "tiempo_desde_inicio_movimiento_s":
                    round(ahora - self.inicio_movimiento, 2),
                "distancia_base_m": round(distancia, 4),
                "muestras": self.filas,
                "criterio_llegada": "distancia < 0.035 m tras salir > 1 m"
            }

            self.resumen_path.write_text(
                json.dumps(resumen, indent=2)
            )

            print("\n=== LLEGADA A BASE DETECTADA ===", flush=True)
            print(f"SoC INICIAL: {self.soc_inicial*100:.2f}%", flush=True)
            print(f"SoC FINAL: {self.soc*100:.2f}%", flush=True)
            print(f"DISTANCIA: {distancia:.3f} m", flush=True)
            print(f"RESUMEN: {self.resumen_path}", flush=True)

            self.fin = True

    def cerrar(self):
        self.f.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--modo", choices=["fijo", "lstm"], required=True)
    p.add_argument("--rep", type=int, choices=range(1, 6), required=True)
    a = p.parse_args()

    rclpy.init()

    try:
        nodo = Registrador(a.modo, a.rep)
    except FileExistsError as e:
        print("ERROR:", e)
        rclpy.shutdown()
        return

    try:
        while rclpy.ok() and not nodo.fin:
            rclpy.spin_once(nodo, timeout_sec=0.2)
    except KeyboardInterrupt:
        print("REGISTRO INTERRUMPIDO", flush=True)
    finally:
        nodo.cerrar()
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
