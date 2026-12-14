"""
title: SinoGate / 深空渡 Multimodal Pipe
author: SinoGate
author_url: https://sinogate.ai
git_url: https://github.com/sinogate-hq/open-webui-sinogate
description: Official Open WebUI Pipe for SinoGate & 深空渡 (Shenkongdu) — auto-discovers DeepSeek V4.1, Qwen4, GLM-5.4, Kimi, MiniMax chat models (with streaming & reasoning tags) and supports Seedream 5.5 image generation.
required_open_webui_version: 0.4.0
requirements: requests
version: 0.1.0
licence: MIT
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Generator, Iterator, List, Union

import requests
from pydantic import BaseModel, Field

OVERSEAS_BASE_URL = "https://api.sinogate.ai/v1"
DOMESTIC_BASE_URL = "https://api.shenkongdu.com/v1"

FALLBACK_MODELS = [
    {"id": "deepseek-v4-1-flash-261017", "name": "DeepSeek-V4.1-Flash"},
    {"id": "deepseek-v4-1-flash-economy-261017", "name": "DeepSeek-V4.1-Flash Economy"},
    {"id": "deepseek-v4-pro-ga-260813", "name": "DeepSeek-V4-Pro"},
    {"id": "qwen4-max", "name": "Qwen4-Max"},
    {"id": "qwen3.8-max", "name": "Qwen3.8-Max"},
    {"id": "qwen3.6-flash", "name": "Qwen3.6-Flash"},
    {"id": "glm-5.4", "name": "GLM-5.4"},
    {"id": "kimi-k3.1-pro", "name": "Kimi-K3.1-Pro"},
    {"id": "MiniMax-M3", "name": "MiniMax-M3"},
]

IMAGE_MODEL_PREFIXES = ("dola-seedream", "seedream", "qwen-image", "wan2.7-image", "z-image")
VIDEO_MODEL_PREFIXES = ("dreamina-seedance", "seedance", "wan3.0-video", "wan2.6-t2v")


class Pipe:
    class Valves(BaseModel):
        SITE: str = Field(
            default="overseas",
            description="Gateway region: 'overseas' (api.sinogate.ai · USD) or 'domestic' (api.shenkongdu.com · CNY)",
        )
        API_KEY: str = Field(
            default="",
            description="API Key (sk-sg-...). Leave blank to read SINOGATE_API_KEY / SHENKONGDU_API_KEY env var.",
        )
        BASE_URL: str = Field(
            default="",
            description="Optional custom gateway base URL override (including /v1).",
        )
        NAME_PREFIX: str = Field(
            default="SinoGate/",
            description="Prefix shown before each model name in Open WebUI.",
        )
        ENABLE_IMAGE_MODELS: bool = Field(
            default=True,
            description="Expose Seedream / Qwen-Image models in the model list (prompt -> markdown image).",
        )

    def __init__(self) -> None:
        self.valves = self.Valves()

    def _is_domestic(self) -> bool:
        return self.valves.SITE.strip().lower() in ("domestic", "cn", "china", "shenkongdu")

    def _base_url(self) -> str:
        if self.valves.BASE_URL.strip():
            return self.valves.BASE_URL.strip().rstrip("/")
        return DOMESTIC_BASE_URL if self._is_domestic() else OVERSEAS_BASE_URL

    def _api_key(self) -> str:
        if self.valves.API_KEY.strip():
            return self.valves.API_KEY.strip()
        primary = "SHENKONGDU_API_KEY" if self._is_domestic() else "SINOGATE_API_KEY"
        fallback = "SINOGATE_API_KEY" if self._is_domestic() else "SHENKONGDU_API_KEY"
        return os.environ.get(primary, "").strip() or os.environ.get(fallback, "").strip()

    def _is_image_model(self, model_id: str) -> bool:
        low = model_id.lower()
        return any(low.startswith(p) for p in IMAGE_MODEL_PREFIXES)

    def _is_video_model(self, model_id: str) -> bool:
        low = model_id.lower()
        return any(low.startswith(p) for p in VIDEO_MODEL_PREFIXES)

    def pipes(self) -> List[Dict[str, str]]:
        prefix = self.valves.NAME_PREFIX
        headers: Dict[str, str] = {"Accept": "application/json"}
        key = self._api_key()
        if key:
            headers["Authorization"] = f"Bearer {key}"
        try:
            resp = requests.get(f"{self._base_url()}/models", headers=headers, timeout=10)
            resp.raise_for_status()
            rows = resp.json().get("data") or []
            out: List[Dict[str, str]] = []
            for row in rows:
                mid = str(row.get("id") or "").strip()
                if not mid or self._is_video_model(mid):
                    continue
                if self._is_image_model(mid) and not self.valves.ENABLE_IMAGE_MODELS:
                    continue
                out.append({"id": mid, "name": f"{prefix}{mid}"})
            if out:
                return out
        except Exception:
            pass
        return [{"id": m["id"], "name": f"{prefix}{m['name']}"} for m in FALLBACK_MODELS]

    def _strip_prefix(self, raw_model: str) -> str:
        if "." in raw_model:
            parts = raw_model.split(".", 1)
            if parts[1]:
                return parts[1]
        return raw_model

    def _run_image(self, model_id: str, body: Dict[str, Any], headers: Dict[str, str]) -> str:
        messages = body.get("messages") or []
        prompt = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                content = msg.get("content")
                if isinstance(content, str):
                    prompt = content.strip()
                elif isinstance(content, list):
                    prompt = " ".join(
                        str(p.get("text", "")) for p in content if isinstance(p, dict) and p.get("type") == "text"
                    ).strip()
                break
        if not prompt:
            return "Please provide an image prompt."

        resp = requests.post(
            f"{self._base_url()}/images/generations",
            headers=headers,
            json={"model": model_id, "prompt": prompt, "n": 1},
            timeout=180,
        )
        if not resp.ok:
            return f"Error ({resp.status_code}): {resp.text[:400]}"
        items = resp.json().get("data") or []
        lines: List[str] = []
        for idx, item in enumerate(items, start=1):
            if item.get("url"):
                lines.append(f"![Generated Image {idx}]({item['url']})")
            elif item.get("b64_json"):
                lines.append(f"![Generated Image {idx}](data:image/png;base64,{item['b64_json']})")
        return "\n\n".join(lines) if lines else "No image returned."

    def pipe(self, body: Dict[str, Any]) -> Union[str, Generator[str, None, None], Iterator[str]]:
        api_key = self._api_key()
        if not api_key:
            keys_url = "https://shenkongdu.com/app/keys" if self._is_domestic() else "https://sinogate.ai/app/keys"
            return f"Missing API key. Configure API_KEY in Pipe Valves (get one at {keys_url})."

        model_id = self._strip_prefix(str(body.get("model") or "deepseek-v4-1-flash-261017"))
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        if self._is_image_model(model_id):
            return self._run_image(model_id, body, headers)

        payload = {**body, "model": model_id}
        stream = bool(payload.get("stream", True))

        if not stream:
            resp = requests.post(
                f"{self._base_url()}/chat/completions",
                headers=headers,
                json=payload,
                timeout=120,
            )
            if not resp.ok:
                return f"Error ({resp.status_code}): {resp.text[:400]}"
            data = resp.json()
            msg = ((data.get("choices") or [{}])[0]).get("message") or {}
            reasoning = msg.get("reasoning_content")
            content = msg.get("content") or ""
            if reasoning:
                return f"<think>\n{reasoning}\n</think>\n\n{content}"
            return content

        def _stream() -> Generator[str, None, None]:
            with requests.post(
                f"{self._base_url()}/chat/completions",
                headers=headers,
                json=payload,
                stream=True,
                timeout=300,
            ) as resp:
                if not resp.ok:
                    yield f"Error ({resp.status_code}): {resp.text[:400]}"
                    return
                in_think = False
                for raw_line in resp.iter_lines(decode_unicode=True):
                    if not raw_line or not raw_line.startswith("data:"):
                        continue
                    data_str = raw_line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    delta = ((chunk.get("choices") or [{}])[0]).get("delta") or {}
                    reasoning_part = delta.get("reasoning_content")
                    content_part = delta.get("content")
                    if reasoning_part:
                        if not in_think:
                            yield "<think>\n"
                            in_think = True
                        yield reasoning_part
                    if content_part:
                        if in_think:
                            yield "\n</think>\n\n"
                            in_think = False
                        yield content_part
                if in_think:
                    yield "\n</think>\n"

        return _stream()
