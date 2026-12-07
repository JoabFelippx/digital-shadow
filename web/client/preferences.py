"""Preferências locais e paleta das fontes de percepção."""

import json

from pyscript import window

PALETTE = ("#7c3aed", "#0284c7", "#dc2626", "#059669", "#d97706", "#db2777", "#0891b2")


def load(key, default=None):
    try:
        value = window.localStorage.getItem("digital-shadow." + key)
        return json.loads(value) if value is not None else default
    except Exception:
        return default


def save(key, value):
    try:
        window.localStorage.setItem("digital-shadow." + key, json.dumps(value))
    except Exception:
        pass  # Armazenamento bloqueado não impede a visualização.


def valid_color(value):
    return (
        isinstance(value, str)
        and len(value) == 7
        and value.startswith("#")
        and all(c in "0123456789abcdefABCDEF" for c in value[1:])
    )


class TopicColors:
    def __init__(self):
        stored = load("cores-topicos", {})
        self.values = (
            {k: v.lower() for k, v in stored.items() if valid_color(v)}
            if isinstance(stored, dict)
            else {}
        )

    def get(self, topic):
        if topic not in self.values:
            self.values[topic] = PALETTE[len(self.values) % len(PALETTE)]
        return self.values[topic]

    def set(self, topic, color):
        if not valid_color(color):
            return False
        self.values[topic] = color.lower()
        self.persist()
        return True

    def persist(self):
        save("cores-topicos", self.values)
