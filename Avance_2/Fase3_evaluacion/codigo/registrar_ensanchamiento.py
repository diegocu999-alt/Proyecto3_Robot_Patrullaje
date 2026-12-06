#!/usr/bin/env python3
import argparse
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
PYTHON = sys.executable

def ejecutar(nombre, argumentos=None, timeout=120):
    comando = [PYTHON, str(BASE / nombre)]
    comando += argumentos or []
    return subprocess.run(
        comando,
        check=True,
        timeout=timeout
    )

def detener(proceso):
    if proceso is None or proceso.poll() is not None:
        return
    proceso.terminate()
    try:
        proceso.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proceso.kill()
        proceso.wait()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--repeticion", type=int, required=True
    )
    args = parser.parse_args()

    if not 1 <= args.repeticion <= 5:
        parser.error("Repeticion entre 1 y 5")

    registrador = None

    try:
        print("REINICIANDO ROBOT", flush=True)
        ejecutar("reiniciar_robot.py", timeout=60)

        print("INICIANDO REGISTRO", flush=True)
        registrador = subprocess.Popen([
            PYTHON,
            str(BASE / "registrador_mision.py"),
            "--escenario", "ensanchamiento",
            "--repeticion", str(args.repeticion),
            "--velocidad", "0.10"
        ])

        time.sleep(3)

        if registrador.poll() is not None:
            raise RuntimeError("Registrador detenido")

        print("EJECUTANDO ENSANCHAMIENTO", flush=True)

        ejecutar(
            "mision_ensanchamiento.py",
            ["--velocidad", "0.10"],
            timeout=90
        )

        print("EJECUCION TERMINADA", flush=True)

    finally:
        try:
            ejecutar("parada_segura.py", timeout=10)
        finally:
            detener(registrador)

        print("COORDINADOR FINALIZADO", flush=True)

if __name__ == "__main__":
    main()
