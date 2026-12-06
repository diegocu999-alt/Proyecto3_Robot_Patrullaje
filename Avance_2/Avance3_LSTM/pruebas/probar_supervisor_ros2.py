import time
import rclpy

from rclpy.node import Node
from sensor_msgs.msg import BatteryState
from nav_msgs.msg import Odometry
from std_msgs.msg import Float32


rclpy.init()
nodo = Node("prueba_supervisor_ros2")

pub_bateria = nodo.create_publisher(
    BatteryState, "/battery_state", 10
)

pub_autonomia = nodo.create_publisher(
    Float32, "/autonomia_restante", 10
)

pub_odom = nodo.create_publisher(
    Odometry, "/odom", 10
)

print("PRUEBA CP2: AUTONOMIA 20 SEGUNDOS", flush=True)

for i in range(30):
    bateria = BatteryState()
    bateria.percentage = 0.80

    autonomia = Float32()
    autonomia.data = 20.0

    odom = Odometry()
    odom.pose.pose.position.x = 4.0
    odom.pose.pose.position.y = 0.8
    odom.pose.pose.orientation.w = 1.0

    pub_bateria.publish(bateria)
    pub_autonomia.publish(autonomia)
    pub_odom.publish(odom)

    rclpy.spin_once(nodo, timeout_sec=0.05)
    time.sleep(0.1)

print("DATOS DE PRUEBA PUBLICADOS", flush=True)

nodo.destroy_node()
rclpy.shutdown()
