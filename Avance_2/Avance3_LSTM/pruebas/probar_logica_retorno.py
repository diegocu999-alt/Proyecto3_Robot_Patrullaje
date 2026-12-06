import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "codigo/ros2"))

from logica_retorno import decidir_retorno


def prueba(nombre, resultado, esperado):
    estado = "CUMPLE" if resultado == esperado else "FALLA"
    print(f"{nombre}: {estado}")
    assert resultado == esperado


prueba(
    "Fijo con SoC menor al 30%",
    decidir_retorno("fijo", True, 0.25, None, 3.17, 0.15),
    True
)

prueba(
    "Fijo con SoC mayor al 30%",
    decidir_retorno("fijo", True, 0.40, None, 3.17, 0.15),
    False
)

prueba(
    "LSTM con autonomia insuficiente",
    decidir_retorno("lstm", True, 0.80, 20.0, 3.17, 0.15),
    True
)

prueba(
    "LSTM con autonomia suficiente",
    decidir_retorno("lstm", True, 0.80, 100.0, 3.17, 0.15),
    False
)

prueba(
    "Fuera del punto de control",
    decidir_retorno("lstm", False, 0.20, 10.0, 3.17, 0.15),
    False
)

prueba(
    "LSTM sin prediccion disponible",
    decidir_retorno("lstm", True, 0.20, None, 3.17, 0.15),
    False
)

print("\n6 PRUEBAS DE DECISION COMPLETADAS")
