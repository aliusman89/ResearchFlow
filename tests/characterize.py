"""Deterministic external-boundary characterization of original and modified revisions."""
import json
from types import SimpleNamespace
from unittest.mock import Mock, patch
from contextlib import redirect_stdout
from io import StringIO
import main
import tools
import utils

def response(text):
    return {"candidates": [{"content": {"parts": [{"text": text if isinstance(text, str) else json.dumps(text)}]}}]}

def run():
    reply = [
        response({"topic":"focused topic", "aspects":["A"], "constraints":[], "assumptions":[], "needs_clarification":False,"clarifying_questions":[]}),
        response({"research_angles":[{"angle":"A","success_criteria":"evidence"}]}),
        {"candidates":[{"content":{"parts":[{"functionCall":{"name":"web_search","args":{"query":"topic"}}}]}}]},
        response({"final_summary":"known evidence","sources_used":["https://example.org/a","https://example.org/b","https://example.org/c"]}),
        response({"is_sufficient":True,"new_angles":[]}), response("# Report")]
    config = SimpleNamespace(MAX_TOOL_ITERATIONS=5,GEMINI_MODEL="model",THINKING_LEVEL="medium",GEMINI_API_KEY="mock",TAVILY_API_KEY="mock")
    endpoints = []
    def post(*args, **kwargs):
        obj = Mock()
        if "tavily.com" in kwargs["url"]:
            endpoints.append("Tavily search")
            obj.json.return_value = {"results":[{"title":"source","url":"https://example.org/a","content":"evidence"}]}
        else:
            endpoints.append("Gemini")
            obj.json.return_value = reply.pop(0)
        return obj
    with redirect_stdout(StringIO()), patch.object(utils,"get_config",return_value=config), patch.object(tools,"get_config",return_value=config), patch("requests.post",side_effect=post):
        report = main.run_worklow("focused query")
    assert not reply and report == "# Report"
    return {"report": report, "endpoint_sequence": endpoints}

if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True))
