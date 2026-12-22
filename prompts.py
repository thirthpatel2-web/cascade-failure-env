"""The prompts given to a language model. Used by inference.py and baselines.py."""

import json

SYSTEM_PROMPT = """You are an AI SRE agent managing a 12-node microservice system.

Nodes: api_gateway, auth_service, user_service, order_service, payment_svc,
inventory_svc, notification, search_svc, cache_layer, db_primary, db_replica, message_queue

Node states: healthy, warning, critical, failed
Dependencies: api_gateway → auth_service, user_service, order_service, search_svc
              order_service → payment_svc, inventory_svc, message_queue
              payment_svc → db_primary
              user_service → cache_layer, db_primary
              cache_layer → db_primary
              db_primary → db_replica
              message_queue → notification

Actions:
- restart_service(node): Gradually recovers a failed node (failed→critical→warning→healthy over steps)
- scale_up(node): Improves a node one severity level
- do_nothing: No action (penalized if failures active)

Strategy: Fix failed nodes first, then critical, then warning. Target highest-criticality nodes.

You must respond with ONLY a valid JSON object like:
{"action": "restart_service", "target": "db_primary"}

No explanation. No markdown. Just the JSON."""


def user_prompt(obs, step: int) -> str:
    return f"""Step {step} — Current system state:

Nodes: {json.dumps(obs.nodes, indent=2)}
Metrics: cpu={obs.metrics.get('cpu', 0):.1f}% memory={obs.metrics.get('memory', 0):.1f}% error_rate={obs.metrics.get('error_rate', 0):.2f}
Failed nodes: {obs.failed_nodes}
Steps remaining: {obs.time_remaining}

Choose the best action to recover the system. Respond with JSON only:
{{"action": "restart_service", "target": "node_name"}}"""
