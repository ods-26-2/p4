import unittest

import numpy as np

from src.image_processing import raw10_to_bgr8


class TestImageProcessing(unittest.TestCase):

    def criar_raw(self, valor, largura=8, altura=8):
        dados = np.full(
            (altura, largura),
            valor << 6,
            dtype="<u2"
        )
        return dados.tobytes()

    def test_imagem_escura(self):
        dados = self.criar_raw(64)
        imagem = raw10_to_bgr8(dados, 8, 8)

        self.assertEqual(imagem.shape, (8, 8, 3))
        self.assertEqual(imagem.dtype, np.uint8)
        self.assertEqual(int(imagem.max()), 0)

    def test_imagem_iluminada(self):
        dados = self.criar_raw(512)
        imagem = raw10_to_bgr8(dados, 8, 8)

        self.assertGreater(float(imagem.mean()), 0)

    def test_tamanho_invalido(self):
        with self.assertRaises(ValueError):
            raw10_to_bgr8(b"\x00" * 10, 8, 8)

    def test_dimensoes_invalidas(self):
        with self.assertRaises(ValueError):
            raw10_to_bgr8(b"", 0, 8)


if __name__ == "__main__":
    unittest.main()
