# VERIFICACION TECNICA - AVANCE 3

## Resultados confirmados
- 5 misiones con umbral fijo.
- 5 misiones con LSTM.
- 6 puntos visitados por mision.
- 10 regresos exitosos a la base.
- 0 retornos anticipados.
- Modelos LSTM y MLP entrenados y evaluados.
- LSTM: MAE 4.069 s, RMSE 6.053 s.
- MLP: MAE 4.834 s, RMSE 7.339 s.
- Mejora LSTM: 15.83 % MAE y 17.52 % RMSE.
- Graficas y metricas por tramos guardadas.

## Integracion
- Predictor LSTM y supervisor ROS2 verificados.
- Formula de retorno: 1.2 * d_base / velocidad.
- Tabla retorno.yaml encontrada.
- Navegacion industrial mediante coordenadas.
- Control Mamdani evaluado previamente por separado.

## Limitaciones
- No se demostro mayor cobertura con LSTM.
- No hubo retornos anticipados durante las diez misiones.
- Las condiciones iniciales no fueron perfectamente identicas.
- Repeticion fija 1 sin todas las metricas comparables.
- No se localizo la evidencia original de calculo A*.
- Optimalidad de las rutas no verificada.
- Las diez misiones usaron velocidad configurada de 0.08 m/s.

## Pendiente de entrega
- Informe IEEE de 8 paginas.
- Repositorio final y tag.
- Video de maximo 3 minutos.
- Preparacion de defensa oral.
