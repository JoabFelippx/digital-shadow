"""Carregamento do ambiente, mapa, posições e rótulos das câmeras."""

import asyncio
import json
import math

from pyscript import document, window
from pyscript.ffi import to_js
from pyscript.js_modules import THREE, loaders


async def fetch_json(url):
    response = await window.fetch(url)
    if not response.ok:
        raise RuntimeError(f"HTTP {response.status}: {url}")
    return json.loads(await response.text())


class Environment:
    def __init__(self, view, ui):
        self.view, self.ui = view, ui
        self.lab = THREE.Group.new()
        self.map = THREE.Group.new()
        self.cameras = THREE.Group.new()
        self.walls = []
        self.labels = []
        self.camera_data = []
        self.model = None
        view.scene.add(self.lab, self.map, self.cameras)
        view.after_render = self.update_labels

    def apply_visibility(self, *args):
        self.lab.visible = self.ui.lab.checked
        self.map.visible = self.ui.map.checked
        self.cameras.visible = self.ui.cameras.checked
        self.view.axes.visible = self.ui.axes.checked
        for wall in self.walls:
            wall.visible = self.ui.walls.checked

    def fit(self, *args):
        # Câmeras externas não devem afastar a vista inicial do laboratório.
        groups = [self.lab, self.map]
        if not any(g.visible and g.children.length for g in groups):
            groups = [self.cameras]
        self.view.fit(groups)
        self.ui.camera_select.value = ""
        self.ui.show_camera(None)

    async def load(self):
        await asyncio.gather(self.load_map_and_cameras(), self.load_lab())

    async def load_map_and_cameras(self):
        try:
            data = await fetch_json("/static/world3d-scene.json")
            self.camera_data = data["cameras"]
            material = THREE.LineBasicMaterial.new(to_js({"color": "#6b8296"}))
            for polygon in data["map"]["polygons"]:
                positions = [value for x, y, z in polygon for value in (x, y, z + 0.025)]
                geometry = THREE.BufferGeometry.new()
                geometry.setAttribute(
                    "position", THREE.Float32BufferAttribute.new(to_js(positions), 3)
                )
                self.map.add(THREE.LineLoop.new(geometry, material))
            for camera in self.camera_data:
                self.add_camera(camera)
            self.ui.populate_cameras(self.camera_data)
            self.apply_visibility()
            if self.model is None:
                self.fit()
            self.ui.map_status.textContent = "Mapa e calibrações disponíveis"
        except Exception as error:
            self.ui.map_status.textContent = f"Falha ao carregar mapa: {error}"

    def add_camera(self, data):
        color = "#e18a39" if data.get("map_only") else "#087f8c"
        center = THREE.Vector3.new(*data["position"])
        tip = center.clone().addScaledVector(THREE.Vector3.new(*data["forward"]), 0.75)
        marker = THREE.Mesh.new(
            THREE.SphereGeometry.new(0.075, 12, 8),
            THREE.MeshBasicMaterial.new(to_js({"color": color, "depthTest": False})),
        )
        marker.position.copy(center)
        marker.renderOrder = 5
        geometry = THREE.BufferGeometry.new().setFromPoints(to_js([center, tip]))
        direction = THREE.Line.new(
            geometry,
            THREE.LineBasicMaterial.new(to_js({"color": color, "depthTest": False})),
        )
        direction.renderOrder = 5
        self.cameras.add(marker, direction)
        label = document.createElement("button")
        label.type, label.className = "button", "camera-label"
        label.textContent = f"C{data['id']}"
        label.setAttribute("data-camera", str(data["id"]))
        label.setAttribute("aria-label", f"Ver pela câmera {data['id']}")
        self.ui.camera_labels.appendChild(label)
        self.labels.append((label, center.clone().add(THREE.Vector3.new(0, 0, 0.2))))

    def update_labels(self):
        for label, position in self.labels:
            pixel = self.view.screen_position(position) if self.cameras.visible else None
            label.hidden = pixel is None
            if pixel is not None:
                label.style.left, label.style.top = f"{pixel[0]}px", f"{pixel[1]}px"

    async def load_lab(self):
        try:
            gltf = await loaders.GLTFLoader.new().loadAsync("/static/models/labsea.glb")
            self.model = gltf.scene
            self.model.rotation.x = math.pi / 2
            pending = [self.model]
            while pending:
                node = pending.pop()
                name = str(node.name)
                if name.startswith("Chair_") or name in ("Table_001", "Cup_001"):
                    node.visible = False
                if name.startswith(("Parede_", "Tile_", "Ceiling_")):
                    self.walls.append(node)
                pending.extend(node.children[i] for i in range(node.children.length))
            self.lab.add(self.model)
            self.apply_visibility()
            if not self.view.calibrated:
                self.fit()
            self.ui.lab_status.textContent = "Modelo do LabSEA carregado"
        except Exception as error:
            self.ui.lab_status.textContent = f"Falha ao carregar laboratório: {error}"
