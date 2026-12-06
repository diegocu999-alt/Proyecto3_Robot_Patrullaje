from pathlib import Path
import csv
import copy
import json
import random

import numpy as np
import torch
import torch.nn as nn
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from torch.utils.data import TensorDataset, DataLoader
from arquitectura_lstm import PredictorAutonomiaLSTM
from arquitectura_mlp import PredictorAutonomiaMLP

BASE = Path(__file__).resolve().parent.parent
PROCESADOS = BASE / "procesados"
MODELOS = BASE / "modelos"
RESULTADOS = BASE / "resultados"
GRAFICAS = BASE / "graficas"

for carpeta in (MODELOS, RESULTADOS, GRAFICAS):
    carpeta.mkdir(parents=True, exist_ok=True)

SEMILLA = 42
EPOCAS_MAX = 30
EPOCAS_MIN = 20
PACIENCIA = 5
LOTE = 64
TASA = 0.001

random.seed(SEMILLA)
np.random.seed(SEMILLA)
torch.manual_seed(SEMILLA)
torch.set_num_threads(2)

def cargar(nombre):
    with np.load(PROCESADOS / f"{nombre}.npz") as d:
        X = d["X"].astype(np.float32)
        y = d["y"].astype(np.float32)
    assert X.ndim == 3 and X.shape[1:] == (30, 5)
    assert len(X) == len(y)
    assert np.isfinite(X).all() and np.isfinite(y).all()
    return X, y

Xtr, ytr = cargar("train")
Xva, yva = cargar("val")
Xte, yte = cargar("test")

media_y = float(ytr.mean())
std_y = float(ytr.std())
if std_y == 0:
    std_y = 1.0

print("=== DATOS CARGADOS ===", flush=True)
print("TRAIN:", Xtr.shape, flush=True)
print("VAL:", Xva.shape, flush=True)
print("TEST:", Xte.shape, flush=True)

def preparar(X, y, tipo):
    if tipo == "MLP":
        X = X[:, -1, :]

    entradas = torch.from_numpy(
        np.ascontiguousarray(X)
    )
    salidas = torch.from_numpy(
        ((y - media_y) / std_y).reshape(-1, 1)
    )

    return TensorDataset(entradas, salidas)

def evaluar_perdida(modelo, cargador, criterio):
    modelo.eval()
    total = 0.0
    cantidad = 0

    with torch.no_grad():
        for X, y in cargador:
            pred = modelo(X)
            perdida = criterio(pred, y)
            total += perdida.item() * len(X)
            cantidad += len(X)

    return total / cantidad

def predecir(modelo, X, tipo):
    modelo.eval()
    if tipo == "MLP":
        X = X[:, -1, :]

    predicciones = []

    with torch.no_grad():
        for inicio in range(0, len(X), 512):
            lote = torch.from_numpy(
                np.ascontiguousarray(X[inicio:inicio+512])
            )
            pred = modelo(lote).numpy().reshape(-1)
            predicciones.append(pred)

    return np.concatenate(predicciones) * std_y + media_y

def metricas(y, pred):
    error = y - pred
    return {
        "MAE_s": float(np.mean(np.abs(error))),
        "RMSE_s": float(np.sqrt(np.mean(error ** 2))),
        "MAE_pct_duracion_media": float(
            100 * np.mean(np.abs(error)) / max(float(np.mean(y)), 1)
        )
    }

reporte = {
    "semilla": SEMILLA,
    "optimizador": "Adam",
    "tasa_aprendizaje": TASA,
    "lote": LOTE,
    "epocas_minimas": EPOCAS_MIN,
    "epocas_maximas": EPOCAS_MAX,
    "early_stopping_paciencia": PACIENCIA,
    "normalizacion_objetivo": {
        "media_train": media_y,
        "std_train": std_y
    },
    "modelos": {}
}

