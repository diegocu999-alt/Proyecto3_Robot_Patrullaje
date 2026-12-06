#!/usr/bin/env python3

import math
import csv
import time
from pathlib import Path

import yaml
import rclpy

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState
from nav_msgs.msg import Odometry
from std_msgs.msg import Float32, Bool, String

from logica_retorno import decidir_retorno


BASE = Path(__file__).resolve().parents[2]


class SupervisorInteligente(Node):

    def __init__(self):
        super().__init__("supervisor_inteligente")

        self.declare_parameter("modo", "lstm")
        self.declare_parameter("velocidad_mision", 0.10)

        self.modo = self.get_parameter(
            "modo"
        ).value

        self.velocidad = float(
            self.get_parameter("velocidad_mision").value
        )

        if self.modo not in ("fijo", "lstm"):
            raise ValueError("Modo debe ser fijo o lstm")

        if self.velocidad <= 0:
            raise ValueError("Velocidad debe ser positiva")

        archivo = BASE / "configuracion/retorno.yaml"

        with open(archivo, encoding="utf-8") as f:
            tabla = yaml.safe_load(f)["retorno_tabla"]

        with (BASE / "resultados/verificacion_astar.csv").open(encoding="utf-8", newline="") as f:
            distancias_astar = {fila["punto"]: float(fila["distancia_astar_grafo_m"]) for fila in csv.DictReader(f)}

        self.puntos = {}

        for fila in tabla:
            nombre = f"CP{fila['punto_id']}"

            self.puntos[nombre] = {
                "x": float(fila["coordenadas"][0]),
                "y": float(fila["coordenadas"][1]),
                "d_base": distancias_astar[nombre]
            }

        self.soc = None
        self.autonomia = None
        self.instante_bateria = None
        self.instante_prediccion = None
        self.posicion = None

        self.punto_atendido = None
        self.en_retorno = False

        self.pub_retorno = self.create_publisher(
            Bool, "/orden_retorno", 10
        )

        self.pub_info = self.create_publisher(
            String, "/decision_retorno_info", 10
        )

        self.create_subscription(
            BatteryState,
            "/battery_state",
            self.cb_bateria,
            qos_profile_sensor_data
        )

        self.create_subscription(
            Float32,
            "/autonomia_restante",
            self.cb_autonomia,
            10
        )

        self.create_subscription(
            Odometry,
            "/odom",
            self.cb_odom,
            qos_profile_sensor_data
        )

        self.create_timer(0.5, self.evaluar)

        self.get_logger().info(
            f"SUPERVISOR INICIADO | modo={self.modo} | "
            f"velocidad={self.velocidad:.2f} m/s | "
            f"puntos={len(self.puntos)}"
        )

    def cb_bateria(self, msg):
        valor = float(msg.percentage)

        if math.isfinite(valor) and 0 <= valor <= 1:
            self.soc = valor
            self.instante_bateria = time.monotonic()

    def cb_autonomia(self, msg):
        valor = float(msg.data)

        if math.isfinite(valor) and valor >= 0:
            self.autonomia = valor
            self.instante_prediccion = time.monotonic()

    def cb_odom(self, msg):
        x = float(msg.pose.pose.position.x)
        y = float(msg.pose.pose.position.y)

        if math.isfinite(x) and math.isfinite(y):
            self.posicion = (x, y)

    def evaluar(self):
        mensaje = Bool()
        mensaje.data = self.en_retorno
        self.pub_retorno.publish(mensaje)

        if self.en_retorno or self.posicion is None:
            return

        ahora = time.monotonic()

        if (
            self.instante_bateria is None
            or ahora - self.instante_bateria > 5.0
        ):
            return

        # Encontrar el punto de control mas cercano.
        distancias = {
            nombre: math.hypot(
                self.posicion[0] - punto["x"],
                self.posicion[1] - punto["y"]
            )
            for nombre, punto in self.puntos.items()
        }

        nombre = min(distancias, key=distancias.get)
        distancia = distancias[nombre]

        # Debe alejarse antes de volver a evaluar
        # el mismo punto de control.
        if distancia > 0.45:
            self.punto_atendido = None

        if distancia >= 0.18:
            return

        if self.punto_atendido == nombre:
            return

        punto = self.puntos[nombre]

        # No usar predicciones ausentes o antiguas.
        prediccion_valida = (
            self.instante_prediccion is not None
            and ahora - self.instante_prediccion <= 5.0
        )

        if self.modo == "lstm" and not prediccion_valida:
            # Respaldo de seguridad: si ya esta por
            # debajo del 30%, solicitar retorno.
            if self.soc < 0.30:
                regresar = True
                motivo = "respaldo_soc_bajo"
            else:
                self.get_logger().warn(
                    f"{nombre}: esperando prediccion LSTM vigente",
                    throttle_duration_sec=5.0
                )
                return
        else:
            regresar = decidir_retorno(
                modo=self.modo,
                en_punto_control=True,
                soc=self.soc,
                autonomia_s=self.autonomia,
                distancia_base_m=punto["d_base"],
                velocidad_m_s=self.velocidad
            )
            motivo = self.modo

        tiempo_retorno = (
            1.2 * punto["d_base"] / self.velocidad
        )

        texto = (
            f"PUNTO={nombre} | MODO={self.modo} | "
            f"SoC={self.soc:.3f} | "
            f"AUTONOMIA={self.autonomia} | "
            f"UMBRAL_RETORNO={tiempo_retorno:.2f}s | "
            f"REGRESAR={regresar} | MOTIVO={motivo}"
        )

        self.get_logger().info(texto)

        info = String()
        info.data = texto
        self.pub_info.publish(info)

        self.punto_atendido = nombre

        if regresar:
            self.en_retorno = True

            mensaje = Bool()
            mensaje.data = True
            self.pub_retorno.publish(mensaje)

            self.get_logger().warn(
                "ORDEN DE RETORNO ACTIVADA"
            )


def main():
    rclpy.init()
    nodo = SupervisorInteligente()

    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
