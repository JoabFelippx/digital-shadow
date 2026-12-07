"""Verifica a integridade dos arquivos importados, sem acesso à rede."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify(root=ROOT):
    manifest = json.loads((root / "static/origem-assets.json").read_text())
    for asset in manifest["arquivos"]:
        data = (root / asset["arquivo"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != asset["sha256"] or len(data) != asset["bytes"]:
            raise ValueError(f"Arquivo alterado: {asset['arquivo']}")
    return len(manifest["arquivos"])


if __name__ == "__main__":
    print(f"Integridade confirmada: {verify()} arquivos.")
