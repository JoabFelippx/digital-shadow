"""Seleção de fontes por aba, preferências e consulta ao gateway HTTP."""

import asyncio
import json
import time
import uuid

from pyscript import window
from pyscript.ffi import to_js

from client import preferences


class TopicController:
    def __init__(self, ui, perception, colors):
        self.ui, self.perception, self.colors = ui, perception, colors
        self.client = uuid.uuid4().hex
        self.selected = []
        self.registered = False
        self.initialized = False
        self.revision = 0
        self.lock = asyncio.Lock()
        self.last_success = 0
        self.validity = 3.0
        ui.on(ui.form, "submit", self.add)
        ui.on(ui.topic_list, "click", self.remove)
        ui.on(ui.topic_list, "input", self.change_color)
        ui.on(ui.topic_list, "change", self.change_color)

    async def select(self, names=None, add=None, remove=None):
        async with self.lock:
            updated = list(self.selected if names is None else names)
            if add is not None:
                updated.append(add.strip())
            if remove is not None:
                updated = [n for n in updated if n != remove]
            response = await window.fetch(
                f"/topicos/{self.client}",
                to_js(
                    {
                        "method": "PUT",
                        "headers": {"Content-Type": "application/json"},
                        "body": json.dumps({"topicos": updated}),
                    }
                ),
            )
            payload = json.loads(await response.text())
            if not response.ok:
                raise RuntimeError(payload.get("detail", f"HTTP {response.status}"))
            self.selected = payload["topicos"]
            self.registered = True
            self.revision += 1
            self.perception.update(
                [s for s in self.perception.sources if s["topico"] in self.selected]
            )
            self.ui.render_topics(self.selected, self.colors)
            self.colors.persist()
            preferences.save("topicos", self.selected)

    async def prepare(self):
        if self.initialized:
            await self.select()
            return
        names = preferences.load("topicos")
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
            response = await window.fetch("/topicos")
            if not response.ok:
                raise RuntimeError("Reinicie o servidor para carregar a seleção de fontes.")
            names = json.loads(await response.text())["topicos"]
        await self.select(names)
        self.initialized = True
        self.ui.topic_input.disabled = self.ui.add_button.disabled = False

    async def change_selection(self, add=None, remove=None):
        try:
            await self.select(add=add, remove=remove)
            if add is not None and str(self.ui.topic_input.value) == add:
                self.ui.topic_input.value = ""
        except Exception as error:
            self.ui.topic_status.textContent = str(error)

    def add(self, event):
        event.preventDefault()
        asyncio.create_task(self.change_selection(add=str(self.ui.topic_input.value)))

    def remove(self, event):
        button = event.target.closest("button[data-topico]")
        if button:  # JsNull é falso; comparar com None não é suficiente.
            asyncio.create_task(
                self.change_selection(remove=str(button.getAttribute("data-topico")))
            )

    def change_color(self, event):
        element = event.target.closest("input[data-cor-topico]")
        if not element:
            return
        if self.colors.set(str(element.getAttribute("data-cor-topico")), str(element.value)):
            self.perception.redraw()

    async def run(self):
        while True:
            try:
                if not self.registered:
                    await self.prepare()
                revision = self.revision
                response = await window.fetch(
                    f"/ponto?cliente={self.client}",
                    to_js({"signal": window.AbortSignal.timeout(2000)}),
                )
                if not response.ok:
                    raise RuntimeError(f"HTTP {response.status}")
                payload = json.loads(await response.text())
                self.last_success = time.monotonic()
                self.validity = payload.get("validade", 3.0)
                if not payload.get("registrado", True):
                    self.registered = False
                    self.perception.update([])
                elif revision == self.revision:
                    sources = [s for s in payload["fontes"] if s["topico"] in self.selected]
                    self.perception.update(sources)
                    self.ui.show_data(
                        self.perception.point_count, self.selected, payload.get("erro")
                    )
            except Exception as error:
                if time.monotonic() - self.last_success >= self.validity:
                    self.perception.update([])
                self.ui.show_data(
                    self.perception.point_count,
                    self.selected,
                    "Servidor indisponível; tentando novamente.",
                )
                self.ui.topic_status.textContent = str(error)
            await asyncio.sleep(0.05 if self.registered else 1)
