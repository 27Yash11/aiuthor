import os
import time
import ollama

from dotenv import load_dotenv
from groq import Groq

from utils.logger import (
    log_prompt,
    log_agent_trace,
    log_token_usage
)

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL   = os.getenv("DEFAULT_MODEL", "llama3.1")

client      = ollama.Client(host=OLLAMA_BASE_URL)
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Groq pricing per 1M tokens (as of 2026-05)
GROQ_PRICING = {
    "llama-3.1-8b-instant": {"input": 0.05,  "output": 0.08},
    "llama3-70b-8192":      {"input": 0.59,  "output": 0.79},
    "mixtral-8x7b-32768":   {"input": 0.24,  "output": 0.24},
    "gemma2-9b-it":         {"input": 0.20,  "output": 0.20},
}


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    pricing = GROQ_PRICING.get(model, {"input": 0.05, "output": 0.08})
    return round(
        (input_tokens  / 1_000_000) * pricing["input"]
        + (output_tokens / 1_000_000) * pricing["output"],
        6
    )


def generate_completion(
    agent_name: str,
    prompt: str,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.7,
    provider: str = "ollama"
):
    start_time = time.time()
    log_prompt(agent_name, prompt)

    try:
        if provider == "groq":

            for attempt in range(4):
                try:
                    response = groq_client.chat.completions.create(
                        model=model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=temperature
                    )
                    break
                except Exception as e:
                    if "429" in str(e) or "Rate limit" in str(e):
                        wait = 15 * (2 ** attempt)  # 15s, 30s, 60s, 120s
                        print(f"Rate limit hit. Waiting {wait}s (attempt {attempt + 1}/4)...")
                        time.sleep(wait)
                    else:
                        raise e
            else:
                raise Exception("Max retries exceeded due to rate limits.")

            output  = response.choices[0].message.content
            latency = time.time() - start_time

            # ── Token / cost ledger ──────────────────────────────────────
            usage = getattr(response, "usage", None)
            if usage:
                input_tokens  = getattr(usage, "prompt_tokens", 0)
                output_tokens = getattr(usage, "completion_tokens", 0)
                cost          = estimate_cost(model, input_tokens, output_tokens)
                log_token_usage(
                    model=model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    estimated_cost=cost
                )

            log_agent_trace(agent_name=agent_name, status="success", latency=latency)
            return output

        else:
            # Ollama (local — $0 cost)
            response = client.chat(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": temperature}
            )

            output  = response["message"]["content"]
            latency = time.time() - start_time

            log_token_usage(model=model, input_tokens=0, output_tokens=0, estimated_cost=0.0)
            log_agent_trace(agent_name=agent_name, status="success", latency=latency)
            return output

    except Exception as e:
        latency = time.time() - start_time
        log_agent_trace(agent_name=agent_name, status=f"failure: {str(e)}", latency=latency)
        raise e
