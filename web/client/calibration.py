"""Matemática da perspectiva calibrada, independente de Three.js.

rt transforma mundo em câmera. Os eixos de tela são R[0], -R[1], e a
orientação de observação é R[2]. nK corresponde à imagem sem distorção.
"""


class CameraCalibration:
    def __init__(self, data):
        self.id = data["id"]
        self.position = data["position"]
        self.intrinsics = data["intrinsics"]["undistorted"]
        self.size = data["intrinsics"].get("image_size") or {"width": 1280, "height": 720}
        rotation = data["world_to_camera"]
        self.right = rotation[0][:3]
        self.up = [-v for v in rotation[1][:3]]
        self.forward = rotation[2][:3]

    def viewport(self, width, height):
        scale = min(width / self.size["width"], height / self.size["height"])
        w, h = self.size["width"] * scale, self.size["height"] * scale
        return {"x": (width - w) / 2, "y": (height - h) / 2, "width": w, "height": h}

    def project(self, point, width, height):
        relative = [v - self.position[i] for i, v in enumerate(point)]

        def dot(axis):
            return sum(a * b for a, b in zip(axis, relative))

        depth = dot(self.forward)
        if depth <= 0.05:
            return None
        x, y = dot(self.right) / depth, -dot(self.up) / depth
        k, viewport = self.intrinsics, self.viewport(width, height)
        sx = viewport["width"] / self.size["width"]
        return (
            viewport["x"] + sx * (k[0][0] * x + k[0][1] * y + k[0][2]),
            viewport["y"] + sx * (k[1][1] * y + k[1][2]),
        )
