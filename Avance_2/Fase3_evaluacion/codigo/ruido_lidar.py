import math
import random
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan

class RuidoLidar(Node):
    def __init__(self):
        super().__init__("ruido_lidar")
        self.pub = self.create_publisher(
            LaserScan, "/scan_ruidoso", 10
        )
        self.sub = self.create_subscription(
            LaserScan, "/scan", self.recibir, 10
        )
        self.get_logger().info("Ruido LiDAR activo: sigma=0.02 m")

    def recibir(self, msg):
        nuevo = LaserScan()
        nuevo.header = msg.header
        nuevo.angle_min = msg.angle_min
        nuevo.angle_max = msg.angle_max
        nuevo.angle_increment = msg.angle_increment
        nuevo.time_increment = msg.time_increment
        nuevo.scan_time = msg.scan_time
        nuevo.range_min = msg.range_min
        nuevo.range_max = msg.range_max

        nuevo.ranges = [
            min(msg.range_max, max(msg.range_min,
                d + random.gauss(0, 0.02)))
            if math.isfinite(d) and msg.range_min <= d <= msg.range_max
            else d
            for d in msg.ranges
        ]
        nuevo.intensities = list(msg.intensities)
        self.pub.publish(nuevo)

rclpy.init()
nodo = RuidoLidar()
try:
    rclpy.spin(nodo)
except KeyboardInterrupt:
    pass
finally:
    nodo.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
