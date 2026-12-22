"""
Measure simple agents, and optionally local language models through Ollama.

    python baselines.py
    python baselines.py --model qwen2.5:3b --model qwen2.5:7b

A model reply that is not valid counts as a wasted step. Nothing steps in to
help the model, so the score is its own.
"""

import argparse
import json
import random
import urllib.request

from environment.env import ALL_NODES, TASK_CONFIGS
from environment.simulator import ACTIONS
from graders import SEEDS, play, rule_based
from prompts import SYSTEM_PROMPT, user_prompt


def do_nothing(obs):
    return "do_nothing", ALL_NODES[0]


def random_agent():
    rng = random.Random(0)
    return lambda obs: (rng.choice(ACTIONS), rng.choice(ALL_NODES))


def ollama_agent(model, stats, host="http://127.0.0.1:11434"):
    def policy(obs):
        body = {
            "model": model, "stream": False,
            "options": {"temperature": 0, "seed": 0, "num_predict": 50},
            "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                         {"role": "user", "content": user_prompt(obs, obs.step + 1)}],
        }
        req = urllib.request.Request(f"{host}/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as res:
            text = json.load(res)["message"]["content"]
        stats["replies"] += 1
        try:
            reply = json.loads(text.replace("```json", "").replace("```", "").strip())
            action, target = str(reply["action"]), str(reply["target"])
        except (ValueError, KeyError, TypeError):
            action, target = "unreadable", ""
        if action not in ACTIONS or target not in ALL_NODES:
            stats["invalid"] += 1
        return action, target
    return policy


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", action="append", default=[], help="an Ollama model name; can be repeated")
    ap.add_argument("--seeds", type=int, default=len(SEEDS))
    ap.add_argument("--json", help="also save the results to this file")
    args = ap.parse_args()

    agents = [("do nothing", do_nothing, None), ("random", random_agent(), None), ("rule-based", rule_based, None)]
    for m in args.model:
        stats = {"replies": 0, "invalid": 0}
        agents.append((m, ollama_agent(m, stats), stats))

    out = []
    print(f"{'agent':<14}{'level':<8}{'score':>7}{'recovered':>12}{'steps':>8}")
    for name, policy, stats in agents:
        for level in TASK_CONFIGS:
            runs = [play(policy, level, s) for s in range(args.seeds)]
            row = {"agent": name, "level": level, "runs": len(runs),
                   "score": round(sum(r["score"] for r in runs) / len(runs), 3),
                   "recovered": sum(r["recovered"] for r in runs),
                   "steps": round(sum(r["steps"] for r in runs) / len(runs), 1)}
            out.append(row)
            print(f"{name:<14}{level:<8}{row['score']:>7.3f}{row['recovered']:>8}/{len(runs)}{row['steps']:>8}", flush=True)
        if stats:
            print(f"{'':<14}{stats['invalid']} of {stats['replies']} replies were not valid", flush=True)
            out.append({"agent": name, **stats})
    if args.json:
        with open(args.json, "w", encoding="utf8") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
