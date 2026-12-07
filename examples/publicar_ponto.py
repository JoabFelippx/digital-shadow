"""Publica um ponto XYZ fixo como ObjectAnnotations, uma vez por segundo.

Execute no terminal, com as dependências do requirements.txt instaladas.
O endereço do broker pode vir de --broker-uri ou da variável BROKER_URI.
"""

import argparse
import os
import time

from is_msgs.image_pb2 import ObjectAnnotations
from is_wire.core import Channel, Message


def criar_anotacoes(x, y, z, frame_id):
    """Mesmo formato do GroundPoint-Publisher: um objeto, um keypoint mundial."""
    anotacoes = ObjectAnnotations(frame_id=frame_id)

    objeto = anotacoes.objects.add()
    objeto.id = 0  # Identificador do objeto de teste, sem rastreamento.
    objeto.score = 1.0

    ponto = objeto.keypoints.add()
    ponto.id = 0
    ponto.score = 1.0
    ponto.position.x = x
    ponto.position.y = y
    ponto.position.z = z

    return anotacoes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--broker-uri", default=os.getenv("BROKER_URI") or os.getenv("IS_URI"))
    parser.add_argument("--topico", default="Teste.Ponto3D.World3D")
    parser.add_argument("--x", type=float, default=1.0)
    parser.add_argument("--y", type=float, default=2.0)
    parser.add_argument("--z", type=float, default=1.0)
    args = parser.parse_args()
    if not args.broker_uri:
        parser.error("Informe --broker-uri ou defina a variável BROKER_URI.")

    canal = Channel(args.broker_uri)
    frame_id = 0
    try:
        while True:
            anotacoes = criar_anotacoes(args.x, args.y, args.z, frame_id)
            mensagem = Message(content=anotacoes)
            mensagem.metadata["is-schema"] = anotacoes.DESCRIPTOR.full_name
            mensagem.metadata["coordinate_frame"] = "world"
            mensagem.metadata["source"] = "publicador-ponto"
            canal.publish(mensagem, topic=args.topico)
            print(f"Publicado ({args.x}, {args.y}, {args.z}) em {args.topico}", flush=True)
            frame_id += 1
            time.sleep(1)
    except KeyboardInterrupt:
        print("Publicação encerrada.")
    finally:
        canal.close()


if __name__ == "__main__":
    main()
