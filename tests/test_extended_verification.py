"""Additional whitebox, adapter and CLI checks with no network or credentials."""
from unittest import TestCase
from unittest.mock import Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import get_ident
from dataclasses import FrozenInstanceError
import tools
import main
import utils
from events import PhaseEvent, PhaseStatus
from researchflow.domain import EvidenceLedger, Telemetry
from researchflow.policy import PolicyEngine, parse_script
from researchflow.concurrent_tools import execute_batch

class WhiteboxChecks(TestCase):
    def test_rep_assertion_detects_corruption(self):
        ledger=EvidenceLedger()
        ledger._sources["bad URL"]=None  # deliberate whitebox corruption
        with self.assertRaises(AssertionError): ledger.snapshot()

    def test_event_nested_mapping_cannot_mutate(self):
        payload={"nested":{"values":[1,2]}}
        event=PhaseEvent("1","Understanding",PhaseStatus.RUNNING,payload)
        payload["nested"]["values"].append(3)
        self.assertEqual(event.data["nested"]["values"],(1,2))
        with self.assertRaises(TypeError): event.data["nested"]["new"]=4
        with self.assertRaises(FrozenInstanceError): event.message="changed"

    def test_policy_copy_and_order(self):
        rules=list(parse_script("RULE a: IF sources_count < 3 THEN search_more RULE b: IF sources_count < 3 THEN continue_research"))
        engine=PolicyEngine(rules)
        rules.clear()
        self.assertEqual(engine.actions(Telemetry()),("search_more","continue_research"))

    def test_worker_input_snapshot(self):
        args={"query":["original"]}
        def mutate(query):
            query.append("mutated")
            return str(query)
        self.assertIn("mutated",execute_batch([("mock",args)],{"mock":mutate})[0].text)
        self.assertEqual(args,{"query":["original"]})

    def test_custom_policy_forwarded_to_tool_batch(self):
        engine=PolicyEngine(parse_script("RULE do_not_retry: IF tool_failed == false THEN retry_tool"))
        fn=Mock(return_value="Error: timeout")
        execute_batch([("mock",{})],{"mock":fn},policy=engine)
        fn.assert_called_once()

class AdapterTests(TestCase):
    def test_arxiv_xml_adapter(self):
        response=Mock()
        response.content=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Paper</title><summary>Abstract text</summary><published>2025-01-01</published><author><name>A</name></author><id>https://arxiv.org/abs/1234</id></entry></feed>'
        with patch("tools.requests.get",return_value=response) as http:
            result=tools.arxiv_search("topic")
        self.assertIn("Paper",result); self.assertIn("https://arxiv.org/abs/1234",result)
        self.assertEqual(http.call_args.kwargs["timeout"],30)

    def test_html_and_jina_fallback(self):
        response=Mock(text="<html><script>ignore</script><p>"+"useful content "*30+"</p></html>")
        with patch("tools.requests.get",return_value=response):
            result=tools.fetch_url("https://example.org")
        self.assertIn("useful content",result); self.assertNotIn("ignore",result)
        with patch.object(tools,"fetch_webpage",return_value="short"), patch.object(tools,"fetch_url_using_jina",return_value="rendered") as fallback:
            self.assertEqual(tools.fetch_url("https://example.org"),"rendered")
        fallback.assert_called_once()

    def test_pdf_adapter(self):
        import pymupdf as fitz
        doc=fitz.open()
        doc.new_page().insert_text((72,72),"Research evidence")
        data=doc.tobytes(); doc.close()
        response=Mock(content=data)
        with patch("tools.requests.get",return_value=response):
            self.assertIn("Research evidence",tools.fetch_pdf("https://example.org/report.pdf"))

    def test_cli_valid_policy_without_credentials(self):
        with patch("sys.argv",["main.py","--check-policy"]), patch.object(main,"get_config") as cfg:
            self.assertEqual(main.main(),0)
            cfg.assert_not_called()

    def test_url_routing_uses_hostname_and_path(self):
        with patch.object(tools,"fetch_arxiv_paper",return_value="paper") as arxiv, patch.object(tools,"fetch_pdf",return_value="pdf") as pdf:
            self.assertEqual(tools.fetch_url("https://arxiv.org/abs/123"),"paper")
            self.assertEqual(tools.fetch_url("https://example.org/arxiv/report.PDF?x=1"),"pdf")
            self.assertIn("invalid",tools.fetch_url("file:///private"))
            arxiv.assert_called_once()
            pdf.assert_called_once()
