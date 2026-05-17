import json
import os

from datetime import datetime


TRACE_DIR = "traces"

os.makedirs(TRACE_DIR, exist_ok=True)


def log_event(filename: str, data: dict):

    path = os.path.join(
        TRACE_DIR,
        filename
    )

    data["timestamp"] = datetime.utcnow().isoformat()

    with open(path, "a", encoding="utf-8") as file:

        file.write(
            json.dumps(data) + "\n"
        )

def log_prompt(
    agent_name: str,
    prompt: str
):

    log_event(
        "prompt_logs.jsonl",
        {
            "agent": agent_name,
            "prompt": prompt
        }
    )

def log_agent_trace(
    agent_name: str,
    status: str,
    latency: float = None
):

    log_event(
        "agent_trace.jsonl",
        {
            "agent": agent_name,
            "status": status,
            "latency": latency
        }
    )

def log_token_usage(
    model: str,
    input_tokens: int,
    output_tokens: int,
    estimated_cost: float
):

    log_event(
        "token_usage.jsonl",
        {
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated_cost": estimated_cost
        }
    )

def log_memory_io(
    operation: str,
    memory_type: str,
    payload: dict
):

    log_event(
        "memory_io.jsonl",
        {
            "operation": operation,
            "memory_type": memory_type,
            "payload": payload
        }
    )
