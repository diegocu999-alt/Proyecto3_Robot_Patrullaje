#!/usr/bin/env python3

import time
from math import pi, inf

import rclpy
from sensor_msgs.msg import LaserScan

from controlador_integrado import ControladorIntegrado


class Capturador:
    def __init__(self):
        self.ordenes = []

    def publish(self, mensaje):
        self.ordenes.append((
            mensaje.linear.x,
            mensaje.angular.z
        ))

    def ultima(self):
        return self.ordenes[-1]


def crear_scan(frente, derecha=0.35, izquierda=1.40):
    msg = LaserScan()

    msg.angle_min = 0.0
    msg.angle_increment = 2 * pi / 360
    msg.range_min = 0.12
    msg.range_max = 3.5

    msg.ranges = [inf] * 360

    # Frontal: 0 grados
    msg.ranges[0] = frente

    # Izquierda: +90 grados
    msg.ranges[90] = izquierda

    # Derecha: -90 grados
    msg.ranges[270] = derecha

    return msg


def comprobar(nombre, condicion):
    estado = "CUMPLE" if condicion else "NO CUMPLE"
    print(f"{nombre}: {estado}")

    if not condicion:
        raise AssertionError(nombre)


def main():
    rclpy.init()
    nodo = ControladorIntegrado()

    # Capturar ordenes sin enviarlas al robot.
    capturador = Capturador()
    nodo.publicador = capturador

    try:
        print("\nPRUEBA DE SEGURIDAD INTEGRADA")
        print("-" * 50)

        # PRUEBA 1: movimiento deshabilitado
        nodo.movimiento_habilitado = False
        nodo.controlar()

        comprobar(
            "1. Movimiento deshabilitado",
            capturador.ultima() == (0.0, 0.0)
        )

        # PRUEBA 2: obstaculo frontal cercano
        nodo.movimiento_habilitado = True
        nodo.recibir_scan(crear_scan(0.20))
        nodo.controlar()

        comprobar(
            "2. Obstaculo a 0.20 m",
            capturador.ultima() == (0.0, 0.0)
            and nodo.seguridad.emergencia
        )

        # PRUEBA 3: perdida de comunicacion LiDAR
        nodo.ultimo_scan = time.monotonic() - 1.0
        nodo.controlar()

        comprobar(
            "3. Perdida de datos LiDAR",
            capturador.ultima() == (0.0, 0.0)
        )

        print("-" * 50)
        print("RESULTADO: 3/3 pruebas satisfactorias")

    finally:
        nodo.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
