import csv
from pathlib import Path
from motor_difuso_skfuzzy import MotorDifusoSkfuzzy

base = Path.home() / "Proyecto3_robot_patrullaje" / "Avance_2" / "Fase2_implementacion"

entrada = base / "matlab" / "resultados_matlab.csv"
salida = base / "pruebas" / "comparacion_skfuzzy_matlab.csv"

motor = MotorDifusoSkfuzzy()
resultados = []

with entrada.open(encoding="utf-8-sig", newline="") as archivo:
    for numero, fila in enumerate(csv.DictReader(archivo), 1):
        error = float(fila["Error_m"])
        variacion = float(fila["Variacion_m_s"])
        matlab = float(fila["Omega_MATLAB_rad_s"])

        python = motor.calcular(error, variacion)
        diferencia = abs(matlab - python)
        cumple = diferencia < 0.048

        resultados.append({
            "prueba": numero,
            "error": error,
            "variacion": variacion,
            "matlab": matlab,
            "skfuzzy": python,
            "diferencia": diferencia,
            "estado": "CUMPLE" if cumple else "NO CUMPLE"
        })

        print(
            f"Prueba {numero:02d} | "
            f"MATLAB={matlab:+.6f} | "
            f"Skfuzzy={python:+.6f} | "
            f"Diferencia={diferencia:.6f} | "
            f"{'CUMPLE' if cumple else 'NO CUMPLE'}"
        )

salida.parent.mkdir(parents=True, exist_ok=True)

with salida.open("w", encoding="utf-8", newline="") as archivo:
    escritor = csv.DictWriter(
        archivo, fieldnames=resultados[0].keys()
    )
    escritor.writeheader()
    escritor.writerows(resultados)

correctas = sum(
    r["estado"] == "CUMPLE" for r in resultados
)

print("-" * 65)
print(f"RESULTADO: {correctas}/{len(resultados)} pruebas cumplen")
print(
    "DIFERENCIA MAXIMA:",
    f"{max(r['diferencia'] for r in resultados):.6f} rad/s"
)

if len(resultados) != 10 or correctas != 10:
    raise SystemExit("Comparacion pendiente de corregir")
