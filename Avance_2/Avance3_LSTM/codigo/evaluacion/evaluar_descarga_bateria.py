#!/usr/bin/env python3

import csv
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
SALIDA = BASE / "resultados" / "descarga_bateria_teorica.csv"

capacidad_ah = 0.20
potencia_w = 4.5
voltaje_nominal = 7.4

soc = 1.0
soc_minimo = 0.10

corriente_a = potencia_w / voltaje_nominal

tiempo = 0
datos = []

while soc > soc_minimo:
    datos.append([
        tiempo,
        round(soc, 6),
        round(corriente_a, 5)
    ])

    soc = max(
        soc_minimo,
        soc - corriente_a / (3600 * capacidad_ah)
    )

    tiempo += 1

SALIDA.parent.mkdir(parents=True, exist_ok=True)

with SALIDA.open("w", newline="") as f:
    escritor = csv.writer(f)
    escritor.writerow(["tiempo_s", "soc", "corriente_a"])
    escritor.writerows(datos)

print("=== DESCARGA TEORICA ===")
print("Capacidad:", capacidad_ah, "Ah")
print("Potencia:", potencia_w, "W")
print("Voltaje asumido:", voltaje_nominal, "V")
print("Corriente aproximada:", round(corriente_a, 3), "A")
print("Tiempo hasta 10 %:", tiempo, "segundos")
print("Archivo:", SALIDA)
