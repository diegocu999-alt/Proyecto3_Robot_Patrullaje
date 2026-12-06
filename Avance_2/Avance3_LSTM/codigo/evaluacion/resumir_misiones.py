#!/usr/bin/env python3

import csv
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
CARPETA = BASE / "resultados" / "misiones"
SALIDA = BASE / "resultados" / "comparacion_fijo_lstm.csv"

patron_cp = re.compile(r"\bCP([1-6]) VISITADO\b")
patron_error = re.compile(
    r"BASE VISITADO.*?error=([0-9.]+)"
)

filas = []

for archivo in sorted(CARPETA.glob("*.txt")):
    texto = archivo.read_text(errors="replace")

    puntos = []
    for numero in patron_cp.findall(texto):
        punto = f"CP{numero}"
        if punto not in puntos:
            puntos.append(punto)

    errores = patron_error.findall(texto)

    if "RETORNO AUTOMATICO DESDE" in texto:
        tipo_retorno = "anticipado"
    elif "MISION FINALIZADA" in texto:
        tipo_retorno = "fin_recorrido"
    else:
        tipo_retorno = "no_confirmado"

    estrategia = (
        "fijo" if "fijo" in archivo.stem
        else "lstm" if "lstm" in archivo.stem
        else "desconocida"
    )

    filas.append({
        "archivo": archivo.name,
        "estrategia": estrategia,
        "puntos_visitados": len(puntos),
        "detalle_puntos": ";".join(puntos),
        "retorno": tipo_retorno,
        "base_alcanzada": "si" if errores else "no",
        "error_base_m": errores[-1] if errores else "",
    })

columnas = [
    "archivo",
    "estrategia",
    "puntos_visitados",
    "detalle_puntos",
    "retorno",
    "base_alcanzada",
    "error_base_m",
]

with SALIDA.open("w", newline="") as f:
    escritor = csv.DictWriter(f, fieldnames=columnas)
    escritor.writeheader()
    escritor.writerows(filas)

print("MISIONES PROCESADAS:", len(filas))
print("ARCHIVO:", SALIDA)

for fila in filas:
    print(
        fila["archivo"],
        "| CP:", fila["puntos_visitados"],
        "| BASE:", fila["base_alcanzada"]
    )
