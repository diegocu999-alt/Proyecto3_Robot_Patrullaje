from pathlib import Path
import re
import csv
import statistics as st

origen = Path("resultados/EVALUACION_FINAL")
salida = Path("resultados/ANALISIS_FINAL")
salida.mkdir(parents=True, exist_ok=True)

def tiempo(linea):
    m = re.search(r"\[(\d+\.\d+)\]", linea)
    return float(m.group(1)) if m else None

def guardar_csv(nombre, datos):
    with (salida / nombre).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(datos[0]))
        w.writeheader()
        w.writerows(datos)

filas = []

for modo in ("fijo", "lstm"):
    for rep in range(1, 6):
        carpeta = origen / f"{modo}_rep{rep:02d}"
        nav = (carpeta / "navegacion.log").read_text().splitlines()
        bat = (carpeta / "bateria.log").read_text().splitlines()
        res = (carpeta / "resultado.txt").read_text()

        assert "MISION FINALIZADA" in res, carpeta
        assert "base_alcanzada=True" in res, carpeta

        inicio = next(
            tiempo(l) for l in nav
            if "MISION INDUSTRIAL COMPLETA INICIADA" in l
        )
        base = next(l for l in nav if "BASE VISITADO" in l)
        fin = tiempo(base)
        error = float(re.search(r"error=([\d.]+)", base).group(1))

        decisiones = set()
        fisicos = set()
        cp_retorno = ""

        for l in nav:
            t = tiempo(l)
            if t is None or not inicio <= t <= fin:
                continue

            m = re.search(
                r"DECISION CP RECIBIDA\s*\|\s*(CP[1-6])\s*\|\s*(CONTINUAR|REGRESAR)", l
            )
            if m:
                decisiones.add(m.group(1))
                if m.group(2) == "REGRESAR":
                    cp_retorno = m.group(1)

            m = re.search(r"\b(CP[1-6]) VISITADO", l)
            if m:
                fisicos.add(m.group(1))

        muestras = []

        for l in bat:
            m = re.search(
                r"Voltaje:\s*([\d.]+)\s*V.*?"
                r"Corriente consumida:\s*([-\d.]+)\s*A.*?"
                r"SoC:\s*([\d.]+)%", l
            )
            t = tiempo(l)
            if m and t is not None and t <= fin:
                muestras.append(
                    (t, float(m.group(1)),
                     float(m.group(2)), float(m.group(3)))
                )

        muestras.sort()
        assert muestras, f"Sin muestras de bateria: {carpeta}"

        primera = muestras[0]
        ultima = muestras[-1]
        previas = [m for m in muestras if m[0] <= inicio]
        assert previas, f"Sin bateria inicial: {carpeta}"
        arranque = previas[-1]

        soc_final = ultima[3]
        soc_minimo = min(m[3] for m in muestras)

        intervalos = [
            b[0] - a[0]
            for a, b in zip(muestras, muestras[1:])
        ]

        filas.append({
            "modo": modo,
            "repeticion": rep,
            "soc_configurado_pct": 45.0,
            "soc_primera_lectura_pct": primera[3],
            "soc_inicio_navegacion_pct": arranque[3],
            "soc_final_pct": soc_final,
            "soc_minimo_pct": soc_minimo,
            "consumo_total_pp": round(45.0 - soc_final, 2),
            "consumo_recorrido_pp": round(arranque[3] - soc_final, 2),
            "capacidad_consumida_mAh": round(
                200.0 * (45.0 - soc_final) / 100.0, 2
            ),
            "duracion_s": round(fin - inicio, 3),
            "cp_patrullados": len(decisiones),
            "cobertura_pct": round(100 * len(decisiones) / 6, 4),
            "cp_fisicos_registrados": len(fisicos),
            "cobertura_fisica_pct": round(100 * len(fisicos) / 6, 4),
            "retorno_anticipado": int("retorno_anticipado=True" in res),
            "cp_retorno": cp_retorno,
            "base_alcanzada": 1,
            "corte_bateria_observado": int(soc_minimo <= 10.0),
            "error_base_m": error,
            "muestras_bateria": len(muestras),
            "desfase_bateria_final_s": round(fin - ultima[0], 3),
            "intervalo_max_bateria_s": round(max(intervalos, default=0), 3)
        })

