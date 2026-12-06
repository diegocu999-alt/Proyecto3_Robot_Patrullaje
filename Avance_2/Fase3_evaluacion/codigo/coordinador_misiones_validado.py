#!/usr/bin/env python3

import signal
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


def parada_segura():
    print("Enviando parada de seguridad...", flush=True)
    subprocess.run(
        [PYTHON, "parada_segura.py"],
        timeout=10,
        check=True
    )


def terminar_proceso(proceso):
    if proceso is None or proceso.poll() is not None:
        return

    proceso.send_signal(signal.SIGINT)

    try:
        proceso.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proceso.terminate()
        try:
            proceso.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proceso.kill()
            proceso.wait()


def main():
    registrador = None
    controlador = None

    print("COORDINADOR DE MISIONES", flush=True)

    try:
        print("1. Reiniciando robot...", flush=True)
        ejecutar([PYTHON, "reiniciar_robot.py"], timeout=60)

        print("2. Verificando condiciones...", flush=True)
        ejecutar([PYTHON, "verificar_inicio.py"], timeout=20)

        print("3. Iniciando registrador...", flush=True)
        registrador = subprocess.Popen([
            PYTHON, "registrador_mision.py",
            "--escenario", "recto_redisenado",
            "--repeticion", "1",
            "--velocidad", "0.10"
        ])

        time.sleep(3)

        if registrador.poll() is not None:
            raise RuntimeError("El registrador se detuvo")

        print("4. Ejecutando controlador...", flush=True)
        controlador = subprocess.Popen([
            PYTHON, "mision_recto_redisenado.py"
        ])

        limite = time.monotonic() + 20

        while controlador.poll() is None:
            if registrador.poll() is not None:
                raise RuntimeError("Se perdio el registrador")

            if time.monotonic() >= limite:
                raise TimeoutError("Tiempo maximo superado")

            time.sleep(0.2)

        if controlador.returncode != 0:
            raise RuntimeError("El controlador termino con error")

        print("MISION FINALIZADA", flush=True)

    finally:
        # Detener primero el controlador para evitar
        # que vuelva a publicar movimiento.
        terminar_proceso(controlador)

        try:
            parada_segura()
        finally:
            terminar_proceso(registrador)

        print("COORDINADOR DETENIDO", flush=True)


if __name__ == "__main__":
    main()
