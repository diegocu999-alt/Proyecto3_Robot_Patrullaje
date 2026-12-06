# Avance 3 - Resultados neuronales

## Comparacion de modelos, conjunto de prueba
- MLP: MAE 4.834 s, RMSE 7.339 s.
- LSTM: MAE 4.069 s, RMSE 6.053 s.
- Datos: 200 misiones sinteticas.
- Division: 140 entrenamiento, 30 validacion, 30 prueba.

## Tres misiones de prueba
- Mision 45: MAE 6.054 s, RMSE 8.939 s.
- Mision 185: MAE 4.191 s, RMSE 6.485 s.
- Mision 35: MAE 2.943 s, RMSE 3.863 s.

## Error por tramo
- Inicio: MAE 5.642 s, RMSE 8.050 s.
- Mitad: MAE 3.589 s, RMSE 5.607 s.
- Final: MAE 3.102 s, RMSE 3.994 s.

## Interpretacion
En estas pruebas sinteticas, la LSTM obtuvo menor
MAE y RMSE que la MLP de referencia.
El error fue mayor al inicio de la descarga.

## Pendiente
Integrar predictor ROS 2, supervisor inteligente y
evaluacion de 5 misiones por estrategia en Gazebo.
