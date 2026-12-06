import os
import sys
import time
import signal
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
os.chdir(BASE)
os.environ["TURTLEBOT3_MODEL"] = "burger"

modo = sys.argv[1]
rep = int(sys.argv[2])

if modo not in ("fijo", "lstm") or not 1 <= rep <= 5:
    raise ValueError("Uso: fijo|lstm 1-5")

carpeta = BASE / "resultados" / "EVIDENCIA_VIDEO" / f"{modo}_rep{rep:02d}"
carpeta.mkdir(parents=True, exist_ok=False)

procesos = []

def iniciar(nombre, comando):
    archivo = (carpeta / f"{nombre}.log").open("w")
    try:
        proceso = subprocess.Popen(
            comando,
            stdout=archivo,
            stderr=subprocess.STDOUT,
            start_new_session=True
        )
    finally:
        archivo.close()
    procesos.append(proceso)
    return proceso

def detener(proceso):
    if proceso.poll() is None:
        os.killpg(proceso.pid, signal.SIGINT)
        try:
            proceso.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proceso.pid, signal.SIGKILL)
            proceso.wait()

def verificar():
    for proceso in procesos:
        if proceso.poll() is not None:
            raise RuntimeError("Un nodo termino inesperadamente")

try:
    (carpeta / "configuracion.txt").write_text(
        f"Modo: {modo}\nRepeticion: {rep}\n"
        "SoC inicial configurado: 45%\n"
        "Carga: 0.25 kg\nVelocidad: 0.10 m/s\n"
        "Calentamiento LSTM comun a ambos modos\n"
    )

    print("REINICIANDO ROBOT", flush=True)

    subprocess.run([
        "ros2", "service", "call", "/delete_entity",
        "gazebo_msgs/srv/DeleteEntity",
        "{name: 'turtlebot3_burger'}"
    ], timeout=30, check=True)

    subprocess.run([
        "ros2", "run", "gazebo_ros", "spawn_entity.py",
        "-entity", "turtlebot3_burger",
        "-file", "/opt/ros/humble/share/turtlebot3_gazebo/models/turtlebot3_burger/model.sdf",
        "-x", "1.0", "-y", "0.4", "-z", "0.05", "-Y", "0"
    ], timeout=60, check=True)

    iniciar("carga", [
        "ros2", "topic", "pub", "-r", "1",
        "/carga_kg", "std_msgs/msg/Float32",
        "{data: 0.25}"
    ])

    iniciar("predictor", [
        sys.executable, "-u",
        "codigo/ros2/predictor_autonomia_final.py"
    ])

    iniciar("supervisor", [
        sys.executable, "-u",
        "codigo/ros2/supervisor_inteligente_final.py",
        "--ros-args", "-p", f"modo:={modo}",
        "-p", "velocidad_mision:=0.10"
    ])

    cero = iniciar("calentamiento", [
        "ros2", "topic", "pub", "-r", "10",
        "/cmd_vel", "geometry_msgs/msg/Twist", "{}"
    ])

    time.sleep(3)
    verificar()

    subprocess.run([
        "ros2", "topic", "echo", "/carga_kg", "--once"
    ], timeout=15, check=True)

    iniciar("bateria", [
        sys.executable, "-u",
        "recuperado_avance1/bateria_sim/bateria_sim_final.py",
        "--ros-args", "-p", "soc_inicial:=0.45"
    ])

    print("ESPERANDO VENTANA LSTM COMPLETA", flush=True)

    prediccion = subprocess.run([
        "ros2", "topic", "echo",
        "/autonomia_restante", "--once"
    ], timeout=75, check=True, capture_output=True, text=True)

    (carpeta / "prediccion_inicial.txt").write_text(prediccion.stdout)

    verificar()
    detener(cero)

    print(f"INICIANDO MISION {modo.upper()} REP {rep}", flush=True)

    navegador = iniciar("navegacion", [
        sys.executable, "-u",
        "codigo/navegacion/mision_industrial_final.py",
        "--ros-args", "-p", "velocidad_mision:=0.10"
    ])

    inicio = time.monotonic()
    resultado = None
    vistos = {"navegacion": 0, "supervisor": 0, "bateria": 0}

    while time.monotonic() - inicio < 1000:
        texto = (carpeta / "navegacion.log").read_text(errors="replace")

        for registro in vistos:
            lineas = (carpeta / f"{registro}.log").read_text(errors="replace").splitlines()
            nuevas = lineas[vistos[registro]:]
            vistos[registro] = len(lineas)
            for linea in nuevas:
                if registro == "navegacion" and ("VISITADO" in linea or "DECISION CP RECIBIDA" in linea or "OBJETIVO=" in linea or "MISION" in linea):
                    print(linea, flush=True)
                elif registro == "supervisor" and "PUNTO=CP" in linea:
                    print(linea, flush=True)
                elif registro == "bateria" and "SoC:" in linea:
                    print(linea, flush=True)

        eventos = [
            linea for linea in texto.splitlines()
            if "MISION FINALIZADA" in linea
            or "MISION FALLIDA" in linea
            or "MISION ABORTADA" in linea
        ]

        if eventos:
            resultado = eventos[-1]
            break

        if navegador.poll() is not None:
            raise RuntimeError("Navegador termino sin resultado registrado")

        for proceso in procesos:
            if proceso is not cero and proceso is not navegador:
                if proceso.poll() is not None:
                    raise RuntimeError("Un nodo de la mision se detuvo")

        time.sleep(0.25)

    if resultado is None:
        raise RuntimeError("Tiempo maximo de mision superado")

    (carpeta / "resultado.txt").write_text(resultado + "\n")
    print(resultado, flush=True)

except BaseException as error:
    (carpeta / "incidencia.txt").write_text(str(error) + "\n")
    raise

finally:
    for proceso in reversed(procesos):
        detener(proceso)

    subprocess.run([
        "ros2", "topic", "pub", "--once",
        "/cmd_vel", "geometry_msgs/msg/Twist", "{}"
    ], timeout=10, check=False)

    os.sync()
    print("REGISTROS GUARDADOS EN:", carpeta, flush=True)
