# AVANCE 3 - COMPARACION LSTM VS MLP

Evaluacion sobre el mismo conjunto de prueba.

| Metrica | LSTM | MLP |
|---|---:|---:|
| MAE (s) | 4.069 | 4.834 |
| RMSE (s) | 6.053 | 7.339 |
| MAE respecto a duracion media (%) | 0.863 | 1.025 |
| Epocas ejecutadas | 20 | 30 |
| Mejor epoca | 11 | 30 |

Reduccion del MAE con LSTM: 15.83 %.
Reduccion del RMSE con LSTM: 17.52 %.

Conclusion:
La LSTM obtuvo menor error de prediccion que la MLP
en el mismo conjunto de prueba.

Limitacion:
En las 10 misiones de Gazebo ambas estrategias
cubrieron los seis puntos y regresaron a la base.
No se demostro mayor cobertura por utilizar LSTM.

Fuente:
resultados/comparacion_lstm_mlp.json
