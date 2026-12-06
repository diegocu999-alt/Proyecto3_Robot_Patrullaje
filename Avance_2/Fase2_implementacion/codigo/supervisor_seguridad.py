#!/usr/bin/env python3

import math


class SupervisorSeguridad:

    def __init__(self):
        self.umbral_activacion = 0.35
        self.umbral_liberacion = 0.50
        self.emergencia = True

    def actualizar(self, distancia_frontal):

        if distancia_frontal is None:
            self.emergencia = True
            return True

        distancia = float(distancia_frontal)

        if math.isnan(distancia) or distancia < 0:
            self.emergencia = True
            return True

        if self.emergencia:
            if distancia > self.umbral_liberacion:
                self.emergencia = False
        else:
            if distancia < self.umbral_activacion:
                self.emergencia = True

        return self.emergencia


if __name__ == "__main__":
    supervisor = SupervisorSeguridad()

    pruebas = [
        1.00,
        0.60,
        0.34,
        0.40,
        0.49,
        0.51
    ]

    print("PRUEBAS DE HISTÉRESIS - RÚBRICA")

    for distancia in pruebas:
        emergencia = supervisor.actualizar(distancia)

        print(
            f"Distancia={distancia:.2f} m | "
            f"Emergencia={emergencia}"
        )
