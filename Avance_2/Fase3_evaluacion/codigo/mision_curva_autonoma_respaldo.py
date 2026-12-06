#!/usr/bin/env python3
import sys
import time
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
        self.movimiento_habilitado = True

        self.inicio = time.monotonic()
        self.terminado = False

        self.create_timer(0.1, self.supervisar)

        self.get_logger().info(
            "CURVA: aproximacion autonoma con Mamdani"
        )

    def supervisar(self):
        if self.terminado:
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
