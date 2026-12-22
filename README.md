---
title: Cascade Failure Env
emoji: 🚨
colorFrom: red
colorTo: yellow
sdk: docker
app_file: app.py
pinned: false
tags:
  - openenv
---

# Cascade Failure Env

[![tests](https://github.com/thirthpatel2-web/cascade-failure-env/actions/workflows/test.yml/badge.svg)](https://github.com/thirthpatel2-web/cascade-failure-env/actions/workflows/test.yml)

**Can an AI agent act as the engineer on call?** One service goes down and takes others with it. The agent sees the state of 12 linked services and makes one move at a time until everything is healthy or time runs out.

[**Try the live version**](https://huggingface.co/spaces/ThirthPatel/cascade-failure-env) · [**API docs**](https://thirthpatel-cascade-failure-env.hf.space/docs) · [**See the failures spread in 3D**](https://thirthpatel2-web.github.io)

Built for the Meta x Hugging Face OpenEnv Hackathon. The live version is still the hackathon build (v1.0). This repo is v1.1, with the fixes below.

## How it works

```mermaid
flowchart LR
  gateway[api_gateway] --> auth[auth_service] & user[user_service] & order[order_service] & search[search_svc]
  auth --> user
  order --> pay[payment_svc] & stock[inventory_svc] & queue[message_queue]
  user --> cache[cache_layer] & db[db_primary]
  search --> cache
  pay --> db
  cache --> db
  db --> replica[db_replica]
  stock --> replica
  queue --> note[notification]
```

A service is `healthy`, `warning`, `critical` or `failed`. After every move, a failed service drags the ones after it down to critical, and a critical one drags healthy ones down to warning. So fixing a symptom doesn't last while its cause is still broken.

| Action | Effect |
|---|---|
| `restart_service` | Improves any unhealthy service by one state |
| `scale_up` | The same, but does nothing for a failed service |
| `do_nothing` | Waits |

| Level | Services that fail | Steps allowed | Steps needed for the worst start |
|---|---|---|---|
| easy | 1 | 20 | 16 |
| medium | 2 | 28 | 22 |
| hard | 3 | 32 | 25 |

The reward after each step is the health of the whole system from 0 to 1, with important services counting more. A step that improves nothing costs 0.15. The score is the average reward per step.

## Results

Average of 20 fixed games per level. "Recovered" means all 12 services were healthy before time ran out.

| Agent | Easy | Medium | Hard | Recovered |
|---|---|---|---|---|
| Do nothing | 0.631 | 0.478 | 0.379 | 0 of 60 |
| Random moves | 0.672 | 0.560 | 0.490 | 0 of 60 |
| Simple rule: failed first, then critical, then warning | 0.898 | 0.818 | 0.764 | 60 of 60 |

Look at recoveries as well as the score. On easy, doing nothing still scores 0.631, because most services never broke.

Run it yourself:

```bash
python baselines.py                        # the table above
python baselines.py --model qwen2.5:3b     # add a local model through Ollama
```

### Two local language models

Five fixed games per level, run through Ollama on a laptop. The simple rule's scores are for the same five games, so they differ from the table above.

| Agent | Easy | Medium | Hard | Recovered |
|---|---|---|---|---|
| `qwen2.5:3b` | 0.726 | 0.701 | 0.526 | 1 of 15 |
| `qwen2.5:7b` | 0.856 | 0.825 | 0.736 | 14 of 15 |
| Simple rule | 0.855 | 0.823 | 0.726 | 15 of 15 |

Every reply from both models was a valid move. [The prompt](prompts.py) already tells them the winning order, so this shows whether a model can follow a plan for a whole game, not whether it can work one out. Fifteen games is also a small sample.

## What I got wrong

I checked my own hackathon build in December 2026 and found five faults:

1. **All three graders ran the easy level.** Medium and hard never set their level, so they used the default.
2. **Two starts couldn't be won.** An `api_gateway` failure needs 16 steps on easy, but only 15 were allowed. On medium, one pair needed 22 of 20.
3. **There was a shortcut.** A leftover `isolate` action, missing from the docs, healed any service in one move.
4. **Nonsense beat waiting.** Only `do_nothing` was penalised, so an invalid action scored higher.
5. **Scores changed on every run.** The graders picked new failures each time, although the API called them deterministic.

All five are fixed, and [the tests](tests/test_env.py) cover each one. They play all 298 possible starts, not a sample. The hackathon build is kept under the tag [`hackathon-2026-04`](https://github.com/thirthpatel2-web/cascade-failure-env/tree/hackathon-2026-04).

## Run it

```bash
git clone https://github.com/thirthpatel2-web/cascade-failure-env && cd cascade-failure-env
pip install -r requirements.txt
```

Test your own agent:

```python
from graders import run_hard

def my_agent(obs):
    # obs.nodes, obs.failed_nodes, obs.metrics, obs.logs, obs.time_remaining
    return "restart_service", "db_primary"

print(run_hard(my_agent))
```

Start the API with `uvicorn app:app --port 7860`, or with Docker: `docker build -t cascade-env . && docker run -p 7860:7860 cascade-env`.

| Address | What it does |
|---|---|
| `POST /reset?task_level=hard` | Starts a game |
| `POST /step?action=restart_service&target=db_primary` | Makes a move |
| `GET /state`, `/tasks`, `/schema`, `/health` | Current game, levels, formats, health |

`inference.py` plays one hard game with a hosted model. Set `HF_TOKEN`, and optionally `API_BASE_URL` and `MODEL_NAME`. If the model fails to answer, it uses a simple rule for that move and prints the error, so use `baselines.py` to compare models fairly.

## Limits

- It is a small simulation with simple rules. Real outages have hidden causes, wrong alerts and slow recoveries.
- The agent sees every service's true state, so this tests the order of repairs, not finding the fault.
- A simple rule wins every game, so failing here means more than passing.
- The API holds one game at a time for everyone using it. `/mcp` only lists the actions; it can't run them.

## Tests

```bash
pip install pytest httpx && pytest
```
