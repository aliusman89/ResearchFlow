import requests
from tools import web_search, arxiv_search, fetch_url
from function_declarations import web_search_dec, fetch_url_dec, arxiv_search_dec
from config import get_config
from copy import deepcopy
from researchflow.concurrent_tools import execute_batch
import json

available_functions = {
  'web_search': web_search,
  'arxiv_search': arxiv_search,
  'fetch_url' : fetch_url,
}

def generate_response(messages, model=None, thinking_level=None, tools=None):
    """Call the original Gemini API. Requires valid configuration and model messages."""
    try:
      config = get_config()
      model = model or config.GEMINI_MODEL
      thinking_level = thinking_level or config.THINKING_LEVEL
      url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={config.GEMINI_API_KEY}"
      headers = {
          "Content-Type": "application/json",
      }

      payload = {
          "contents": messages,
          "generationConfig": {
              "thinkingConfig": {
                  "thinkingLevel": thinking_level
              },
          }
      }

      if tools:
        payload["tools"] = [
              {"functionDeclarations": tools}
          ]

      response = requests.post(url=url, headers=headers, json=payload, timeout=90)
      response.raise_for_status()
      return response.json()
    
    except Exception as e:
      raise RuntimeError(f"Failed to generate response: {type(e).__name__}") from None

def prepare_message(user_message="", model_message="", tool_calls=None, tools_response=None):
    """Require exactly one nonempty message variant; return a detached protocol object.

    Raises ValueError for zero or multiple variants. The caller retains ownership.
    """
    if sum(bool(v) for v in (user_message, model_message, tool_calls, tools_response)) != 1:
        raise ValueError("Exactly one nonempty message variant required")
    if user_message:
        return {"role":"user", "parts":[{"text":user_message}]}
    if model_message:
        return {"role":"model", "parts":[{"text":model_message}]}
    if tool_calls:
        return {"role":"model", "parts":deepcopy(tool_calls)}
    return {"role":"user", "parts":deepcopy(tools_response)}


def extract_content(response):
    """Return all candidate parts for tool calls, else joined visible text.

    Raises ValueError for a malformed, blocked or empty response. Metadata and
    signatures are retained in tool-call protocol history, not in report text.
    """
    try:
        parts = response["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError, TypeError):
        raise ValueError("Missing model candidate content") from None
    if not isinstance(parts, list) or not parts or not all(isinstance(p, dict) for p in parts):
        raise ValueError("Invalid model candidate parts")
    if any("functionCall" in p for p in parts):
        return deepcopy(parts)
    text = "".join(p["text"] for p in parts if not p.get("thought") and isinstance(p.get("text"), str))
    if not text.strip():
        raise ValueError("Model returned no visible text")
    return text


def convert_response_to_json(content):
    """Return a JSON object; reject nonobjects or malformed text without logging raw data."""
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Expected nonempty JSON text")
    if "```json" in content:
        content = content.split("```json", 1)[1].split("```", 1)[0].strip()
    try:
        result = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid model JSON at line {exc.lineno}, column {exc.colno}") from None
    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object")
    return result


def generate_response_with_fn_calls(conv_messsages, event_handler=None, max_iterations=None, *, policy=None):
    """Run the original Gemini tool protocol; preserve caller history and result order.

    Requires a positive iteration limit and valid initial message list. Returns
    final model text, or raises for malformed/exhausted protocol. Independent
    actual tool calls run concurrently; callbacks execute on the caller thread.
    """
    config = get_config()
    limit = config.MAX_TOOL_ITERATIONS if max_iterations is None else max_iterations
    if type(limit) is not int or limit <= 0:
        raise ValueError("Tool iteration limit must be positive")
    messages = deepcopy(conv_messsages)
    for _ in range(limit):
        response = generate_response(messages=messages, thinking_level="medium",
                                     tools=[web_search_dec, arxiv_search_dec, fetch_url_dec])
        content = extract_content(response)
        if isinstance(content, str):
            return content
        if not isinstance(content, list) or not content:
            raise ValueError("Invalid model tool response")
        messages.append(prepare_message(tool_calls=content))
        calls = []
        call_ids = []
        for part in content:
            if "functionCall" not in part:
                continue
            call = part.get("functionCall")
            if not isinstance(call, dict) or not isinstance(call.get("name"), str) or not isinstance(call.get("args", {}), dict):
                raise ValueError("Malformed tool call")
            calls.append((call["name"], call.get("args", {})))
            call_ids.append(call.get("id"))
        results = []
        for result in execute_batch(calls, available_functions, policy=policy):
            name, args = calls[result.index]
            if event_handler:
                event_handler.emit_tool_call(name, args, result.text)
            reply = {"name": name, "response": {"result": result.text}}
            if call_ids[result.index] is not None:
                reply["id"] = call_ids[result.index]
            results.append({"functionResponse": reply})
        messages.append(prepare_message(tools_response=results))
    final = extract_content(generate_response(messages=messages, thinking_level="medium", tools=[]))
    if not isinstance(final, str):
        raise ValueError("Model did not return a final text summary")
    return final
