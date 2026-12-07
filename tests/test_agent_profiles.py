import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {"general.toml", "planner.toml", "executor.toml",
            "reviewer.toml", "supervisor.toml", "memory_specialist.toml"}

class AgentProfileTests(unittest.TestCase):
    def test_profiles_are_valid_toml_with_required_fields(self):
        self.assertEqual({p.name for p in ROOT.glob("*.toml")}, PROFILES)
        names = set()
        for path in ROOT.glob("*.toml"):
            with path.open("rb") as stream:
                profile = tomllib.load(stream)
            self.assertTrue(profile["name"])
            self.assertTrue(profile["description"])
            self.assertTrue(profile["developer_instructions"])
            self.assertNotIn(profile["name"], names)
            names.add(profile["name"])

    def test_specialists_cover_their_contracts(self):
        expectations = {
            "planner.toml": ("planning", "termination", "budget"),
            "executor.toml": ("bounded loop", "retry", "approval"),
            "reviewer.toml": ("without editing", "tests", "memory"),
            "supervisor.toml": ("delegate", "budget", "completion condition"),
            "memory_specialist.toml": ("working", "retrieval", "forget"),
        }
        for filename, phrases in expectations.items():
            with (ROOT / filename).open("rb") as stream:
                profile = tomllib.load(stream)
            text = profile["developer_instructions"].casefold()
            for phrase in phrases:
                self.assertIn(phrase, text, f"{filename} missing {phrase!r}")

if __name__ == "__main__":
    unittest.main()
