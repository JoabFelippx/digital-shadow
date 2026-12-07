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


def replace_geometry(obj, positions, colors):
    geometry = THREE.BufferGeometry.new()
    geometry.setAttribute("position", attribute(positions))
    geometry.setAttribute("color", attribute(color_components(colors)))
    if positions:
        geometry.computeBoundingSphere()
    previous = obj.geometry
    obj.geometry = geometry
    previous.dispose()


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
        scene.add(self.points, self.links)
        self.sphere_geometry = THREE.SphereGeometry.new(0.05, 12, 8)
        self.sphere_material = THREE.MeshStandardMaterial.new(to_js({"color": "#ffffff"}))
        self.spheres = None
        self.capacity = 0
        self.previous_colors = ()
        self.matrix = THREE.Matrix4.new()
        self.point_count = 0

    def update(self, sources):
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
            replace_geometry(self.points, [v for p in positions for v in p], colors)
            self.points.visible = bool(positions)
        else:
            self.update_spheres(positions, colors)
        replace_geometry(self.links, segments, segment_colors)
        self.links.visible = self.show_links and bool(segments)

    def update_spheres(self, positions, colors):
        count = len(positions)
        if count > self.capacity:
            capacity = max(count, self.capacity * 2)
            replacement = THREE.InstancedMesh.new(
                self.sphere_geometry, self.sphere_material, capacity
            )
            replacement.instanceMatrix.setUsage(THREE.DynamicDrawUsage)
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
        converted = {c: THREE.Color.new(c) for c in set(colors)} if changed_colors else {}
        for i, (x, y, z) in enumerate(positions):
            self.matrix.makeTranslation(x, y, z)
            self.spheres.setMatrixAt(i, self.matrix)
            if changed_colors:
                self.spheres.setColorAt(i, converted[colors[i]])
        self.spheres.instanceMatrix.needsUpdate = True
        if changed_colors:
            self.spheres.instanceColor.needsUpdate = True
            self.previous_colors = tuple(colors)
        self.spheres.computeBoundingSphere()

    def redraw(self):
        self.update(self.sources)
