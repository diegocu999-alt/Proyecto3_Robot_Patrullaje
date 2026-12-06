#!/usr/bin/env python3

DT = 0.1
LIMITE = 0.15


def calcular_derivada(actual, anterior):
    derivada = (actual - anterior) / DT
    return max(-LIMITE, min(LIMITE, derivada))


pruebas = [
    ("Sin variacion", 0.30, 0.30, 0.00),
    ("Aumento pequeno", 0.31, 0.30, 0.10),
    ("Disminucion pequena", 0.29, 0.30, -0.10),
    ("Saturacion positiva", 0.35, 0.30, 0.15),
    ("Saturacion negativa", 0.25, 0.30, -0.15),
]

print("VALIDACION DERIVADA - RUBRICA")
print("-" * 60)

correctas = 0

for nombre, actual, anterior, esperado in pruebas:

    resultado = calcular_derivada(actual, anterior)

    cumple = abs(resultado - esperado) < 1e-9
    correctas += int(cumple)

    print(
        f"{nombre}: "
        f"Derivada={resultado:+.3f} m/s | "
        f"{'CUMPLE' if cumple else 'NO CUMPLE'}"
    )

print("-" * 60)
print(f"RESULTADO: {correctas}/{len(pruebas)} pruebas")

if correctas != len(pruebas):
    raise SystemExit(1)
