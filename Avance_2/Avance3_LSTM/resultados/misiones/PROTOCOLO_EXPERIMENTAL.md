# Comparacion de estrategias de retorno

Escenario: factory_world.world
Robot: TurtleBot3 Burger
Base inicial: (1.0, 0.4)
Puntos de control: CP1 a CP6
Radio de visita: 0.18 m
Seguridad frontal: 0.35 m
Velocidad maxima del navegador: 0.08 m/s

ESTRATEGIA FIJA:
Retorno cuando SoC < 0.30.

ESTRATEGIA LSTM:
Retorno cuando autonomia_predicha_s <=
1.2 * distancia_A_estrella_m / velocidad_mision.

Velocidad configurada en supervisor: 0.08 m/s.

Repeticiones previstas:
5 con umbral fijo y 5 con LSTM.

Condiciones por documentar antes de las pruebas:
- SoC inicial identico.
- Carga transportada identica.
- Misma posicion y orientacion inicial.
- Una sola instancia del supervisor.
- Un solo controlador de movimiento.
- Registrar SoC final, puntos visitados y regreso.

Parametros confirmados de bateria_sim_node.py:
- SoC inicial: 1.0 (100 %)
- SoC minimo: 0.10 (10 %)
- Capacidad: 0.20 Ah
- Resistencia interna: 0.15 ohmios
- Potencia base: 4.5 W
- Reinicio: iniciar un nuevo proceso bateria_sim_node.py

En las misiones oficiales:
- No inyectar /battery_state manualmente.
- No inyectar /autonomia_restante manualmente.
- Reiniciar el nodo de bateria en cada repeticion.
- Reiniciar el robot en la misma posicion de base.
