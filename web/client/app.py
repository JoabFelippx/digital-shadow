"""Ponto de composição do cliente: conecta interface, cena e fontes."""

import asyncio

from pyscript import document

from client.environment import Environment
from client.perception import PerceptionLayer
from client.preferences import TopicColors
from client.scene import SceneView
from client.topics import TopicController
from client.ui import Interface


class Application:
    def __init__(self):
        self.ui = Interface()
        self.view = SceneView(self.ui.container)
        self.colors = TopicColors()
        self.perception = PerceptionLayer(self.view.scene, self.colors)
        self.environment = Environment(self.view, self.ui)
        self.topics = TopicController(self.ui, self.perception, self.colors)
        for checkbox in [self.ui.lab, self.ui.walls, self.ui.map, self.ui.axes, self.ui.cameras]:
            self.ui.on(checkbox, "change", self.environment.apply_visibility)
        self.ui.on(self.ui.mode, "change", self.change_representation)
        self.ui.on(self.ui.links, "change", self.change_representation)
        self.ui.on(self.ui.camera_select, "change", self.select_camera)
        self.ui.on(self.ui.camera_labels, "click", self.camera_marker_clicked)
        self.ui.on(document.getElementById("enquadrar"), "click", self.environment.fit)
        self.tasks = []

    def change_representation(self, event=None):
        self.perception.mode = str(self.ui.mode.value)
        self.perception.show_links = bool(self.ui.links.checked)
        self.perception.redraw()

    def select_camera(self, event=None):
        selected = str(self.ui.camera_select.value)
        data = next((c for c in self.environment.camera_data if str(c["id"]) == selected), None)
        self.view.set_camera(data)
        self.ui.show_camera(data)

    def camera_marker_clicked(self, event):
        button = event.target.closest("button[data-camera]")
        if button:
            self.ui.camera_select.value = str(button.getAttribute("data-camera"))
            self.select_camera()

    def start(self):
        self.environment.apply_visibility()
        self.change_representation()
        self.view.start()
        self.tasks = [
            asyncio.create_task(self.environment.load()),
            asyncio.create_task(self.topics.run()),
        ]


def iniciar():
    app = Application()
    app.start()
    return app
