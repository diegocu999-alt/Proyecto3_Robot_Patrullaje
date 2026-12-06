#!/usr/bin/env python3

import numpy as np
import skfuzzy as fuzz

from motor_difuso import MotorDifuso


class MotorDifusoSkfuzzy:

    def __init__(self):
        self.referencia = MotorDifuso()

        self.entradas = self.referencia.entradas
        self.salidas = self.referencia.salidas
        self.reglas = self.referencia.reglas

        self.universo = np.linspace(
            -1.2, 1.2, 2401
        )

        self.curvas_salida = [
            self.pertenencia(self.universo, mf)
            for mf in self.salidas
        ]

        print(
            "Motor scikit-fuzzy cargado:",
            len(self.reglas),
            "reglas"
        )

    @staticmethod
    def pertenencia(x, mf):
        nombre, tipo, parametros = mf

        valores = np.asarray(x, dtype=float)
        parametros = list(parametros)

        if tipo == "trimf":
            return fuzz.trimf(valores, parametros)

        if tipo == "trapmf":
            return fuzz.trapmf(valores, parametros)

        raise ValueError(
            f"Funcion no reconocida: {nombre}"
        )

    def calcular(self, error, variacion):

        error = float(np.clip(
            error, -0.30, 0.30
        ))

        variacion = float(np.clip(
            variacion, -0.15, 0.15
        ))

        grados_error = [
            float(self.pertenencia(
                [error], mf
            )[0])
            for mf in self.entradas[0]
        ]

        grados_variacion = [
            float(self.pertenencia(
                [variacion], mf
            )[0])
            for mf in self.entradas[1]
        ]

        agregada = np.zeros_like(
            self.universo
        )

        for e, de, salida, peso, conexion in self.reglas:

            activacion = min(
                grados_error[e],
                grados_variacion[de]
            ) * peso

            recortada = np.fmin(
                activacion,
                self.curvas_salida[salida]
            )

            agregada = np.fmax(
                agregada,
                recortada
            )

        if not np.any(agregada > 0):
            raise ValueError(
                "Ninguna regla difusa activada"
            )

        omega = fuzz.defuzz(
            self.universo,
            agregada,
            'centroid'
        )

        return float(omega)


if __name__ == "__main__":

    motor = MotorDifusoSkfuzzy()

    pruebas = [
        (0.00, 0.00),
        (-0.25, -0.10),
        (-0.10, 0.00),
        (0.10, 0.00),
        (0.25, 0.10)
    ]

    print("\nPRUEBAS MOTOR SCIKIT-FUZZY")
    print("-" * 55)

    for error, variacion in pruebas:

        omega = motor.calcular(
            error, variacion
        )

        print(
            f"Error={error:+.3f} | "
            f"Variacion={variacion:+.3f} | "
            f"Omega={omega:+.6f} rad/s"
        )
