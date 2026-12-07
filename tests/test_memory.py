import unittest
from lab.memory import MemoryKind, MemoryScope, MemoryStore, Retention, WorkingMemory

class MemoryTests(unittest.TestCase):
    def test_context_is_not_persisted_automatically(self):
        store = MemoryStore()
        _task_context = "User prefers concise weather summaries"
        self.assertEqual(store.all_records(), ())

    def test_semantic_episodic_retrieval_is_scoped(self):
        store = MemoryStore()
        store.remember("The user prefers metric units", kind=MemoryKind.SEMANTIC,
                       scope=MemoryScope.USER, now=10, tags=("weather",))
        store.remember("Agent used the radar tool successfully", kind=MemoryKind.EPISODIC,
                       scope=MemoryScope.AGENT, now=11)
        result = store.retrieve("metric weather", now=12, scope=MemoryScope.USER)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].kind, MemoryKind.SEMANTIC)

    def test_short_term_expires_and_long_term_persists(self):
        store = MemoryStore()
        self.assertIsNone(store.remember("working", kind=MemoryKind.WORKING,
                                         scope=MemoryScope.AGENT, now=10))
        short = store.remember("Temporary radar focus", kind=MemoryKind.EPISODIC,
                               scope=MemoryScope.AGENT, now=10,
                               retention=Retention.SHORT_TERM, ttl_seconds=30)
        long = store.remember("Organization review process", kind=MemoryKind.SEMANTIC,
                              scope=MemoryScope.ORGANIZATION, now=10)
        self.assertEqual([r.id for r in store.retrieve("radar", now=20)], [short.id])
        self.assertEqual(store.retrieve("radar", now=40), [])
        self.assertEqual([r.id for r in store.retrieve("review process", now=40)], [long.id])

    def test_extraction_requires_confirmation_and_rejects_sensitive_data(self):
        store = MemoryStore()
        records = store.extract([
            {"content": "User prefers Portuguese", "confirmed": True},
            {"content": "raw context", "confirmed": False},
            {"content": "private token", "confirmed": True, "sensitive": True},
        ], now=1)
        self.assertEqual([r.content for r in records], ["User prefers Portuguese"])

    def test_summary_is_relevant_and_bounded(self):
        store = MemoryStore()
        store.remember("Uses metric units for weather", kind=MemoryKind.SEMANTIC,
                       scope=MemoryScope.USER, now=1)
        summary = store.summarize("weather metric", now=2, max_chars=40)
        self.assertTrue(summary.startswith("[user/semantic]"))
        self.assertLessEqual(len(summary), 40)

    def test_forget_and_expiry_sweep(self):
        store = MemoryStore()
        stable = store.remember("Stable preference", kind=MemoryKind.SEMANTIC,
                                scope=MemoryScope.USER, now=1)
        store.remember("Short event", kind=MemoryKind.EPISODIC, scope=MemoryScope.AGENT,
                       now=1, retention=Retention.SHORT_TERM, ttl_seconds=1)
        self.assertTrue(store.forget(stable.id))
        self.assertEqual(store.forget_expired(now=3), 1)
        self.assertEqual(store.all_records(), ())

    def test_working_memory_is_volatile(self):
        working = WorkingMemory()
        working.set("last_tool_result", "12")
        self.assertEqual(working.get("last_tool_result"), "12")
        working.clear()
        self.assertIsNone(working.get("last_tool_result"))

    def test_scope_filters_organization_memory(self):
        store = MemoryStore()
        store.remember("Organization requires reviewers", kind=MemoryKind.SEMANTIC,
                       scope=MemoryScope.ORGANIZATION, now=1)
        self.assertEqual(store.retrieve("reviewers", now=2, scope=MemoryScope.USER), [])
        self.assertEqual(len(store.retrieve("reviewers", now=2,
                                            scope=MemoryScope.ORGANIZATION)), 1)

    def test_short_term_requires_ttl(self):
        with self.assertRaises(ValueError):
            MemoryStore().remember("temporary", kind=MemoryKind.EPISODIC,
                                   scope=MemoryScope.AGENT, now=1,
                                   retention=Retention.SHORT_TERM)

if __name__ == "__main__":
    unittest.main()
