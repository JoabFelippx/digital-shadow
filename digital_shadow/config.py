"""Configuração do servidor; credenciais são recebidas por variáveis de ambiente."""

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    broker_uri: str = ""
    initial_topics: tuple[str, ...] = ("Teste.Ponto3D.World3D",)
    points_ttl: float = 3.0
    client_ttl: float = 30.0
    root: Path = ROOT

    @classmethod
    def from_env(cls):
        topics = os.getenv("TOPICOS", os.getenv("TOPICO", "Teste.Ponto3D.World3D"))
        return cls(
            broker_uri=os.getenv("BROKER_URI") or os.getenv("IS_URI", ""),
            initial_topics=tuple(t.strip() for t in topics.split(",") if t.strip()),
            points_ttl=float(os.getenv("POINTS_TTL", "3")),
            client_ttl=float(os.getenv("CLIENT_TTL", "30")),
        )
