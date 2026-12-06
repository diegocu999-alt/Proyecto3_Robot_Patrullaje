#!/usr/bin/env python3

import time
import rclpy
from controlador_integrado import ControladorIntegrado


class Capturador:
    def __init__(self):
        self.ordenes = []

    def publish(self, msg):
        self.ordenes.append((
            msg.linear.x,
            msg.angular.z
        ))

    def ultima(self):
        return self.ordenes[-1]


def comprobar(nombre, condicion):
    estado = "CUMPLE" if condicion else "NO CUMPLE"
    print(f"{nombre}: {estado}")
    return condicion


def main():
    rclpy.init()
    nodo = ControladorIntegrado()
    capturador = Capturador()

    nodo.publicador = capturador

    try:
        nodo.movimiento_habilitado = True
        resultados = []

        def ejecutar(frente, lado):
            nodo.lado = lado
            nodo.frontal = frente
            nodo.ultimo_scan = time.monotonic()
            nodo.controlar()
            return capturador.ultima()

        print("\nPRUEBAS GIRO DE EMERGENCIA")
        print("-" * 50)

        # Emergencia siguiendo pared derecha
        lineal, angular = ejecutar(0.30, "derecha")
        resultados.append(comprobar(
            "1. Giro izquierdo ante obstaculo",
            abs(lineal) < 1e-9 and angular > 0
        ))

        # Mantener emergencia en banda de histeresis
        lineal, angular = ejecutar(0.40, "derecha")
        resultados.append(comprobar(
            "2. Histeresis mantiene giro",
            abs(lineal) < 1e-9 and angular > 0
        ))

        # Modo espejo: invertir giro
        lineal, angular = ejecutar(0.30, "izquierda")
        resultados.append(comprobar(
            "3. Giro derecho en modo espejo",
            abs(lineal) < 1e-9 and angular < 0
        ))

        # Perdida del LiDAR: parada total
        nodo.frontal = 0.30
        nodo.ultimo_scan = time.monotonic() - 1.0
        nodo.controlar()
        lineal, angular = capturador.ultima()

        resultados.append(comprobar(
            "4. Perdida LiDAR detiene el robot",
            abs(lineal) < 1e-9 and abs(angular) < 1e-9
        ))

        print("-" * 50)
        print(
            f"RESULTADO: {sum(resultados)}/"
            f"{len(resultados)} pruebas satisfactorias"
        )

        if not all(resultados):
            raise SystemExit(1)

    finally:
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
