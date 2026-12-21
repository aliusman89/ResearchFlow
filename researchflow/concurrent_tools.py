"""Concurrent actual tool execution with FIFO worker-to-coordinator messages."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import dataclass
from queue import Queue
from typing import Any, Callable, Mapping

from .domain import Telemetry
from .policy import PolicyEngine, default_policy


@dataclass(frozen=True, slots=True)
class ToolResult:
    """Immutable completion message; index identifies the original call."""
    index: int
    text: str


def evaluate_tool(function: Callable[..., str], args: dict[str, Any], *, policy: PolicyEngine | None = None) -> str:
    """Call the original tool; retry once on reported failure, then return real result.
    No synthetic evidence is created. Empty results instruct the model to replan.
    """
    def invoke() -> str:
        try:
            value = function(**deepcopy(args))
            return value if isinstance(value, str) else str(value)
        except Exception as exc:
            return f"Error executing tool: {type(exc).__name__}"
    engine = policy or default_policy()
    result = invoke()
    failed = result.lower().startswith(("error", "invalid arxiv"))
    if "retry_tool" in engine.actions(
        Telemetry(tool_failed=failed), frozenset({"retry_tool"})
    ):
        result = invoke()
    empty = not result.strip() or result.lower().startswith(("no results", "no content"))
    if "change_query" in engine.actions(
        Telemetry(search_results_empty=empty), frozenset({"change_query"})
    ):
        result += "\nNo useful results; revise the query or choose another research tool."
    return result


def execute_batch(calls: list[tuple[str, dict[str, Any]]],
                  tools: Mapping[str, Callable[..., str]], *, policy: PolicyEngine | None = None) -> tuple[ToolResult, ...]:
    """Requires a finite batch; run independent calls concurrently.
    Return one immutable result per original call, ordered for model protocol.
    Worker messages cross a private Queue; no UI callback runs on a worker.
    """
    if not calls:
        return ()
    batch = tuple((name, deepcopy(args)) for name, args in calls)
    registry = dict(tools)
    messages: Queue[ToolResult] = Queue()

    def worker(index: int, name: str, args: dict[str, Any]) -> None:
        fn = registry.get(name)
        text = evaluate_tool(fn, args, policy=policy) if fn is not None else "Error: unknown tool"
        messages.put(ToolResult(index, text))

    with ThreadPoolExecutor(max_workers=min(4, len(batch))) as pool:
        futures = [pool.submit(worker, i, name, args) for i, (name, args) in enumerate(batch)]
        for future in futures:
            future.result()
    results = tuple(sorted((messages.get_nowait() for _ in batch), key=lambda r: r.index))
    assert tuple(r.index for r in results) == tuple(range(len(batch)))
    return results