guardar_csv("metricas_por_mision.csv", filas)

resumen = []

metricas = [
    "soc_inicio_navegacion_pct",
    "soc_final_pct",
    "soc_minimo_pct",
    "consumo_total_pp",
    "consumo_recorrido_pp",
    "capacidad_consumida_mAh",
    "duracion_s",
    "cp_patrullados",
    "cobertura_pct",
    "cp_fisicos_registrados",
    "cobertura_fisica_pct",
    "error_base_m",
    "desfase_bateria_final_s",
    "intervalo_max_bateria_s"
]

for metrica in metricas:
    fila = {"metrica": metrica}
    for modo in ("fijo", "lstm"):
        valores = [r[metrica] for r in filas if r["modo"] == modo]
        fila[f"{modo}_media"] = round(st.mean(valores), 4)
        fila[f"{modo}_desv_est"] = round(st.stdev(valores), 4)
        fila[f"{modo}_min"] = round(min(valores), 4)
        fila[f"{modo}_max"] = round(max(valores), 4)
    resumen.append(fila)

guardar_csv("resumen_estadistico.csv", resumen)

eventos = []

for modo in ("fijo", "lstm"):
    grupo = [r for r in filas if r["modo"] == modo]
    eventos.append({
        "modo": modo,
        "misiones": len(grupo),
        "bases_alcanzadas": sum(r["base_alcanzada"] for r in grupo),
        "retornos_anticipados": sum(r["retorno_anticipado"] for r in grupo),
        "cortes_bateria_observados": sum(r["corte_bateria_observado"] for r in grupo),
        "cp_patrullados_total": sum(r["cp_patrullados"] for r in grupo),
        "cp_fisicos_total": sum(r["cp_fisicos_registrados"] for r in grupo)
    })

guardar_csv("resumen_eventos.csv", eventos)

print("\nRESULTADOS INDIVIDUALES")
print("=" * 99)
print(f"{'MODO':<7} {'REP':>3} {'SoCi %':>8} {'SoCf %':>8} {'CONS. pp':>9} {'TIEMPO s':>9} {'CP':>4} {'FIS.':>4} {'CORTE':>6} {'ERR. m':>8}")
print("-" * 99)

for r in filas:
    print(f"{r['modo']:<7} {r['repeticion']:>3}"
          f" {r['soc_inicio_navegacion_pct']:>8.2f}"
          f" {r['soc_final_pct']:>8.2f}"
          f" {r['consumo_total_pp']:>9.2f}"
          f" {r['duracion_s']:>9.2f}"
          f" {r['cp_patrullados']:>4}"
          f" {r['cp_fisicos_registrados']:>4}"
          f" {r['corte_bateria_observado']:>6}"
          f" {r['error_base_m']:>8.3f}")

print("=" * 99)

print("\nCOMPARACION ESTADISTICA: MEDIA +/- DESVIACION ESTANDAR")
print("=" * 85)

for r in resumen:
    print(f"{r['metrica']:<32}"
          f" FIJO: {r['fijo_media']:>9.4f} +/- {r['fijo_desv_est']:.4f}"
          f" LSTM: {r['lstm_media']:>9.4f} +/- {r['lstm_desv_est']:.4f}")

print("\nRESUMEN DE EVENTOS")
for r in eventos:
    print(r)

print("\nCONTROL DE CALIDAD DE REGISTROS")
for r in filas:
    if r["desfase_bateria_final_s"] > 2 or r["intervalo_max_bateria_s"] > 3:
        print("REVISAR MUESTREO:", r["modo"], r["repeticion"])

print("\nARCHIVOS GENERADOS EN:", salida.resolve())
