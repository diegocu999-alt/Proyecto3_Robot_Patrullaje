from pathlib import Path
import csv
import statistics as st
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ruta = Path("resultados/ANALISIS_FINAL")
destino = ruta / "graficas"
destino.mkdir(exist_ok=True)

with (ruta / "metricas_por_mision.csv").open() as f:
    datos = list(csv.DictReader(f))

fijo = [r for r in datos if r["modo"] == "fijo"]
lstm = [r for r in datos if r["modo"] == "lstm"]

colores = ["#52677D", "#16856B"]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.labelsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "pdf.fonttype": 42
})

def valores(grupo, campo):
    return [float(r[campo]) for r in grupo]

def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig(destino / (nombre + ".png"),
                dpi=300, bbox_inches="tight")
    fig.savefig(destino / (nombre + ".pdf"),
                bbox_inches="tight")
    plt.close(fig)

def comparar(campo, titulo, ylabel, nombre, limite=None):
    series = [valores(fijo, campo), valores(lstm, campo)]
    medias = [st.mean(s) for s in series]
    desv = [st.stdev(s) for s in series]

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    barras = ax.bar(
        ["Umbral fijo", "LSTM"], medias,
        yerr=desv, capsize=6, width=0.52,
        color=colores, edgecolor="#333333",
        linewidth=0.6
    )

    ymax = max(m + d for m, d in zip(medias, desv))
    ax.set_ylim(0, ymax * 1.25)

    for b, m, d in zip(barras, medias, desv):
        ax.text(
            b.get_x() + b.get_width()/2,
            m+d+ymax*0.035,
            f"{m:.2f}", ha="center",
            fontweight="bold"
        )

    if limite is not None:
        ax.axhline(limite, color="#B64242",
                   linestyle="--", label="Limite operativo")
        ax.legend(frameon=False)

    ax.set_title(titulo, fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)
    guardar(fig, nombre)

comparar(
    "cobertura_pct",
    "Cobertura de patrullaje activo",
    "Cobertura (%)",
    "01_cobertura_activa"
)

comparar(
    "cobertura_fisica_pct",
    "Cobertura fisica registrada",
    "Cobertura (%)",
    "02_cobertura_fisica"
)

comparar(
    "soc_final_pct",
    "Estado de carga al regresar a la base",
    "SoC final (%)",
    "03_soc_final", 10
)

comparar(
    "duracion_s",
    "Duracion media de las misiones",
    "Duracion (s)",
    "04_duracion"
)

comparar(
    "capacidad_consumida_mAh",
    "Capacidad media consumida",
    "Capacidad (mAh)",
    "05_capacidad_consumida"
)

fig, ax = plt.subplots(figsize=(7.0, 4.2))

for grupo, nombre, color, marcador in [
    (fijo, "Umbral fijo", colores[0], "o"),
    (lstm, "LSTM", colores[1], "s")
]:
    ax.plot(
        range(1, 6),
        valores(grupo, "soc_final_pct"),
        marker=marcador, color=color,
        linewidth=2, label=nombre
    )

ax.axhline(10, color="#B64242", linestyle="--",
           label="Limite operativo (10%)")
ax.set_xticks(range(1, 6))
ax.set_ylim(8, 21)
ax.set_xlabel("Repeticion")
ax.set_ylabel("SoC final (%)")
ax.set_title("Bateria restante por mision",
             fontweight="bold")
ax.legend(frameon=False)
ax.grid(alpha=0.2)
guardar(fig, "06_soc_por_repeticion")

fig, ax = plt.subplots(figsize=(7.0, 4.2))
x = np.arange(5)

ax.bar(x-0.18, valores(fijo, "cp_patrullados"),
       0.36, color=colores[0], label="Umbral fijo")

ax.bar(x+0.18, valores(lstm, "cp_patrullados"),
       0.36, color=colores[1], label="LSTM")

ax.set_xticks(x, ["01", "02", "03", "04", "05"])
ax.set_yticks(range(7))
ax.set_ylim(0, 7)
ax.set_xlabel("Repeticion")
ax.set_ylabel("Puntos de control")
ax.set_title("Puntos patrullados por mision",
             fontweight="bold")
ax.legend(frameon=False)
ax.grid(axis="y", alpha=0.2)
ax.set_axisbelow(True)
guardar(fig, "07_cp_por_repeticion")

fig, ax = plt.subplots(figsize=(7.0, 4.2))
x = np.arange(3)

a = [
    sum(valores(fijo, "base_alcanzada")),
    sum(valores(fijo, "retorno_anticipado")),
    sum(valores(fijo, "corte_bateria_observado"))
]

b = [
    sum(valores(lstm, "base_alcanzada")),
    sum(valores(lstm, "retorno_anticipado")),
    sum(valores(lstm, "corte_bateria_observado"))
]

p1 = ax.bar(x-0.18, a, 0.36,
            color=colores[0], label="Umbral fijo")
p2 = ax.bar(x+0.18, b, 0.36,
            color=colores[1], label="LSTM")

ax.bar_label(p1, padding=3)
ax.bar_label(p2, padding=3)
ax.set_xticks(x, ["Base alcanzada",
                  "Retorno anticipado",
                  "Corte de bateria"])
ax.set_ylim(0, 6)
ax.set_yticks(range(6))
ax.set_ylabel("Numero de misiones")
ax.set_title("Comparacion de eventos operativos",
             fontweight="bold")
ax.legend(frameon=False)
ax.grid(axis="y", alpha=0.2)
ax.set_axisbelow(True)
guardar(fig, "08_eventos_operativos")

print("GRAFICAS GENERADAS CORRECTAMENTE")
for archivo in sorted(destino.iterdir()):
    print(archivo.name)
