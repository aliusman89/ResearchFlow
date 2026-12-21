"""Contract partitions, actual phase integration and concurrent operation checks."""
from dataclasses import FrozenInstanceError
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, get_ident
from types import SimpleNamespace
from unittest.mock import patch, Mock
import json
import unittest

import main
import utils
import tools
from events import WorkflowEventHandler
from researchflow.domain import Telemetry, EvidenceLedger, Topic, valid_source
from researchflow.policy import Rule, PolicyEngine, PolicySyntaxError, parse_script, default_policy
from researchflow.concurrent_tools import execute_batch, evaluate_tool


def model_response(value):
    text = value if isinstance(value, str) else json.dumps(value)
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


class DomainTests(unittest.TestCase):
    def test_partitions_and_immutable(self):
        for count in (0, 1, 3, 4, 100):
            self.assertEqual(Telemetry(sources_count=count).sources_count, count)
        for value in (-1, True, 1.5, "1"):
            with self.assertRaises(ValueError):
                Telemetry(sources_count=value)
        with self.assertRaises(ValueError):
            Telemetry(human_approved=1)
        t = Telemetry()
        with self.assertRaises(FrozenInstanceError):
            t.sources_count = 9

    def test_recursive_tree_and_defensive_copy(self):
        children = [Topic("leaf")]
        tree = Topic("root", children)
        children.append(Topic("later"))
        self.assertEqual(tree.route("root"), ("root",))
        self.assertEqual(tree.route("leaf"), ("root", "leaf"))
        self.assertEqual(tree.route("later"), ())
        self.assertEqual(tree.route("missing"), ())
        with self.assertRaises(ValueError):
            tree.route("")

    def test_ledger_atomicity(self):
        ledger = EvidenceLedger()
        source_list = ["https://example.org/a"]
        ledger.add("evidence", source_list, ["A"])
        source_list.append("https://example.org/b")
        before = ledger.snapshot()
        with self.assertRaises(ValueError):
            ledger.add("bad", ["not a URL"], ["A"])
        self.assertEqual(ledger.snapshot(), before)
        with ThreadPoolExecutor(max_workers=8) as pool:
            tuple(pool.map(lambda _: ledger.add("more", ["https://example.org/a"], ["A"]), range(100)))
        self.assertEqual(ledger.snapshot()[1], ("https://example.org/a",))

    def test_source_syntax_not_truth(self):
        for value in ("https://example.org", "http://arxiv.org/abs/1"):
            self.assertTrue(valid_source(value))
        for value in ("not a URL", "ftp://x", "https://", "https://[bad", None):
            self.assertFalse(valid_source(value))


class PolicyTests(unittest.TestCase):
    def test_actual_antlr_and_recovery(self):
        self.assertEqual(len(default_policy().rules), 10)
        invalid = ["", "RULE q: IF source < 3 THEN search_more",
                   "RULE q: IF sources_count = 3 THEN search_more",
                   "RULE q: IF human_approved < true THEN ask_user",
                   "RULE q: IF sources_count < true THEN search_more",
                   "RULE q: IF sources_count < 3 THEN evil",
                   "RULE 1q: IF sources_count < 3 THEN search_more",
                   "RULE q: IF sources_count < 3 THEN search_more @",
                   "RULE q: IF sources_count < 3 THEN search_more RULE q: IF sources_count < 2 THEN search_more"]
        for script in invalid:
            with self.subTest(script=script), self.assertRaises(PolicySyntaxError):
                parse_script(script)
        self.assertEqual(len(parse_script("RULE q: IF sources_count < 3 THEN search_more")), 1)

    def test_numeric_partition_and_boolean(self):
        expected = {"<": (True, False, False), ">": (False, False, True),
                    "<=": (True, True, False), ">=": (False, True, True),
                    "==": (False, True, False), "!=": (True, False, True)}
        for op, results in expected.items():
            rule = Rule("q", "sources_count", op, 3, "search_more")
            self.assertEqual(tuple(rule.matches(Telemetry(sources_count=n)) for n in (2,3,4)), results)
        self.assertTrue(Rule("q", "human_approved", "!=", True, "request_review").matches(Telemetry(human_approved=False)))

    def test_all_ten_actions_and_custom_data(self):
        state = Telemetry(sources_count=1, research_attempts=4, research_angles=7,
                          needs_clarification=True, research_sufficient=False,
                          tool_failed=True, search_results_empty=True, source_valid=False,
                          human_approved=False, report_ready=True)
        self.assertEqual(len(default_policy().actions(state)), 10)
        custom = PolicyEngine(parse_script("RULE custom: IF sources_count == 2 THEN search_more"))
        self.assertEqual(custom.actions(Telemetry(sources_count=1)), ())
        self.assertEqual(custom.actions(Telemetry(sources_count=2)), ("search_more",))


class ConcurrencyTests(unittest.TestCase):
    def test_actual_parallel_calls_and_order(self):
        gate = Barrier(2)
        owner = get_ident()
        def worker(query):
            self.assertNotEqual(owner, get_ident())
            gate.wait(timeout=2)
            return query
        results = execute_batch([("web_search", {"query": "first"}), ("web_search", {"query": "second"})], {"web_search": worker})
        self.assertEqual(tuple(r.text for r in results), ("first", "second"))

    def test_retry_empty_unknown(self):
        fn = Mock(side_effect=["Error: timeout", "actual data"])
        self.assertEqual(evaluate_tool(fn, {}), "actual data")
        self.assertEqual(fn.call_count, 2)
        self.assertIn("revise the query", evaluate_tool(lambda: "No results found.", {}))
        self.assertIn("unknown tool", execute_batch([("unknown", {})], {})[0].text)


