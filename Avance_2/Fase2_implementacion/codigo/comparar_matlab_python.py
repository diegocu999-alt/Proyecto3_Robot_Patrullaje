#!/usr/bin/env python3

import csv
from pathlib import Path
from motor_difuso import MotorDifuso

BASE = (
    Path.home()
    / "Proyecto3_robot_patrullaje"
    / "Avance_2"
    / "Fase2_implementacion"
)

ENTRADA = BASE / "matlab" / "resultados_matlab.csv"
SALIDA = BASE / "pruebas" / "comparacion_matlab_python.csv"

TOLERANCIA = 0.048

motor = MotorDifuso()
resultados = []

with ENTRADA.open("r", encoding="utf-8-sig", newline="") as archivo:
    lector = csv.DictReader(archivo)

    for numero, fila in enumerate(lector, 1):
        error = float(fila["Error_m"])
        variacion = float(fila["Variacion_m_s"])
        omega_matlab = float(fila["Omega_MATLAB_rad_s"])

        omega_python = motor.calcular(error, variacion)
        diferencia = abs(omega_matlab - omega_python)

        estado = "CUMPLE" if diferencia < TOLERANCIA else "NO CUMPLE"

        resultados.append({
            "Prueba": numero,
            "Error_m": error,
            "Variacion_m_s": variacion,
            "Omega_MATLAB_rad_s": omega_matlab,
            "Omega_Python_rad_s": omega_python,
            "Diferencia_rad_s": diferencia,
            "Estado": estado
        })

if len(resultados) != 10:
    raise SystemExit(
        f"Se esperaban 10 pruebas; se encontraron {len(resultados)}."
    )

SALIDA.parent.mkdir(parents=True, exist_ok=True)

with SALIDA.open("w", newline="", encoding="utf-8") as archivo:
    escritor = csv.DictWriter(
        archivo,
        fieldnames=list(resultados[0].keys())
    )
    escritor.writeheader()
    escritor.writerows(resultados)

print("\nCOMPARACION MATLAB VS PYTHON")
print("-" * 75)

for r in resultados:
    print(
        f"Prueba {r['Prueba']:02d} | "
        f"MATLAB={r['Omega_MATLAB_rad_s']:+.6f} | "
        f"Python={r['Omega_Python_rad_s']:+.6f} | "
        f"Diferencia={r['Diferencia_rad_s']:.6f} | "
        f"{r['Estado']}"
    )

cumplen = sum(r["Estado"] == "CUMPLE" for r in resultados)
maxima = max(r["Diferencia_rad_s"] for r in resultados)

print("-" * 75)
print(f"RESULTADO: {cumplen}/10 pruebas cumplen")
print(f"Diferencia maxima: {maxima:.6f} rad/s")
print(f"Tolerancia: menor que {TOLERANCIA:.6f} rad/s")
print(f"Archivo guardado: {SALIDA}")
