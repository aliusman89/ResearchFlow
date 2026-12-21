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
    """Construct a protocol message; copy mutable tool data."""
    
    if user_message:
       return {"role":"user", "parts":[{"text":user_message}]} 
    elif model_message:
       return {"role":"model", "parts":[{"text":model_message}]}
    elif tool_calls:
       return {"role":"model", "parts":deepcopy(tool_calls)}
    elif tools_response:
       return {"role":"user", "parts":deepcopy(tools_response)}
    
def extract_content(response):
    try:
        candidate = response["candidates"][0]
        content = candidate["content"]
        parts = content["parts"]

        # check if text is present
        if "text" in parts[0]:
            return parts[0]["text"]
        
        # if text not present, return fn calls
        return parts

    except Exception as e:
        raise Exception(f"Failed to generate response: {str(e)}")

def convert_response_to_json(content):
    try:
        # Handle markdown code blocks
        if isinstance(content, str) and "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()

        # If content is not a string, convert it
        if not isinstance(content, str):
            raise ValueError(f"Expected string content, got {type(content)}")

        # Try to parse JSON
        if not content.strip():
            raise ValueError("Empty content received - cannot parse JSON")

        return json.loads(content)
    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {e}")
        print(f"Content received: {content[:200]}...")
        raise Exception(f"Failed to parse JSON response. Content preview: {content[:100]}")
    except Exception as e:
        print(f"Error converting response to JSON: {e}")
        print(f"Content type: {type(content)}, Content: {str(content)[:200]}")
        raise

def generate_response_with_fn_calls(conv_messsages, event_handler=None, max_iterations=None):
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
        for part in content:
            call = part.get("functionCall")
            if not isinstance(call, dict) or not isinstance(call.get("name"), str) or not isinstance(call.get("args", {}), dict):
                raise ValueError("Malformed tool call")
            calls.append((call["name"], call.get("args", {})))
        results = []
        for result in execute_batch(calls, available_functions):
            name, args = calls[result.index]
            if event_handler:
                event_handler.emit_tool_call(name, args, result.text)
            results.append({"functionResponse": {"name": name, "response": {"result": result.text}}})
        messages.append(prepare_message(tools_response=results))
    final = extract_content(generate_response(messages=messages, thinking_level="medium", tools=[]))
    if not isinstance(final, str):
        raise ValueError("Model did not return a final text summary")
    return final
