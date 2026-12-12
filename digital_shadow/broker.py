"""Uma thread possui o canal AMQP e modifica as assinaturas com segurança."""

import logging
import threading

from is_msgs.image_pb2 import ObjectAnnotations
from is_wire.core import Channel, Subscription

LOGGER = logging.getLogger(__name__)


class BrokerWorker:
    def __init__(self, uri, state, channel_factory=Channel, subscription_factory=Subscription):
        self.uri = uri
        self.state = state
        self.channel_factory = channel_factory
        self.subscription_factory = subscription_factory
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self.run, name="amqp-consumer", daemon=True)

    def start(self):
        if self.uri:
            self.thread.start()
        else:
            self.state.set_broker(False, "Configure BROKER_URI no servidor para receber dados.")

    def stop(self):
        self.stop_event.set()
        if self.thread.ident is not None:
            self.thread.join(timeout=2)

    def sync_subscriptions(self, subscription, active):
        desired = self.state.desired_topics()
        for topic in sorted(active - desired):
            subscription.unsubscribe(topic)
            active.remove(topic)
        for topic in sorted(desired - active):
            subscription.subscribe(topic)
            active.add(topic)

    def run(self):
        while not self.stop_event.is_set():
            try:
                with self.channel_factory(self.uri) as channel:
                    subscription = self.subscription_factory(channel)
                    active = set()
                    self.state.set_broker(True)
                    while not self.stop_event.is_set():
                        self.sync_subscriptions(subscription, active)
                        try:
                            message = channel.consume(timeout=0.2)
                        except TimeoutError:
                            continue  # Nenhum publicador ativo é uma situação normal.
                        try:
                            publisher = next(
                                (
                                    str(message.metadata[key])
                                    for key in (
                                        "source",
                                        "publisher",
                                        "service",
                                        "producer",
                                        "is-source",
                                    )
                                    if message.metadata.get(key)
                                ),
                                None,
                            )
                            self.state.record(
                                message.topic, message.unpack(ObjectAnnotations), publisher
                            )
                        except Exception:
                            LOGGER.warning("ObjectAnnotations inválido em %s", message.topic)
            except Exception:
                self.state.set_broker(
                    False, "Conexão com o broker indisponível; tentando novamente."
                )
                LOGGER.warning("Conexão AMQP interrompida; nova tentativa em um segundo.")
                self.stop_event.wait(1)
