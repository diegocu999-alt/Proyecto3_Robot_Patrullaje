import csv
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
RESULTADOS = BASE / "resultados"
SALIDA = RESULTADOS / "metricas_lstm_por_tramo.csv"

def calcular(filas):
    errores = [
        float(r["predicho_s"]) - float(r["real_s"])
        for r in filas
    ]
    mae = sum(abs(e) for e in errores) / len(errores)
    rmse = math.sqrt(sum(e * e for e in errores) / len(errores))
    return round(mae, 3), round(rmse, 3)

resultados = []

for mision in (35, 45, 185):
    archivo = RESULTADOS / f"prediccion_mision_{mision}.csv"

    with archivo.open() as f:
        filas = list(csv.DictReader(f))

    filas.sort(key=lambda r: float(r["tiempo_s"]))
    n = len(filas)

    if n < 3:
        raise ValueError(f"Mision {mision}: datos insuficientes")

    # Dividir la descarga en tres tramos temporales.
    cortes = [0, n // 3, 2 * n // 3, n]

    grupos = [
        ("Inicio", filas[cortes[0]:cortes[1]]),
        ("Mitad", filas[cortes[1]:cortes[2]]),
        ("Final", filas[cortes[2]:cortes[3]]),
        ("Global", filas)
    ]

    for tramo, datos in grupos:
        mae, rmse = calcular(datos)
        resultados.append({
            "mision": mision,
            "tramo": tramo,
            "muestras": len(datos),
            "mae_s": mae,
            "rmse_s": rmse
        })

with SALIDA.open("w", newline="") as f:
    columnas = ["mision", "tramo", "muestras", "mae_s", "rmse_s"]
    escritor = csv.DictWriter(f, fieldnames=columnas)
    escritor.writeheader()
    escritor.writerows(resultados)

print("\n=== ERRORES DE PREDICCION LSTM ===")
print(f"{'MISION':<9} {'TRAMO':<9} {'MUESTRAS':>8} {'MAE (s)':>11} {'RMSE (s)':>11}")
print("-" * 54)

for r in resultados:
    print(
        f"{r['mision']:<9} "
        f"{r['tramo']:<9} "
        f"{r['muestras']:>8} "
        f"{r['mae_s']:>11.3f} "
        f"{r['rmse_s']:>11.3f}"
    )

print("\nARCHIVO GUARDADO:", SALIDA)
print("Nota: tramos definidos por tercios temporales de las muestras.")
