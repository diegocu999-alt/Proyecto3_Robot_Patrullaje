import math
import rclpy
from nav_msgs.msg import Odometry

rclpy.init()
nodo = rclpy.create_node("verificar_orientacion_curva")

def recibir(msg):
    q = msg.pose.pose.orientation

    yaw = math.atan2(
        2 * (q.w*q.z + q.x*q.y),
        1 - 2 * (q.y*q.y + q.z*q.z)
    )

    print("ORIENTACION ACTUAL")
    print("Yaw radianes:", round(yaw, 4))
    print("Yaw grados:", round(math.degrees(yaw), 2))

nodo.create_subscription(Odometry, "/odom", recibir, 10)
rclpy.spin_once(nodo, timeout_sec=5.0)
nodo.destroy_node()
rclpy.shutdown()
