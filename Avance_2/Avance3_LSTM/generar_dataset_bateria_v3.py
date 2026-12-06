from pathlib import Path
import json
import numpy as np
import pandas as pd

SEMILLA = 42
NUM_MISIONES = 200
DT = 1.0
SOC_MIN = 0.10
CAPACIDAD_AH = 0.20
RESISTENCIA_OHM = 0.15

rng = np.random.default_rng(SEMILLA)
salida = Path(__file__).resolve().parent
carpeta_datos = salida / "datos"
carpeta_datos.mkdir(exist_ok=True)

registros = []
resumen = []

def voltaje_circuito_abierto(soc):
    # Misma curva OCV del nodo bateria_sim del Avance 1.
    # No es la curva OCV original del Avance 1.
    return float(np.interp(soc, [0.0, 0.1, 0.2, 0.5, 0.8, 1.0], [6.0, 6.8, 7.1, 7.4, 7.8, 8.4]))

for mision in range(1, NUM_MISIONES + 1):
    soc = 1.0
    carga = float(rng.uniform(0.0, 0.5))
    velocidad_base = float(rng.uniform(0.10, 0.20))
    fase = int(rng.integers(0, 150))

    filas = []
    tiempo = 0

    while soc > SOC_MIN and tiempo < 3000:
        # Paradas simuladas en puntos de control.
        parada = ((tiempo + fase) % 180) < 22
        velocidad = 0.0 if parada else velocidad_base
        velocidad += 0.0 if parada else float(rng.normal(0, 0.008))
        velocidad = float(min(0.20, max(0.0, velocidad)))

        potencia = (
            4.5
            + 15.0 * velocidad ** 2
            + 6.0 * carga * abs(velocidad)
            + float(rng.normal(0, 0.05))
        )
        potencia = max(0.1, potencia)

        ocv = voltaje_circuito_abierto(soc)
        discriminante = max(
            0.0, ocv ** 2 - 4 * RESISTENCIA_OHM * potencia
        )
        voltaje = (
            ocv + np.sqrt(discriminante)
        ) / 2.0

        corriente_descarga = potencia / voltaje

        filas.append({
            "mision_id": mision,
            "tiempo_s": tiempo,
            "voltaje_v": voltaje,
            # Convencion ROS BatteryState: descarga negativa.
            "corriente_a": -corriente_descarga,
            "velocidad_m_s": velocidad,
            "carga_kg": carga,
            "soc": soc,
        })

        soc = max(
            SOC_MIN,
            soc - corriente_descarga * DT / (3600 * CAPACIDAD_AH)
        )
        tiempo += 1

    # El objetivo es el tiempo restante hasta el
    # final de la mision, en segundos.
    duracion = len(filas)

    for fila in filas:
        fila["tiempo_restante_s"] = (
            duracion - 1 - fila["tiempo_s"]
        )

    registros.extend(filas)
    resumen.append({
        "mision_id": mision,
        "registros": duracion,
        "duracion_s": duracion,
        "carga_kg": carga,
        "velocidad_base_m_s": velocidad_base,
        "soc_final_simulado": soc,
    })

df = pd.DataFrame(registros)
df_resumen = pd.DataFrame(resumen)

df.to_csv(
    carpeta_datos / "misiones_200_regeneradas.csv",
    index=False
)
df_resumen.to_csv(
    carpeta_datos / "resumen_misiones.csv",
    index=False
)

metadatos = {
    "origen": "SINTETICO REGENERADO",
    "base": "Modelo energetico documentado en README Avance 1",
    "semilla": SEMILLA,
    "misiones": NUM_MISIONES,
    "frecuencia_hz": 1,
    "soc_inicial": 1.0,
    "soc_limite": SOC_MIN,
    "capacidad_ah": CAPACIDAD_AH,
    "resistencia_ohm": RESISTENCIA_OHM,
    "potencia_base_w": 4.5,
    "coeficiente_k1": 15,
    "coeficiente_k2": 6,
    "ruido_potencia_sigma_w": 0.05,
    "ocv": "Curva OCV por interpolacion: (0,6.0), (0.1,6.8), (0.2,7.1), (0.5,7.4), (0.8,7.8), (1.0,8.4)",
    "variables_entrada": [
        "voltaje_v",
        "corriente_a",
        "velocidad_m_s",
        "carga_kg",
        "soc"
    ],
    "objetivo": "tiempo_restante_s",
    "nota": (
        "Este dataset no es el archivo original del Avance 1. "
        "Se regenero con hipotesis documentadas."
    )
}

(carpeta_datos / "metadatos_dataset.json").write_text(
    json.dumps(metadatos, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

assert df["mision_id"].nunique() == 200
assert df.groupby("mision_id").size().min() >= 30
assert df["tiempo_restante_s"].ge(0).all()

print("DATASET GENERADO CORRECTAMENTE")
print("MISIONES:", df["mision_id"].nunique())
print("REGISTROS:", len(df))
print("MINIMO DE PASOS:", df_resumen["registros"].min())
print("MAXIMO DE PASOS:", df_resumen["registros"].max())
print("CARPETA:", carpeta_datos)
