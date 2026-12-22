"""
Graders for the three levels.

Each grader plays the same fixed set of failures every time, so a score can be
repeated. Pass your own policy to grade your agent:

    def my_agent(obs):
        return "restart_service", "db_primary"

    run_hard(my_agent)
"""

import os
import sys
from typing import Callable, Dict, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from environment.env import CascadeEnv, Observation  # noqa: E402

Policy = Callable[[Observation], Tuple[str, str]]
SEEDS = range(20)


def rule_based(obs: Observation) -> Tuple[str, str]:
    """Fix failed services first, then critical, then warning."""
    for state, action in (("failed", "restart_service"), ("critical", "scale_up"), ("warning", "scale_up")):
        for node, status in obs.nodes.items():
            if status == state:
                return action, node
    return "do_nothing", next(iter(obs.nodes))


def play(policy: Policy, level: str, seed: int) -> Dict:
    """Play one episode. The score is the average reward per step."""
    env = CascadeEnv(task_level=level, seed=seed)
    obs, done, rewards, info = env.reset(), False, [], {}
    while not done:
        obs, reward, done, info = env.step(*policy(obs))
        rewards.append(reward.value)
    return {"score": sum(rewards) / len(rewards), "recovered": info["success"], "steps": len(rewards)}


def grade(policy: Policy, level: str, seeds=SEEDS) -> float:
    runs = [play(policy, level, s) for s in seeds]
    return round(sum(r["score"] for r in runs) / len(runs), 4)


def run_easy(policy: Policy = rule_based) -> float:
    return grade(policy, "easy")


def run_medium(policy: Policy = rule_based) -> float:
    return grade(policy, "medium")


def run_hard(policy: Policy = rule_based) -> float:
    return grade(policy, "hard")


run_task = run_easy  # default alias


if __name__ == "__main__":
    print(f"Easy:   {run_easy()}")
    print(f"Medium: {run_medium()}")
    print(f"Hard:   {run_hard()}")
