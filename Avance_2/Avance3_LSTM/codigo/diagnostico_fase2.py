import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RESULTADOS = BASE / "resultados"

with open(RESULTADOS / "comparacion_lstm_mlp.json") as f:
    reporte = json.load(f)

lineas = [
    "# AVANCE 3 - DIAGNOSTICO DE ENTRENAMIENTO",
    "",
    "## Metodologia",
    "Se entrenaron dos modelos para estimar el tiempo restante",
    "hasta SoC = 10 %, utilizando datos sinteticos de bateria.",
    "La LSTM recibe ventanas de 30 x 5 variables y la MLP",
    "utiliza las cinco variables del instante actual.",
    "",
    "Optimizador: Adam",
    "Tasa de aprendizaje: 0.001",
    "Tamano de lote: 64",
    "Funcion de perdida: MSE",
    "",
]

for nombre in ("MLP", "LSTM"):
    archivo = RESULTADOS / f"historial_{nombre.lower()}.csv"

    with archivo.open(newline="") as f:
        historial = list(csv.DictReader(f))

    train = [
        float(f["mse_train_normalizado"])
        for f in historial
    ]
    val = [
        float(f["mse_val_normalizado"])
        for f in historial
    ]

    datos = reporte["modelos"][nombre]
    mejor = min(range(len(val)), key=lambda i: val[i])

    lineas += [
        f"## Diagnostico de {nombre}",
        "",
        f"- Epocas ejecutadas: {len(historial)}",
        f"- Mejor epoca de validacion: {mejor + 1}",
        f"- MSE entrenamiento inicial: {train[0]:.6f}",
        f"- MSE entrenamiento final: {train[-1]:.6f}",
        f"- MSE validacion inicial: {val[0]:.6f}",
        f"- MSE validacion minimo: {val[mejor]:.6f}",
        f"- MSE validacion final: {val[-1]:.6f}",
        f"- MAE prueba: {datos['test']['MAE_s']:.3f} s",
        f"- RMSE prueba: {datos['test']['RMSE_s']:.3f} s",
        "",
    ]

    if val[-1] > val[mejor] * 1.10:
        lineas.append(
            "La perdida de validacion final supera en mas del 10 % "
            "el minimo registrado. Esto sugiere fluctuaciones o "
            "posible sobreajuste en las ultimas epocas, "
            "pero no demuestra por si solo sobreajuste."
        )
    else:
        lineas.append(
            "La perdida de validacion final se mantiene cercana "
            "al mejor valor. No se observa un deterioro final "
            "pronunciado con este criterio."
        )

    if nombre == "LSTM":
        lineas.append(
            "Se aplico early stopping y se recuperaron "
            "los pesos de la mejor epoca de validacion."
        )
    else:
        lineas.append(
            "La MLP completo las 30 epocas programadas."
        )

    lineas.append("")

mlp = reporte["modelos"]["MLP"]["test"]
lstm = reporte["modelos"]["LSTM"]["test"]

mejora_mae = 100 * (
    mlp["MAE_s"] - lstm["MAE_s"]
) / mlp["MAE_s"]

mejora_rmse = 100 * (
    mlp["RMSE_s"] - lstm["RMSE_s"]
) / mlp["RMSE_s"]

lineas += [
    "## Comparacion final",
    "",
    f"- Reduccion de MAE con LSTM: {mejora_mae:.2f} %",
    f"- Reduccion de RMSE con LSTM: {mejora_rmse:.2f} %",
    "",
    "## Interpretacion",
    "",
    "En este conjunto de prueba sintetico, la LSTM obtuvo",
    "menor error de prediccion que la MLP de referencia.",
    "El comportamiento de las curvas debe interpretarse",
    "junto con las metricas de validacion y prueba.",
    "",
    "Estos resultados aun no validan el predictor integrado",
    "en ROS 2 ni el comportamiento del robot en Gazebo.",
    "",
    "## Evidencias",
    "",
    "- graficas/perdida_lstm.png",
    "- graficas/perdida_mlp.png",
    "- graficas/prediccion_mision_45.png",
    "- graficas/prediccion_mision_185.png",
    "- graficas/prediccion_mision_35.png",
    "- resultados/comparacion_lstm_mlp.json",
    "- resultados/errores_por_tramo.csv",
]

destino = RESULTADOS / "DIAGNOSTICO_FASE2.md"
destino.write_text(
    "\n".join(lineas) + "\n",
    encoding="utf-8"
)

print("DIAGNOSTICO GENERADO CORRECTAMENTE")
print("ARCHIVO:", destino)
print("MEJORA MAE:", round(mejora_mae, 2), "%")
print("MEJORA RMSE:", round(mejora_rmse, 2), "%")
