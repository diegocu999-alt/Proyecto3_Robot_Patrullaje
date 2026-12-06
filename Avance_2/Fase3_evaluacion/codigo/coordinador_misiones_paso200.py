#!/usr/bin/env python3

import subprocess
import sys
import time
import signal

PYTHON = sys.executable


def ejecutar(comando, timeout=60):
    return subprocess.run(
        comando,
        check=True,
        timeout=timeout
    )


def detener_robot():
    print("Enviando parada de seguridad...", flush=True)

    try:
        subprocess.run(
            [PYTHON, "parada_segura.py"],
            timeout=10,
            check=True
        )
    except Exception as error:
        print("ADVERTENCIA: fallo al enviar parada:", error)


def main():
    print("COORDINADOR DE MISIONES", flush=True)

    registrador = None

    try:
        print("1. Verificando y reiniciando robot...", flush=True)

        ejecutar(
            [PYTHON, "reiniciar_robot.py"],
            timeout=60
        )

        print("Verificando condiciones iniciales...", flush=True)

        ejecutar(
            [PYTHON, "verificar_inicio.py"],
            timeout=20
        )

        print("2. Iniciando registrador...", flush=True)

        registrador = subprocess.Popen([
            PYTHON,
            "registrador_mision.py",
            "--escenario", "recto_redisenado",
            "--repeticion", "1",
            "--velocidad", "0.10"
        ])

        time.sleep(3)

        if registrador.poll() is not None:
            raise RuntimeError("El registrador terminó")

        print("3. Ejecutando misión...", flush=True)

        ejecutar(
            [PYTHON, "mision_recto_redisenado.py"],
            timeout=25
        )

        print("MISIÓN COORDINADA FINALIZADA", flush=True)

    finally:
        detener_robot()

        if registrador is not None:
            if registrador.poll() is None:
                registrador.send_signal(signal.SIGINT)

            try:
                registrador.wait(timeout=5)
            except subprocess.TimeoutExpired:
                registrador.terminate()
                registrador.wait(timeout=5)

        print("COORDINADOR DETENIDO", flush=True)


if __name__ == "__main__":
    main()
