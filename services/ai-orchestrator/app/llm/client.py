import base64
import json
import os
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional


def _load_dotenv() -> None:
    """Load key=value pairs from .env without external dependencies."""
    candidates = [
        Path(__file__).resolve().parents[2] / ".env",
        Path(__file__).resolve().parents[4] / ".env",
    ]
    for env_path in candidates:
        if not env_path.exists():
            continue
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v


_load_dotenv()


class LLMClient:
    """Model-agnostic client defaulting to Google Gemini (OpenAI-compatible endpoint)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        self.api_key = (
            api_key
            or os.getenv("GEMINI_API_KEY")
            or os.getenv("GOOGLE_API_KEY")
            or os.getenv("OPENAI_API_KEY", "")
        )
        default_base = (
            "https://generativelanguage.googleapis.com/v1beta/openai"
            if (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or not os.getenv("OPENAI_API_KEY"))
            else "https://api.openai.com/v1"
        )
        self.base_url = (base_url or os.getenv("GEMINI_BASE_URL") or os.getenv("OPENAI_BASE_URL") or default_base).rstrip("/")
        self.model = model or os.getenv("GEMINI_MODEL") or os.getenv("OPENAI_MODEL") or "gemini-2.5-flash"

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> Dict[str, Any]:
        if not self.is_configured:
            raise RuntimeError("API key (GEMINI_API_KEY or OPENAI_API_KEY) is not configured")

        url = f"{self.base_url}/chat/completions"
        body = json.dumps(
            {
                "model": self.model,
                "temperature": temperature,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)

    def generate_image(self, prompt: str) -> bytes:
        """Generate a PNG image using Google Gemini Imagen 3 API."""
        if not self.is_configured:
            raise RuntimeError("GEMINI_API_KEY is not configured")

        url = "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict"
        body = json.dumps(
            {
                "instances": [{"prompt": prompt}],
                "parameters": {"sampleCount": 1},
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        b64 = data["predictions"][0]["bytesBase64Encoded"]
        return base64.b64decode(b64)

    def chat_vision_json(
        self,
        system_prompt: str,
        user_prompt: str,
        png_bytes: bytes,
        temperature: float = 0.2,
    ) -> Dict[str, Any]:
        """Send a rendered PNG (base64) to an OpenAI-compatible Vision model for blind critique."""
        if not self.is_configured:
            raise RuntimeError("API key (GEMINI_API_KEY or OPENAI_API_KEY) is not configured")

        b64 = base64.b64encode(png_bytes).decode("ascii")
        url = f"{self.base_url}/chat/completions"
        body = json.dumps(
            {
                "model": self.model,
                "temperature": temperature,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                        ],
                    },
                ],
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)

    def generate_image(self, prompt: str) -> bytes:
        """Generate a PNG image using Google Gemini Imagen 3 API."""
        if not self.is_configured:
            raise RuntimeError("GEMINI_API_KEY is not configured")

        url = "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict"
        body = json.dumps(
            {
                "instances": [{"prompt": prompt}],
                "parameters": {"sampleCount": 1},
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        b64 = data["predictions"][0]["bytesBase64Encoded"]
        return base64.b64decode(b64)
