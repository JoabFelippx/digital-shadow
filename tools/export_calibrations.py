"""Atualiza as câmeras do JSON a partir dos NPZ locais; preserva os polígonos.

Uso: uv run python tools/export_calibrations.py --output /tmp/world3d-scene.json
O destino é obrigatório para evitar sobrescrever os assets importados sem querer.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def export_cameras(calibration_dir):
    cameras = []
    for path in sorted(calibration_dir.glob("calib_rt*.npz")):
        identifier = int(path.stem.removeprefix("calib_rt"))
        with np.load(path, allow_pickle=False) as data:
            rt = data["rt"]
            homogeneous = np.eye(4)
            homogeneous[: rt.shape[0], : rt.shape[1]] = rt
            inverse = np.linalg.inv(homogeneous)
            size = (
                {"width": int(data["width"]), "height": int(data["height"])}
                if "width" in data
                else None
            )
            roi_size = {"width": int(data["w"]), "height": int(data["h"])} if "w" in data else None
            cameras.append(
                {
                    "id": identifier,
                    "position": inverse[:3, 3].tolist(),
                    "forward": rt[2, :3].tolist(),
                    "world_to_camera": rt.tolist(),
                    "camera_to_world": inverse.tolist(),
                    "intrinsics": {
                        "raw": data["K"].tolist(),
                        "undistorted": data["nK"].tolist(),
                        "distortion": data["dist"].flatten().tolist(),
                        "roi_xywh": data["roi"].tolist(),
                        "image_size": size,
                        "roi_size": roi_size,
                    },
                    "map_only": identifier in (7, 8, 9),
                    "source": path.name,
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                }
            )
    return cameras


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    scene = json.loads((ROOT / "static/world3d-scene.json").read_text())
    scene["cameras"] = export_cameras(ROOT / "data/calibrations")
    args.output.write_text(json.dumps(scene, ensure_ascii=False, indent=2) + "\n")
    print(f"Exportadas {len(scene['cameras'])} câmeras para {args.output}")


if __name__ == "__main__":
    main()
