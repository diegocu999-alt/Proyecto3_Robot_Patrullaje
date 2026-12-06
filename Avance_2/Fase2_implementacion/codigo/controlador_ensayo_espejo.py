#!/usr/bin/env python3

import time
import rclpy

from controlador_integrado import ControladorIntegrado


class MotorLimitado:
    def __init__(self, motor):
        self.motor = motor

    def calcular(self, error, variacion):
        omega = self.motor.calcular(error, variacion)
        return max(-0.10, min(0.10, omega))


class EnsayoEspejo(ControladorIntegrado):

    def __init__(self):
        super().__init__()

        # Seguir pared izquierda
        self.cambiar_lado("izquierda")

        # Limites del ensayo
        self.velocidad = 0.03
        self.motor = MotorLimitado(self.motor)

        # Ensayo temporal
        self.fin_ensayo = time.monotonic() + 6.0
        self.ensayo_terminado = False

        self.movimiento_habilitado = True

        self.create_timer(0.1, self.supervisar)

        self.get_logger().info(
            "ENSAYO ESPEJO: pared izquierda, 6 segundos"
        )

    def supervisar(self):
        if self.ensayo_terminado:
            return

        if time.monotonic() >= self.fin_ensayo:
            self.movimiento_habilitado = False
            self.ensayo_terminado = True
            self.detener()

            self.get_logger().info(
                "MODO ESPEJO FINALIZADO: PARADA ACTIVADA"
            )


def main():
    rclpy.init()
    nodo = EnsayoEspejo()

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
