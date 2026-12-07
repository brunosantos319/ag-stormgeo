# AI Agent and Memory Lab

This repository is both a Codex custom-agent collection and a deterministic learning lab for roadmap modules 06 (AI Agents) and 07 (Memory).

## Codex profiles

The TOML files here define personal custom agents loaded from ~/.codex/agents:

- general.toml: broad project work
- planner.toml: planning, decomposition, and budgets
- executor.toml: bounded tool use and error recovery
- reviewer.toml: read-only verification
- supervisor.toml: coordinating independent specialists
- memory_specialist.toml: memory extraction, retrieval, retention, and scope

Start a new Codex session after changing profiles so the client can reload them. Profiles inherit the parent session's tools and permissions.

## Learning lab

The Python examples use fake tools and local data. They make no model or network calls.

- lab/agent_runtime.py demonstrates Observe -> Decide -> Act, tool selection and execution, bounded retries, permissions, approval, termination, iteration limits, and tool-call budgets.
- lab/memory.py demonstrates working, semantic, and episodic memory; short- and long-term retention; user, agent, and organizational scope; explicit extraction; retrieval; summarization; expiry; and forgetting.

The implementation is intentionally small and deterministic, not a production LLM runtime or vector database. Memory stores selected state or experience; RAG retrieves source material for a task. They can be used together.

## Run checks

Requires Python 3.11 or newer.

```sh
python3 -m unittest discover -s tests -v
```

Tests cover runtime control flow, memory policies, and TOML profile contracts. Live model behavior remains a manual smoke test because it depends on the configured Codex model and tools.
