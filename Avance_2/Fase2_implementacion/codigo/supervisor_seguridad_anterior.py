#!/usr/bin/env python3

import math


class SupervisorSeguridad:

    def __init__(self):
        self.umbral_activacion = 0.25
        self.umbral_liberacion = 0.35

        # Por seguridad, iniciar bloqueado
        # hasta recibir una medicion valida.
        self.emergencia = True

    def actualizar(self, distancia_frontal):

        # Ante ausencia de datos, mantener
        # el robot detenido.
        if distancia_frontal is None:
            self.emergencia = True
            return self.emergencia

        distancia = float(distancia_frontal)

        if math.isnan(distancia) or distancia < 0:
            self.emergencia = True
            return self.emergencia

        # +inf representa camino sin deteccion
        # dentro del alcance del sensor.

        if self.emergencia:
            if distancia >= self.umbral_liberacion:
                self.emergencia = False
        else:
            if distancia <= self.umbral_activacion:
                self.emergencia = True

        return self.emergencia


if __name__ == '__main__':

    supervisor = SupervisorSeguridad()

    pruebas = [
        1.00,
        0.40,
        0.24,
        0.28,
        0.33,
        0.36
    ]

    print("PRUEBAS DE HISTÉRESIS")
    print("-" * 45)

    for distancia in pruebas:
        emergencia = supervisor.actualizar(distancia)

        print(
            f"Distancia={distancia:.2f} m | "
            f"Emergencia={emergencia}"
        )
