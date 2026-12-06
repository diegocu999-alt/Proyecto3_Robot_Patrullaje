#!/usr/bin/env python3

import csv
import math
import sys
from pathlib import Path

OBJETIVO = 0.30
BANDA = 0.03


def calcular(ruta):
    tiempos = []
    errores = []

    with open(ruta, newline="", encoding="utf-8") as archivo:
        lector = csv.DictReader(archivo)

        for fila in lector:
            distancia = fila["distancia_derecha_m"]

            if not distancia:
                continue

            distancia = float(distancia)

            if not math.isfinite(distancia):
                continue

            tiempo = float(fila["tiempo_s"])
            error = distancia - OBJETIVO

            tiempos.append(tiempo)
            errores.append(error)

    if not errores:
        print("ERROR: no hay mediciones validas.")
        return 1

    error_max = max(abs(e) for e in errores)

    rmse = math.sqrt(
        sum(e ** 2 for e in errores) / len(errores)
    )

    sobrepaso = max(
        [max(0.0, -e) for e in errores],
        default=0.0
    )

    # Solo se considera estabilizado cuando
    # todas las lecturas posteriores quedan en banda.
    tiempo_estabilizacion = None

    for i in range(len(errores)):
        if all(abs(e) <= BANDA for e in errores[i:]):
            tiempo_estabilizacion = tiempos[i]
            break

    print("\nMETRICAS DE EVALUACION")
    print("-" * 48)
    print(f"Muestras validas: {len(errores)}")
    print(f"Error maximo: {error_max:.4f} m")
    print(f"RMSE: {rmse:.4f} m")
    print(f"Sobrepaso inferior: {sobrepaso:.4f} m")

    if tiempo_estabilizacion is None:
        print("Tiempo estabilizacion: NO ALCANZADO")
    else:
        print(
            f"Tiempo estabilizacion: "
            f"{tiempo_estabilizacion:.3f} s"
        )

    print("-" * 48)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python3 calcular_metricas.py archivo.csv")
        sys.exit(1)

    sys.exit(calcular(Path(sys.argv[1])))
