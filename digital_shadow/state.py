"""Estado compartilhado: seleção por aba e último quadro por tópico.

IDs de objetos e de juntas são preservados dentro de cada quadro. Nenhuma
associação entre pessoas de quadros diferentes é realizada aqui.
"""

import math
import threading
import time


def normalize_topics(topics):
    result = []
    for topic in topics:
        topic = topic.strip()
        if (
            not topic
            or len(topic.encode("utf-8")) > 255
            or any(c in topic for c in "/#*")
            or any(c.isspace() for c in topic)
        ):
            raise ValueError("Informe um tópico completo, sem espaços, /, # ou *.")
        if topic not in result:
            result.append(topic)
    return result


class TopicState:
    def __init__(self, points_ttl=3.0, client_ttl=30.0, clock=time.monotonic):
        self.points_ttl = points_ttl
        self.client_ttl = client_ttl
        self.clock = clock
        self.lock = threading.RLock()
        self.clients = {}
        self.frames = {}
        self.broker_error = None
        self.broker_connected = False

    def select(self, client, topics):
        topics = normalize_topics(topics)
        with self.lock:
            self.clients[client] = {"topics": topics, "seen_at": self.clock()}
        return topics

    def _desired(self, now):
        for client, selection in list(self.clients.items()):
            if now - selection["seen_at"] >= self.client_ttl:
                del self.clients[client]
        return {topic for c in self.clients.values() for topic in c["topics"]}

    def desired_topics(self):
        with self.lock:
            desired = self._desired(self.clock())
            for topic in set(self.frames) - desired:
                del self.frames[topic]
            return desired

    def set_broker(self, connected, error=None):
        with self.lock:
            self.broker_connected = connected
            self.broker_error = error

    def record(self, topic, annotations, publisher=None):
        points, objects = [], []
        for obj in annotations.objects:
            keypoints = []
            for joint in obj.keypoints:
                xyz = [joint.position.x, joint.position.y, joint.position.z]
                if all(math.isfinite(v) for v in xyz):
                    points.append(xyz)
                    keypoints.append({"id": joint.id, "position": xyz})
            objects.append({"id": obj.id, "keypoints": keypoints})
        with self.lock:
            if topic in self._desired(self.clock()):
                now = self.clock()
                frames = self.frames.setdefault(topic, {})
                for key, frame in list(frames.items()):
                    if now - frame["received_at"] >= self.points_ttl:
                        del frames[key]
                # Um vazio sem origem não pode apagar o quadro de outro serviço.
                # O último quadro anônimo continua sujeito ao TTL original.
                if publisher is None and not points:
                    return
                frames[publisher] = {
                    "points": points,
                    "objects": objects,
                    "received_at": now,
                }

    def snapshot(self, client=None):
        now = self.clock()
        with self.lock:
            desired = self._desired(now)
            if client is not None:
                if client not in self.clients:
                    return self._response([], {}, [], registered=False)
                self.clients[client]["seen_at"] = now
                selected = self.clients[client]["topics"]
            else:
                selected = sorted(desired)
            points, counts, sources = [], {}, []
            for topic in selected:
                frames = self.frames.get(topic, {})
                fresh = [
                    frame
                    for frame in frames.values()
                    if now - frame["received_at"] < self.points_ttl
                ]
                recent = [point for frame in fresh for point in frame["points"]]
                points.extend(recent)
                counts[topic] = len(recent)
                sources.append(
                    {
                        "topico": topic,
                        "pontos": recent,
                        "objetos": [obj for frame in fresh for obj in frame["objects"]],
                    }
                )
            return self._response(points, counts, sources)

    def _response(self, points, counts, sources, registered=True):
        return {
            "pontos": points,
            "topicos": counts,
            "fontes": sources,
            "erro": self.broker_error,
            "registrado": registered,
            "conectado": self.broker_connected,
            "validade": self.points_ttl,
        }
