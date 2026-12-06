#!/usr/bin/env python3

import time
import rclpy

from controlador_integrado import ControladorIntegrado


class Capturador:
    def __init__(self):
        self.ordenes = []

    def publish(self, mensaje):
        self.ordenes.append((
            mensaje.linear.x,
            mensaje.angular.z
        ))


def main():
    rclpy.init()
    nodo = ControladorIntegrado()
    capturador = Capturador()

    # Sustituir publicador por capturador de pruebas
    nodo.publicador = capturador

    try:
        print("\nPRUEBA DE PARADA AUTOMATICA")
        print("-" * 50)

        # Simular que antes existio una orden de avance
        capturador.ordenes.append((0.15, 0.20))

        print("Orden anterior: avance 0.15 m/s")

        # Habilitacion solo en este objeto de prueba
        nodo.movimiento_habilitado = True

        # Simular ultima lectura hace 1 segundo
        nodo.ultimo_scan = time.monotonic() - 1.0

        # Ejecutar la logica de seguridad
        nodo.controlar()

        ultima = capturador.ordenes[-1]

        print(
            f"Orden de parada: "
            f"lineal={ultima[0]:.3f} | "
            f"angular={ultima[1]:.3f}"
        )

        cumple = (
            len(capturador.ordenes) >= 2
            and ultima == (0.0, 0.0)
            and nodo.seguridad.emergencia
        )

        print("-" * 50)
        print(
            "RESULTADO: "
            + ("CUMPLE" if cumple else "NO CUMPLE")
        )

        if not cumple:
            raise AssertionError(
                "La parada automatica no se verifico"
            )

    finally:
        nodo.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
