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
        super().__init__("mision_industrial_automatica")

        # Coordenadas originales del Avance 1.
        # Los puntos intermedios permiten circular
        # por el centro del pasillo sur.
        self.ruta = [
            ("CP1", 1.0, 0.8, 0.18),
            ("PASILLO_SUR_1", 1.0, 0.5, 0.10),
            ("PASILLO_SUR_2", 4.0, 0.5, 0.10),
            ("CP2", 4.0, 0.8, 0.18),
            ("PASILLO_ESTE_ENTRADA", 4.5, 0.6, 0.12),
            ("CP3", 4.5, 2.5, 0.18),
            ("PASILLO_ESTE_NORTE", 4.5, 4.5, 0.12),
            ("CP4", 4.0, 4.2, 0.18),
            ("PASILLO_NORTE_ENTRADA", 4.5, 4.5, 0.12),
            ("CP5", 2.5, 4.5, 0.18),
            ("PASILLO_NORTE_OESTE", 1.0, 4.5, 0.12),
            ("CP6", 1.0, 4.2, 0.18),
            ("PASILLO_OESTE_NORTE", 0.5, 4.5, 0.12),
            ("PASILLO_OESTE_SUR", 0.5, 0.5, 0.12),
            ("BASE", 1.0, 0.4, 0.03),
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

        self.orden_pendiente = False
        self.regresando = False
        self.pausa_cp_hasta = 0.0

        self.create_subscription(
            Bool, "/orden_retorno", self.cb_retorno, 10
        )

        self.create_timer(0.1, self.controlar)

        self.get_logger().info(
            "MISION INDUSTRIAL COMPLETA INICIADA"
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
        if msg.data and not self.regresando:
            if not self.orden_pendiente:
                self.get_logger().warn(
                    "ORDEN RECIBIDA: RETORNO PENDIENTE"
                )
            self.orden_pendiente = True

    def preparar_regreso(self, punto):
        # Rutas de retorno provisionales por pasillos.
        # Pendiente validar optimalidad con A*.
        rutas = {
            "CP1": [],
            "CP2": [
                ("PASILLO_SUR_2", 4.0, 0.5, 0.12),
                ("PASILLO_SUR_1", 1.0, 0.5, 0.12),
            ],
            "CP3": [
                ("PASILLO_ESTE_ENTRADA", 4.5, 0.6, 0.12),
                ("PASILLO_SUR_2", 4.0, 0.5, 0.12),
                ("PASILLO_SUR_1", 1.0, 0.5, 0.12),
            ],
            "CP4": [
                ("PASILLO_ESTE_NORTE", 4.5, 4.5, 0.12),
                ("CP3", 4.5, 2.5, 0.18),
                ("PASILLO_ESTE_ENTRADA", 4.5, 0.6, 0.12),
                ("PASILLO_SUR_2", 4.0, 0.5, 0.12),
                ("PASILLO_SUR_1", 1.0, 0.5, 0.12),
            ],
            "CP5": [
                ("PASILLO_NORTE_OESTE", 1.0, 4.5, 0.12),
                ("PASILLO_OESTE_NORTE", 0.5, 4.5, 0.12),
                ("PASILLO_OESTE_SUR", 0.5, 0.5, 0.12),
            ],
            "CP6": [
                ("PASILLO_OESTE_NORTE", 0.5, 4.5, 0.12),
                ("PASILLO_OESTE_SUR", 0.5, 0.5, 0.12),
            ],
        }

        self.ruta = rutas[punto] + [
            ("BASE", 1.0, 0.4, 0.03)
        ]

        self.indice = 0
        self.regresando = True
        self.orden_pendiente = False

        self.get_logger().warn(
            f"RETORNO AUTOMATICO DESDE {punto}"
        )

    def detener(self):
        self.pub.publish(Twist())

    def controlar(self):
        if self.terminado:
            return

        ahora = time.monotonic()

        if ahora < self.pausa_cp_hasta:
            self.detener()
            return

        if self.orden_pendiente and not self.regresando:
            if self.indice > 0:
                anterior = self.ruta[self.indice - 1][0]
                if anterior.startswith("CP"):
                    self.preparar_regreso(anterior)
                    self.detener()
                    return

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

            # Esperar brevemente en cada CP para que
            # el supervisor evalúe la batería o LSTM.
            if nombre.startswith("CP") and not self.regresando:
                if self.orden_pendiente:
                    self.preparar_regreso(nombre)
                    return

                self.pausa_cp_hasta = ahora + 2.0

            self.indice += 1

            if self.indice >= len(self.ruta):
                self.terminado = True

                self.get_logger().info(
                    f"MISION FINALIZADA | retorno_anticipado={self.regresando} | base_alcanzada=True"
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
