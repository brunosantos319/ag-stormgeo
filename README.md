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
- lab/memory.py demonstrates working, semantic, episodic, and procedural memory; short- and long-term retention; private and shared access; user, agent, and organizational scope; explicit extraction; retrieval; summarization; expiry; and forgetting.

The implementation is intentionally small and deterministic, not a production LLM runtime or vector database. Its memory store lives only in process memory: long-term means no configured expiry in this example, not durable storage across restarts. Memory stores selected state or experience; RAG retrieves source material for a task. They can be used together.

## Memory types and dimensions

These labels describe different aspects of memory, so they can combine rather than compete with one another:

| Type or dimension | What it does | Example |
| --- | --- | --- |
| Working (short-term) | Keeps information active for the current task, such as the current goal or latest tool result. It is temporary. | The current radar location while generating a report. |
| Long-term retention | Keeps a selected memory available beyond a short task window. This describes retention time, not the kind of information stored. | A durable preference, if the storage system persists it. |
| Semantic | Stores general facts, preferences, and rules without depending on one specific event. | The user prefers metric units. |
| Episodic | Stores a particular event with its time, context, and outcome. | The radar request failed yesterday because the service timed out. |
| Procedural | Stores how to do something: steps, tool-use patterns, or a runbook. | Check the radar service, retry once, then report the result. |
| Shared access | Makes a memory available to more than one agent. This is an access property; shared memory can be semantic, episodic, or procedural. | Several agents can read the organization's review checklist. |

For example, a review checklist can be **semantic** (the rule itself), **procedural** (the steps to follow), **long-term**, and **shared** at the same time. An event describing one failed review is **episodic**. A task's current checklist progress belongs in **working memory**.

In the Python lab, `WorkingMemory` is volatile task state. `MemoryStore` represents semantic, episodic, and procedural records; `Retention` sets expiry behavior, and `MemorySharing` labels records as private or shared for retrieval. The lab is a single-process teaching model: it does not provide durable persistence, separate agent identities, or production access control.

## Run checks

Requires Python 3.11 or newer.

```sh
python3 -m unittest discover -s tests -v
```

Tests cover runtime control flow, memory policies, and TOML profile contracts. Live model behavior remains a manual smoke test because it depends on the configured Codex model and tools.
