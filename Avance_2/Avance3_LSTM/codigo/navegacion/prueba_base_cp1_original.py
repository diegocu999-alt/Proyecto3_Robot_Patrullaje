#!/usr/bin/env python3

import math
import time

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from rclpy.qos import qos_profile_sensor_data


class PruebaBaseCP1(Node):

    def __init__(self):
        super().__init__("prueba_base_cp1")

        self.objetivo = (1.0, 0.8)
        self.posicion = None
        self.yaw = None
        self.distancia_frontal = None

        self.inicio = time.monotonic()
        self.terminado = False

        self.pub = self.create_publisher(
            Twist, "/cmd_vel", 10
        )

        self.create_subscription(
            Odometry,
            "/odom",
            self.cb_odom,
            10
        )

        self.create_subscription(
            LaserScan,
            "/scan",
            self.cb_scan,
            qos_profile_sensor_data
        )

        self.create_timer(0.1, self.controlar)

        self.get_logger().info(
            "PRUEBA BASE -> CP1 INICIADA"
        )

    def cb_odom(self, msg):
        p = msg.pose.pose.position
        q = msg.pose.pose.orientation

        self.posicion = (float(p.x), float(p.y))

        self.yaw = math.atan2(
            2 * (q.w * q.z + q.x * q.y),
            1 - 2 * (q.y * q.y + q.z * q.z)
        )

    def cb_scan(self, msg):
        valores = []

        for i, d in enumerate(msg.ranges):
            angulo = (
                msg.angle_min
                + i * msg.angle_increment
            )

            angulo = math.atan2(
                math.sin(angulo),
                math.cos(angulo)
            )

            if (
                abs(angulo) <= math.radians(15)
                and math.isfinite(d)
                and msg.range_min <= d <= msg.range_max
            ):
                valores.append(float(d))

        self.distancia_frontal = (
            min(valores) if valores else None
        )

    def detener(self):
        self.pub.publish(Twist())

    def controlar(self):
        if self.terminado:
            return

        if time.monotonic() - self.inicio > 25:
            self.get_logger().warn(
                "TIEMPO MAXIMO: ROBOT DETENIDO"
            )
            self.detener()
            self.terminado = True
            return

        if self.posicion is None or self.yaw is None:
            return

        if self.distancia_frontal is None:
            self.get_logger().warn(
                "SIN LECTURA FRONTAL: DETENIDO",
                throttle_duration_sec=3.0
            )
            self.detener()
            return

        dx = self.objetivo[0] - self.posicion[0]
        dy = self.objetivo[1] - self.posicion[1]

        distancia = math.hypot(dx, dy)

        if distancia <= 0.08:
            self.detener()
            self.terminado = True

            self.get_logger().info(
                f"CP1 ALCANZADO | "
                f"x={self.posicion[0]:.3f} | "
                f"y={self.posicion[1]:.3f}"
            )
            return

        if self.distancia_frontal < 0.35:
            self.detener()

            self.get_logger().warn(
                "OBSTACULO FRONTAL: PARADA ACTIVADA",
                throttle_duration_sec=3.0
            )
            return

        angulo_objetivo = math.atan2(dy, dx)

        error = math.atan2(
            math.sin(angulo_objetivo - self.yaw),
            math.cos(angulo_objetivo - self.yaw)
        )

        cmd = Twist()

        cmd.angular.z = max(
            -0.5,
            min(0.5, 1.5 * error)
        )

        if abs(error) < 0.25:
            cmd.linear.x = min(0.08, distancia * 0.4)
        else:
            cmd.linear.x = 0.0

        self.pub.publish(cmd)


def main():
    rclpy.init()
    nodo = PruebaBaseCP1()

    try:
        while rclpy.ok() and not nodo.terminado:
            rclpy.spin_once(nodo, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.detener()
        nodo.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
