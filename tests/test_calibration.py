import json
from pathlib import Path

import numpy as np
import pytest
from client.calibration import CameraCalibration

from tools.export_calibrations import export_cameras
from tools.verify_assets import verify

ROOT = Path(__file__).resolve().parents[1]
CAMERAS = json.loads((ROOT / "static/world3d-scene.json").read_text())["cameras"]


def test_imported_assets_intact():
    assert verify() == 16


def test_json_matches_original_npz():
    exported = export_cameras(ROOT / "data/calibrations")
    assert [c["id"] for c in exported] == [1, 2, 3, 4, 7, 8, 9]
    for actual, expected in zip(exported, CAMERAS):
        for field in ["position", "forward", "world_to_camera", "camera_to_world"]:
            np.testing.assert_allclose(actual[field], expected[field], atol=1e-12)
        assert actual["intrinsics"] == expected["intrinsics"]


@pytest.mark.parametrize("data", CAMERAS, ids=lambda c: str(c["id"]))
def test_projection_matches_opencv_matrix_convention(data):
    calibration = CameraCalibration(data)
    # Escolhe um ponto à frente e fora do centro óptico.
    relative = (
        np.array(calibration.forward) * 4
        + np.array(calibration.right) * 0.7
        + np.array(calibration.up) * 0.2
    )
    point = np.array(calibration.position) + relative
    rt = np.array(data["world_to_camera"])[:3, :]
    pixel = np.array(calibration.intrinsics) @ (rt @ np.append(point, 1))
    pixel = pixel[:2] / pixel[2]
    viewport = calibration.viewport(1000, 900)
    expected = pixel * viewport["width"] / calibration.size["width"] + [
        viewport["x"],
        viewport["y"],
    ]
    np.testing.assert_allclose(calibration.project(point, 1000, 900), expected, atol=1e-8)
    assert calibration.project(np.array(calibration.position) - relative, 1000, 900) is None
