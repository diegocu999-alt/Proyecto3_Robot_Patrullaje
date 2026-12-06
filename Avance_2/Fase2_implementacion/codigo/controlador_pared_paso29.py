#!/usr/bin/env python3

import rclpy
from rclpy.node import Node


class ControladorPared(Node):

    def __init__(self):
        super().__init__('controlador_pared')

        self.distancia_objetivo = 0.30
        self.velocidad_lineal = 0.15
        self.frecuencia = 10.0

        self.timer = self.create_timer(
            1.0 / self.frecuencia,
            self.actualizar_control
        )

        self.get_logger().info(
            'Controlador de pared iniciado correctamente'
        )

    def actualizar_control(self):
        self.get_logger().info(
            'Controlador activo a 10 Hz',
            throttle_duration_sec=2.0
        )


def main(args=None):
    rclpy.init(args=args)
    nodo = ControladorPared()

    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

