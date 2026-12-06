#!/usr/bin/env python3

import subprocess
import sys
import time

PYTHON = sys.executable


def ejecutar(comando, timeout=60):
    return subprocess.run(
        comando,
        check=True,
        timeout=timeout
    )


def main():
    print("COORDINADOR DE MISIONES", flush=True)

    print("1. Reiniciando robot...", flush=True)
    ejecutar([PYTHON, "reiniciar_robot.py"])

    print("2. Iniciando registrador...", flush=True)

    registrador = subprocess.Popen([
        PYTHON,
        "registrador_mision.py",
        "--escenario", "recto_redisenado",
        "--repeticion", "1",
        "--velocidad", "0.10"
    ])

    try:
        time.sleep(3)

        if registrador.poll() is not None:
            raise RuntimeError(
                "El registrador termino inesperadamente"
            )

        print("3. Ejecutando mision...", flush=True)

        ejecutar([
            PYTHON,
            "mision_recto_redisenado.py"
        ], timeout=25)

        print("MISION COORDINADA FINALIZADA", flush=True)

    finally:
        registrador.terminate()

        try:
            registrador.wait(timeout=5)
        except subprocess.TimeoutExpired:
            registrador.kill()
            registrador.wait()


if __name__ == "__main__":
    main()
