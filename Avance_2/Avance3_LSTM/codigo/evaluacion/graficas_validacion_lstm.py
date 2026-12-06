import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parents[2]
RESULTADOS = BASE / "resultados"
SALIDA = RESULTADOS / "graficas_validacion"
SALIDA.mkdir(exist_ok=True)

# GRÁFICA 1: entrenamiento y validación LSTM
archivo = RESULTADOS / "historial_lstm.csv"

with archivo.open() as f:
    datos = list(csv.DictReader(f))

epocas = [int(r["epoca"]) for r in datos]
train = [float(r["mse_train_normalizado"]) for r in datos]
val = [float(r["mse_val_normalizado"]) for r in datos]

plt.figure(figsize=(9, 5))
plt.plot(epocas, train, marker="o", label="Entrenamiento")
plt.plot(epocas, val, marker="o", label="Validación")
plt.xlabel("Época")
plt.ylabel("MSE normalizado")
plt.title("LSTM - Curvas de entrenamiento y validación")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(SALIDA / "01_entrenamiento_lstm.png", dpi=180)
plt.close()

print("GUARDADA: 01_entrenamiento_lstm.png")

# GRÁFICAS 2, 3 y 4: autonomía real vs. predicha
for mision in (35, 45, 185):
    archivo = RESULTADOS / f"prediccion_mision_{mision}.csv"

    with archivo.open() as f:
        datos = list(csv.DictReader(f))

    t = [float(r["tiempo_s"]) for r in datos]
    real = [float(r["real_s"]) for r in datos]
    pred = [float(r["predicho_s"]) for r in datos]

    plt.figure(figsize=(9, 5))
    plt.plot(t, real, label="Autonomía real", linewidth=2)
    plt.plot(t, pred, label="Predicción LSTM", linewidth=2)

    plt.xlabel("Tiempo transcurrido (s)")
    plt.ylabel("Autonomía restante (s)")
    plt.title(f"Misión {mision}: autonomía real vs. LSTM")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    nombre = f"02_prediccion_mision_{mision}.png"
    plt.savefig(SALIDA / nombre, dpi=180)
    plt.close()

    print("GUARDADA:", nombre)

print("\nCUATRO GRAFICAS GENERADAS CORRECTAMENTE")
