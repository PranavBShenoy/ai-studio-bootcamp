import os
from typing import Any


def log_llm_cost(
    name: str,
    model: str,
    prompt: str,
    output: str,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    metadata: dict[str, Any] | None = None,
) -> None:
    public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "").strip()
    secret_key = os.getenv("LANGFUSE_SECRET_KEY", "").strip()
    base_url = os.getenv("LANGFUSE_BASE_URL", "https://us.cloud.langfuse.com").strip()

    if not public_key or not secret_key:
        return

    try:
        from langfuse import Langfuse
    except Exception:
        return

    client = Langfuse(
        public_key=public_key,
        secret_key=secret_key,
        host=base_url,
    )

    total_tokens = int(prompt_tokens or 0) + int(completion_tokens or 0)
    usage_payload = {
        "input": int(prompt_tokens or 0),
        "output": int(completion_tokens or 0),
        "total": total_tokens,
        "unit": "TOKENS",
    }

    if hasattr(client, "start_as_current_observation"):
        with client.start_as_current_observation(
            name=name,
            as_type="generation",
            model=model,
            input=prompt,
            output=output,
            usage_details=usage_payload,
            metadata=metadata or {},
        ):
            pass
    elif hasattr(client, "generation"):
        client.generation(
            name=name,
            model=model,
            input=prompt,
            output=output,
            usage=usage_payload,
            metadata=metadata or {},
        )

    if hasattr(client, "flush"):
        client.flush()
