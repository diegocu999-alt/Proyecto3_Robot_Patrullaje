#!/usr/bin/env python3

import csv
import math
import time
from pathlib import Path

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist


class RegistradorEvaluacion(Node):

    def __init__(self):
        super().__init__('registrador_evaluacion')

        base = (
            Path.home()
            / 'Proyecto3_robot_patrullaje'
            / 'Avance_2'
            / 'Fase3_evaluacion'
            / 'datos'
        )
        base.mkdir(parents=True, exist_ok=True)

        nombre = time.strftime(
            'evaluacion_%Y%m%d_%H%M%S.csv'
        )

        self.ruta = base / nombre

        self.archivo = open(
            self.ruta, 'w', newline='', encoding='utf-8'
        )

        self.escritor = csv.writer(self.archivo)

        self.escritor.writerow([
            'tiempo_s',
            'distancia_derecha_m',
            'distancia_izquierda_m',
            'distancia_frontal_m',
            'error_derecha_m',
            'posicion_x_m',
            'posicion_y_m',
            'velocidad_lineal_cmd',
            'velocidad_angular_cmd'
        ])

        self.inicio = time.monotonic()

        self.derecha = None
        self.izquierda = None
        self.frente = None

        self.x = None
        self.y = None

        self.v = 0.0
        self.omega = 0.0

        self.create_subscription(
            LaserScan, '/scan', self.recibir_scan, 10
        )

        self.create_subscription(
            Odometry, '/odom', self.recibir_odom, 10
        )

        self.create_subscription(
            Twist, '/cmd_vel', self.recibir_cmd, 10
        )

        self.create_timer(0.1, self.registrar)

        self.get_logger().info(
            f'Registrando datos en: {self.ruta}'
        )

    def medir(self, msg, grados):
        objetivo = math.radians(grados)
        valores = []

        for i, distancia in enumerate(msg.ranges):
            angulo = msg.angle_min + i * msg.angle_increment

            diferencia = math.atan2(
                math.sin(angulo - objetivo),
                math.cos(angulo - objetivo)
            )

            if abs(diferencia) <= math.radians(10):
                if (
                    math.isfinite(distancia)
                    and msg.range_min <= distancia <= msg.range_max
                ):
                    valores.append(distancia)

        return min(valores) if valores else None

    def recibir_scan(self, msg):
        self.derecha = self.medir(msg, -90)
        self.izquierda = self.medir(msg, 90)
        self.frente = self.medir(msg, 0)

    def recibir_odom(self, msg):
        self.x = msg.pose.pose.position.x
        self.y = msg.pose.pose.position.y

    def recibir_cmd(self, msg):
        self.v = msg.linear.x
        self.omega = msg.angular.z

    def registrar(self):
        tiempo = time.monotonic() - self.inicio

        error = (
            self.derecha - 0.30
            if self.derecha is not None
            else None
        )

        self.escritor.writerow([
            round(tiempo, 3),
            self.derecha,
            self.izquierda,
            self.frente,
            error,
            self.x,
            self.y,
            self.v,
            self.omega
        ])

        self.archivo.flush()

    def cerrar(self):
        if not self.archivo.closed:
            self.archivo.close()


def main():
    rclpy.init()
    nodo = RegistradorEvaluacion()

    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.cerrar()
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
