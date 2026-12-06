import math
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry

from controlador_curva_autonoma import ControladorIntegrado


def normalizar(angulo):
    return math.atan2(math.sin(angulo), math.cos(angulo))


class MisionCurvaAutonoma(ControladorIntegrado):

    def __init__(self):
        super().__init__()

        self.lado = "derecha"
        self.velocidad = 0.08
        self.movimiento_habilitado = False

        self.estado = "SEGUIR"
        self.terminado = False
        self.inicio_estado = time.monotonic()
        self.inicio_general = time.monotonic()
        self.sensor_fallo_desde = None

        self.x = None
        self.y = None
        self.yaw = None
        self.yaw_inicial = None
        self.ultima_odom = None

        self.contador_transicion = 0
        self.ultimo_scan_contado = 0

        self.x_giro = 2.05
        self.y_salida = -2.0
        self.yaw_objetivo = None

        self.create_subscription(
            Odometry, "/odom", self.recibir_odom, 10
        )

        self.get_logger().info(
            "MISION INICIADA: SEGUIR -> APROXIMAR -> GIRAR -> SALIR"
        )

    def recibir_odom(self, msg):
        p = msg.pose.pose.position
        q = msg.pose.pose.orientation

        self.x = p.x
        self.y = p.y

        self.yaw = math.atan2(
            2.0 * (q.w * q.z + q.x * q.y),
            1.0 - 2.0 * (q.y * q.y + q.z * q.z)
        )

        self.ultima_odom = time.monotonic()

        if self.yaw_inicial is None:
            self.yaw_inicial = self.yaw

    def cambiar_estado(self, nuevo):
        self.detener()
        self.movimiento_habilitado = False
        self.estado = nuevo
        self.inicio_estado = time.monotonic()

        self.get_logger().info(
            f"CAMBIO DE ESTADO: {nuevo} | "
            f"X={self.x:.3f} Y={self.y:.3f} "
            f"Yaw={math.degrees(self.yaw):.2f}"
        )

    def ordenar(self, velocidad, giro):
        orden = Twist()
        orden.linear.x = float(velocidad)
        orden.angular.z = float(giro)
        self.publicador.publish(orden)

    def finalizar(self, motivo):
        if self.terminado:
            return

        self.terminado = True
        self.estado = "FINALIZADO"
        self.movimiento_habilitado = False
        self.detener()

        self.get_logger().info(
            f"FIN: {motivo} | "
            f"X={self.x} Y={self.y} "
            f"Yaw={math.degrees(self.yaw) if self.yaw is not None else None}"
        )

    def controlar(self):
        if self.terminado:
            self.detener()
            return

        ahora = time.monotonic()

        # Ningun movimiento sin odometria y LiDAR recientes.
        odom_ok = (
            self.ultima_odom is not None
            and ahora - self.ultima_odom <= 0.5
            and self.yaw is not None
        )

        lidar_ok = (
            self.ultimo_scan is not None
            and ahora - self.ultimo_scan <= 0.5
            and self.frontal is not None
        )

        if not odom_ok or not lidar_ok:
            self.movimiento_habilitado = False
            self.detener()

            if self.sensor_fallo_desde is None:
                self.sensor_fallo_desde = ahora
                self.get_logger().warn(
                    f"ESPERANDO SENSORES | ESTADO={self.estado} "
                    f"ODOM={odom_ok} "
                    f"EDAD_ODOM={ahora - self.ultima_odom if self.ultima_odom is not None else -1:.2f}s "
                    f"LIDAR={lidar_ok} "
                    f"EDAD_LIDAR={ahora - self.ultimo_scan if self.ultimo_scan is not None else -1:.2f}s"
                )

            if ahora - self.sensor_fallo_desde >= 8.0:
                self.finalizar(
                    f"SENSORES NO DISPONIBLES: "
                    f"ODOM={odom_ok} LIDAR={lidar_ok}"
                )
            return

        self.sensor_fallo_desde = None

        # Proteccion frontal en todas las etapas.
        if self.frontal <= 0.35:
            self.finalizar("OBSTACULO FRONTAL: PARADA SEGURA")
            return

        # Limite total para evitar una mision interminable.
        if ahora - self.inicio_general > 140:
            self.finalizar("TIEMPO TOTAL AGOTADO")
            return

        tiempo_estado = ahora - self.inicio_estado

        if self.estado == "SEGUIR":

            if tiempo_estado > 35:
                self.finalizar("SIN TRANSICION EN 35 SEGUNDOS")
                return

            desviacion = normalizar(
                self.yaw - self.yaw_inicial
            )

            if abs(desviacion) > math.radians(15):
                self.finalizar("DESVIACION ANGULAR EXCESIVA")
                return

            if self.derecha is None:
                self.detener()
                return

            numero = getattr(self, "numero_scan", 0)

            if numero != self.ultimo_scan_contado:
                self.ultimo_scan_contado = numero

                diagonal = getattr(
                    self, "diagonal_derecha", None
                )

                transicion = (
                    diagonal is not None
                    and diagonal > 2.0
                    and self.derecha < 0.60
                    and self.frontal > 0.55
                )

                if transicion:
                    self.contador_transicion += 1
                else:
                    self.contador_transicion = 0

            if self.contador_transicion >= 3:
                self.cambiar_estado("APROXIMAR")
                return

            # Aqui permanece el controlador Mamdani original.
            self.movimiento_habilitado = True
            super().controlar()
            return

        if self.estado == "APROXIMAR":

            if tiempo_estado > 30:
                self.finalizar("APROXIMACION SIN COMPLETAR")
                return

            error_x = self.x_giro - self.x

            # Supervisar la orientacion durante la aproximacion.
            error_yaw = normalizar(
                self.yaw_inicial - self.yaw
            )

            if abs(error_yaw) > math.radians(18):
                self.finalizar("DESVIACION EN APROXIMACION")
                return

            if error_x <= 0.05:
                self.yaw_objetivo = normalizar(
                    self.yaw_inicial - math.pi / 2
                )
                self.cambiar_estado("GIRAR")
                return

            if self.frontal <= 0.55:
                self.finalizar(
                    "SIN ESPACIO FRONTAL PARA APROXIMAR"
                )
                return

            velocidad = min(
                0.08, max(0.025, 0.30 * error_x)
            )
            giro = max(
                -0.10, min(0.10, 1.5 * error_yaw)
            )

            self.ordenar(velocidad, giro)
            return

        if self.estado == "GIRAR":

            if tiempo_estado > 18:
                self.finalizar("GIRO NO COMPLETADO")
                return

            error = normalizar(
                self.yaw_objetivo - self.yaw
            )

            if abs(error) <= math.radians(4):
                self.cambiar_estado("SALIR")
                return

            # Giro sobre el lugar, sin velocidad lineal.
            giro = max(
                -0.35, min(0.35, 1.4 * error)
            )

            # Evita que el giro quede bloqueado cerca
            # del objetivo por una orden demasiado pequena.
            if abs(giro) < 0.10:
                giro = math.copysign(0.10, giro)

            self.ordenar(0.0, giro)
            return

        if self.estado == "SALIR":

            if tiempo_estado > 75:
                self.finalizar("TIEMPO DE SALIDA AGOTADO")
                return

            if self.frontal <= 0.55:
                self.finalizar("OBSTACULO DURANTE SALIDA")
                return

            if self.derecha is not None and self.derecha < 0.22:
                self.finalizar("DEMASIADO CERCA DE PARED DERECHA")
                return

            # Recuperacion: buscar gradualmente la pared derecha.
            # El muro interior esta aproximadamente en X=1.1.
            # El objetivo X=1.65 deja cerca de 0.45 m
            # entre el LiDAR y la pared, segun la geometria.
            x_objetivo = 1.55

            error_x = self.x - x_objetivo

            correccion = max(
                0.0, min(0.25, 0.65 * error_x)
            )

            yaw_deseado = normalizar(
                self.yaw_objetivo - correccion
            )

            error_yaw = normalizar(
                yaw_deseado - self.yaw
            )

            if abs(normalizar(
                self.yaw - self.yaw_objetivo
            )) > math.radians(22):
                self.finalizar("DESVIACION EXCESIVA EN SALIDA")
                return

            # Reactivar Mamdani solo cuando exista una
            # pared derecha a una distancia razonable.
            if (
                self.derecha is not None
                and 0.30 <= self.derecha <= 0.45
            ):
                self.cambiar_estado("RECUPERAR")
                return

            # No seguir indefinidamente sin pared.
            if self.y <= -4.4:
                self.finalizar(
                    "SALIDA COMPLETADA SIN RECUPERAR MAMDANI"
                )
                return

            giro = max(
                -0.12, min(0.12, 1.5 * error_yaw)
            )

            self.ordenar(0.06, giro)
            return

        if self.estado == "RECUPERAR":

            if self.frontal <= 0.55:
                self.finalizar("OBSTACULO EN RECUPERACION")
                return

            if self.derecha is None:
                self.finalizar("PARED DERECHA PERDIDA")
                return

            if self.derecha < 0.22:
                self.finalizar("DISTANCIA LATERAL PELIGROSA")
                return

            if self.derecha > 0.75:
                self.finalizar("PARED DEMASIADO LEJANA")
                return

            desviacion = normalizar(
                self.yaw - self.yaw_objetivo
            )

            if abs(desviacion) > math.radians(20):
                self.finalizar("DESVIACION EN RECUPERACION")
                return

            if tiempo_estado >= 10:
                self.finalizar(
                    "RECUPERACION MAMDANI EJECUTADA 10 SEGUNDOS"
                )
                return

            self.velocidad = 0.07
            self.movimiento_habilitado = True
            super().controlar()
            return


def main():
    rclpy.init()
    nodo = MisionCurvaAutonoma()

    try:
        while rclpy.ok() and not nodo.terminado:
            rclpy.spin_once(nodo, timeout_sec=0.1)
    except KeyboardInterrupt:
        nodo.finalizar("INTERRUMPIDO POR USUARIO")
    finally:
        nodo.detener()
        nodo.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
