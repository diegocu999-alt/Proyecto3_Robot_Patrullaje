# AVANCE 3 - DIAGNOSTICO DE ENTRENAMIENTO

## Metodologia
Se entrenaron dos modelos para estimar el tiempo restante
hasta SoC = 10 %, utilizando datos sinteticos de bateria.
La LSTM recibe ventanas de 30 x 5 variables y la MLP
utiliza las cinco variables del instante actual.

Optimizador: Adam
Tasa de aprendizaje: 0.001
Tamano de lote: 64
Funcion de perdida: MSE

## Diagnostico de MLP

- Epocas ejecutadas: 30
- Mejor epoca de validacion: 30
- MSE entrenamiento inicial: 0.222703
- MSE entrenamiento final: 0.000751
- MSE validacion inicial: 0.011372
- MSE validacion minimo: 0.000833
- MSE validacion final: 0.000833
- MAE prueba: 4.834 s
- RMSE prueba: 7.339 s

La perdida de validacion final se mantiene cercana al mejor valor. No se observa un deterioro final pronunciado con este criterio.
La MLP completo las 30 epocas programadas.

## Diagnostico de LSTM

- Epocas ejecutadas: 20
- Mejor epoca de validacion: 11
- MSE entrenamiento inicial: 0.100627
- MSE entrenamiento final: 0.002382
- MSE validacion inicial: 0.002966
- MSE validacion minimo: 0.000603
- MSE validacion final: 0.000675
- MAE prueba: 4.069 s
- RMSE prueba: 6.053 s

La perdida de validacion final supera en mas del 10 % el minimo registrado. Esto sugiere fluctuaciones o posible sobreajuste en las ultimas epocas, pero no demuestra por si solo sobreajuste.
Se aplico early stopping y se recuperaron los pesos de la mejor epoca de validacion.

## Comparacion final

- Reduccion de MAE con LSTM: 15.82 %
- Reduccion de RMSE con LSTM: 17.52 %

## Interpretacion

En este conjunto de prueba sintetico, la LSTM obtuvo
menor error de prediccion que la MLP de referencia.
El comportamiento de las curvas debe interpretarse
junto con las metricas de validacion y prueba.

Estos resultados aun no validan el predictor integrado
en ROS 2 ni el comportamiento del robot en Gazebo.

## Evidencias

- graficas/perdida_lstm.png
- graficas/perdida_mlp.png
- graficas/prediccion_mision_45.png
- graficas/prediccion_mision_185.png
- graficas/prediccion_mision_35.png
- resultados/comparacion_lstm_mlp.json
- resultados/errores_por_tramo.csv
