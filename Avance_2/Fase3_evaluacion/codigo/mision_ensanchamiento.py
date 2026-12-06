#!/usr/bin/env python3

from nav_msgs.msg import Odometry
import sys
import time
import math
import argparse
from pathlib import Path

import rclpy

base = Path.home() / "Proyecto3_robot_patrullaje" / "Avance_2"

sys.path.insert(
    0, str(base / "Fase2_implementacion" / "codigo")
)

from controlador_integrado import ControladorIntegrado


class MotorLimitado:
    def __init__(self, motor):
        self.motor = motor

    def calcular(self, error, variacion):
        omega = self.motor.calcular(error, variacion)
        return max(-0.10, min(0.10, omega))


class MisionRedisenada(ControladorIntegrado):

    def __init__(self, velocidad_nominal=0.10):
        super().__init__()

        self.velocidad_nominal = velocidad_nominal
        self.velocidad = self.velocidad_nominal
        self.lado = "derecha"

        self.motor = MotorLimitado(self.motor)

        self.fin = time.monotonic() + 60.0
        self.terminado = False

        self.resultado = "PENDIENTE"

        self.posicion_x = None

        self.create_subscription(
            Odometry,
            "/odom",
            self.recibir_odom,
            10
        )

        # Se habilita desde el inicio del ensayo.
        self.movimiento_habilitado = True

        self.create_timer(0.1, self.supervisar)

        self.get_logger().info(
            "REDISENO: velocidad adaptativa, 10 segundos"
        )

    def recibir_odom(self, msg):
        self.posicion_x = msg.pose.pose.position.x

    def controlar(self):

        # Reducir velocidad al aproximarse a la pared
        # sin modificar las reglas Mamdani.
        if self.derecha is not None:
            distancia = self.derecha

            if math.isfinite(distancia):
                if distancia <= 0.30:
                    self.velocidad = 0.02
                elif distancia < 0.40:
                    factor = (distancia - 0.30) / 0.10
                    self.velocidad = (
                        0.02
                        + (self.velocidad_nominal - 0.02) * factor
                )
                else:
                    self.velocidad = self.velocidad_nominal
            else:
                self.velocidad = 0.0
        else:
            self.velocidad = 0.0

        # La clase base conserva la logica de
        # seguridad, filtrado e inferencia.
        super().controlar()

    def supervisar(self):
        if self.terminado:
            return

        if self.posicion_x is not None and self.posicion_x >= 1.70:
            self.movimiento_habilitado = False
            self.terminado = True
            self.detener()

            self.resultado = "OBJETIVO_ALCANZADO"

            self.get_logger().info(
                f"ENSANCHAMIENTO SUPERADO: X={self.posicion_x:.3f} m"
            )
            return

        if time.monotonic() >= self.fin:
            self.movimiento_habilitado = False
            self.terminado = True
            self.detener()

            self.resultado = "TIEMPO_AGOTADO"

            self.get_logger().info(
                "REDISENO FINALIZADO: PARADA ACTIVADA"
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--velocidad",
        type=float,
        choices=[0.10, 0.20],
        default=0.10
    )
    args = parser.parse_args()

    rclpy.init()
    nodo = MisionRedisenada(args.velocidad)

    try:
        while rclpy.ok() and not nodo.terminado:
            rclpy.spin_once(nodo, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass

    finally:
        nodo.movimiento_habilitado = False

        try:
            nodo.detener()
        except Exception:
            pass

        resultado_final = nodo.resultado

        nodo.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

    print("RESULTADO FINAL:", resultado_final, flush=True)

    if resultado_final != "OBJETIVO_ALCANZADO":
        raise SystemExit(1)

if __name__ == "__main__":
    main()
