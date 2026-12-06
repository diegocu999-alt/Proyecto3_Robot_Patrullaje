import torch
import torch.nn as nn


class PredictorAutonomiaMLP(nn.Module):
    """
    Modelo de referencia para comparar con la LSTM.

    Entrada: 5 variables de un solo instante:
    voltaje, corriente, velocidad, carga y SoC.

    Salida: autonomia restante en segundos.
    """

    def __init__(self):
        super().__init__()

        self.red = nn.Sequential(
            nn.Linear(5, 32),
            nn.ReLU(),
            nn.Linear(32, 1)
        )

    def forward(self, x):
        return self.red(x)


if __name__ == "__main__":
    modelo = PredictorAutonomiaMLP()
    entrada = torch.randn(1, 5)

    modelo.eval()
    with torch.no_grad():
        salida = modelo(entrada)

    print("=== AVANCE 3: ARQUITECTURA MLP ===")
    print(modelo)
    print("ENTRADA:", tuple(entrada.shape))
    print("SALIDA:", tuple(salida.shape))

    parametros = sum(
        p.numel() for p in modelo.parameters()
    )

    print("PARAMETROS ENTRENABLES:", parametros)

    assert salida.shape == (1, 1)

    print("ARQUITECTURA MLP VERIFICADA CORRECTAMENTE")
    print("NOTA: La red aun no esta entrenada.")
