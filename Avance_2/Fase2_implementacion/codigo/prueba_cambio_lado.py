#!/usr/bin/env python3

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

    # Interceptar las ordenes para no mover el robot
    nodo.publicador = capturador

    try:
        # Simular historial de la pared derecha
        nodo.historial.extend([0.32, 0.34, 0.33])
        nodo.error_anterior = 0.03
        nodo.tiempo_anterior = 1.0
        nodo.nueva_lectura = True

        # Simular movimiento previamente habilitado
        nodo.movimiento_habilitado = True

        nodo.cambiar_lado("izquierda")

        pruebas = {
            "Cambio a izquierda": nodo.lado == "izquierda",
            "Historial vacio": len(nodo.historial) == 0,
            "Error reiniciado": nodo.error_anterior is None,
            "Tiempo reiniciado": nodo.tiempo_anterior is None,
            "Movimiento deshabilitado":
                nodo.movimiento_habilitado is False,
            "Nueva lectura requerida":
                nodo.nueva_lectura is False,
            "Orden de parada":
                capturador.ordenes[-1] == (0.0, 0.0)
        }

        print("\nPRUEBAS DE CAMBIO DE PARED")
        print("-" * 50)

        for nombre, cumple in pruebas.items():
            print(
                f"{nombre}: "
                f"{'CUMPLE' if cumple else 'NO CUMPLE'}"
            )

        correctas = sum(pruebas.values())

        print("-" * 50)
        print(
            f"RESULTADO: {correctas}/{len(pruebas)} "
            "pruebas satisfactorias"
        )

        if correctas != len(pruebas):
            raise SystemExit(1)

    finally:
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
