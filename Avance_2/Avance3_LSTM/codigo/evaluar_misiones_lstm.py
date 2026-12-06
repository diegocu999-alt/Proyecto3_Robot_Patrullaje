from pathlib import Path
from collections import defaultdict
import csv
import json
import sys

import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from arquitectura_lstm import PredictorAutonomiaLSTM

BASE = Path(__file__).resolve().parent.parent
DATOS = BASE / "datos"
PROCESADOS = BASE / "procesados"
MODELOS = BASE / "modelos"
RESULTADOS = BASE / "resultados"
GRAFICAS = BASE / "graficas"

RESULTADOS.mkdir(exist_ok=True)
GRAFICAS.mkdir(exist_ok=True)

with open(PROCESADOS / "preprocesamiento.json") as f:
    meta = json.load(f)

variables = meta["variables"]
ventana = meta["tam_ventana"]
paso = meta["paso_ventana"]
misiones_test = [int(x) for x in meta["misiones_test"]]

media = np.array(
    [meta["media"][v] for v in variables],
    dtype=np.float32
)
desviacion = np.array(
    [meta["desviacion"][v] for v in variables],
    dtype=np.float32
)
desviacion[desviacion == 0] = 1

checkpoint = torch.load(
    MODELOS / "lstm_final.pt",
    map_location="cpu",
    weights_only=True
)

modelo = PredictorAutonomiaLSTM()
modelo.load_state_dict(checkpoint["state_dict"])
modelo.eval()

media_y = float(checkpoint["media_y"])
std_y = float(checkpoint["std_y"])

filas = defaultdict(list)

with open(DATOS / "misiones_200_regeneradas.csv", newline="") as f:
    lector = csv.DictReader(f)

    for fila in lector:
        identificador = int(fila["mision_id"])

        if identificador in misiones_test:
            filas[identificador].append(fila)

def evaluar_mision(identificador):
    registros = sorted(
        filas[identificador],
        key=lambda r: float(r["tiempo_s"])
    )

    x_original = np.array([
        [float(r[v]) for v in variables]
        for r in registros
    ], dtype=np.float32)

    x_normalizado = (x_original - media) / desviacion

    tiempos = []
    reales = []
    ventanas = []

    for inicio in range(0, len(registros) - ventana + 1, paso):
        fin = inicio + ventana

        ventanas.append(x_normalizado[inicio:fin])

        tiempos.append(
            float(registros[fin - 1]["tiempo_s"])
        )
        reales.append(
            float(registros[fin - 1]["tiempo_restante_s"])
        )

    if not ventanas:
        raise ValueError(
            f"Mision {identificador}: sin ventanas validas"
        )

    X = torch.tensor(np.array(ventanas), dtype=torch.float32)

    with torch.no_grad():
        predicciones = (
            modelo(X).numpy().reshape(-1) * std_y + media_y
        )

    tiempos = np.array(tiempos)
    reales = np.array(reales)
    errores = predicciones - reales

    duracion = max(
        float(registros[-1]["tiempo_s"]),
        1.0
    )

    return tiempos, reales, predicciones, errores, duracion

# Evaluar TODAS las misiones reservadas para prueba.
resultados = {}
errores_tramos = defaultdict(list)

for identificador in misiones_test:
    tiempos, reales, pred, errores, duracion = evaluar_mision(
        identificador
    )

    resultados[identificador] = (
        tiempos, reales, pred, errores, duracion
    )

    for tiempo, error in zip(tiempos, errores):
        fraccion = tiempo / duracion

        if fraccion < 1/3:
            tramo = "Inicio"
        elif fraccion < 2/3:
            tramo = "Mitad"
        else:
            tramo = "Final"

        errores_tramos[tramo].append(float(error))

# Crear tres graficas de misiones NO utilizadas al entrenar.
seleccionadas = misiones_test[:3]

for identificador in seleccionadas:
    tiempos, reales, pred, errores, duracion = resultados[
        identificador
    ]

    plt.figure(figsize=(9, 5))
    plt.plot(tiempos, reales, label="Autonomia real")
    plt.plot(tiempos, pred, label="Prediccion LSTM")

    plt.xlabel("Tiempo transcurrido (s)")
    plt.ylabel("Autonomia restante (s)")
    plt.title(f"Mision de prueba {identificador}")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    destino = GRAFICAS / f"prediccion_mision_{identificador}.png"
    plt.savefig(destino, dpi=160)
    plt.close()

    csv_destino = (
        RESULTADOS / f"prediccion_mision_{identificador}.csv"
    )

    with csv_destino.open("w", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow([
            "tiempo_s", "real_s", "predicho_s", "error_s"
        ])

        for valores in zip(tiempos, reales, pred, errores):
            escritor.writerow([float(v) for v in valores])

    mae = float(np.mean(np.abs(errores)))
    rmse = float(np.sqrt(np.mean(errores ** 2)))

    print(
        f"MISION {identificador} | "
        f"MAE={mae:.3f} s | RMSE={rmse:.3f} s"
    )
    print("GRAFICA:", destino)

# Calcular metricas por tramo en todas las misiones test.
tabla = []

for tramo in ("Inicio", "Mitad", "Final"):
    errores = np.array(errores_tramos[tramo])

    fila = {
        "tramo": tramo,
        "muestras": len(errores),
        "MAE_s": float(np.mean(np.abs(errores))),
        "RMSE_s": float(np.sqrt(np.mean(errores ** 2)))
    }

    tabla.append(fila)

with (RESULTADOS / "errores_por_tramo.csv").open(
    "w", newline=""
) as f:
    escritor = csv.DictWriter(f, fieldnames=list(tabla[0]))
    escritor.writeheader()
    escritor.writerows(tabla)

print("\n=== ERROR POR TRAMO - TODAS LAS MISIONES TEST ===")

for fila in tabla:
    print(
        fila["tramo"],
        "| muestras:", fila["muestras"],
        "| MAE:", round(fila["MAE_s"], 3), "s",
        "| RMSE:", round(fila["RMSE_s"], 3), "s"
    )

print("\nEVALUACION DE MISIONES FINALIZADA")
