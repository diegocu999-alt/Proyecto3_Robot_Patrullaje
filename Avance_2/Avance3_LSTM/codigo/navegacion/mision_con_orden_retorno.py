#!/usr/bin/env python3

import math
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool


class PruebaCP1CP2(Node):

    def __init__(self):
        super().__init__("mision_con_orden_retorno")

        # Coordenadas originales del Avance 1.
        # Los puntos intermedios permiten circular
        # por el centro del pasillo sur.
        self.ruta = [
            ("CP1", 1.0, 0.8, 0.18),
            ("PASILLO_SUR_1", 1.0, 0.5, 0.10),
            ("PASILLO_SUR_2", 4.0, 0.5, 0.10),
            ("CP2", 4.0, 0.8, 0.18),
        ]

        self.indice = 0
        self.x = None
        self.y = None
        self.yaw = None
        self.frente = None

        self.ultimo_odom = None
        self.ultimo_scan = None

        self.inicio = time.monotonic()
        self.ultimo_log = 0.0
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

        self.esperando_retorno = False
        self.regresando = False

        self.create_subscription(
            Bool, "/orden_retorno", self.cb_retorno, 10
        )

        self.create_timer(0.1, self.controlar)

        self.get_logger().info(
            "PRUEBA BASE -> CP1 -> CP2 INICIADA"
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
        lecturas = []

        for i, distancia in enumerate(msg.ranges):
            angulo = msg.angle_min + i * msg.angle_increment

            angulo = math.atan2(
                math.sin(angulo),
                math.cos(angulo)
            )

            if (
                abs(angulo) <= math.radians(15)
                and math.isfinite(distancia)
                and msg.range_min <= distancia <= msg.range_max
            ):
                lecturas.append(float(distancia))

        self.frente = min(lecturas) if lecturas else None
        self.ultimo_scan = time.monotonic()

    def cb_retorno(self, msg):
        if not msg.data or not self.esperando_retorno:
            return

        self.esperando_retorno = False
        self.regresando = True
        self.indice = 0

        self.ruta = [
            ("PASILLO_SUR_2", 4.0, 0.5, 0.12),
            ("PASILLO_SUR_1", 1.0, 0.5, 0.12),
            ("BASE", 1.0, 0.4, 0.03),
        ]

        self.get_logger().warn(
            "ORDEN DE RETORNO RECIBIDA: REGRESANDO A BASE"
        )

    def detener(self):
        self.pub.publish(Twist())

    def controlar(self):
        if self.terminado:
            return

        if self.esperando_retorno:
            self.detener()
            return

        ahora = time.monotonic()

        if ahora - self.inicio > 900:
            self.detener()
            self.terminado = True
            self.get_logger().error(
                "PRUEBA NO COMPLETADA: TIEMPO MAXIMO"
            )
            return

        # No mover si falta odometria o LiDAR reciente.
        if (
            self.x is None
            or self.y is None
            or self.yaw is None
            or self.frente is None
            or self.ultimo_odom is None
            or self.ultimo_scan is None
            or ahora - self.ultimo_odom > 2.0
            or ahora - self.ultimo_scan > 2.0
        ):
            self.detener()

            if ahora - self.ultimo_log > 4:
                self.get_logger().warn(
                    "ESPERANDO SENSORES VALIDOS"
                )
                self.ultimo_log = ahora

            return

        nombre, meta_x, meta_y, tolerancia = (
            self.ruta[self.indice]
        )

        dx = meta_x - self.x
        dy = meta_y - self.y
        distancia = math.hypot(dx, dy)

        if distancia < tolerancia:
            self.detener()

            self.get_logger().info(
                f"{nombre} VISITADO | "
                f"x={self.x:.3f} | y={self.y:.3f} | "
                f"error={distancia:.3f} m"
            )

            self.indice += 1

            if self.indice >= len(self.ruta):
                if self.regresando:
                    self.terminado = True
                    self.get_logger().info(
                        "RETORNO COMPLETADO: BASE ALCANZADA"
                    )
                else:
                    self.esperando_retorno = True
                    self.get_logger().info(
                        "CP2 VISITADO: ESPERANDO /orden_retorno"
                    )
            return

        angulo_meta = math.atan2(dy, dx)

        error_angular = math.atan2(
            math.sin(angulo_meta - self.yaw),
            math.cos(angulo_meta - self.yaw)
        )

        comando = Twist()

        comando.angular.z = max(
            -0.5,
            min(0.5, 1.5 * error_angular)
        )

        # Girar primero, avanzar despues.
        if abs(error_angular) > 0.20:
            comando.linear.x = 0.0

        elif self.frente < 0.35:
            # Mantener la seguridad frontal.
            comando.linear.x = 0.0

            if ahora - self.ultimo_log > 3:
                self.get_logger().warn(
                    f"SEGURIDAD FRONTAL: {self.frente:.3f} m "
                    f"| objetivo={nombre}"
                )
                self.ultimo_log = ahora

        else:
            comando.linear.x = min(
                0.08,
                0.4 * distancia
            )

        self.pub.publish(comando)

        if ahora - self.ultimo_log > 5:
            self.get_logger().info(
                f"OBJETIVO={nombre} | "
                f"distancia={distancia:.3f} m | "
                f"frente={self.frente:.3f} m"
            )
            self.ultimo_log = ahora


def main():
    rclpy.init()
    nodo = PruebaCP1CP2()

    try:
        while rclpy.ok() and not nodo.terminado:
            rclpy.spin_once(nodo, timeout_sec=0.1)

    except KeyboardInterrupt:
        pass

    finally:
        # Garantizar parada del robot.
        for _ in range(5):
            nodo.detener()
            rclpy.spin_once(nodo, timeout_sec=0.05)

        nodo.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
