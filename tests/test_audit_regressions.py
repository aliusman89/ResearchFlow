"""Review-driven regression tests; all external service calls are simulated."""
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch, Mock
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
import main
import utils
import config
from researchflow.policy import PolicyEngine, PolicySyntaxError, parse_script
from researchflow.domain import Telemetry, EvidenceLedger, Topic

class ProtocolTests(TestCase):
    def test_thought_and_text_parts(self):
        response = {"candidates":[{"content":{"parts":[{"text":"internal", "thought":True},{"text":"first "},{"text":"second"}]}}]}
        self.assertEqual(utils.extract_content(response), "first second")

    def test_function_call_with_thought_and_id(self):
        parts = [{"text":"internal","thought":True},{"functionCall":{"name":"web_search","args":{"query":"q"},"id":"call-1"},"thoughtSignature":"sig"}]
        response = {"candidates":[{"content":{"parts":parts}}]}
        final = {"candidates":[{"content":{"parts":[{"text":"done"}]}}]}
        with patch.object(utils,"get_config",return_value=SimpleNamespace(MAX_TOOL_ITERATIONS=2)), \
             patch.object(utils,"generate_response",side_effect=[response,final]) as model, \
             patch.dict(utils.available_functions,{"web_search":lambda query:"result"}):
            self.assertEqual(utils.generate_response_with_fn_calls([{"role":"user","parts":[{"text":"q"}]}]),"done")
        messages = model.call_args.kwargs["messages"]
        self.assertEqual(messages[-2]["parts"], parts)
        self.assertEqual(messages[-1]["parts"][0]["functionResponse"]["id"],"call-1")

    def test_invalid_json_is_safe(self):
        for value in ("[]","null","42","{}", "invalid-private-payload"):
            if value == "{}":
                self.assertEqual(utils.convert_response_to_json(value), {})
            else:
                with self.assertRaises(ValueError): utils.convert_response_to_json(value)

    def test_blank_message_rejected(self):
        with self.assertRaises(ValueError): utils.prepare_message()

class AuditTests(TestCase):
    def test_invalid_policy_members(self):
        with self.assertRaises(PolicySyntaxError): PolicyEngine((object(),))

    def test_config_rejects_placeholder(self):
        with patch.dict("os.environ",{"GEMINI_API_KEY":"your_gemini_api_key_here","TAVILY_API_KEY":"your_tavily_api_key_here"},clear=True), \
             patch.object(config.Config,"_load_env_file"), patch.dict("sys.modules",{"streamlit":None}):
            with self.assertRaises(config.ConfigurationError): config.Config()

    def test_config_singleton_is_coherent(self):
        class Fresh(config.Config):
            def __init__(self):
                import time
                time.sleep(.01)
        with ThreadPoolExecutor(max_workers=10) as pool:
            values=list(pool.map(lambda _:Fresh.get_instance(),range(40)))
        self.assertTrue(all(v is values[0] for v in values))

    def test_ledger_rejects_scalar_string_collections(self):
        ledger=EvidenceLedger()
        with self.assertRaises(ValueError): ledger.add("summary", [], "angle")
        self.assertEqual(ledger.snapshot(),("",(),()))

    def test_nested_route_and_first_match(self):
        tree=Topic("root",(Topic("left",(Topic("shared"),)),Topic("right",(Topic("shared"),))))
        self.assertEqual(tree.route("shared"),("root","left","shared"))

    def test_custom_policy_controls_real_workflow(self):
        policy=PolicyEngine(parse_script("RULE single: IF research_attempts >= 1 THEN stop_research RULE publish: IF report_ready == true THEN generate_report"))
        plan={"research_angles":[{"angle":"A","success_criteria":"evidence"}]}
        with patch.object(main,"phase_1_fn",return_value={"needs_clarification":False}), \
             patch.object(main,"phase_2_fn",return_value=plan), \
             patch.object(main,"phase_3_fn",return_value=("summary",["https://e.org/a"],["A"])) as research, \
             patch.object(main,"phase_4_fn",return_value={"is_sufficient":False}), \
             patch.object(main,"phase_5_fn",return_value="report"):
            self.assertIn("incomplete", main.run_worklow("q",policy=policy))
            self.assertEqual(research.call_count,1)

    def test_invalid_cli_policy_rejected_before_api(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"bad.rr"
            path.write_text("invalid",encoding="utf-8")
            with patch("sys.argv",["main.py","--check-policy","--policy",str(path)]), patch.object(main,"get_config") as cfg:
                self.assertNotEqual(main.main(),0)
                cfg.assert_not_called()
