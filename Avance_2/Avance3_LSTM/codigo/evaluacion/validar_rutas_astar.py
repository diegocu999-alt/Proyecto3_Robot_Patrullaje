import ast
import csv
import math
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]

mundo = ET.parse(BASE / "mundos/factory_world.world")
obstaculos = []

for modelo in mundo.findall(".//model"):
    nombre = modelo.get("name", "")
    pose = modelo.find("pose")
    caja = modelo.find(".//collision/geometry/box/size")

    if pose is None or caja is None:
        continue

    x, y = map(float, pose.text.split()[:2])
    sx, sy = map(float, caja.text.split()[:2])

    obstaculos.append((nombre, x, y, sx, sy))

codigo = ast.parse(
    (BASE / "codigo/navegacion/mision_industrial_automatica.py").read_text()
)

puntos = {}

for nodo in ast.walk(codigo):
    if isinstance(nodo, ast.Assign):
        if any(
            isinstance(t, ast.Attribute) and t.attr == "ruta"
            for t in nodo.targets
        ):
            try:
                ruta = ast.literal_eval(nodo.value)
                if isinstance(ruta, list):
                    puntos = {p[0]: (p[1], p[2]) for p in ruta}
            except (ValueError, TypeError):
                pass

RADIO_SEGURIDAD = 0.12

def revisar_tramo(a, b):
    x1, y1 = puntos[a]
    x2, y2 = puntos[b]
    longitud = math.hypot(x2-x1, y2-y1)
    pasos = max(1, math.ceil(longitud / 0.02))

    for i in range(pasos + 1):
        t = i / pasos
        x = x1 + t*(x2-x1)
        y = y1 + t*(y2-y1)

        for nombre, ox, oy, sx, sy in obstaculos:
            dx = max(abs(x-ox) - sx/2, 0)
            dy = max(abs(y-oy) - sy/2, 0)

            if math.hypot(dx, dy) < RADIO_SEGURIDAD:
                return nombre

    return None

with (BASE / "resultados/verificacion_astar.csv").open() as f:
    filas = list(csv.DictReader(f))

print("\n=== VALIDACION GEOMETRICA A* ===")

todos_validos = True

for fila in filas:
    nombres = fila["ruta"].split(" -> ")
    problemas = []

    for a, b in zip(nombres, nombres[1:]):
        obstaculo = revisar_tramo(a, b)
        if obstaculo:
            problemas.append(f"{a}->{b}: {obstaculo}")

    if problemas:
        todos_validos = False
        print(f"{fila['punto']}: REVISAR")
        for problema in problemas:
            print("  ", problema)
    else:
        print(f"{fila['punto']}: SIN COLISION GEOMETRICA")

print("\nRESULTADO:", "6 RUTAS LIBRES" if todos_validos else "HAY TRAMOS POR REVISAR")
print("Margen geométrico utilizado: 0.12 m")
print("No sustituye una prueba dinámica en Gazebo.")
