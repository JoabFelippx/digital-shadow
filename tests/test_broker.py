from digital_shadow.broker import BrokerWorker
from digital_shadow.state import TopicState


class Subscription:
    def __init__(self):
        self.calls = []

    def subscribe(self, topic):
        self.calls.append(("add", topic))

    def unsubscribe(self, topic):
        self.calls.append(("remove", topic))


def test_binding_union_and_remove_only_when_last_client_leaves():
    state = TopicState()
    worker = BrokerWorker("", state)
    subscription, active = Subscription(), set()
    state.select("one", ["A", "B"])
    state.select("two", ["B"])
    worker.sync_subscriptions(subscription, active)
    state.select("one", [])
    worker.sync_subscriptions(subscription, active)
    assert active == {"B"}
    assert subscription.calls == [("add", "A"), ("add", "B"), ("remove", "A")]
    state.select("two", [])
    worker.sync_subscriptions(subscription, active)
    assert not active
