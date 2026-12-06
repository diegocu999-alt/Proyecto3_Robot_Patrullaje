#!/usr/bin/env python3

import subprocess
import time

NOMBRE = "turtlebot3_burger"

MODELO = (
    "/opt/ros/humble/share/"
    "turtlebot3_gazebo/models/"
    "turtlebot3_burger/model.sdf"
)


def ejecutar(comando):
    return subprocess.run(
        comando,
        capture_output=True,
        text=True,
        timeout=40
    )


print("REINICIO DEL ROBOT PARA EVALUACION")

print("1. Eliminando entidad anterior...")

resultado = ejecutar([
    "ros2", "service", "call",
    "/delete_entity",
    "gazebo_msgs/srv/DeleteEntity",
    "{name: 'turtlebot3_burger'}"
])

print(resultado.stdout)

if resultado.returncode != 0:
    raise SystemExit(
        "Error al solicitar eliminacion"
    )

time.sleep(2)

print("2. Insertando TurtleBot3...")

resultado = ejecutar([
    "ros2", "run", "gazebo_ros",
    "spawn_entity.py",
    "-entity", NOMBRE,
    "-file", MODELO,
    "-x", "0",
    "-y", "-0.43",
    "-z", "0.05",
    "-Y", "0.0"
])

print(resultado.stdout)

if resultado.returncode != 0:
    raise SystemExit(
        "No se pudo insertar el robot"
    )

# Gazebo puede escribir sus mensajes en stdout o stderr
salida_completa = resultado.stdout + resultado.stderr

if "Successfully spawned entity" not in salida_completa:
    print("Salida de Gazebo:")
    print(salida_completa)
    raise SystemExit(
        "No se pudo verificar la insercion"
    )

print("REINICIO COMPLETADO")
