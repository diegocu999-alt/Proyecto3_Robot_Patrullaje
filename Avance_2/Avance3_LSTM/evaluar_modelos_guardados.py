"""Evaluacion reproducible de los checkpoints, sin entrenamiento ni ROS.
Copiar este archivo a la raiz de Avance3_LSTM y ejecutar con .venv activo.
"""
from pathlib import Path
import csv
import json
import sys
import numpy as np
import torch

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / 'codigo'))
from arquitectura_lstm import PredictorAutonomiaLSTM
from arquitectura_mlp import PredictorAutonomiaMLP

torch.set_num_threads(2)
meta = json.loads((BASE / 'procesados/preprocesamiento.json').read_text())
with (BASE / 'datos/resumen_misiones.csv').open(newline='') as f:
    misiones = {int(r['mision_id']): r for r in csv.DictReader(f)}
ventana, paso = meta['tam_ventana'], meta['paso_ventana']
salida = BASE / 'resultados/ANALISIS_FINAL'
salida.mkdir(parents=True, exist_ok=True)
filas = []
for nombre, clase in [('MLP', PredictorAutonomiaMLP), ('LSTM', PredictorAutonomiaLSTM)]:
    ck = torch.load(BASE / 'modelos' / f'{nombre.lower()}_final.pt', map_location='cpu', weights_only=True)
    modelo = clase()
    modelo.load_state_dict(ck['state_dict'])
    modelo.eval()
    print(f'\n{nombre} | parametros: {sum(p.numel() for p in modelo.parameters())} | mejor epoca: {ck["mejor_epoca"]}')
    print(modelo)
    for conjunto in ('val', 'test'):
        with np.load(BASE / 'procesados' / f'{conjunto}.npz') as d:
            X, y = d['X'].astype(np.float32), d['y'].astype(np.float64).reshape(-1)
        # El preprocesador original agrupa por mision en orden ascendente.
        duraciones = []
        for mid in sorted(meta['misiones_' + conjunto]):
            m = misiones[mid]
            n = (int(m['registros']) - ventana) // paso + 1
            if n > 0:
                duraciones.extend([float(m['duracion_s'])] * n)
        duraciones = np.asarray(duraciones, dtype=np.float64)
        assert len(duraciones) == len(y) and (duraciones > 0).all()
        # Verifica la alineacion: el tiempo restante cae 10 s por ventana
        # dentro de cada mision en el conjunto generado a 1 Hz.
        pos = 0
        for mid in sorted(meta['misiones_' + conjunto]):
            m = misiones[mid]
            n = max(0, (int(m['registros']) - ventana) // paso + 1)
            if n:
                esperado = float(m['duracion_s']) - ventana - paso * np.arange(n)
                assert np.allclose(y[pos:pos+n], esperado, atol=1.01), (conjunto, mid)
            pos += n
        if nombre == 'MLP':
            X = X[:, -1, :]
        with torch.inference_mode():
            pred = np.concatenate([modelo(torch.from_numpy(np.ascontiguousarray(X[i:i+512]))).numpy().reshape(-1) for i in range(0, len(X), 512)])
        pred = (pred * float(ck['std_y']) + float(ck['media_y'])).astype(np.float64)
        err = pred - y
        err_pct = 100 * err / duraciones
        fila = {'modelo': nombre, 'conjunto': conjunto, 'misiones': len(meta['misiones_'+conjunto]), 'ventanas': len(y), 'MAE_s': np.mean(np.abs(err)), 'RMSE_s': np.sqrt(np.mean(err**2)), 'MAE_pct_duracion_mision': np.mean(np.abs(err_pct)), 'RMSE_pct_duracion_mision': np.sqrt(np.mean(err_pct**2))}
        filas.append(fila)
        print(f'{conjunto:4s} | {len(y)} ventanas | MAE={fila["MAE_s"]:.4f} s ({fila["MAE_pct_duracion_mision"]:.4f} %) | RMSE={fila["RMSE_s"]:.4f} s ({fila["RMSE_pct_duracion_mision"]:.4f} %)')
with (salida / 'evaluacion_modelos_guardados.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(filas[0]))
    w.writeheader()
    w.writerows(filas)
print('\nPorcentajes: error de cada ventana dividido por la duracion completa de su propia mision; agregacion sobre todas las ventanas.')
print('CSV:', salida / 'evaluacion_modelos_guardados.csv')
