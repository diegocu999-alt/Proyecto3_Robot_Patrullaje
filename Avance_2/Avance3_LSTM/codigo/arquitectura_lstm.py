import torch
import torch.nn as nn


class PredictorAutonomiaLSTM(nn.Module):
    """
    LSTM para predecir la autonomía restante de batería.

    Entrada: 30 pasos temporales x 5 variables
    Variables: voltaje, corriente, velocidad, carga, SoC
    Salida: tiempo restante hasta SoC = 10%, en segundos
    """

    def __init__(self):
        super().__init__()

        self.lstm = nn.LSTM(
            input_size=5,
            hidden_size=64,
            batch_first=True
        )

        self.dropout = nn.Dropout(0.2)
        self.densa = nn.Linear(64, 32)
        self.relu = nn.ReLU()
        self.salida = nn.Linear(32, 1)

    def forward(self, x):
        secuencia, _ = self.lstm(x)

        ultimo_paso = secuencia[:, -1, :]

        x = self.dropout(ultimo_paso)
        x = self.densa(x)
        x = self.relu(x)
        x = self.salida(x)

        return x


if __name__ == "__main__":

    modelo = PredictorAutonomiaLSTM()

    entrada = torch.randn(1, 30, 5)

    modelo.eval()

    with torch.no_grad():
        prediccion = modelo(entrada)

    print("=== AVANCE 3 - ARQUITECTURA LSTM ===")
    print(modelo)
    print("Entrada:", tuple(entrada.shape))
    print("Salida:", tuple(prediccion.shape))

    parametros = sum(
        p.numel() for p in modelo.parameters()
    )

    print("Parametros entrenables:", parametros)

    assert prediccion.shape == (1, 1)

    print("ARQUITECTURA VERIFICADA CORRECTAMENTE")
    print("NOTA: La red aun no esta entrenada.")
