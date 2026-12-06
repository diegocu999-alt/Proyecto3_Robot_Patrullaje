import ast
import csv
import heapq
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
ORIGEN = BASE / "codigo/navegacion/mision_industrial_automatica.py"
SALIDA = BASE / "resultados/verificacion_astar.csv"

arbol = ast.parse(ORIGEN.read_text())
ruta = None

for nodo in ast.walk(arbol):
    if isinstance(nodo, ast.Assign):
        if any(
            isinstance(t, ast.Attribute) and t.attr == "ruta"
            for t in nodo.targets
        ):
            try:
                valor = ast.literal_eval(nodo.value)
                if isinstance(valor, list) and any(
                    p[0] == "BASE" for p in valor
                ):
                    ruta = valor
                    break
            except (ValueError, TypeError):
                pass

if ruta is None:
    raise SystemExit("ERROR: No se encontró la ruta original.")

n = len(ruta)
base = next(i for i, p in enumerate(ruta) if p[0] == "BASE")

def distancia(i, j):
    return math.hypot(
        ruta[i][1] - ruta[j][1],
        ruta[i][2] - ruta[j][2]
    )

# Grafo circular: cada waypoint conectado con sus vecinos.
# Incluye la conexion BASE-CP1, que debe validarse físicamente.
grafo = {
    i: [
        ((i - 1) % n),
        ((i + 1) % n)
    ]
    for i in range(n)
}

def astar(inicio):
    cola = [(distancia(inicio, base), 0.0, inicio)]
    costos = {inicio: 0.0}
    padres = {}

    while cola:
        _, costo, actual = heapq.heappop(cola)

        if costo > costos[actual] + 1e-9:
            continue

        if actual == base:
            camino = [actual]
            while camino[-1] != inicio:
                camino.append(padres[camino[-1]])
            camino.reverse()
            return costo, camino

        for vecino in grafo[actual]:
            nuevo = costo + distancia(actual, vecino)

            if nuevo < costos.get(vecino, float("inf")):
                costos[vecino] = nuevo
                padres[vecino] = actual
                prioridad = nuevo + distancia(vecino, base)
                heapq.heappush(
                    cola, (prioridad, nuevo, vecino)
                )

    raise RuntimeError("No existe una ruta a la base.")

filas = []

print("\n=== A* SOBRE GRAFO DE PASILLOS ===")
print(f"{'PUNTO':<8} {'DISTANCIA':>12} {'SENTIDO':>12}")
print("-" * 38)

for i, punto in enumerate(ruta):
    if not punto[0].startswith("CP"):
        continue

    metros, camino = astar(i)
    siguiente = camino[1]

    sentido = (
        "CONTINUAR" if siguiente == (i + 1) % n
        else "REGRESAR"
    )

    nombres = [ruta[j][0] for j in camino]

    filas.append({
        "punto": punto[0],
        "distancia_astar_grafo_m": round(metros, 3),
        "sentido": sentido,
        "ruta": " -> ".join(nombres)
    })

    print(f"{punto[0]:<8} {metros:>10.2f} m {sentido:>12}")

with SALIDA.open("w", newline="") as f:
    escritor = csv.DictWriter(
        f, fieldnames=filas[0].keys()
    )
    escritor.writeheader()
    escritor.writerows(filas)

print("\nARCHIVO GUARDADO:", SALIDA)
print("IMPORTANTE: Grafo basado en waypoints.")
print("Las conexiones deben validarse contra el mundo Gazebo.")
