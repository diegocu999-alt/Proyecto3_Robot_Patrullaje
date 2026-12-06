#!/usr/bin/env python3

import sys
import time

import rclpy
from geometry_msgs.msg import Twist

def main():
    rclpy.init()
    nodo = rclpy.create_node("parada_segura")
    publicador = nodo.create_publisher(Twist, "/cmd_vel", 10)

    try:
        # Publicar velocidad cero repetidamente
        # para permitir la entrega del mensaje.
        for _ in range(10):
            publicador.publish(Twist())
            rclpy.spin_once(nodo, timeout_sec=0.1)
            time.sleep(0.05)

        print("ORDENES DE PARADA ENVIADAS")

    finally:
        nodo.destroy_node()
        rclpy.shutdown()

if __name__ == "__main__":
    main()
