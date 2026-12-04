import os
import time
from contextlib import contextmanager

try:
    from langfuse import Langfuse
except ImportError:
    Langfuse = None  # type: ignore


def get_langfuse():
    if Langfuse and os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
        return Langfuse(
            public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
            secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
            host=os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com"),
        )
    return None


@contextmanager
def trace_rag_run(name: str, input_data: dict):
    lf = get_langfuse()
    t0 = time.perf_counter()
    trace = lf.trace(name=name, input=input_data) if lf else None
    meta = {"trace": trace, "output": None}
    try:
        yield meta
    finally:
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        if trace is not None:
            trace.update(output=meta["output"], metadata={"latency_ms": latency_ms})
        if lf is not None:
            lf.flush()
