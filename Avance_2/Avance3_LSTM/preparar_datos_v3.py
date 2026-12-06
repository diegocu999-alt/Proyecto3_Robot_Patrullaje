from pathlib import Path
import json
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
DATOS = BASE / "datos"
SALIDA = BASE / "procesados"
SALIDA.mkdir(exist_ok=True)

VARIABLES = [
    "voltaje_v",
    "corriente_a",
    "velocidad_m_s",
    "carga_kg",
    "soc",
]

OBJETIVO = "tiempo_restante_s"
TAM_VENTANA = 30
PASO = 10
SEMILLA = 42

df = pd.read_csv(DATOS / "misiones_200_regeneradas.csv")

ids = np.sort(df["mision_id"].unique())
assert len(ids) == 200, "Deben existir 200 misiones"

rng = np.random.default_rng(SEMILLA)
ids = rng.permutation(ids)

train_ids = ids[:140]
val_ids = ids[140:170]
test_ids = ids[170:]

assert len(train_ids) == 140
assert len(val_ids) == 30
assert len(test_ids) == 30

assert not (set(train_ids) & set(val_ids))
assert not (set(train_ids) & set(test_ids))
assert not (set(val_ids) & set(test_ids))

# Normalizar EXCLUSIVAMENTE con estadísticas
# calculadas sobre las misiones de entrenamiento.
train_df = df[df["mision_id"].isin(train_ids)]

media = train_df[VARIABLES].mean()
desviacion = train_df[VARIABLES].std(ddof=0)

# Evita division por cero.
desviacion = desviacion.replace(0, 1.0)

def construir_ventanas(misiones):
    X, y = [], []

    subset = df[df["mision_id"].isin(misiones)]

    for _, grupo in subset.groupby("mision_id"):
        grupo = grupo.sort_values("tiempo_s")

        valores = grupo[VARIABLES].to_numpy(dtype=np.float32)
        objetivos = grupo[OBJETIVO].to_numpy(dtype=np.float32)

        valores = (
            valores - media.to_numpy(dtype=np.float32)
        ) / desviacion.to_numpy(dtype=np.float32)

        for inicio in range(
            0, len(grupo) - TAM_VENTANA + 1, PASO
        ):
            fin = inicio + TAM_VENTANA
            X.append(valores[inicio:fin])
            y.append(objetivos[fin - 1])

    return (
        np.asarray(X, dtype=np.float32),
        np.asarray(y, dtype=np.float32),
    )

for nombre, misiones in [
    ("train", train_ids),
    ("val", val_ids),
    ("test", test_ids),
]:
    X, y = construir_ventanas(misiones)

    assert X.ndim == 3
    assert X.shape[1:] == (30, 5)
    assert len(X) == len(y)

    np.savez_compressed(
        SALIDA / f"{nombre}.npz",
        X=X,
        y=y,
    )

    print(
        f"{nombre.upper()}: "
        f"{len(misiones)} misiones | "
        f"{len(X)} ventanas | "
        f"forma X={X.shape}"
    )

parametros = {
    "semilla": SEMILLA,
    "variables": VARIABLES,
    "objetivo": OBJETIVO,
    "tam_ventana": TAM_VENTANA,
    "paso_ventana": PASO,
    "normalizacion": "Solo misiones de entrenamiento",
    "media": media.to_dict(),
    "desviacion": desviacion.to_dict(),
    "misiones_train": train_ids.tolist(),
    "misiones_val": val_ids.tolist(),
    "misiones_test": test_ids.tolist(),
}

(SALIDA / "preprocesamiento.json").write_text(
    json.dumps(parametros, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

print("\nDIVISION Y NORMALIZACION CORRECTAS")
print("VENTANAS 30 x 5 GENERADAS")
