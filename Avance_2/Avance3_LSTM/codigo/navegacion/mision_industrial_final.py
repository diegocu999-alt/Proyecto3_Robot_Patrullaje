#!/usr/bin/env python3

import math
import time
import sys
from pathlib import Path
from collections import deque

FASE2 = (
    Path(__file__).resolve().parents[3]
    / "Fase2_implementacion" / "codigo"
)
sys.path.insert(0, str(FASE2))
from motor_difuso_skfuzzy import MotorDifusoSkfuzzy
from supervisor_seguridad import SupervisorSeguridad

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan, BatteryState
from std_msgs.msg import String


class PruebaCP1CP2(Node):

    def __init__(self):
        super().__init__("mision_industrial_automatica")
        self.declare_parameter("velocidad_mision", 0.10)
        self.velocidad_mision = float(self.get_parameter("velocidad_mision").value)
        if not 0.10 <= self.velocidad_mision <= 0.20:
            raise ValueError("velocidad_mision debe estar entre 0.10 y 0.20 m/s")

        # Coordenadas originales del Avance 1.
        # Los puntos intermedios permiten circular
        # por el centro del pasillo sur.
        self.ruta = [
            ("CP1", 1.0, 0.8, 0.18),
            ("PASILLO_SUR_1", 1.0, 0.5, 0.10),
            ("PASILLO_SUR_2", 4.0, 0.5, 0.10),
            ("CP2", 4.0, 0.8, 0.18),
            ("PASILLO_ESTE_ENTRADA", 4.5, 0.6, 0.12),
            ("CP3", 4.5, 2.5, 0.18),
            ("PASILLO_ESTE_NORTE", 4.5, 4.5, 0.12),
            ("CP4", 4.0, 4.2, 0.18),
            ("PASILLO_NORTE_ENTRADA", 4.5, 4.5, 0.12),
            ("CP5", 2.5, 4.5, 0.18),
            ("PASILLO_NORTE_OESTE", 1.0, 4.5, 0.12),
            ("CP6", 1.0, 4.2, 0.18),
            ("PASILLO_OESTE_NORTE", 0.5, 4.5, 0.12),
            ("PASILLO_OESTE_SUR", 0.5, 0.5, 0.12),
            ("BASE", 1.0, 0.4, 0.03),
        ]

        self.indice = 0
        self.x = None
        self.y = None
        self.yaw = None
        self.frente = None

        self.ultimo_odom = None
        self.ultimo_scan = None

        # Mamdani: pared exterior a la derecha.
        self.motor_mamdani = MotorDifusoSkfuzzy()
        self.supervisor_frontal = SupervisorSeguridad()
        self.signo_pared = 1.0
        self.historial_derecha = deque(maxlen=3)
        self.error_derecha_anterior = None
        self.omega_mamdani = None
        self.distancia_derecha = None
        self.ultimo_mamdani = 0.0

        self.inicio = time.monotonic()
        self.ultimo_log = 0.0
        self.terminado = False

        self.pub = self.create_publisher(
            Twist, "/cmd_vel", 10
        )

        self.create_subscription(
            Odometry,
            "/odom",
            self.cb_odom,
            10
        )

        self.create_subscription(
            LaserScan,
            "/scan",
            self.cb_scan,
            qos_profile_sensor_data
        )

        self.regresando = False
        self.cp_esperando = None
        self.respuesta_cp = None
        self.inicio_espera_cp = 0.0
        self.ultima_solicitud_cp = 0.0
        self.pub_cp = self.create_publisher(String, "/punto_control_visitado", 10)
        self.create_subscription(String, "/decision_cp", self.cb_decision_cp, 10)

        self.soc_actual = None
        self.ultimo_bateria = None
        self.create_subscription(BatteryState, "/battery_state", self.cb_bateria, qos_profile_sensor_data)

        self.create_timer(0.1, self.controlar)

        self.get_logger().info(
            "MISION INDUSTRIAL COMPLETA INICIADA"
        )

    def cb_odom(self, msg):
        p = msg.pose.pose.position
        q = msg.pose.pose.orientation

        self.x = float(p.x)
        self.y = float(p.y)

        self.yaw = math.atan2(
            2 * (q.w*q.z + q.x*q.y),
            1 - 2 * (q.y*q.y + q.z*q.z)
        )

        self.ultimo_odom = time.monotonic()

    def cb_scan(self, msg):
        lecturas = []

        for i, distancia in enumerate(msg.ranges):
            angulo = msg.angle_min + i * msg.angle_increment

            angulo = math.atan2(
                math.sin(angulo),
                math.cos(angulo)
            )

            if (
                abs(angulo) <= math.radians(15)
                and math.isfinite(distancia)
                and msg.range_min <= distancia <= msg.range_max
            ):
                lecturas.append(float(distancia))

        self.frente = min(lecturas) if lecturas else None

        # Sector derecho: 12.5 grados alrededor de -90.
        derecha = []
        for i, valor in enumerate(msg.ranges):
            ang = msg.angle_min + i * msg.angle_increment
            diferencia = math.atan2(
                math.sin(ang + self.signo_pared * math.pi / 2),
                math.cos(ang + self.signo_pared * math.pi / 2)
            )

            if (
                abs(diferencia) <= math.radians(12.5)
                and math.isfinite(valor)
                and msg.range_min <= valor <= msg.range_max
                and valor <= 1.2
            ):
                derecha.append(float(valor))

        if derecha:
            self.historial_derecha.append(min(derecha))

            if len(self.historial_derecha) == 3:
                d = sum(self.historial_derecha) / 3.0
                error = max(-0.30, min(0.30, d - 0.30))

                if self.error_derecha_anterior is None:
                    variacion = 0.0
                else:
                    variacion = max(
                        -0.15,
                        min(
                            0.15,
                            (error - self.error_derecha_anterior) / 0.1
                        )
                    )

                self.error_derecha_anterior = error
                self.distancia_derecha = d
                self.omega_mamdani = self.signo_pared * self.motor_mamdani.calcular(
                    error, variacion
                )
                self.ultimo_mamdani = time.monotonic()
        else:
            self.historial_derecha.clear()
            self.error_derecha_anterior = None
            self.omega_mamdani = None
        self.ultimo_scan = time.monotonic()

    def cb_decision_cp(self, msg):
        partes = msg.data.split("|")
        if (len(partes) == 2 and partes[0] == self.cp_esperando
                and partes[1] in ("CONTINUAR", "REGRESAR")):
            self.respuesta_cp = partes[1]

    def solicitar_decision_cp(self, ahora):
        mensaje = String()
        mensaje.data = self.cp_esperando
        self.pub_cp.publish(mensaje)
        self.ultima_solicitud_cp = ahora

    def preparar_regreso(self, punto):
        import csv
        from pathlib import Path

        archivo = (
            Path(__file__).resolve().parents[2]
            / "resultados/verificacion_astar.csv"
        )

        with archivo.open() as f:
            filas = list(csv.DictReader(f))

        rutas = {
            fila["punto"]: fila["ruta"].split(" -> ")
            for fila in filas
        }

        catalogo = {
            elemento[0]: elemento
            for elemento in self.ruta
        }

        if punto not in rutas:
            raise ValueError(f"Sin ruta A* para {punto}")

        nombres = rutas[punto][1:]

        if not nombres or nombres[-1] != "BASE":
            raise ValueError("Ruta A* sin destino BASE")

        sentido = next(fila["sentido"] for fila in filas if fila["punto"] == punto)
        if sentido not in ("REGRESAR", "CONTINUAR"):
            raise ValueError(f"Sentido A* invalido: {sentido}")
        self.signo_pared = -1.0 if sentido == "REGRESAR" else 1.0
        self.historial_derecha.clear()
        self.error_derecha_anterior = None
        self.distancia_derecha = None
        self.omega_mamdani = None
        self.ultimo_mamdani = 0.0
        lado = "IZQUIERDA" if self.signo_pared < 0 else "DERECHA"
        self.get_logger().info(f"MODO MAMDANI: {lado} | sentido={sentido}")

        self.ruta = [catalogo[n] for n in nombres]
        self.indice = 0
        self.regresando = True

        self.get_logger().warn(
            f"RETORNO A* DESDE {punto} | "
            f"RUTA={' -> '.join(nombres)}"
        )

    def cb_bateria(self, msg):
        soc = float(msg.percentage)
        if math.isfinite(soc) and 0.0 <= soc <= 1.0:
            self.soc_actual = soc
            self.ultimo_bateria = time.monotonic()

    def detener(self):
        self.pub.publish(Twist())

    def controlar(self):
        if self.terminado:
            return
        if self.soc_actual is None or self.ultimo_bateria is None or time.monotonic() - self.ultimo_bateria > 3.0:
            self.detener()
            return
        if self.soc_actual <= 0.100001:
            self.detener()
            self.terminado = True
            self.get_logger().error("MISION FALLIDA | BATERIA AGOTADA | SoC <= 10% | base_alcanzada=False")
            return

        if self.terminado:
            return

        ahora = time.monotonic()

        if self.cp_esperando is not None:
            self.detener()
            if self.respuesta_cp is not None:
                punto = self.cp_esperando
                respuesta = self.respuesta_cp
                self.cp_esperando = None
                self.respuesta_cp = None
                self.get_logger().info(f"DECISION CP RECIBIDA | {punto} | {respuesta}")
                if respuesta == "REGRESAR":
                    self.preparar_regreso(punto)
                else:
                    self.indice += 1
            elif ahora - self.inicio_espera_cp >= 45.0:
                self.terminado = True
                self.get_logger().error(f"MISION ABORTADA: sin decision para {self.cp_esperando}")
            elif ahora - self.ultima_solicitud_cp >= 0.5:
                self.solicitar_decision_cp(ahora)
            return

        if ahora - self.inicio > 900:
            self.detener()
            self.terminado = True
            self.get_logger().error(
                "PRUEBA NO COMPLETADA: TIEMPO MAXIMO"
            )
            return

        # No mover si falta odometria o LiDAR reciente.
        if (
            self.x is None
            or self.y is None
            or self.yaw is None
            or self.frente is None
            or self.ultimo_odom is None
            or self.ultimo_scan is None
            or ahora - self.ultimo_odom > 2.0
            or ahora - self.ultimo_scan > 2.0
        ):
            self.detener()

            if ahora - self.ultimo_log > 4:
                self.get_logger().warn(
                    "ESPERANDO SENSORES VALIDOS"
                )
                self.ultimo_log = ahora

            return

        nombre, meta_x, meta_y, tolerancia = (
            self.ruta[self.indice]
        )

        dx = meta_x - self.x
        dy = meta_y - self.y
        distancia = math.hypot(dx, dy)

        if distancia < tolerancia:
            self.detener()


            self.get_logger().info(
                f"{nombre} VISITADO | "
                f"x={self.x:.3f} | y={self.y:.3f} | "
                f"error={distancia:.3f} m"
            )

            if nombre.startswith("CP") and not self.regresando:
                self.cp_esperando = nombre
                self.respuesta_cp = None
                self.inicio_espera_cp = ahora
                self.solicitar_decision_cp(ahora)
                return

            self.indice += 1

            if self.indice >= len(self.ruta):
                self.terminado = True

                self.get_logger().info(
                    f"MISION FINALIZADA | retorno_anticipado={self.regresando} | base_alcanzada=True"
                )
            return

        angulo_meta = math.atan2(dy, dx)

        error_angular = math.atan2(
            math.sin(angulo_meta - self.yaw),
            math.cos(angulo_meta - self.yaw)
        )

        comando = Twist()

        comando.angular.z = max(
            -0.5,
            min(0.5, 1.5 * error_angular)
        )

        # SEGURIDAD FRONTAL PRIORITARIA.
        # Activacion < 0.35 m; liberacion > 0.50 m.
        if self.supervisor_frontal.actualizar(self.frente):
            comando.linear.x = 0.0
            comando.angular.z = 1.20 * self.signo_pared
            self.pub.publish(comando)
            if ahora - self.ultimo_log > 3:
                self.get_logger().warn(
                    f"EMERGENCIA FRONTAL | "
                    f"distancia={self.frente:.3f} m | "
                    f"omega={comando.angular.z:+.2f} rad/s"
                )
                self.ultimo_log = ahora
            return

        # Girar primero, avanzar despues.
        if abs(error_angular) > 0.20:
            comando.linear.x = 0.0

        elif self.frente < 0.35:
            # Mantener la seguridad frontal.
            comando.linear.x = 0.0

            if ahora - self.ultimo_log > 3:
                self.get_logger().warn(
                    f"SEGURIDAD FRONTAL: {self.frente:.3f} m "
                    f"| objetivo={nombre}"
                )
                self.ultimo_log = ahora

        else:
            comando.linear.x = min(
                self.velocidad_mision,
                0.4 * distancia
            )

        # Correccion difusa SOLO durante avance recto.
        # La seguridad frontal y los giros mantienen prioridad.
        if (
            nombre.startswith("PASILLO")
            and comando.linear.x > 0.0
            and abs(error_angular) < 0.12
            and self.frente is not None
            and self.frente >= 0.50
            and self.omega_mamdani is not None
            and ahora - self.ultimo_mamdani < 0.50
        ):
            correccion = max(
                -0.10,
                min(0.10, 0.25 * self.omega_mamdani)
            )

            comando.angular.z = max(
                -0.5,
                min(0.5, comando.angular.z + correccion)
            )

            if ahora - self.ultimo_log > 5:
                self.get_logger().info(
                    f"MAMDANI ACTIVO | "
                    f"pared={self.distancia_derecha:.3f} m | "
                    f"correccion={correccion:.3f} rad/s"
                )

        self.pub.publish(comando)

        if ahora - self.ultimo_log > 5:
            self.get_logger().info(
                f"OBJETIVO={nombre} | "
                f"distancia={distancia:.3f} m | "
                f"frente={self.frente:.3f} m"
            )
            self.ultimo_log = ahora


def main():
    rclpy.init()
    nodo = PruebaCP1CP2()

    try:
        while rclpy.ok() and not nodo.terminado:
            rclpy.spin_once(nodo, timeout_sec=0.1)

    except KeyboardInterrupt:
        pass

    finally:
        # Garantizar parada del robot.
        for _ in range(5):
            nodo.detener()
            rclpy.spin_once(nodo, timeout_sec=0.05)

        nodo.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