for tipo in ("MLP", "LSTM"):
    print("\n=== ENTRENANDO", tipo, "===", flush=True)

    if tipo == "MLP":
        modelo = PredictorAutonomiaMLP()
    else:
        modelo = PredictorAutonomiaLSTM()

    train_ds = preparar(Xtr, ytr, tipo)
    val_ds = preparar(Xva, yva, tipo)

    train_loader = DataLoader(
        train_ds, batch_size=LOTE, shuffle=True
    )
    val_loader = DataLoader(
        val_ds, batch_size=LOTE, shuffle=False
    )

    optimizador = torch.optim.Adam(
        modelo.parameters(), lr=TASA
    )
    criterio = nn.MSELoss()

    historial = []
    mejor_val = float("inf")
    mejor_estado = None
    mejor_epoca = 0
    sin_mejora = 0

    for epoca in range(1, EPOCAS_MAX + 1):
        modelo.train()
        total = 0.0

        for X, y in train_loader:
            optimizador.zero_grad()
            pred = modelo(X)
            perdida = criterio(pred, y)
            perdida.backward()
            optimizador.step()
            total += perdida.item() * len(X)

        loss_train = total / len(train_ds)
        loss_val = evaluar_perdida(
            modelo, val_loader, criterio
        )

        historial.append({
            "epoca": epoca,
            "mse_train_normalizado": loss_train,
            "mse_val_normalizado": loss_val
        })

        print(
            f"{tipo} EPOCA {epoca:02d}/{EPOCAS_MAX} | "
            f"MSE train={loss_train:.5f} | "
            f"MSE val={loss_val:.5f}",
            flush=True
        )

        if loss_val < mejor_val - 1e-5:
            mejor_val = loss_val
            mejor_epoca = epoca
            mejor_estado = copy.deepcopy(
                modelo.state_dict()
            )
            sin_mejora = 0
        else:
            sin_mejora += 1

        if epoca >= EPOCAS_MIN and sin_mejora >= PACIENCIA:
            print("EARLY STOPPING ACTIVADO", flush=True)
            break

    modelo.load_state_dict(mejor_estado)

    ruta_modelo = MODELOS / f"{tipo.lower()}_final.pt"
    torch.save({
        "modelo": tipo,
        "state_dict": mejor_estado,
        "media_y": media_y,
        "std_y": std_y,
        "mejor_epoca": mejor_epoca
    }, ruta_modelo)

    metricas_tipo = {
        "mejor_epoca": mejor_epoca,
        "epocas_ejecutadas": len(historial)
    }

    for nombre, X, y in (
        ("train", Xtr, ytr),
        ("val", Xva, yva),
        ("test", Xte, yte)
    ):
        pred = predecir(modelo, X, tipo)
        metricas_tipo[nombre] = metricas(y, pred)

        if nombre == "test":
            ruta_pred = RESULTADOS / (
                f"predicciones_test_{tipo.lower()}.csv"
            )
            with ruta_pred.open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "indice", "real_s", "predicho_s", "error_s"
                ])
                for i, (real, estimado) in enumerate(zip(y, pred)):
                    writer.writerow([
                        i, float(real),
                        float(estimado),
                        float(estimado - real)
                    ])

    reporte["modelos"][tipo] = metricas_tipo

    ruta_hist = RESULTADOS / (
        f"historial_{tipo.lower()}.csv"
    )
    with ruta_hist.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(historial[0])
        )
        writer.writeheader()
        writer.writerows(historial)

    plt.figure(figsize=(8, 5))
    plt.plot(
        [h["epoca"] for h in historial],
        [h["mse_train_normalizado"] for h in historial],
        label="Entrenamiento"
    )
    plt.plot(
        [h["epoca"] for h in historial],
        [h["mse_val_normalizado"] for h in historial],
        label="Validacion"
    )
    plt.xlabel("Epoca")
    plt.ylabel("MSE del objetivo normalizado")
    plt.title("Curva de perdida - " + tipo)
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(
        GRAFICAS / f"perdida_{tipo.lower()}.png",
        dpi=160
    )
    plt.close()

    print(
        tipo,
        "MAE TEST:",
        round(metricas_tipo["test"]["MAE_s"], 3),
        "segundos",
        flush=True
    )
    print(
        tipo,
        "RMSE TEST:",
        round(metricas_tipo["test"]["RMSE_s"], 3),
        "segundos",
        flush=True
    )

ruta_reporte = RESULTADOS / "comparacion_lstm_mlp.json"
ruta_reporte.write_text(
    json.dumps(reporte, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n=== ENTRENAMIENTO COMPLETADO ===", flush=True)
print("RESULTADOS:", ruta_reporte, flush=True)
print("MODELOS:", MODELOS, flush=True)
print("GRAFICAS:", GRAFICAS, flush=True)
