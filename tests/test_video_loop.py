import unittest
from unittest.mock import patch

import cv2
import numpy as np

from src.video_file_source import VideoFileSource
from src.p4 import P4


class CapturaSimulada:
    def __init__(self):
        self.frames = [
            np.full((2, 3, 3), i, dtype=np.uint8)
            for i in range(3)
        ]
        self.pos = 0
        self.reinicios = 0

    def isOpened(self):
        return True

    def get(self, propriedade):
        valores = {
            cv2.CAP_PROP_FRAME_WIDTH: 3,
            cv2.CAP_PROP_FRAME_HEIGHT: 2,
            cv2.CAP_PROP_FPS: 30,
        }
        return valores.get(propriedade, 0)

    def read(self):
        if self.pos >= len(self.frames):
            return False, None

        frame = self.frames[self.pos]
        self.pos += 1
        return True, frame

    def set(self, propriedade, valor):
        if propriedade != cv2.CAP_PROP_POS_FRAMES or valor != 0:
            return False

        self.pos = 0
        self.reinicios += 1
        return True

    def release(self):
        pass


class TestVideoLoop(unittest.TestCase):
    def test_loop_continuo(self):
        captura = CapturaSimulada()
        frames = []
        sessoes = []

        with patch(
            "src.video_file_source.cv2.VideoCapture",
            return_value=captura
        ), patch("src.video_file_source.time.sleep"):

            fonte = VideoFileSource("teste.mp4")
            p4 = P4(fonte, "file_teste", fps=30)

            try:
                p4.run(
                    consumer=lambda frame, meta: frames.append(
                        (frame.frame_index, frame.data[0], meta.session_id)
                    ),
                    frame_limit=8,
                    on_session_started=sessoes.append
                )
            finally:
                p4.release()

        self.assertEqual(
            [f[0] for f in frames],
            list(range(8))
        )

        self.assertEqual(
            [f[1] for f in frames],
            [0, 1, 2, 0, 1, 2, 0, 1]
        )

        self.assertEqual(captura.reinicios, 2)
        self.assertEqual(len(sessoes), 1)
        self.assertEqual(len({f[2] for f in frames}), 1)
        self.assertEqual(
            p4.metrics.frames_perdidos_estimados, 0
        )


if __name__ == "__main__":
    unittest.main()
