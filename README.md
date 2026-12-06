# Proyecto 3 — Robot de patrullaje industrial

**Seguimiento de pasillos y predicción de autonomía de batería**

Universidad Ecotec
Ingeniería Mecatrónica
MEC451 — Autómatas y Expertos
Grupo 3 | Avance 3 | 2026

## 1. Descripción

Sistema de patrullaje industrial desarrollado en ROS 2 Humble
y Gazebo Classic mediante un robot TurtleBot3 Burger.

El sistema integra:

- Planificación de rutas mediante A*.
- Seguimiento de paredes con lógica difusa Mamdani.
- Seguridad y detección de obstáculos.
- Modelado energético de la batería.
- Predicción de autonomía mediante una red LSTM.
- Supervisor inteligente para decisiones de retorno.
- Estacionamiento automático en la base.

El alcance de esta entrega corresponde exclusivamente
al sistema desarrollado y evaluado en simulación.

## 2. Arquitectura del sistema

![Arquitectura ROS 2](Avance_2/Avance3_LSTM/rosgraph.svg)

| Componente | Implementación |
|---|---|
| Navegación | A* y Mamdani |
| Control difuso | 15 reglas |
| Seguridad | Supervisión frontal |
| Batería | Modelo energético simulado |
| Predicción | LSTM de 64 unidades |
| Referencia neuronal | MLP |
| Supervisor | Umbral fijo y retorno predictivo |

## 3. Organización del repositorio

| Carpeta | Contenido |
|---|---|
| [Fase2_implementacion](Avance_2/Fase2_implementacion/) | Controlador difuso y validación MATLAB-Python |
| [Fase3_evaluacion](Avance_2/Fase3_evaluacion/) | Evaluación del controlador difuso |
| [Avance3_LSTM](Avance_2/Avance3_LSTM/) | Integración neuronal y evaluación final |
| [Código](Avance_2/Avance3_LSTM/codigo/) | Programas de navegación, predicción y supervisión |
| [Datos](Avance_2/Avance3_LSTM/datos/) | Dataset sintético original |
| [Procesados](Avance_2/Avance3_LSTM/procesados/) | Entrenamiento, validación y prueba |
| [Modelos](Avance_2/Avance3_LSTM/modelos/) | Redes neuronales entrenadas |
| [Mundos](Avance_2/Avance3_LSTM/mundos/) | Entorno industrial Gazebo |
| [Resultados](Avance_2/Avance3_LSTM/resultados/) | Evidencias experimentales |

## 4. Dataset y entrenamiento neuronal

- 200 misiones sintéticas.
- 191850 registros.
- Entrenamiento: 140 misiones.
- Validación: 30 misiones.
- Prueba: 30 misiones.
- Ventanas de 30 muestras.
- Cinco variables de entrada.
- Normalización ajustada con datos de entrenamiento.

Variables: voltaje, corriente, velocidad, carga y SoC.

La salida neuronal representa el tiempo restante
de autonomía en segundos.

| Modelo | Parámetros | MAE (s) | RMSE (s) |
|---|---:|---:|---:|
| MLP | 225 | 4.8338 | 7.3389 |
| LSTM | 20289 | 4.0689 | 6.0530 |

| Modelo | MAE (%) | RMSE (%) |
|---|---:|---:|
| MLP | 0.5007 | 0.7610 |
| LSTM | 0.4201 | 0.6245 |

Los errores porcentuales se normalizan respecto
a la duración completa de cada misión.

[Evaluación de modelos guardados](Avance_2/Avance3_LSTM/resultados/ANALISIS_FINAL/evaluacion_modelos_guardados.csv)

![Entrenamiento LSTM](Avance_2/Avance3_LSTM/graficas/perdida_lstm.png)

![Entrenamiento MLP](Avance_2/Avance3_LSTM/graficas/perdida_mlp.png)

## 5. Evaluación experimental principal

Condiciones experimentales:

- Seis puntos de control.
- SoC inicial configurado: 45%.
- SoC mínimo operativo: 10%.
- Capacidad simulada: 200 mAh.
- Carga adicional: 0.25 kg.
- Velocidad nominal: 0.10 m/s.
- Umbral fijo de retorno: 30%.
- Factor de seguridad LSTM: 1.20.
- Cinco repeticiones por estrategia.

| Indicador | Umbral fijo | LSTM |
|---|---:|---:|
| CP activos | 24/30 | 30/30 |
| Cobertura activa | 80% | 100% |
| Cobertura física | 93.33% | 100% |
| SoC final promedio | 17.400% | 17.256% |
| Duración promedio (s) | 269.98 | 270.18 |
| Capacidad consumida (mAh) | 55.200 | 55.488 |
| Retornos anticipados | 5/5 | 0/5 |
| Cortes observados | 0/5 | 0/5 |
| Llegadas a la base | 5/5 | 5/5 |

![Cobertura activa](Avance_2/Avance3_LSTM/resultados/ANALISIS_FINAL/graficas/01_cobertura_activa.png)

![SoC final](Avance_2/Avance3_LSTM/resultados/ANALISIS_FINAL/graficas/03_soc_final.png)

La estrategia predictiva incrementó la cobertura activa
en 20 puntos porcentuales, manteniendo un consumo
promedio comparable al de la estrategia fija.

## 6. Campaña audiovisual complementaria

Se realizaron diez misiones adicionales para documentar
el funcionamiento del sistema.

