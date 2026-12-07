"""Elementos da página, painel recolhível e lista de fontes."""

from pyscript import document, window
from pyscript.ffi import create_proxy

from client import preferences


class Interface:
    def __init__(self):
        self.callbacks = []
        self.container = document.getElementById("cena")
        for field, identifier in {
            "mode": "representacao",
            "links": "mostrar-conexoes",
            "lab": "mostrar-laboratorio",
            "walls": "mostrar-paredes",
            "map": "mostrar-mapa",
            "axes": "mostrar-eixos",
            "cameras": "mostrar-cameras",
            "camera_select": "camera-view",
            "camera_labels": "camera-labels",
            "lab_status": "laboratorio-status",
            "map_status": "mapa-status",
            "form": "topicos-form",
            "topic_input": "novo-topico",
            "add_button": "adicionar-topico",
            "topic_list": "lista-topicos",
            "topic_status": "topicos-status",
            "data_status": "status",
            "point_count": "point-count",
            "source_count": "source-count",
            "view_name": "view-name",
            "camera_position": "camera-position",
            "camera_count": "camera-count",
            "navigation_hint": "navigation-hint",
            "sidebar": "sidebar",
            "toggle": "toggle-sidebar",
        }.items():
            setattr(self, field, document.getElementById(identifier))
        self.on(self.toggle, "click", lambda event: self.set_collapsed(not self.collapsed))
        self.on(
            document.getElementById("close-sidebar"),
            "click",
            lambda event: self.set_collapsed(True),
        )
        self.on(
            document.getElementById("sidebar-backdrop"),
            "click",
            lambda event: self.set_collapsed(True),
        )
        self.on(document, "keydown", self.keydown)
        saved = preferences.load("sidebar-collapsed", window.innerWidth < 850)
        self.set_collapsed(bool(saved))

    def on(self, element, event, callback):
        proxy = create_proxy(callback)
        self.callbacks.append(proxy)
        element.addEventListener(event, proxy)

    def set_collapsed(self, collapsed):
        self.collapsed = collapsed
        document.body.classList.toggle("sidebar-collapsed", collapsed)
        self.sidebar.inert = collapsed
        self.toggle.setAttribute("aria-expanded", "false" if collapsed else "true")
        self.toggle.title = "Mostrar painel" if collapsed else "Recolher painel"
        preferences.save("sidebar-collapsed", collapsed)

    def keydown(self, event):
        if event.key == "Escape":
            self.set_collapsed(True)

    def show_camera(self, camera):
        if camera is None:
            self.view_name.textContent = "Navegação livre"
            self.camera_position.hidden = True
            self.navigation_hint.textContent = (
                "Arraste para girar · Central para deslocar · Roda para zoom"
            )
        else:
            self.view_name.textContent = f"Câmera {camera['id']}"
            self.camera_position.hidden = False
            for i, axis in enumerate("xyz"):
                document.getElementById(
                    "camera-" + axis
                ).textContent = f"{camera['position'][i]:.3f} m"
            self.navigation_hint.textContent = "Perspectiva calibrada · imagem sem distorção"

    def populate_cameras(self, cameras):
        for camera in cameras:
            option = document.createElement("option")
            option.value = str(camera["id"])
            option.textContent = f"Câmera {camera['id']}"
            self.camera_select.appendChild(option)
        self.camera_count.textContent = f"{len(cameras)} câmeras calibradas"

    def render_topics(self, topics, colors):
        self.topic_list.replaceChildren()
        for topic in topics:
            item = document.createElement("li")
            item.className = "topic-card"
            swatch = document.createElement("input")
            swatch.type, swatch.value = "color", colors.get(topic)
            swatch.setAttribute("data-cor-topico", topic)
            swatch.setAttribute("aria-label", f"Cor do tópico {topic}")
            swatch.title = f"Cor do tópico {topic}"
            name = document.createElement("span")
            name.className, name.textContent, name.title = "topic-name", topic, topic
            remove = document.createElement("button")
            remove.type, remove.textContent, remove.className = "button", "×", "remove-topic"
            remove.setAttribute("data-topico", topic)
            remove.setAttribute("aria-label", f"Remover tópico {topic}")
            remove.title = "Remover tópico"
            item.appendChild(swatch)
            item.appendChild(name)
            item.appendChild(remove)
            self.topic_list.appendChild(item)
        self.source_count.textContent = str(len(topics))
        document.getElementById("empty-topics").hidden = bool(topics)

    def show_data(self, count, selected, error=None):
        self.point_count.textContent = str(count)
        if error:
            message = "Broker não configurado" if error.startswith("Configure ") else "Reconectando"
            state = "warning"
        elif count:
            message, state = "Recebendo dados", "live"
        elif selected:
            message, state = "Aguardando dados", "idle"
        else:
            message, state = "Nenhuma fonte selecionada", "idle"
        self.data_status.textContent = message
        self.data_status.parentElement.setAttribute("data-state", state)
        self.topic_status.textContent = error or (
            f"{len(selected)} fonte(s) selecionada(s)"
            if selected
            else "Adicione seu primeiro tópico 3D."
        )
