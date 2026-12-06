#!/usr/bin/env python3

import sys
import math
import json
from pathlib import Path
from collections import deque

import numpy as np
import torch
import rclpy

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from sensor_msgs.msg import BatteryState
from geometry_msgs.msg import Twist
from std_msgs.msg import Float32


BASE = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(BASE / "codigo"))

from arquitectura_lstm import PredictorAutonomiaLSTM


class NodoPredictorAutonomia(Node):

    def __init__(self):
        super().__init__("predictor_autonomia")

        self.ventana = deque(maxlen=30)
        self.velocidad = None
        self.carga = None

        self.contador = 0

        # Normalizacion usada durante el entrenamiento
        archivo_meta = BASE / "procesados/preprocesamiento.json"

        with open(archivo_meta, encoding="utf-8") as f:
            meta = json.load(f)

        self.variables = meta["variables"]

        esperadas = [
            "voltaje_v",
            "corriente_a",
            "velocidad_m_s",
            "carga_kg",
            "soc"
        ]

        if self.variables != esperadas:
            raise ValueError(
                f"Orden de variables inesperado: {self.variables}"
            )

        self.media = np.array(
            [meta["media"][v] for v in self.variables],
            dtype=np.float32
        )

        self.desviacion = np.array(
            [meta["desviacion"][v] for v in self.variables],
            dtype=np.float32
        )

        if np.any(self.desviacion <= 0):
            raise ValueError("Normalizacion invalida")

        # Cargar modelo ya entrenado
        checkpoint = torch.load(
            BASE / "modelos/lstm_final.pt",
            map_location="cpu",
            weights_only=True
        )

        self.modelo = PredictorAutonomiaLSTM()
        self.modelo.load_state_dict(
            checkpoint["state_dict"]
        )
        self.modelo.eval()

        self.media_y = float(checkpoint["media_y"])
        self.std_y = float(checkpoint["std_y"])

        # Publicacion de autonomia en segundos
        self.publicador = self.create_publisher(
            Float32,
            "/autonomia_restante",
            10
        )

        # Entradas desde ROS 2
        self.create_subscription(
            BatteryState,
            "/battery_state",
            self.recibir_bateria,
            qos_profile_sensor_data
        )

        self.create_subscription(
            Twist,
            "/cmd_vel",
            self.recibir_velocidad,
            10
        )

        self.create_subscription(
            Float32,
            "/carga_kg",
            self.recibir_carga,
            10
        )

        self.get_logger().info(
            "PREDICTOR LSTM INICIADO"
        )

        self.get_logger().info(
            "Esperando /battery_state, /cmd_vel y /carga_kg"
        )

    def recibir_velocidad(self, msg):
        self.velocidad = abs(float(msg.linear.x))

    def recibir_carga(self, msg):
        self.carga = float(msg.data)

    def recibir_bateria(self, msg):

        if self.velocidad is None or self.carga is None:
            self.get_logger().warn(
                "Esperando velocidad y carga de mision",
                throttle_duration_sec=5.0
            )
            return

        # BatteryState.percentage utiliza SoC de 0 a 1.
        soc = float(msg.percentage)
        if soc <= 0.100001:
            self.ventana.clear()
            mensaje = Float32()
            mensaje.data = 0.0
            self.publicador.publish(mensaje)
            return

        muestra = np.array([
            float(msg.voltage),
            float(msg.current),
            self.velocidad,
            self.carga,
            soc
        ], dtype=np.float32)

        if not np.isfinite(muestra).all():
            self.get_logger().warn(
                "Lectura de bateria no valida"
            )
            return

        if not 0.0 <= soc <= 1.0:
            self.get_logger().warn(
                "SoC fuera del rango esperado 0..1"
            )
            return

        self.ventana.append(muestra)
        self.contador += 1

        if len(self.ventana) < 30:
            if self.contador % 5 == 0:
                self.get_logger().info(
                    f"VENTANA LSTM: {len(self.ventana)}/30"
                )
            return

        X = np.array(
            self.ventana,
            dtype=np.float32
        )

        X = (X - self.media) / self.desviacion

        entrada = torch.from_numpy(
            X.copy()
        ).unsqueeze(0)

        with torch.no_grad():
            salida = self.modelo(entrada)

        segundos = (
            float(salida.item()) * self.std_y
            + self.media_y
        )

        segundos = max(0.0, segundos)

        if not math.isfinite(segundos):
            self.get_logger().error(
                "Prediccion no valida"
            )
            return

        mensaje = Float32()
        mensaje.data = float(segundos)

        self.publicador.publish(mensaje)

        if self.contador % 10 == 0:
            self.get_logger().info(
                f"AUTONOMIA PREDICHA: {segundos:.2f} s"
            )


def main():
    rclpy.init()
    nodo = NodoPredictorAutonomia()

    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
