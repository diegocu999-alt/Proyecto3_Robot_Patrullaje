#!/usr/bin/env python3

import argparse
import subprocess
import sys
import time
from pathlib import Path

PYTHON = sys.executable
BASE = Path(__file__).resolve().parent

def ejecutar(script, argumentos=None, timeout=90):
    comando = [PYTHON, str(BASE / script)]
    if argumentos:
        comando.extend(argumentos)

    return subprocess.run(
        comando,
        check=True,
        timeout=timeout
    )

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeticion", type=int, required=True)
    args = parser.parse_args()

    if not 1 <= args.repeticion <= 5:
        parser.error("Repeticion entre 1 y 5")

    print(f"CURVA 90 - REPETICION {args.repeticion}", flush=True)

    registrador = None

    try:
        ejecutar("reiniciar_robot.py")

        registrador = subprocess.Popen([
            PYTHON,
            str(BASE / "registrador_ruido.py"),
            "--escenario", "ruido_lidar_2cm",
            "--repeticion", str(args.repeticion),
            "--velocidad", "0.10"
        ])

        time.sleep(3)

        if registrador.poll() is not None:
            raise RuntimeError("Registrador no disponible")

        ejecutar("mision_ruido_lidar.py", ["--velocidad", "0.10"], timeout=30)

        print("EJECUCION FINALIZADA", flush=True)

    finally:
        try:
            ejecutar("parada_segura.py", timeout=10)
        finally:
            if registrador is not None:
                if registrador.poll() is None:
                    registrador.terminate()
                try:
                    registrador.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    registrador.kill()
                    registrador.wait()

if __name__ == "__main__":
    main()
