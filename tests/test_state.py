import math

import pytest
from is_msgs.image_pb2 import ObjectAnnotations

from digital_shadow.state import TopicState, normalize_topics


def annotations():
    result = ObjectAnnotations()
    for ident, positions in [(1, [(7, (1, 2, 3)), (9, (4, 5, 6))]), (2, [(7, (7, 8, 9))])]:
        obj = result.objects.add(id=ident)
        for joint, xyz in positions:
            kp = obj.keypoints.add(id=joint)
            kp.position.x, kp.position.y, kp.position.z = xyz
    return result


def test_selection_isolated_by_client_and_no_cross_object_joint_merging():
    state = TopicState()
    state.select("one", ["A", "B"])
    state.select("two", ["B"])
    state.record("A", annotations())
    assert len(state.snapshot("one")["pontos"]) == 3
    assert state.snapshot("two")["pontos"] == []
    objects = state.snapshot("one")["fontes"][0]["objetos"]
    assert [obj["id"] for obj in objects] == [1, 2]
    assert [kp["id"] for kp in objects[0]["keypoints"]] == [7, 9]
    state.select("one", [])
    assert state.desired_topics() == {"B"}
    assert "A" not in state.frames


def test_expiration_and_idle_are_normal():
    now = [0]
    state = TopicState(clock=lambda: now[0])
    state.select("one", ["A"])
    state.record("A", annotations())
    now[0] = 3
    response = state.snapshot("one")
    assert response["pontos"] == [] and response["erro"] is None
    assert response["registrado"] is True
    now[0] = 34
    assert state.snapshot("one")["registrado"] is False
    assert state.desired_topics() == set()
    state.select("one", ["A"])
    assert state.snapshot("one")["registrado"] is True


def test_invalid_coordinates_and_unselected_messages_discarded():
    state = TopicState()
    state.select("one", ["A"])
    payload = annotations()
    payload.objects[0].keypoints[0].position.x = math.nan
    state.record("A", payload)
    state.record("Other", annotations())
    assert len(state.snapshot("one")["pontos"]) == 2
    assert "Other" not in state.frames


@pytest.mark.parametrize("topic", ["", " ", "a b", "A.*", "#", "a/b", "é" * 128])
def test_reject_invalid_topic(topic):
    with pytest.raises(ValueError):
        normalize_topics([topic])


def test_deduplicate():
    assert normalize_topics([" A ", "A", "B"]) == ["A", "B"]


def test_anonymous_empty_frames_keep_pose_only_until_original_expiry():
    now = [0]
    state = TopicState(clock=lambda: now[0])
    state.select("one", ["A"])
    state.record("A", annotations())
    now[0] = 1
    state.record("A", ObjectAnnotations())
    assert len(state.snapshot("one")["pontos"]) == 3
    now[0] = 3
    state.record("A", ObjectAnnotations())
    assert state.snapshot("one")["pontos"] == []


def test_publishers_keep_separate_snapshots_and_expire_independently():
    now = [0]
    state = TopicState(clock=lambda: now[0])
    state.select("one", ["A"])
    state.record("A", annotations(), "camera1")
    now[0] = 1
    state.record("A", annotations(), "camera2")
    assert len(state.snapshot("one")["pontos"]) == 6
    state.record("A", ObjectAnnotations())
    assert len(state.snapshot("one")["pontos"]) == 6
    state.record("A", ObjectAnnotations(), "camera1")
    assert len(state.snapshot("one")["pontos"]) == 3
    now[0] = 4
    assert state.snapshot("one")["pontos"] == []