| Indicador | Umbral fijo | LSTM |
|---|---:|---:|
| CP activos | 21/30 | 30/30 |
| CP físicos | 22/30 | 30/30 |
| Cobertura activa | 70% | 100% |
| SoC final promedio | 17.024% | 16.572% |
| Duración promedio (s) | 271.96 | 277.71 |
| Retornos anticipados | 5/5 | 0/5 |
| Cortes observados | 0/5 | 0/5 |
| Llegadas a la base | 5/5 | 5/5 |

Las campañas científica y audiovisual se mantienen
separadas para preservar la trazabilidad experimental.

## 7. Índice de evidencias

| Evidencia | Acceso |
|---|---|
| Diez misiones científicas | [EVALUACION_FINAL](Avance_2/Avance3_LSTM/resultados/EVALUACION_FINAL/) |
| Estadística científica | [ANALISIS_FINAL](Avance_2/Avance3_LSTM/resultados/ANALISIS_FINAL/) |
| Diez misiones audiovisuales | [EVIDENCIA_VIDEO](Avance_2/Avance3_LSTM/resultados/EVIDENCIA_VIDEO/) |
| Estadística audiovisual | [ANALISIS_VIDEO](Avance_2/Avance3_LSTM/resultados/ANALISIS_VIDEO/) |
| Incidencias científicas | [INCIDENCIAS](Avance_2/Avance3_LSTM/resultados/INCIDENCIAS/) |
| Incidencias audiovisuales | [INCIDENCIAS_VIDEO](Avance_2/Avance3_LSTM/resultados/INCIDENCIAS_VIDEO/) |
| Gráficas científicas | [Gráficas](Avance_2/Avance3_LSTM/resultados/ANALISIS_FINAL/graficas/) |
| Validación neuronal | [Validación](Avance_2/Avance3_LSTM/resultados/graficas_validacion/) |
| Rutas A* | [Verificación A*](Avance_2/Avance3_LSTM/resultados/verificacion_astar.csv) |
| Registros de entrenamiento | [Registros](Avance_2/Avance3_LSTM/registros/) |

Se conservan tres carpetas de incidencias científicas
y cuatro carpetas de incidencias audiovisuales.

Estas incidencias no forman parte de las veinte
misiones definitivas analizadas.

## 8. Requisitos de ejecución

- Ubuntu 22.04 LTS.
- ROS 2 Humble.
- Gazebo Classic.
- TurtleBot3 Burger.
- Python 3.10.
- PyTorch.
- NumPy.
- Pandas.
- Matplotlib.
- SciPy.
- Scikit-fuzzy.
- NetworkX.
- PyYAML.

[Inventario del entorno original](Avance_2/Avance3_LSTM/requisitos_entorno.txt)

El inventario incluye paquetes del sistema y ROS 2.
No debe instalarse íntegramente mediante pip.

Para reproducir la simulación, ubicar el proyecto en
~/Proyecto3_robot_patrullaje, debido a las rutas que utiliza
el cargador del controlador difuso.

Mantener la estructura original de Avance_2.

## 9. Evaluación de los modelos

Desde Avance_2/Avance3_LSTM, con las dependencias
instaladas y el entorno Python activo:

    python3 evaluar_modelos_guardados.py

Este programa evalúa los modelos existentes
sin repetir el entrenamiento neuronal.

## 10. Ejecución integrada

Terminal del simulador:

    source /opt/ros/humble/setup.bash
    export TURTLEBOT3_MODEL=burger
    cd ~/Proyecto3_robot_patrullaje/Avance_2/Avance3_LSTM
    ros2 launch gazebo_ros gazebo.launch.py world:=$PWD/mundos/factory_world.world

En una segunda terminal, con ROS 2 y el entorno
Python preparados:

    python3 ejecutar_mision_final.py fijo 1

    python3 ejecutar_mision_final.py lstm 1

Las repeticiones se identifican mediante números del 1 al 5.

Para las pruebas audiovisuales:

    python3 ejecutar_mision_video.py fijo 1

    python3 ejecutar_mision_video.py lstm 1

IMPORTANTE: ejecutar nuevas misiones únicamente en una
copia de reproducción y archivar previamente las carpetas
EVALUACION_FINAL o EVIDENCIA_VIDEO correspondientes.

Los ejecutores no sobrescriben las carpetas existentes.

## 11. Reproducción de resultados

Desde Avance_2/Avance3_LSTM:

    python3 analizar_resultados_finales.py

    python3 analizar_resultados_video.py

    python3 generar_graficas_finales.py

Estos programas generan tablas y gráficas a partir
de los registros experimentales conservados.

Trabajar en una copia para evitar modificar
los resultados originales de la entrega.

## 12. Limitaciones

Los datos de batería son sintéticos y los experimentos
corresponden a un entorno simulado.

Se presentan resultados descriptivos de cinco
repeticiones por estrategia y campaña.

Durante el desarrollo también ocurrieron incidencias
de ejecución, congelamientos e intentos interrumpidos,
documentados en las carpetas correspondientes.

## 13. Documentación y entrega

- Video de revisión: (https://youtu.be/r6EiXGHCVbc)
- Etiqueta de entrega: avance3.
- Repositorio:
  https://github.com/diegocu999-alt/Proyecto3_Robot_Patrullaje

## 14. Participación

El trabajo fue desarrollado conjuntamente por los
dos integrantes participantes del Grupo 3.

La autoría se identifica en el informe IEEE definitivo.
