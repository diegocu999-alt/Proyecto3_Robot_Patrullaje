import csv
import json
import re
from pathlib import Path
from statistics import mean

BASE = Path(__file__).resolve().parents[2]
CARPETA = BASE / "resultados" / "misiones"
SALIDA = BASE / "resultados" / "comparacion_final_10_misiones.csv"

filas = []

for modo in ("fijo", "lstm"):
    for rep in range(1, 6):
        nombre = f"{modo}_rep{rep:02d}"
        resumen = CARPETA / f"{nombre}_resumen.json"
        log = CARPETA / f"{nombre}.txt"

        datos = {}
        if resumen.exists():
            datos = json.loads(resumen.read_text())

        texto = log.read_text() if log.exists() else ""

        puntos = set(re.findall(
            r"\b(CP[1-6]) VISITADO\b", texto
        ))

        base_alcanzada = bool(
            re.search(r"BASE VISITADO", texto)
            and re.search(r"base_alcanzada=True", texto)
        )

        retorno = datos.get("retorno_ordenado")
        if retorno is None:
            retorno = bool(re.search(
                r"retorno_anticipado=True", texto
            ))

        filas.append({
            "estrategia": modo,
            "repeticion": rep,
            "soc_inicial_pct": (
                round(datos["soc_inicio_movimiento"] * 100, 2)
                if datos.get("soc_inicio_movimiento") is not None
                else ""
            ),
            "soc_final_pct": (
                round(datos["soc_llegada_base"] * 100, 2)
                if datos.get("soc_llegada_base") is not None
                else ""
            ),
            "duracion_s": datos.get(
                "tiempo_desde_inicio_movimiento_s", ""
            ),
            "puntos_visitados": len(puntos),
            "base_alcanzada": base_alcanzada,
            "retorno_anticipado": bool(retorno),
            "autonomia_ultima_s": datos.get(
                "autonomia_ultima", ""
            ),
            "distancia_base_m": datos.get(
                "distancia_base_m", ""
            )
        })

SALIDA.parent.mkdir(parents=True, exist_ok=True)

with SALIDA.open("w", newline="") as archivo:
    escritor = csv.DictWriter(
        archivo, fieldnames=list(filas[0])
    )
    escritor.writeheader()
    escritor.writerows(filas)

print("\n=== COMPARACION DE LAS 10 MISIONES ===\n")

for fila in filas:
    print(
        f"{fila['estrategia']:4s} "
        f"REP {fila['repeticion']} | "
        f"SoC inicial: {str(fila['soc_inicial_pct']):>6} % | "
        f"SoC final: {str(fila['soc_final_pct']):>6} % | "
        f"Tiempo: {str(fila['duracion_s']):>6} s | "
        f"CP: {fila['puntos_visitados']}/6 | "
        f"Base: {fila['base_alcanzada']}"
    )

print("\n=== PROMEDIOS CON DATOS DISPONIBLES ===")

for modo in ("fijo", "lstm"):
    grupo = [f for f in filas if f["estrategia"] == modo]
    print("\nESTRATEGIA:", modo.upper())

    for campo in ("soc_final_pct", "duracion_s"):
        valores = [
            float(f[campo])
            for f in grupo
            if isinstance(f[campo], (float, int))
        ]

        if valores:
            print(
                f"{campo}: {mean(valores):.2f} "
                f"(n={len(valores)})"
            )

    print(
        "Llegadas confirmadas:",
        sum(f["base_alcanzada"] for f in grupo),
        "/5"
    )

print("\nARCHIVO GUARDADO:", SALIDA)
print("NOTA: Las medias usan solo datos disponibles.")
print("Repeticion fija 1: revisar medicion V1 por separado.")
