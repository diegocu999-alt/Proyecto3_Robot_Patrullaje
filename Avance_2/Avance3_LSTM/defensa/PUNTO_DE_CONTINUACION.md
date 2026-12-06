# PROYECTO 3 - AVANCE 3
## Punto de continuacion - 28 noviembre 2026

FASE 1 - ARQUITECTURA
- Arquitecturas MLP y LSTM creadas.
- Dataset sintetico de 200 misiones.
- Ventanas de 30 muestras y 5 variables.

FASE 2 - ENTRENAMIENTO
- Modelos entrenados y guardados.
- LSTM test: MAE 4.069 s, RMSE 6.053 s.
- MLP test: MAE 4.834 s, RMSE 7.339 s.
- Graficas y evaluaciones guardadas.

FASE 3 - COMPROBADO
- bateria_sim publica /battery_state a 1 Hz.
- predictor_autonomia publica /autonomia_restante.
- supervisor_inteligente funciona como nodo ROS 2.
- Pruebas de logica de retorno aprobadas.
- Seis puntos de control visitados en Gazebo.
- MISION INDUSTRIAL COMPLETA:
  BASE -> CP1 -> CP2 -> CP3 -> CP4 -> CP5 -> CP6 -> BASE.
- Ultimo registro: BASE VISITADO, error aproximado 0.030 m.
- Seguridad frontal conservada en 0.35 m.
- Radio de visita de CP: 0.18 m.
- Mundo original del Avance 1 sin cambios.

EVIDENCIAS PRINCIPALES
- resultados/mision_industrial_completa.txt
- resultados/prueba_cp1_cp2.txt
- resultados/prueba_cp3_cp4.txt
- resultados/prueba_cp5_cp6.txt
- resultados/prueba_retorno_base.txt
- resultados/estacionamiento_final_corregido.txt
- resultados/verificacion_autonomia_ros2.txt
- resultados/verificacion_bateria_ros2.txt

MUY IMPORTANTE
La mision completa utilizo navegacion provisional
por coordenadas. Todavia no se ha demostrado
una mision integrada con control Mamdani y
retorno automatico basado en SoC o LSTM.

PROXIMA ETAPA
1. Integrar /orden_retorno con el controlador de navegacion.
2. Ejecutar mision con retorno fijo SoC < 30%.
3. Ejecutar mision con retorno predictivo LSTM.
4. Verificar rutas de regreso y criterio de estacionamiento.
5. Realizar 5 misiones por estrategia bajo condiciones iguales.
6. Registrar puntos visitados, SoC final y descargas completas.
7. Preparar tablas, graficas, informe IEEE y video de defensa.

NO BORRAR:
- modelos/
- datos/
- procesados/
- resultados/
- graficas/
- codigo/
- mundos/
- configuracion/
