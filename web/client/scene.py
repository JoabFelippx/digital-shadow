"""Cena, navegação e câmera virtual. Calibração não altera coordenadas do mundo."""

import math

from pyscript import window
from pyscript.ffi import create_proxy, to_js
from pyscript.js_modules import THREE, controles

from client.calibration import CameraCalibration


class SceneView:
    def __init__(self, container):
        self.container = container
        self.scene = THREE.Scene.new()
        self.scene.background = THREE.Color.new("#e8edf2")
        self.camera = THREE.PerspectiveCamera.new(55, 1, 0.05, 1000)
        self.camera.up.set(0, 0, 1)
        self.camera.position.set(10, -12, 9)
        self.renderer = THREE.WebGLRenderer.new(to_js({"antialias": True}))
        self.renderer.setPixelRatio(min(window.devicePixelRatio or 1, 2))
        self.renderer.outputColorSpace = THREE.SRGBColorSpace
        self.renderer.toneMapping = THREE.ACESFilmicToneMapping
        self.renderer.setClearColor("#141e2d")
        container.prepend(self.renderer.domElement)
        self.controls = controles.OrbitControls.new(self.camera, self.renderer.domElement)
        self.controls.target.set(0, 0, 1)
        self.controls.enableDamping = True
        self.controls.minDistance = 0.8
        self.controls.maxDistance = 500
        self.controls.mouseButtons = to_js(
            {
                "LEFT": THREE.MOUSE.ROTATE,
                "MIDDLE": THREE.MOUSE.PAN,
                "RIGHT": THREE.MOUSE.PAN,
            }
        )
        self.controls.update()
        self.scene.add(THREE.HemisphereLight.new("#ffffff", "#9ca3af", 2.4))
        sunlight = THREE.DirectionalLight.new("#ffffff", 2.2)
        sunlight.position.set(7, -6, 12)
        self.scene.add(sunlight)
        self.axes = THREE.Group.new()
        grid = THREE.GridHelper.new(10, 10, "#a3afbc", "#d4dce5")
        grid.rotation.x = math.pi / 2
        grid.position.z = -0.01
        self.axes.add(grid, THREE.AxesHelper.new(2))
        self.scene.add(self.axes)
        self.calibrated = None
        self.saved_view = None
        self.after_render = None
        self.callbacks = []

    def set_camera(self, data=None):
        if data is not None:
            if self.calibrated is None:
                self.saved_view = (
                    self.camera.position.clone(),
                    self.controls.target.clone(),
                    self.camera.near,
                    self.camera.far,
                )
            self.calibrated = CameraCalibration(data)
            self.controls.enabled = False
            self.apply_calibration()
        else:
            self.calibrated = None
            self.controls.enabled = True
            self.camera.up.set(0, 0, 1)
            if self.saved_view:
                position, target, near, far = self.saved_view
                self.camera.position.copy(position)
                self.controls.target.copy(target)
                self.camera.near, self.camera.far = near, far
                self.saved_view = None
            self.resize()
            self.controls.update()

    def apply_calibration(self):
        calibration = self.calibrated
        self.camera.position.set(*calibration.position)
        basis = THREE.Matrix4.new().makeBasis(
            THREE.Vector3.new(*calibration.right),
            THREE.Vector3.new(*calibration.up),
            THREE.Vector3.new(*[-v for v in calibration.forward]),
        )
        self.camera.quaternion.setFromRotationMatrix(basis)
        self.camera.near, self.camera.far = 0.05, 1000
        k, size, near = calibration.intrinsics, calibration.size, self.camera.near
        width, height = size["width"], size["height"]
        self.camera.projectionMatrix.makePerspective(
            -k[0][2] * near / k[0][0],
            (width - k[0][2]) * near / k[0][0],
            k[1][2] * near / k[1][1],
            -(height - k[1][2]) * near / k[1][1],
            near,
            self.camera.far,
        )
        self.camera.projectionMatrix.elements[4] = -2 * k[0][1] / width
        self.camera.projectionMatrixInverse.copy(self.camera.projectionMatrix).invert()
        self.camera.updateMatrixWorld()

    def resize(self, *args):
        width, height = max(1, self.container.clientWidth), max(1, self.container.clientHeight)
        self.renderer.setSize(width, height)
        self.camera.aspect = width / height
        self.camera.updateProjectionMatrix()
        if self.calibrated:
            self.apply_calibration()

    def fit(self, groups):
        if self.calibrated:
            self.set_camera()
        bounds = THREE.Box3.new()
        for group in groups:
            if group.visible and group.children.length:
                bounds.expandByObject(group)
        if bounds.isEmpty():
            bounds.expandByPoint(THREE.Vector3.new(-5, -5, 0))
            bounds.expandByPoint(THREE.Vector3.new(5, 5, 3))
        center = bounds.getCenter(THREE.Vector3.new())
        radius = max(bounds.getSize(THREE.Vector3.new()).length() / 2, 3)
        self.controls.target.copy(center)
        self.camera.position.copy(center).add(
            THREE.Vector3.new(radius * 1.5, -radius * 1.7, radius)
        )
        self.camera.near, self.camera.far = max(radius / 1000, 0.01), max(radius * 30, 100)
        self.camera.updateProjectionMatrix()
        self.controls.update()

    def screen_position(self, point):
        projected = point.clone().project(self.camera)
        if projected.z < -1 or projected.z > 1 or abs(projected.x) > 1 or abs(projected.y) > 1:
            return None
        width, height = self.container.clientWidth, self.container.clientHeight
        viewport = (
            self.calibrated.viewport(width, height)
            if self.calibrated
            else {
                "x": 0,
                "y": 0,
                "width": width,
                "height": height,
            }
        )
        return (
            viewport["x"] + (projected.x + 1) * viewport["width"] / 2,
            viewport["y"] + (1 - projected.y) * viewport["height"] / 2,
        )

    def draw(self, *args):
        if not self.calibrated:
            self.controls.update()
        width, height = self.container.clientWidth, self.container.clientHeight
        self.renderer.setViewport(0, 0, width, height)
        self.renderer.clear()
        if self.calibrated:
            v = self.calibrated.viewport(width, height)
            self.renderer.setViewport(v["x"], v["y"], v["width"], v["height"])
        self.renderer.autoClear = False
        self.renderer.render(self.scene, self.camera)
        if self.after_render:
            self.after_render()

    def start(self):
        resize = create_proxy(self.resize)
        draw = create_proxy(self.draw)
        self.callbacks.extend([resize, draw])
        self.observer = window.ResizeObserver.new(resize)
        self.observer.observe(self.container)
        self.resize()
        self.renderer.setAnimationLoop(draw)
