import sys
import csv
import math
import time
import rclpy
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist
from rclpy.qos import qos_profile_sensor_data

archivo = sys.argv[1]

rclpy.init()
nodo = rclpy.create_node('medir_redisenio_defensa')

inicio = None
muestras = []

def recibir_movimiento(msg):
    global inicio
    if inicio is None and abs(msg.linear.x) > 0.001:
        inicio = time.monotonic()
        print("MOVIMIENTO DETECTADO", flush=True)

def recibir_lidar(msg):
    if inicio is None:
        return

    tiempo = time.monotonic() - inicio

    if tiempo > 10:
        return

    valores = []

    for i, distancia in enumerate(msg.ranges):
        angulo = msg.angle_min + i * msg.angle_increment
        diferencia = math.atan2(
            math.sin(angulo + math.pi / 2),
            math.cos(angulo + math.pi / 2)
        )

        if abs(diferencia) <= math.radians(10):
            if (
                math.isfinite(distancia)
                and msg.range_min <= distancia <= msg.range_max
            ):
                valores.append(distancia)

    if valores:
        d = min(valores)
        muestras.append((tiempo, d, d - 0.30))

nodo.create_subscription(
    LaserScan, '/scan', recibir_lidar, qos_profile_sensor_data
)

nodo.create_subscription(
    Twist, '/cmd_vel', recibir_movimiento, 10
)

print("REGISTRADOR LISTO:", archivo, flush=True)

espera = time.monotonic()

while time.monotonic() - espera < 35:
    rclpy.spin_once(nodo, timeout_sec=0.1)

    if inicio is not None and time.monotonic() - inicio >= 10:
        break

with open(archivo, 'w', newline='') as f:
    escritor = csv.writer(f)
    escritor.writerow(['tiempo_s', 'distancia_m', 'error_m'])
    escritor.writerows(muestras)

if muestras:
    rmse = math.sqrt(
        sum(e ** 2 for _, _, e in muestras) / len(muestras)
    )

    print("MUESTRAS:", len(muestras))
    print("RMSE:", round(rmse, 5), "m")
    print("ARCHIVO:", archivo)
else:
    print("SIN DATOS")

nodo.destroy_node()
rclpy.shutdown()
