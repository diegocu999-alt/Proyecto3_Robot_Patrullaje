import csv
from pathlib import Path
import matplotlib.pyplot as plt

base = Path(__file__).resolve().parents[2]
archivo = base / "resultados/comparacion_final_10_misiones.csv"

with archivo.open() as f:
    filas = list(csv.DictReader(f))

def datos(modo, columna):
    resultado = []
    for fila in filas:
        if fila["estrategia"] == modo and fila[columna]:
            resultado.append((
                int(fila["repeticion"]),
                float(fila[columna])
            ))
    return resultado

for columna, titulo, ylabel, nombre in [
    (
        "soc_final_pct",
        "Bateria al regresar a la base",
        "SoC final (%)",
        "comparacion_soc_final.png"
    ),
    (
        "duracion_s",
        "Duracion de las misiones",
        "Tiempo (s)",
        "comparacion_tiempos.png"
    )
]:
    plt.figure(figsize=(9, 5))

    for modo, color in [
        ("fijo", "steelblue"),
        ("lstm", "darkorange")
    ]:
        valores = datos(modo, columna)
        x = [r[0] for r in valores]
        y = [r[1] for r in valores]

        plt.plot(
            x, y, marker="o", linewidth=2,
            color=color, label=modo.upper()
        )

    plt.xlabel("Repeticion")
    plt.ylabel(ylabel)
    plt.title(titulo)
    plt.xticks(range(1, 6))
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()

    salida = base / "resultados" / nombre
    plt.savefig(salida, dpi=180)
    plt.close()

    print("GRAFICA GUARDADA:", salida)

print("COMPARACION GRAFICA COMPLETADA")
