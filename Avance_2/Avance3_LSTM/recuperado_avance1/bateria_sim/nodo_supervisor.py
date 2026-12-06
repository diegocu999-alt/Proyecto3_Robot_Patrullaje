
import heapq
import math

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import BatteryState

class SupervisorNode(Node):

    def __init__(self):
        super().__init__('nodo_supervisor')

        # Coordenadas del circuito industrial en Gazebo
        self.puntos = {
            'BASE': (1.0, 0.4),
            'CP1': (1.0, 0.8),
            'CP2': (4.0, 0.8),
            'CP3': (4.5, 2.5),
            'CP4': (4.0, 4.2),
            'CP5': (2.5, 4.5),
            'CP6': (1.0, 4.2),
        }

        # Orden de patrullaje
        self.patrulla = [
            'CP1', 'CP2', 'CP3',
            'CP4', 'CP5', 'CP6'
        ]

        # Conexiones permitidas por los pasillos
        # No se permiten atajos por el bloque central
        self.vecinos = {
            'BASE': ['CP1'],
            'CP1': ['BASE', 'CP2', 'CP6'],
            'CP2': ['CP1', 'CP3'],
            'CP3': ['CP2', 'CP4'],
            'CP4': ['CP3', 'CP5'],
            'CP5': ['CP4', 'CP6'],
            'CP6': ['CP5', 'CP1'],
        }

        # Estado de la mision
        self.indice = 0
        self.inicio_tramo = 'BASE'
        self.ruta_retorno = []
        self.en_retorno = False
        self.mision_finalizada = False

        # Estado del robot
        self.soc = None
        self.x = None
        self.y = None
        self.yaw = None

        self.ultima_bateria = None
        self.ultima_odom = None

        # Publicador de velocidad
        self.pub_cmd = self.create_publisher(
            Twist, '/cmd_vel', 10
        )

        # Suscripciones
        self.create_subscription(
            BatteryState,
            '/battery_state',
            self.cb_bateria,
            10
        )

        self.create_subscription(
            Odometry,
            '/odom',
            self.cb_odom,
            10
        )

        # Control a 10 Hz
        self.create_timer(0.1, self.control_loop)

        self.get_logger().info(
            'Supervisor iniciado: 6 puntos de control '
            'y retorno por el perimetro.'
        )

    def ahora(self):
        return self.get_clock().now().nanoseconds / 1e9

    # Recibir estado de bateria
    def cb_bateria(self, msg):
        if math.isfinite(msg.percentage):
            self.soc = msg.percentage
            self.ultima_bateria = self.ahora()

    # Recibir posicion y orientacion del robot
    def cb_odom(self, msg):

        p = msg.pose.pose.position
        q = msg.pose.pose.orientation

        if not (
            math.isfinite(p.x)
            and math.isfinite(p.y)
        ):
            return

        self.x = p.x
        self.y = p.y

        # Conversion de cuaternion a angulo yaw
        self.yaw = math.atan2(
            2.0 * (q.w * q.z + q.x * q.y),
            1.0 - 2.0 * (q.y ** 2 + q.z ** 2)
        )

        self.ultima_odom = self.ahora()

    # Distancia entre puntos del circuito
    def distancia(self, a, b):

        ax, ay = self.puntos[a]
        bx, by = self.puntos[b]

        return math.hypot(bx - ax, by - ay)

    # Buscar el camino mas corto a la base
    # utilizando las conexiones del circuito
    def camino_mas_corto(self, origen, destino):

        pendientes = [(0.0, origen, [origen])]
        visitados = set()

        while pendientes:

            costo, nodo, camino = heapq.heappop(
                pendientes
            )

            if nodo in visitados:
                continue

            if nodo == destino:
                return camino, costo

            visitados.add(nodo)

            for vecino in self.vecinos[nodo]:

                if vecino not in visitados:

                    nuevo_costo = (
                        costo + self.distancia(nodo, vecino)
                    )

                    heapq.heappush(
                        pendientes,
                        (
                            nuevo_costo,
                            vecino,
                            camino + [vecino]
                        )
                    )

        raise RuntimeError(
            'No existe ruta de retorno a la base'
        )

    # Activar retorno por los pasillos
    def preparar_retorno(self):

        destino_tramo = self.patrulla[self.indice]
        alternativas = []

        # El robot puede regresar por cualquiera de
        # los extremos del tramo que esta recorriendo
        extremos = {
            self.inicio_tramo,
            destino_tramo
        }

        for extremo in extremos:

            ruta, largo_ruta = self.camino_mas_corto(
                extremo, 'BASE'
            )

            ex, ey = self.puntos[extremo]

            distancia_actual = math.hypot(
                ex - self.x,
                ey - self.y
            )

            costo_total = (
                distancia_actual + largo_ruta
            )

            alternativas.append(
                (costo_total, ruta)
            )

        _, self.ruta_retorno = min(
            alternativas,
            key=lambda elemento: elemento[0]
        )

        self.en_retorno = True

        self.get_logger().warn(
            f'SoC {self.soc * 100:.1f}%: '
            'activando retorno a la base. Ruta: '
            + ' -> '.join(self.ruta_retorno)
        )

    # Control principal del supervisor
    def control_loop(self):

        cmd = Twist()

        # Mantener el robot detenido al finalizar
        if self.mision_finalizada:
            self.pub_cmd.publish(cmd)
            return

        # No mover el robot sin datos recientes
        tiempo = self.ahora()

        if (
            self.soc is None
            or self.x is None
            or self.yaw is None
            or self.ultima_bateria is None
            or self.ultima_odom is None
            or tiempo - self.ultima_bateria > 3.0
            or tiempo - self.ultima_odom > 3.0
        ):
            self.pub_cmd.publish(cmd)
            return

        # Regla fija de retorno: SoC inferior al 30%
        if self.soc < 0.30 and not self.en_retorno:
            self.preparar_retorno()

        # Seleccionar objetivo
        if self.en_retorno:
            meta = self.ruta_retorno[0]
        else:
            meta = self.patrulla[self.indice]

        meta_x, meta_y = self.puntos[meta]

        error_x = meta_x - self.x
        error_y = meta_y - self.y

        distancia_meta = math.hypot(
            error_x, error_y
        )

        # Verificar llegada al punto
        if distancia_meta < 0.18:

            if self.en_retorno:

                self.ruta_retorno.pop(0)

                if not self.ruta_retorno:

                    self.mision_finalizada = True

                    self.get_logger().info(
                        'Base alcanzada. Robot detenido.'
                    )

                    self.pub_cmd.publish(Twist())
                    return

                meta = self.ruta_retorno[0]

            else:

                self.get_logger().info(
                    f'{meta} alcanzado.'
                )

                self.inicio_tramo = meta

                self.indice = (
                    self.indice + 1
                ) % len(self.patrulla)

                meta = self.patrulla[self.indice]

            # Actualizar distancia al siguiente punto
            meta_x, meta_y = self.puntos[meta]

            error_x = meta_x - self.x
            error_y = meta_y - self.y

            distancia_meta = math.hypot(
                error_x, error_y
            )

        # Calcular direccion hacia la meta
        angulo_meta = math.atan2(
            error_y, error_x
        )

        # Error angular relativo a la orientacion
        # actual del robot
        error_angular = math.atan2(
            math.sin(angulo_meta - self.yaw),
            math.cos(angulo_meta - self.yaw)
        )

        # Control proporcional angular
        cmd.angular.z = max(
            -1.0,
            min(1.0, 2.0 * error_angular)
        )

        # Primero orientar el robot;
        # despues permitir avance lineal
        if abs(error_angular) < 0.30:

            cmd.linear.x = min(
                0.15,
                0.6 * distancia_meta
            )

        else:
            cmd.linear.x = 0.0

        # Publicar velocidades
        self.pub_cmd.publish(cmd)

def main(args=None):

    rclpy.init(args=args)

    node = SupervisorNode()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:

        # Detener el robot al finalizar
        node.pub_cmd.publish(Twist())

        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
