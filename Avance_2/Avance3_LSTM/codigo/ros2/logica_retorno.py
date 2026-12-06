import math


def decidir_retorno(
    modo,
    en_punto_control,
    soc,
    autonomia_s,
    distancia_base_m,
    velocidad_m_s
):
    """Decide el retorno solamente en puntos de control."""

    if not en_punto_control:
        return False

    if modo == "fijo":
        return (
            math.isfinite(soc)
            and soc < 0.30
        )

    if modo == "lstm":
        if autonomia_s is None:
            return False

        valores = [
            autonomia_s,
            distancia_base_m,
            velocidad_m_s
        ]

        if not all(math.isfinite(v) for v in valores):
            return False

        if distancia_base_m < 0 or velocidad_m_s <= 0:
            return False

        tiempo_retorno = distancia_base_m / velocidad_m_s

        return autonomia_s <= 1.2 * tiempo_retorno

    raise ValueError(f"Modo desconocido: {modo}")
