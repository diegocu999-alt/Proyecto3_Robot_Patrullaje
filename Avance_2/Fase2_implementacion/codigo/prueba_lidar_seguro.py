#!/usr/bin/env python3

from math import pi, inf, nan, isclose
from sensor_msgs.msg import LaserScan
from controlador_integrado import ControladorIntegrado


def crear_scan(frente):
    msg = LaserScan()
    msg.angle_min = 0.0
    msg.angle_increment = 2 * pi / 360
    msg.range_min = 0.12
    msg.range_max = 3.5
    msg.ranges = [inf] * 360
    msg.ranges[0] = frente
    return msg


pruebas = [
    ("Obstaculo cercano", 0.20, 0.20),
    ("Sin obstaculo", inf, 3.5),
    ("Lectura invalida", nan, None),
]

correctas = 0

print("PRUEBAS DE SEGURIDAD DEL LIDAR")
print("-" * 50)

for nombre, valor, esperado in pruebas:

    resultado = ControladorIntegrado.medir_frente_seguro(
        crear_scan(valor)
    )

    if esperado is None:
        cumple = resultado is None
    else:
        cumple = (
            resultado is not None
            and isclose(resultado, esperado, abs_tol=1e-5)
        )

    correctas += int(cumple)

    print(
        f"{nombre}: {resultado} | "
        f"{'CUMPLE' if cumple else 'NO CUMPLE'}"
    )

print("-" * 50)
print(f"RESULTADO: {correctas}/3 pruebas satisfactorias")

if correctas != len(pruebas):
    raise SystemExit(1)
