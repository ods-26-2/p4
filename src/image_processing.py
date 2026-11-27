"""Processamento visual de frames RAW10 das câmeras IMX."""

import cv2
import numpy as np


def raw10_to_bgr8(data: bytes, width: int, height: int) -> np.ndarray:
    """
    Converte RAW10 Bayer RGGB armazenado em T_R16 para BGR8.

    Esta conversão é destinada à visualização.
    Não modifica os dados RAW originais do P4.
    """
    tamanho_esperado = width * height * 2

    if width <= 0 or height <= 0:
        raise ValueError("Dimensões inválidas")

    if len(data) != tamanho_esperado:
        raise ValueError(
            f"Tamanho RAW inválido: {len(data)} bytes. "
            f"Esperado: {tamanho_esperado}"
        )

    # RAW10 na Jetson Orin: 10 bits úteis nos bits superiores.
    raw16 = np.frombuffer(data, dtype="<u2").reshape(height, width)
    raw10 = (raw16 >> 6).astype(np.float32)

    # Remoção aproximada do nível de preto.
    linear = np.maximum(raw10 - 64.0, 0.0)

    # Conversão para 16 bits preservando precisão no demosaicing.
    mosaico16 = np.clip(
        linear * (65535.0 / 959.0),
        0,
        65535
    ).astype(np.uint16)

    # Reconstrução dos canais de cor.
    bgr16 = cv2.cvtColor(
        mosaico16,
        cv2.COLOR_BayerRGGB2BGR
    )

    bgr = bgr16.astype(np.float32) / 65535.0

    # Balanço de branco automático aproximado.
    brilho = bgr.mean(axis=2)

    mascara = (
        (brilho > 0.03) &
        (bgr.max(axis=2) < 0.85)
    )

    if np.count_nonzero(mascara) > 1000:
        medias = bgr[mascara].mean(axis=0)

        ganhos = np.clip(
            medias[1] / np.maximum(medias, 0.001),
            0.4,
            3.0
        )

        bgr *= ganhos

    # Gamma para visualização em monitores convencionais.
    bgr = np.power(
        np.clip(bgr, 0.0, 1.0),
        1.0 / 2.2
    )

    return np.round(bgr * 255.0).astype(np.uint8)
