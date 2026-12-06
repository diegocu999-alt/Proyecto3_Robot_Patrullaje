import math
import time
import rclpy

from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist

rclpy.init()
n = rclpy.create_node("prueba_curva_completa")

pub = n.create_publisher(Twist, "/cmd_vel", 10)
estado = {"x": None, "y": None, "yaw": None,
          "frente": None, "ultimo": 0.0}

def odom(msg):
    p = msg.pose.pose.position
    q = msg.pose.pose.orientation
    estado["x"], estado["y"] = p.x, p.y
    estado["yaw"] = math.atan2(
        2*(q.w*q.z + q.x*q.y),
        1 - 2*(q.y*q.y + q.z*q.z)
    )

def scan(msg):
    valores = []
    sin_obstaculo = False

    for i, d in enumerate(msg.ranges):
        a = msg.angle_min + i * msg.angle_increment

        if abs(math.atan2(math.sin(a), math.cos(a))) <= math.radians(15):

            if math.isfinite(d):
                if msg.range_min <= d <= msg.range_max:
                    valores.append(d)

            elif math.isinf(d) and d > 0:
                sin_obstaculo = True

    if valores:
        estado["frente"] = min(valores)

    elif sin_obstaculo:
        estado["frente"] = msg.range_max

    else:
        estado["frente"] = None

    estado["ultimo"] = time.monotonic()

n.create_subscription(Odometry, "/odom", odom, 10)
n.create_subscription(LaserScan, "/scan", scan, 10)

def angulo(a):
    return math.atan2(math.sin(a), math.cos(a))

def parar():
    for _ in range(10):
        pub.publish(Twist())
        rclpy.spin_once(n, timeout_sec=0.05)

def etapa(nombre, objetivo, limite_seg=30):
    print(nombre, flush=True)
    limite = time.monotonic() + limite_seg

    while time.monotonic() < limite:
        rclpy.spin_once(n, timeout_sec=0.05)

        if estado["x"] is None:
            continue

        if (estado["frente"] is None or
            time.monotonic() - estado["ultimo"] > 1.0):
            raise RuntimeError("LiDAR sin datos recientes")

        if estado["frente"] < 0.50:
            raise RuntimeError("Obstaculo frontal: parada")

        orden = Twist()

        if nombre == "AVANCE HASTA ESQUINA":
            error = 2.05 - estado["x"]
            if error <= 0.05:
                parar()
                return

            orden.linear.x = min(0.10, 0.3*error)
            orden.angular.z = max(
                -0.12,
                min(0.12, -0.7*estado["y"] - 0.301
                    - 0.8*angulo(estado["yaw"]))
            )

        elif nombre == "GIRO DERECHA":
            error = angulo(-math.pi/2 - estado["yaw"])
            if abs(error) < math.radians(4):
                parar()
                return

            orden.angular.z = max(
                -0.20, min(0.20, 1.2*error)
            )

        elif nombre == "SALIDA":
            if estado["y"] <= -2.0:
                parar()
                return

            error = angulo(-math.pi/2 - estado["yaw"])
            orden.linear.x = 0.08
            orden.angular.z = max(
                -0.12,
                min(0.12,
                   -0.7*(estado["x"] - 2.05) + 0.8*error)
            )

        pub.publish(orden)

    raise RuntimeError("Tiempo limite en " + nombre)

try:
    if n.count_publishers("/cmd_vel") != 1:
        raise RuntimeError("Numero inesperado de publicadores")

    limite = time.monotonic() + 5
    while (estado["x"] is None or estado["frente"] is None):
        if time.monotonic() > limite:
            raise RuntimeError("Sensores no disponibles")
        rclpy.spin_once(n, timeout_sec=0.1)

    if not (abs(estado["x"]) < 0.15
            and abs(estado["y"] + 0.43) < 0.15
            and abs(estado["yaw"]) < 0.15):
        raise RuntimeError("Robot fuera de posicion inicial")

    etapa("AVANCE HASTA ESQUINA", None, 35)
    etapa("GIRO DERECHA", None, 18)
    etapa("SALIDA", None, 25)

    print("CURVA 90 COMPLETADA", flush=True)

except (Exception, KeyboardInterrupt) as e:
    print("PRUEBA INTERRUMPIDA:", e, flush=True)
    raise

finally:
    parar()
    print("PARADA ACTIVADA", flush=True)
    print("POSICION FINAL:", estado["x"], estado["y"])
    print("ORIENTACION FINAL:",
          math.degrees(estado["yaw"])
          if estado["yaw"] is not None else None)
    n.destroy_node()
    rclpy.shutdown()
