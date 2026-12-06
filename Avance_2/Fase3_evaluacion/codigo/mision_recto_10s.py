#!/usr/bin/env python3

import sys
import time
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


class MisionRecto(ControladorIntegrado):

    def __init__(self):
        super().__init__()

        self.velocidad = 0.10
        self.lado = "derecha"
        self.motor = MotorLimitado(self.motor)

        self.fin = time.monotonic() + 10.0
        self.terminado = False
        self.movimiento_habilitado = True

        self.create_timer(0.1, self.supervisar)

        self.get_logger().info(
            "MISION RECTA: REP 1 | V=0.10 m/s"
        )

    def supervisar(self):
        if self.terminado:
            return

        if time.monotonic() >= self.fin:
            self.movimiento_habilitado = False
            self.terminado = True
            self.detener()

            self.get_logger().info(
                "MISION FINALIZADA: PARADA ACTIVADA"
            )


def main():
    rclpy.init()
    nodo = MisionRecto()

    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            nodo.movimiento_habilitado = False
            try:
                nodo.detener()
            except Exception:
                pass

        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
