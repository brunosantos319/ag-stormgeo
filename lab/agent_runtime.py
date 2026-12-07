"""A small deterministic agent-loop harness for learning and tests."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

ToolFunction = Callable[[Mapping[str, Any]], Any]
DecisionFunction = Callable[[str, Mapping[str, Any], tuple["Step", ...]], Mapping[str, Any]]

@dataclass(frozen=True)
class Tool:
    name: str
    run: ToolFunction
    requires_approval: bool = False
    retryable: bool = False
    max_retries: int = 0

@dataclass(frozen=True)
class AgentPolicy:
    max_iterations: int = 8
    max_tool_calls: int = 4
    max_retries_per_tool: int = 1
    allowed_tools: frozenset[str] | None = None

@dataclass
class Step:
    iteration: int
    action: Mapping[str, Any]
    observation: Any = None
    error: str | None = None
    attempts: int = 0

@dataclass
class AgentResult:
    status: str
    answer: str | None
    trace: list[Step] = field(default_factory=list)
    tool_calls: int = 0
    pending_action: Mapping[str, Any] | None = None

def run_agent(task: str, tools: Mapping[str, Tool], decide: DecisionFunction,
              policy: AgentPolicy | None = None,
              approval: Callable[[Tool, Mapping[str, Any]], bool] | None = None) -> AgentResult:
    """Run Observe -> Decide -> Act with explicit termination and call limits.

    The decide callback stands in for a model. The harness owns control flow,
    which makes the concepts testable without an API.
    """
    policy = policy or AgentPolicy()
    trace: list[Step] = []
    state: dict[str, Any] = {"task": task, "last_observation": None}
    calls = 0

    for iteration in range(1, max(policy.max_iterations, 0) + 1):
        action = dict(decide(task, state, tuple(trace)))
        kind = action.get("type")
        if kind == "finish":
            return AgentResult("completed", str(action.get("output", "")), trace, calls)
        if kind != "tool":
            trace.append(Step(iteration, action, error="invalid action type"))
            return AgentResult("invalid_action", None, trace, calls)

        name = str(action.get("name", ""))
        tool = tools.get(name)
        if tool is None:
            trace.append(Step(iteration, action, error="unknown tool"))
            state["last_observation"] = {"error": "unknown tool", "tool": name}
            continue
        if policy.allowed_tools is not None and name not in policy.allowed_tools:
            trace.append(Step(iteration, action, error="tool not permitted"))
            return AgentResult("permission_denied", None, trace, calls)
        if tool.requires_approval and (approval is None or not approval(tool, action)):
            return AgentResult("approval_required", None, trace, calls, action)
        if calls >= policy.max_tool_calls:
            return AgentResult("budget_exhausted", None, trace, calls)

        retries = min(max(tool.max_retries, 0), max(policy.max_retries_per_tool, 0)) if tool.retryable else 0
        step = Step(iteration, action)
        for attempt in range(retries + 1):
            if calls >= policy.max_tool_calls:
                step.error = step.error or "tool-call budget exhausted"
                trace.append(step)
                return AgentResult("budget_exhausted", None, trace, calls)
            calls += 1
            step.attempts += 1
            try:
                step.observation = tool.run(action.get("input", {}))
                break
            except Exception as exc:
                step.error = f"{type(exc).__name__}: {exc}"
                if attempt == retries:
                    break
        trace.append(step)
        state["last_observation"] = (
            {"result": step.observation} if step.error is None
            else {"error": step.error, "tool": name}
        )
    return AgentResult("max_iterations", None, trace, calls)
