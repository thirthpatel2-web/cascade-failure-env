import itertools
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import graders  # noqa: E402
from environment.env import TASK_CONFIGS, CascadeEnv  # noqa: E402
from environment.simulator import EDGES, NODES, SystemSimulator  # noqa: E402

STEPS = {"healthy": 0, "warning": 1, "critical": 2, "failed": 3}


def start(*failed):
    sim = SystemSimulator(0)
    sim.reset()
    for n in failed:
        sim.inject_failure(n)
    sim.propagate()
    return sim


def test_graph():
    assert len(NODES) == 12
    assert all(a in NODES and b in NODES for a, b in EDGES)


def test_failure_spreads_downstream_only():
    sim = start("db_primary")
    assert sim.nodes["db_replica"] == "critical"
    assert sim.nodes["payment_svc"] == "healthy"


def test_fixing_downstream_first_does_not_last():
    sim = start("db_primary")
    sim.apply_action("scale_up", "db_replica")
    assert sim.nodes["db_replica"] == "warning"
    sim.propagate()
    assert sim.nodes["db_replica"] == "critical"


@pytest.mark.parametrize("level", TASK_CONFIGS)
def test_every_start_can_be_won(level):
    """Play every possible set of failures, not a sample of them."""
    cfg = TASK_CONFIGS[level]
    worst = 0
    for failed in itertools.combinations(NODES, cfg["num_failures"]):
        env = CascadeEnv(level, seed=0)
        env.reset()
        env.sim = start(*failed)
        obs, done, info = env._build_obs(), False, {}
        while not done:
            obs, _, done, info = env.step(*graders.rule_based(obs))
        assert info["success"], failed
        worst = max(worst, info["step"])
    assert worst < cfg["max_steps"]


@pytest.mark.parametrize("level", TASK_CONFIGS)
def test_grader_plays_its_own_level(level, monkeypatch):
    seen = set()
    real = CascadeEnv.__init__

    def spy(self, task_level="easy", seed=None):
        seen.add(task_level)
        real(self, task_level, seed)

    monkeypatch.setattr(CascadeEnv, "__init__", spy)
    getattr(graders, f"run_{level}")()
    assert seen == {level}


def test_scores_repeat():
    assert [graders.run_hard() for _ in range(3)] == [graders.run_hard()] * 3


def test_no_shortcut_action():
    env = CascadeEnv("hard", seed=1)
    before = dict(env.reset().nodes)
    obs, _, _, _ = env.step("isolate", env.sim.get_failed_nodes()[0])
    assert obs.nodes == before


def test_every_wasted_step_costs_the_same():
    def reward(action, target):
        env = CascadeEnv("hard", seed=1)
        env.reset()
        return env.step(action, target)[1].value

    failed = CascadeEnv("hard", seed=1).reset().failed_nodes[0]
    wait = reward("do_nothing", "api_gateway")
    assert reward("banana", failed) == wait
    assert reward("restart_service", "nowhere") == wait
    assert reward("scale_up", failed) == wait
    assert reward("restart_service", failed) > wait


def test_step_after_the_end_changes_nothing():
    env = CascadeEnv("easy", seed=0)
    obs, done = env.reset(), False
    while not done:
        obs, _, done, _ = env.step(*graders.rule_based(obs))
    again, reward, done, _ = env.step("restart_service", "api_gateway")
    assert done and reward.value == 0 and again.nodes == obs.nodes


def test_config_file_matches_the_code():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    text = open(os.path.join(root, "openenv.yaml"), encoding="utf8").read()
    assert [int(n) for n in re.findall(r"max_steps: (\d+)", text)] == [c["max_steps"] for c in TASK_CONFIGS.values()]
