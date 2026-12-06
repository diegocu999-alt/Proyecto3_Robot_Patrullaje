#!/usr/bin/env python3

from motor_difuso import MotorDifuso


class ModoEspejo:

    def __init__(self):
        self.motor = MotorDifuso()

    def calcular(self, error, variacion, lado="derecha"):
        omega = self.motor.calcular(error, variacion)

        if lado == "derecha":
            return omega

        if lado == "izquierda":
            return -omega

        raise ValueError(
            "El lado debe ser 'derecha' o 'izquierda'"
        )


if __name__ == "__main__":
    espejo = ModoEspejo()

    pruebas = [
        (0.00, 0.00),
        (-0.10, 0.00),
        (0.10, 0.00),
        (0.20, -0.05)
    ]

    print("PRUEBA DEL MODO ESPEJO")
    print("-" * 55)

    for error, variacion in pruebas:
        derecha = espejo.calcular(
            error, variacion, "derecha"
        )
        izquierda = espejo.calcular(
            error, variacion, "izquierda"
        )

        print(
            f"Error={error:+.2f} | "
            f"Derecha={derecha:+.4f} | "
            f"Izquierda={izquierda:+.4f}"
        )
