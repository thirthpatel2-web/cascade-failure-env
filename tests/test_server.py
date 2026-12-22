import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from environment.env import TASK_CONFIGS  # noqa: E402
from server.app import app  # noqa: E402

client = TestClient(app)


def test_play_over_http():
    for level, cfg in TASK_CONFIGS.items():
        obs = client.post("/reset", params={"task_level": level}).json()
        assert len(obs["failed_nodes"]) == cfg["num_failures"]
        target = obs["failed_nodes"][0]
        r = client.post("/step", params={"action": "restart_service", "target": target}).json()
        assert r["info"]["step"] == 1 and 0 <= r["reward"]["value"] <= 1
        assert client.get("/state").json()["task_level"] == level


def test_tasks_match_the_config():
    tasks = client.get("/tasks").json()["tasks"]
    assert {t["id"]: t["max_steps"] for t in tasks} == {k: v["max_steps"] for k, v in TASK_CONFIGS.items()}


def test_information_pages():
    for path in ("/", "/health", "/metadata", "/schema"):
        assert client.get(path).status_code == 200
