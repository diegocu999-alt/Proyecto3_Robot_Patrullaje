#!/usr/bin/env python3

import time
import rclpy
from controlador_integrado import ControladorIntegrado


class EnsayoEvaluacion(ControladorIntegrado):

    def __init__(self):
        super().__init__()

        self.velocidad = 0.15
        self.lado = "derecha"

        self.fin = time.monotonic() + 5.0
        self.terminado = False

        self.movimiento_habilitado = True

        self.create_timer(0.1, self.supervisar)

        self.get_logger().info(
            "ENSAYO EVALUACION: 0.15 m/s, 5 segundos"
        )

    def supervisar(self):
        if self.terminado:
            return

        if time.monotonic() >= self.fin:
            self.movimiento_habilitado = False
            self.terminado = True
            self.detener()

            self.get_logger().info(
                "ENSAYO TERMINADO: PARADA ACTIVADA"
            )


def main():
    rclpy.init()
    nodo = EnsayoEvaluacion()

    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            nodo.movimiento_habilitado = False
            try:
                nodo.detener()
            except Exception:
                pass

        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
