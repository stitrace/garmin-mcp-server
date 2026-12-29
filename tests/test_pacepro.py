import json

import pytest

import garmin_mcp_server.server as server
from garmin_mcp_server import pacepro


def test_parse_duration_accepts_clock_and_seconds():
    assert pacepro.parse_duration("1:45:30") == 6330
    assert pacepro.parse_duration("24:10") == 1450
    assert pacepro.parse_duration(300) == 300
    assert pacepro.parse_duration("312.5") == 312.5


@pytest.mark.parametrize("bad", ["", "abc", "1:2:3:4", "-5", 0, True])
def test_parse_duration_rejects_nonsense(bad):
    with pytest.raises(ValueError):
        pacepro.parse_duration(bad)


def test_split_distances_keeps_the_short_last_split():
    assert pacepro.split_distances(5000) == [1000.0] * 5
    d = pacepro.split_distances(21097.5)
    assert len(d) == 22 and d[-1] == pytest.approx(97.5)
    assert pacepro.split_distances(400) == [400]


def test_even_strategy_hits_the_goal_time_exactly():
    body = pacepro.build_strategy("HM", 21.0975, goal_time="1:45:00")
    summary, splits = body["paceBandSummary"], body["paceBandSplits"]
    assert summary["goalTime"] == 6300
    assert summary["totalDistance"] == pytest.approx(21097.5)
    assert summary["manualPaceEdit"] is False
    assert len(splits) == 22
    assert splits[-1]["cumulativeTimeFromStart"] == pytest.approx(6300, abs=0.01)
    assert splits[-1]["cumulativeDistanceFromStart"] == pytest.approx(21097.5)
    speeds = {round(s["splitAvgSpeed"], 6) for s in splits}
    assert len(speeds) == 1


def test_negative_split_speeds_up_and_keeps_the_goal():
    body = pacepro.build_strategy("10k", 10, goal_time="50:00", negative_split_pct=4)
    splits = body["paceBandSplits"]
    paces = [1000 / s["splitAvgSpeed"] for s in splits]
    assert paces == sorted(paces, reverse=True)
    assert paces[-1] / paces[0] == pytest.approx(0.96)
    assert splits[-1]["cumulativeTimeFromStart"] == pytest.approx(3000, abs=0.01)
    assert body["paceBandSummary"]["manualPaceEdit"] is True


def test_explicit_split_paces_define_the_goal():
    body = pacepro.build_strategy("5k", 5, split_paces=["5:00", "4:55", 290, "4:45", "4:40"])
    assert body["paceBandSummary"]["goalTime"] == 1450
    assert [round(1000 / s["splitAvgSpeed"]) for s in body["paceBandSplits"]] == [
        300, 295, 290, 285, 280,
    ]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "x", "distance_km": 5},  # no pacing at all
        {"name": " ", "distance_km": 5, "goal_time": "25:00"},
        {"name": "x", "distance_km": 5, "split_paces": ["5:00"]},  # wrong count
        {"name": "x", "distance_km": 5, "goal_time": "25:00", "negative_split_pct": 30},
        {"name": "x", "distance_km": 5, "goal_time": "5:00"},  # 1:00/km
        {"name": "x", "distance_km": 0, "goal_time": "25:00"},
        {"name": "x", "distance_km": 2, "goal_time": "9:00", "split_paces": ["5:00", "5:00"]},
        {"name": "x", "distance_km": 2, "split_paces": ["5:00", "5:00"], "negative_split_pct": 2},
    ],
)
def test_build_strategy_rejects_bad_input(kwargs):
    with pytest.raises(ValueError):
        pacepro.build_strategy(**kwargs)


def test_describe_reads_what_garmin_returns():
    body = pacepro.build_strategy("5k", 5, goal_time="25:00")
    body["paceBandPk"] = 42
    out = pacepro.describe(body)
    assert out["id"] == 42 and out["goal_time"] == "0:25:00" and out["distance_km"] == 5
    assert out["splits"][0] == {"km": 1.0, "pace": "5:00", "elapsed": "0:05:00"}
    assert out["splits"][-1]["elapsed"] == "0:25:00"


@pytest.fixture
def fake_client(monkeypatch):
    from unittest.mock import MagicMock

    fake = MagicMock()
    monkeypatch.setattr(server, "get_client", lambda: fake)
    return fake


def test_create_tool_posts_the_strategy(fake_client):
    fake_client.request.side_effect = lambda verb, path, json: {**json, "paceBandPk": 7}
    out = server.create_pacepro_strategy(
        name="5k", distance_km=5, split_paces=json.dumps(["5:00"] * 5), event_date="2027-01-08"
    )
    verb, path = fake_client.request.call_args[0]
    sent = fake_client.request.call_args[1]["json"]
    assert (verb, path) == ("post", "/course-service/pacebands")
    assert sent["paceBandSummary"]["eventDate"] == "2027-01-08"
    assert out["id"] == 7 and len(out["splits"]) == 5


def test_create_tool_rejects_non_list_paces(fake_client):
    with pytest.raises(ValueError):
        server.create_pacepro_strategy(name="5k", distance_km=5, split_paces='{"a": 1}')
    fake_client.request.assert_not_called()


def test_send_tool_queues_a_pace_band_message(fake_client):
    fake_client.call.side_effect = lambda method, *a: (
        {"paceBandSummary": {"name": "Race"}} if method == "connectapi" else {"userDeviceId": 99}
    )
    fake_client.request.return_value = [
        {"messageId": 1, "messageStatus": "new", "deviceName": "watch"}
    ]
    out = server.send_pacepro_to_device(strategy_id=7)
    verb, path = fake_client.request.call_args[0]
    message = fake_client.request.call_args[1]["json"][0]
    assert (verb, path) == ("post", "/device-service/devicemessage/messages")
    assert message["messageType"] == "pace-band"
    assert message["messageUrl"] == "course-service/pacebands/7/fit"
    assert message["deviceId"] == 99 and message["messageName"] == "Race"
    assert out == {
        "strategy_id": 7, "name": "Race", "device_id": 99, "device_name": "watch",
        "message_id": 1, "status": "new",
    }


def test_delete_and_list_tools(fake_client):
    assert server.delete_pacepro_strategy(strategy_id=7) == {"deleted": 7}
    fake_client.request.assert_called_once_with("delete", "/course-service/pacebands/7")
    fake_client.call.return_value = [
        {"paceBandPk": 7, "paceBandSummary": {"name": "A", "totalDistance": 5000, "goalTime": 1500},
         "paceBandSplits": [{"splitAvgSpeed": 3.3}]}
    ]
    listed = server.get_pacepro_strategies()
    assert listed[0]["id"] == 7 and "splits" not in listed[0]