class RealWorkflowTests(unittest.TestCase):
    def test_original_phases_use_real_tool_adapter_and_synthesis(self):
        """Run genuine original phase functions; only Gemini/Tavily boundary is mocked."""
        understanding = {"topic":"topic", "aspects":["aspect"], "constraints":[], "assumptions":[],
                         "needs_clarification":False, "clarifying_questions":[]}
        plan = {"research_angles":[{"angle":"A","success_criteria":"evidence"}]}
        tool_call = {"candidates":[{"content":{"parts":[{"functionCall":{"name":"web_search","args":{"query":"topic"}}}]}}]}
        angle = {"final_summary":"evidence obtained", "sources_used":["https://example.org/a","https://example.org/b","https://example.org/c"]}
        reflection = {"is_sufficient":True,"new_angles":[]}
        replies = [model_response(understanding), model_response(plan), tool_call,
                   model_response(angle), model_response(reflection), model_response("# Actual model report")]
        config = SimpleNamespace(MAX_TOOL_ITERATIONS=5, GEMINI_MODEL="model",
                                 THINKING_LEVEL="medium", GEMINI_API_KEY="test", TAVILY_API_KEY="test")
        phase_events, tool_events = [], []
        handler = WorkflowEventHandler(on_phase_update=phase_events.append,on_tool_call=tool_events.append)
        def post(*args, **kwargs):
            response = Mock()
            if "tavily.com" in kwargs.get("url", ""):
                response.json.return_value = {"results":[{"title":"actual response fixture","url":"https://example.org/a","content":"evidence"}]}
            else:
                response.json.return_value = replies.pop(0)
            return response
        with patch.object(utils, "get_config", return_value=config), patch.object(tools,"get_config",return_value=config), patch("requests.post", side_effect=post) as transport:
            final = main.run_worklow("topic", event_handler=handler, strict=True, approve_report=lambda sources: len(sources)==3)
        self.assertEqual(final, "# Actual model report")
        self.assertEqual(len(replies), 0)
        self.assertEqual(len(tool_events), 1)
        self.assertEqual(tool_events[0].tool_name, "web_search")
        self.assertEqual(transport.call_count, 7)
        self.assertTrue(any(e.phase_number == "5" for e in phase_events))
        payloads = [c.kwargs["json"] for c in transport.call_args_list if "generativelanguage" in c.kwargs["url"]]
        self.assertIn("evidence obtained", str(payloads[-1]))
        self.assertIn("https://example.org/a", str(payloads[-1]))

    def test_strict_rejects_approval_and_insufficient_evidence(self):
        plan = {"research_angles": [{"angle":"A","success_criteria":"evidence"}]}
        with patch.object(main,"phase_1_fn",return_value={"needs_clarification":False}), \
             patch.object(main,"phase_2_fn",return_value=plan), \
             patch.object(main,"phase_3_fn",return_value=("evidence", ["https://e.org/a","https://e.org/b","https://e.org/c"], ["A"])), \
             patch.object(main,"phase_4_fn",return_value={"is_sufficient":True,"new_angles":[]}), \
             patch.object(main,"phase_5_fn") as synthesis:
            with self.assertRaisesRegex(ValueError, "approval"):
                main.run_worklow("q", strict=True, approve_report=lambda _:False)
            synthesis.assert_not_called()
        with patch.object(main,"phase_1_fn",return_value={"needs_clarification":False}), \
             patch.object(main,"phase_2_fn",return_value=plan), \
             patch.object(main,"phase_3_fn",return_value=("evidence", ["invalid"], ["A"])) as research, \
             patch.object(main,"phase_4_fn",return_value={"is_sufficient":False,"new_angles":[]}), \
             patch.object(main,"phase_5_fn") as synthesis:
            with self.assertRaisesRegex(ValueError, "insufficient"):
                main.run_worklow("q",strict=True,approve_report=lambda _:True)
            self.assertEqual(research.call_count,4)
            synthesis.assert_not_called()

    def test_standard_two_round_limit_and_original_clarification(self):
        plan = {"research_angles": [{"angle":"A","success_criteria":"evidence"}]}
        with patch.object(main,"phase_1_fn",return_value={"needs_clarification":True}), \
             patch.object(main,"phase_1_1_fn",return_value={}) as clarify, \
             patch.object(main,"phase_2_fn",return_value=plan), \
             patch.object(main,"phase_3_fn",return_value=("evidence", ["https://e.org/a"], ["A"])) as research, \
             patch.object(main,"phase_4_fn",return_value={"is_sufficient":False,"new_angles":[]}), \
             patch.object(main,"phase_5_fn",return_value="report"):
            result = main.run_worklow("q",user_clarification="answer")
            self.assertIn("incomplete",result)
            self.assertEqual(research.call_count,2)
            self.assertEqual(clarify.call_args.kwargs["user_answer"], "answer")


if __name__ == "__main__":
    unittest.main()
