#!/usr/bin/env python3

import math
import time
import rclpy

from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from rclpy.qos import qos_profile_sensor_data


class EstacionamientoFinal(Node):

    def __init__(self):
        super().__init__("estacionamiento_final")

        self.base_x = 1.0
        self.base_y = 0.4

        self.tolerancia_posicion = 0.03
        self.yaw_final = math.radians(90)
        self.tolerancia_angular = math.radians(4)

        self.x = None
        self.y = None
        self.yaw = None
        self.frente = None

        self.ultimo_odom = None
        self.ultimo_scan = None
        self.terminado = False
        self.posicion_alcanzada = False
        self.inicio = time.monotonic()

        self.publicador = self.create_publisher(
            Twist, "/cmd_vel", 10
        )

        self.create_subscription(
            Odometry, "/odom", self.cb_odom, 10
        )

        self.create_subscription(
            LaserScan,
            "/scan",
            self.cb_scan,
            qos_profile_sensor_data
        )

        self.create_timer(0.1, self.controlar)

        self.get_logger().info(
            "ESTACIONAMIENTO FINAL INICIADO"
        )

    def cb_odom(self, msg):
        p = msg.pose.pose.position
        q = msg.pose.pose.orientation

        self.x = float(p.x)
        self.y = float(p.y)

        self.yaw = math.atan2(
            2 * (q.w*q.z + q.x*q.y),
            1 - 2 * (q.y*q.y + q.z*q.z)
        )

        self.ultimo_odom = time.monotonic()

    def cb_scan(self, msg):
        valores = []

        for i, d in enumerate(msg.ranges):
            a = msg.angle_min + i * msg.angle_increment
            a = math.atan2(math.sin(a), math.cos(a))

            if (
                abs(a) <= math.radians(15)
                and math.isfinite(d)
                and msg.range_min <= d <= msg.range_max
            ):
                valores.append(float(d))

        self.frente = min(valores) if valores else None
        self.ultimo_scan = time.monotonic()

    def controlar(self):

        if self.terminado:
            return

        ahora = time.monotonic()

        if ahora - self.inicio > 60:
            self.publicador.publish(Twist())
            self.get_logger().error(
                "ESTACIONAMIENTO NO COMPLETADO: TIEMPO MAXIMO"
            )
            self.terminado = True
            return

        if (
            self.x is None
            or self.y is None
            or self.yaw is None
            or self.frente is None
            or self.ultimo_odom is None
            or self.ultimo_scan is None
            or ahora - self.ultimo_odom > 2
            or ahora - self.ultimo_scan > 2
        ):
            self.publicador.publish(Twist())
            return

        distancia = math.hypot(
            self.base_x - self.x,
            self.base_y - self.y
        )

        cmd = Twist()

        # Primero: acercarse al centro de la base.
        if not self.posicion_alcanzada and distancia >= self.tolerancia_posicion:

            angulo_meta = math.atan2(
                self.base_y - self.y,
                self.base_x - self.x
            )

            error = math.atan2(
                math.sin(angulo_meta - self.yaw),
                math.cos(angulo_meta - self.yaw)
            )

            cmd.angular.z = max(
                -0.3,
                min(0.3, 1.2 * error)
            )

            if (
                abs(error) < math.radians(10)
                and self.frente >= 0.35
            ):
                cmd.linear.x = min(
                    0.03,
                    0.4 * distancia
                )

            self.publicador.publish(cmd)
            return

        # Posicion aceptada: no volver a corregirla.
        self.posicion_alcanzada = True

        # Segundo: orientar el robot hacia el norte.
        error_final = math.atan2(
            math.sin(self.yaw_final - self.yaw),
            math.cos(self.yaw_final - self.yaw)
        )

        if abs(error_final) > self.tolerancia_angular:
            cmd.linear.x = 0.0
            cmd.angular.z = max(
                -0.25,
                min(0.25, 1.0 * error_final)
            )

            self.publicador.publish(cmd)
            return

        self.publicador.publish(Twist())
        self.terminado = True

        self.get_logger().info(
            f"ESTACIONAMIENTO COMPLETADO | "
            f"x={self.x:.3f} | "
            f"y={self.y:.3f} | "
            f"error={distancia:.3f}m | "
            f"yaw={math.degrees(self.yaw):.2f} grados"
        )


def main():
    rclpy.init()
    nodo = EstacionamientoFinal()

    try:
        while rclpy.ok() and not nodo.terminado:
            rclpy.spin_once(nodo, timeout_sec=0.1)

    except KeyboardInterrupt:
        pass

    finally:
        for _ in range(5):
            nodo.publicador.publish(Twist())
            rclpy.spin_once(nodo, timeout_sec=0.05)

        nodo.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
