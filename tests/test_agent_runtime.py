import unittest
from lab.agent_runtime import AgentPolicy, Tool, run_agent

class AgentRuntimeTests(unittest.TestCase):
    def test_observe_decide_act_then_finish(self):
        seen = []
        decisions = iter([
            {"type": "tool", "name": "lookup", "input": {"key": "wind"}},
            {"type": "finish", "output": "wind is 12 km/h"},
        ])
        def decide(task, state, trace):
            seen.append(state["last_observation"])
            return next(decisions)
        result = run_agent("Find wind", {"lookup": Tool("lookup", lambda args: 12)}, decide)
        self.assertEqual((result.status, result.answer, result.tool_calls),
                         ("completed", "wind is 12 km/h", 1))
        self.assertEqual(seen[1], {"result": 12})

    def test_iteration_limit_terminates(self):
        result = run_agent("loop", {}, lambda *args: {"type": "tool", "name": "missing"},
                           AgentPolicy(max_iterations=2))
        self.assertEqual(result.status, "max_iterations")
        self.assertEqual(len(result.trace), 2)

    def test_tool_budget_stops_before_call(self):
        called = []
        result = run_agent("use", {"lookup": Tool("lookup", lambda args: called.append(args))},
                           lambda *args: {"type": "tool", "name": "lookup"},
                           AgentPolicy(max_tool_calls=0))
        self.assertEqual(result.status, "budget_exhausted")
        self.assertEqual(called, [])

    def test_disallowed_tool_is_not_executed(self):
        called = []
        result = run_agent("write", {"write": Tool("write", lambda args: called.append(args))},
                           lambda *args: {"type": "tool", "name": "write"},
                           AgentPolicy(allowed_tools=frozenset({"read"})))
        self.assertEqual(result.status, "permission_denied")
        self.assertEqual(called, [])

    def test_sensitive_tool_requires_approval(self):
        called = []
        result = run_agent("send", {"send": Tool("send", lambda args: called.append(args),
                                                 requires_approval=True)},
                           lambda *args: {"type": "tool", "name": "send"})
        self.assertEqual(result.status, "approval_required")
        self.assertEqual(called, [])

    def test_approved_tool_runs(self):
        result = run_agent("send", {"send": Tool("send", lambda args: "sent",
                                                 requires_approval=True)},
                           lambda *args: {"type": "tool", "name": "send"},
                           approval=lambda tool, action: True)
        self.assertEqual(result.trace[0].observation, "sent")

    def test_retry_is_bounded_and_opt_in(self):
        attempts = []
        def flaky(args):
            attempts.append(1)
            if len(attempts) == 1:
                raise TimeoutError("temporary")
            return "ok"
        result = run_agent("retry", {"lookup": Tool("lookup", flaky, retryable=True, max_retries=2)},
                           lambda task, state, trace: (
                               {"type": "tool", "name": "lookup"} if not trace
                               else {"type": "finish", "output": "done"}),
                           AgentPolicy(max_retries_per_tool=1))
        self.assertEqual(result.status, "completed")
        self.assertEqual((len(attempts), result.trace[0].attempts), (2, 2))

    def test_invalid_action_is_reported(self):
        result = run_agent("bad", {}, lambda *args: {"type": "maybe"})
        self.assertEqual(result.status, "invalid_action")

if __name__ == "__main__":
    unittest.main()
