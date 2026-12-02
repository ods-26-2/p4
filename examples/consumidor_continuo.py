#!/usr/bin/env python3
"""Exemplo de consumidor continuo do P4 via GStreamer/SHM."""

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    import gi
except ModuleNotFoundError as erro:
    if erro.name != "gi":
        raise
    sys.path.append("/usr/lib/python3/dist-packages")
    import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gst

from src.shm_protocol import ler_cabecalho


SOCKETS = {
    "imx519": "/tmp/p4_imx519_shm",
    "imx477": "/tmp/p4_imx477_shm",
    "video": "/tmp/p4_file_shm",
}


def processar_frame(metadata, pixels):
    """
    Ponto de integracao para outros squads.

    metadata: dicionario com informacoes do frame.
    pixels: bytes da imagem (RG10 ou BGR8).

    Substitua esta funcao pelo processamento desejado.
    """
    pass


def main():
    parser = argparse.ArgumentParser(
        description="Consumidor continuo de frames do P4"
    )

    parser.add_argument(
        "--fonte",
        choices=SOCKETS,
        required=True,
    )

    parser.add_argument(
        "--limite",
        type=int,
        default=0,
        help="Quantidade de frames; 0 = continuo"
    )

    parser.add_argument(
        "--log-cada",
        type=int,
        default=30,
        help="Intervalo entre mensagens no terminal"
    )

    args = parser.parse_args()

    if args.limite < 0 or args.log_cada <= 0:
        parser.error("Limite e intervalo de log invalidos")

    socket = SOCKETS[args.fonte]

    if not Path(socket).exists():
        parser.error(
            f"Socket nao encontrado: {socket}. "
            "Inicie o produtor P4 primeiro."
        )

    Gst.init(None)

    pipeline = Gst.parse_launch(
        f"shmsrc socket-path={socket} "
        "is-live=true do-timestamp=true "
        "! application/x-ods-frame,version=1 "
        "! appsink name=sink sync=false "
        "max-buffers=1 drop=true"
    )

    sink = pipeline.get_by_name("sink")
    bus = pipeline.get_bus()

    contador = 0
    ultimo_id = None
    ultima_sessao = None
    ultimo_recebimento = time.monotonic()

    print(f"[P4] Conectando: {socket}")
    print("[P4] Ctrl+C para encerrar")

    try:
        resultado = pipeline.set_state(Gst.State.PLAYING)

        if resultado == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError("Falha ao iniciar pipeline SHM")

        while args.limite == 0 or contador < args.limite:
            sample = sink.emit(
                "try-pull-sample", Gst.SECOND
            )

            if sample is None:
                msg = bus.timed_pop_filtered(
                    0,
                    Gst.MessageType.ERROR |
                    Gst.MessageType.EOS
                )

                if msg is not None:
                    if msg.type == Gst.MessageType.ERROR:
                        erro, detalhes = msg.parse_error()
                        raise RuntimeError(
                            f"Erro GStreamer: {erro}; {detalhes}"
                        )
                    raise RuntimeError("Fluxo SHM encerrado")

                if time.monotonic() - ultimo_recebimento > 10:
                    raise RuntimeError(
                        "Nenhum frame recebido em 10 segundos"
                    )

                continue

            ultimo_recebimento = time.monotonic()

            buffer = sample.get_buffer()
            sucesso, mapped = buffer.map(Gst.MapFlags.READ)

            if not sucesso:
                raise RuntimeError("Falha ao mapear buffer")

            try:
                pacote = bytes(mapped.data)
            finally:
                buffer.unmap(mapped)

            metadata, inicio = ler_cabecalho(pacote)
            pixels = pacote[inicio:]

            largura = metadata["width"]
            altura = metadata["height"]
            formato = metadata["format"]

            if formato == "RG10":
                esperado = largura * altura * 2
            elif formato == "BGR8":
                esperado = largura * altura * 3
            else:
                raise ValueError(
                    f"Formato nao suportado: {formato}"
                )

            if len(pixels) != esperado:
                raise ValueError(
                    "Tamanho de imagem inconsistente"
                )

            sessao = metadata["session_id"]
            frame_id = metadata["frame_id"]

            if sessao != ultima_sessao:
                print(f"[P4] Nova sessao: {sessao}")
                ultima_sessao = sessao
                ultimo_id = None

            if ultimo_id is not None:
                if frame_id > ultimo_id + 1:
                    print(
                        f"[P4] Salto de frames: "
                        f"{ultimo_id} -> {frame_id}"
                    )

            ultimo_id = frame_id

            # Aqui outro squad pode processar a imagem.
            processar_frame(metadata, pixels)

            contador += 1

            if contador == 1 or contador % args.log_cada == 0:
                print(
                    f"[P4] Recebidos={contador} | "
                    f"Frame ID={frame_id} | "
                    f"Fonte={metadata['source_id']} | "
                    f"{largura}x{altura} | "
                    f"{formato} | "
                    f"Bytes={len(pixels)}"
                )

    except KeyboardInterrupt:
        print("\n[P4] Interrompido manualmente")

    finally:
        pipeline.set_state(Gst.State.NULL)
        print(f"[P4] Total recebido: {contador}")


if __name__ == "__main__":
    main()
