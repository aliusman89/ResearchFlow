"""Reproduce upstream defects using deterministic mocked research steps."""
import unittest
from unittest.mock import patch
import main
from events import WorkflowEventHandler, PhaseStatus
import utils

class BaselineRegressions(unittest.TestCase):
    def test_reflection_retains_first_round_sources(self):
        understanding = {"needs_clarification": False, "topic": "test"}
        plan = {"research_angles": [{"angle": "A", "success_criteria": "evidence"}]}
        followup = {"is_sufficient": False, "new_angles": [{"angle": "B", "success_criteria": "evidence"}]}
        with patch.object(main, "phase_1_fn", return_value=understanding), \
             patch.object(main, "phase_2_fn", return_value=plan), \
             patch.object(main, "phase_3_fn", side_effect=[("first", ["https://example.org/a"], ["A"]), ("second", ["https://example.org/b", "https://example.org/c"], ["B"])]), \
             patch.object(main, "phase_4_fn", side_effect=[followup, {"is_sufficient": True, "new_angles": []}]), \
             patch.object(main, "phase_5_fn", return_value="report") as synthesize:
            main.run_worklow("topic")
            self.assertEqual(synthesize.call_args.args[2], ["https://example.org/a", "https://example.org/b", "https://example.org/c"])

    def test_event_snapshot_does_not_alias_nested_argument(self):
        emitted = []
        handler = WorkflowEventHandler(on_tool_call=emitted.append)
        args = {"query": ["first"]}
        handler.emit_tool_call("web_search", args, "result")
        args["query"].append("mutated")
        self.assertEqual(tuple(emitted[0].arguments["query"]), ("first",))

    def test_last_iteration_text_is_not_discarded(self):
        from types import SimpleNamespace
        with patch.object(utils, "get_config", return_value=SimpleNamespace(MAX_TOOL_ITERATIONS=1)), \
             patch.object(utils, "generate_response", side_effect=[{"candidates":[{"content":{"parts":[{"text":"final"}]}}]}, {"candidates":[{"content":{"parts":[{"text":"wrong extra call"}]}}]}]) as model:
            self.assertEqual(utils.generate_response_with_fn_calls([{"role":"user","parts":[{"text":"question"}]}]), "final")
            self.assertEqual(model.call_count, 1)

if __name__ == "__main__":
    unittest.main()
