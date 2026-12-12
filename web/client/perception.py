"""Marcadores, esferas e conexões: geometrias agrupadas, cores por tópico."""

from pyscript.ffi import to_js
from pyscript.js_modules import THREE

# IDs do skeleton-links.js do is-viewer; não são índices nem IDs de pessoas.
SKELETON_LINKS = (
    (17, 15),
    (15, 13),
    (18, 16),
    (16, 14),
    (13, 14),
    (7, 13),
    (8, 14),
    (7, 8),
    (7, 9),
    (9, 11),
    (8, 10),
    (10, 12),
    (3, 4),
    (2, 3),
    (2, 4),
    (3, 5),
    (4, 6),
)


def attribute(values):
    return THREE.Float32BufferAttribute.new(to_js(values), 3)


def color_components(colors):
    converted = {value: THREE.Color.new(value) for value in set(colors)}
    result = []
    for value in colors:
        color = converted[value]
        result.extend([color.r, color.g, color.b])
    return result


def update_geometry(obj, positions, colors):
    geometry = obj.geometry
    position = geometry.getAttribute("position")
    count = len(positions) // 3
    if not position or position.count < count:
        capacity = max(count, int(position.count) * 2 if position else 64)
        geometry.setAttribute("position", attribute([0.0] * (capacity * 3)))
        geometry.setAttribute("color", attribute([0.0] * (capacity * 3)))
        position = geometry.getAttribute("position")
        position.setUsage(THREE.DynamicDrawUsage)
        geometry.getAttribute("color").setUsage(THREE.DynamicDrawUsage)
    if count:
        position.array.set(to_js(positions))
        position.needsUpdate = True
        color = geometry.getAttribute("color")
        color.array.set(to_js(color_components(colors)))
        color.needsUpdate = True
    geometry.setDrawRange(0, count)


class PerceptionLayer:
    def __init__(self, scene, colors):
        self.scene, self.colors = scene, colors
        self.sources = []
        self.mode = "esferas"
        self.show_links = True
        self.points = THREE.Points.new(
            THREE.BufferGeometry.new(),
            THREE.PointsMaterial.new(
                to_js(
                    {
                        "color": "#ffffff",
                        "vertexColors": True,
                        "size": 7,
                        "sizeAttenuation": False,
                    }
                )
            ),
        )
        self.links = THREE.LineSegments.new(
            THREE.BufferGeometry.new(),
            THREE.LineBasicMaterial.new(to_js({"color": "#ffffff", "vertexColors": True})),
        )
        self.points.visible = self.links.visible = False
        # Os buffers têm capacidade excedente e coordenadas atualizadas em movimento.
        self.points.frustumCulled = self.links.frustumCulled = False
        scene.add(self.points, self.links)
        self.sphere_geometry = THREE.SphereGeometry.new(0.05, 12, 8)
        self.sphere_material = THREE.MeshStandardMaterial.new(to_js({"color": "#ffffff"}))
        self.spheres = None
        self.capacity = 0
        self.previous_colors = ()
        self.point_count = 0

    def update(self, sources):
        if sources == self.sources:
            return
        self.sources = sources
        positions, colors, segments, segment_colors = [], [], [], []
        for source in sources:
            color = self.colors.get(source["topico"])
            for point in source["pontos"]:
                positions.append(point)
                colors.append(color)
            for obj in source.get("objetos", []):
                joints = {int(j["id"]): j["position"] for j in obj["keypoints"]}
                for start, end in SKELETON_LINKS:
                    if start in joints and end in joints:
                        segments.extend(joints[start])
                        segments.extend(joints[end])
                        segment_colors.extend([color, color])
        self.point_count = len(positions)
        self.points.visible = False
        if self.spheres is not None:
            self.spheres.visible = False
        if self.mode == "pontos":
            update_geometry(self.points, [v for p in positions for v in p], colors)
            self.points.visible = bool(positions)
        else:
            self.update_spheres(positions, colors)
        update_geometry(self.links, segments, segment_colors)
        self.links.visible = self.show_links and bool(segments)

    def update_spheres(self, positions, colors):
        count = len(positions)
        if count > self.capacity:
            capacity = max(count, self.capacity * 2)
            replacement = THREE.InstancedMesh.new(
                self.sphere_geometry, self.sphere_material, capacity
            )
            replacement.instanceMatrix.setUsage(THREE.DynamicDrawUsage)
            replacement.frustumCulled = False
            if self.spheres is not None:
                self.scene.remove(self.spheres)
                self.spheres.dispose()
            self.spheres, self.capacity = replacement, capacity
            self.previous_colors = ()
            self.scene.add(replacement)
        if self.spheres is None:
            return
        self.spheres.count, self.spheres.visible = count, count > 0
        if not count:
            return
        changed_colors = tuple(colors) != self.previous_colors
        # Enviar o lote de matrizes reduz as chamadas Python/JavaScript por junta.
        matrices = []
        for x, y, z in positions:
            matrices.extend((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1))
        self.spheres.instanceMatrix.array.set(to_js(matrices))
        self.spheres.instanceMatrix.needsUpdate = True
        if changed_colors:
            if not self.spheres.instanceColor:
                self.spheres.setColorAt(0, THREE.Color.new(colors[0]))
            self.spheres.instanceColor.array.set(to_js(color_components(colors)))
            self.spheres.instanceColor.needsUpdate = True
            self.previous_colors = tuple(colors)

    def redraw(self):
        sources = self.sources
        self.sources = None
        self.update(sources)
