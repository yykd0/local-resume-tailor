"""Configurable model and reviewer adapters. Secrets stay in environment variables."""
import importlib
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def load_config(path=None):
    path = path or os.getenv("RESUME_TAILOR_CONFIG")
    return json.loads(Path(path).read_text(encoding="utf-8")) if path else {}


def callable_from(spec):
    module, name = spec.split(":", 1)
    function = getattr(importlib.import_module(module), name)
    if not callable(function):
        raise ValueError("Adapter must be callable")
    return function


def model_config(config, role):
    return config.get("models", {}).get(role) or config.get("models", {}).get("default") or {
        "provider": "gemini",
        "model": os.getenv("GEMINI_MODEL"),
        "api_key_env": "GEMINI_API_KEY",
    }


def request_json(url, body, headers, timeout):
    parsed = urlsplit(url)
    if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1")):
        raise ValueError("Use HTTPS or local HTTP for model endpoints")
    req = Request(url, json.dumps(body, ensure_ascii=False).encode(),
                  {"Content-Type": "application/json", **headers})
    try:
        with build_opener(NoRedirect()).open(req, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        raise ValueError(f"Model returned HTTP {error.code}") from None


def generate(config, role, instruction, parts):
    settings = model_config(config, role)
    provider = settings.get("provider")
    model = settings.get("model")
    if provider == "custom":
        answer = callable_from(settings["adapter"])(instruction, parts, settings)
    else:
        if not model:
            raise ValueError(f"Configure a model for {role}")
        key_env = settings.get("api_key_env")
        key = os.getenv(key_env) if key_env else None
        if key_env and not key:
            raise ValueError(f"Set {key_env} for the configured model")
        timeout = settings.get("timeout", 300)
        if provider == "gemini":
            if not key or not re.fullmatch(r"[\w.-]+", model):
                raise ValueError("Gemini requires a key and model ID")
            base = settings.get("base_url", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
            raw = request_json(base + "/models/" + quote(model) + ":generateContent",
                {"systemInstruction":{"parts":[{"text":instruction}]},
                 "contents":[{"role":"user","parts":parts}],
                 "generationConfig":{"responseMimeType":"application/json"}},
                {"x-goog-api-key":key}, timeout)
            candidates = raw.get("candidates", [])
            if len(candidates) != 1 or candidates[0].get("finishReason") != "STOP":
                raise ValueError("Incomplete Gemini response")
            result = "".join(p.get("text","") for p in candidates[0]["content"]["parts"] if not p.get("thought"))
        elif provider in ("openai", "anthropic"):
            content = []
            for part in parts:
                if "text" in part:
                    content.append({"type":"text","text":part["text"]})
                else:
                    if not settings.get("supports_pdf", False):
                        raise ValueError("Visual comparison requires an adapter with PDF support")
                    data = part["inlineData"]["data"]
                    if provider == "openai":
                        content.append({"type":"file","file":{"filename":"resume.pdf","file_data":"data:application/pdf;base64,"+data}})
                    else:
                        content.append({"type":"document","source":{"type":"base64","media_type":"application/pdf","data":data}})
            if provider == "openai":
                base = settings.get("base_url", "https://api.openai.com/v1").rstrip("/")
                body = {"model":model,"messages":[{"role":"system","content":instruction},{"role":"user","content":content}]}
                if settings.get("json_mode",True):
                    body["response_format"] = {"type":"json_object"}
                if "max_tokens" in settings:
                    body["max_tokens"] = settings["max_tokens"]
                raw = request_json(base+"/chat/completions",body,{"Authorization":"Bearer "+key} if key else {},timeout)
                choice = raw["choices"][0]
                if choice.get("finish_reason") != "stop":
                    raise ValueError("Incomplete model response")
                result = choice["message"]["content"]
            else:
                base = settings.get("base_url","https://api.anthropic.com/v1").rstrip("/")
                if not key:
                    raise ValueError("Anthropic requires an API key")
                raw = request_json(base+"/messages",{"model":model,"system":instruction,
                    "max_tokens":settings.get("max_tokens",8192),"messages":[{"role":"user","content":content}]},
                    {"x-api-key":key,"anthropic-version":"2023-06-01"},timeout)
                if raw.get("stop_reason") != "end_turn":
                    raise ValueError("Incomplete model response")
                result = "".join(p["text"] for p in raw["content"] if p.get("type")=="text")
        else:
            raise ValueError(f"Unknown model provider: {provider}")
        result = result.strip()
        if result.startswith("```json") and result.endswith("```"):
            result = result[7:-3].strip()
        answer = json.loads(result)
    if not isinstance(answer, dict):
        raise ValueError("Adapter must return a JSON object")
    return answer


def identity(config, role):
    settings = model_config(config, role)
    return {"provider":settings.get("provider"),"model":settings.get("model"),"adapter":settings.get("adapter")}
