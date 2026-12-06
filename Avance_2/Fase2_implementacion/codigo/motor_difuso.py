#!/usr/bin/env python3

import re
from pathlib import Path


class MotorDifuso:

    def __init__(self):
        base = Path.home() / "Proyecto3_robot_patrullaje"
        self.ruta_fis = (
            base / "Avance_2" / "Fase2_implementacion"
            / "matlab" / "controlador_pared.fis"
        )

        self.entradas = [[], []]
        self.salidas = []
        self.reglas = []
        self.metodos = {}

        self.cargar_fis()

    def cargar_fis(self):
        if not self.ruta_fis.exists():
            raise FileNotFoundError(self.ruta_fis)

        seccion = ""

        for linea in self.ruta_fis.read_text().splitlines():
            linea = linea.strip()

            if not linea or linea.startswith("%"):
                continue

            if linea.startswith("[") and linea.endswith("]"):
                seccion = linea
                continue

            if seccion == "[System]" and "=" in linea:
                clave, valor = linea.split("=", 1)
                self.metodos[clave] = valor.strip("'")

            if seccion in ("[Input1]", "[Input2]", "[Output1]"):
                patron = (
                    r"MF\d+='([^']+)':'(trimf|trapmf)',"
                    r"\s*\[([^\]]+)\]"
                )
                coincidencia = re.match(patron, linea)

                if coincidencia:
                    nombre, tipo, parametros = coincidencia.groups()
                    valores = [float(x) for x in parametros.split()]
                    funcion = (nombre, tipo, valores)

                    if seccion == "[Input1]":
                        self.entradas[0].append(funcion)
                    elif seccion == "[Input2]":
                        self.entradas[1].append(funcion)
                    else:
                        self.salidas.append(funcion)

            if seccion == "[Rules]":
                patron = (
                    r"(\d+)\s+(\d+),\s*(\d+)"
                    r"\s+\(([\d.]+)\)\s*:\s*(\d+)"
                )
                coincidencia = re.match(patron, linea)

                if coincidencia:
                    e, de, salida, peso, conexion = (
                        coincidencia.groups()
                    )
                    self.reglas.append((
                        int(e) - 1,
                        int(de) - 1,
                        int(salida) - 1,
                        float(peso),
                        int(conexion)
                    ))

        esperados = {
            "Type": "mamdani",
            "AndMethod": "min",
            "ImpMethod": "min",
            "AggMethod": "max",
            "DefuzzMethod": "centroid"
        }

        for clave, esperado in esperados.items():
            if self.metodos.get(clave, "").lower() != esperado:
                raise ValueError(
                    f"Metodo no compatible: {clave}"
                )

        if (
            len(self.entradas[0]) != 5
            or len(self.entradas[1]) != 3
            or len(self.salidas) != 5
            or len(self.reglas) != 15
        ):
            raise ValueError("Estructura FIS inesperada")

        if any(r[4] != 1 for r in self.reglas):
            raise ValueError("Se esperaba conexion AND")

    @staticmethod
    def pertenencia(x, funcion):
        _, tipo, p = funcion

        if tipo == "trimf":
            a, b, c = p

            if x < a or x > c:
                return 0.0
            if x == b:
                return 1.0
            if x < b:
                return (x - a) / (b - a)
            if x > b:
                return (c - x) / (c - b)
            return 0.0

        if tipo == "trapmf":
            a, b, c, d = p

            if x < a or x > d:
                return 0.0
            if b <= x <= c:
                return 1.0
            if x < b:
                return (x - a) / (b - a)
            if x > c:
                return (d - x) / (d - c)
            return 0.0

        raise ValueError("Funcion no reconocida")

    @staticmethod
    def saturar(x, minimo, maximo):
        return max(minimo, min(x, maximo))

    def calcular(self, error, variacion):
        error = self.saturar(float(error), -0.30, 0.30)
        variacion = self.saturar(float(variacion), -0.15, 0.15)

        grados_e = [
            self.pertenencia(error, mf)
            for mf in self.entradas[0]
        ]

        grados_de = [
            self.pertenencia(variacion, mf)
            for mf in self.entradas[1]
        ]

        activaciones = []

        for e, de, salida, peso, conexion in self.reglas:
            fuerza = min(grados_e[e], grados_de[de]) * peso
            activaciones.append((salida, fuerza))

        # Integracion numerica para el centroide.
        # 2401 puntos en el intervalo [-1.2, 1.2].
        n = 2401
        paso = 2.4 / (n - 1)

        numerador = 0.0
        denominador = 0.0

        for i in range(n):
            omega = -1.2 + i * paso
            agregado = 0.0

            for indice, fuerza in activaciones:
                grado = self.pertenencia(
                    omega, self.salidas[indice]
                )
                agregado = max(
                    agregado, min(fuerza, grado)
                )

            # Regla trapezoidal de integracion
            peso = 0.5 if i in (0, n - 1) else 1.0
            numerador += peso * omega * agregado
            denominador += peso * agregado

        if denominador <= 0:
            raise ValueError("No se activo ninguna regla difusa")

        return numerador / denominador


if __name__ == "__main__":
    motor = MotorDifuso()

    print("MOTOR DIFUSO MAMDANI")
    print("Archivo:", motor.ruta_fis)
    print("Reglas cargadas:", len(motor.reglas))
    print("-" * 55)

    pruebas = [
        (0.00, 0.00),
        (-0.25, -0.10),
        (-0.10, 0.00),
        (0.10, 0.00),
        (0.25, 0.10)
    ]

    for error, variacion in pruebas:
        omega = motor.calcular(error, variacion)

        print(
            f"Error={error:+.3f} | "
            f"Variacion={variacion:+.3f} | "
            f"Omega={omega:+.6f} rad/s"
        )
