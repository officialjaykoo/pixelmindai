import base64
import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .engines.pipeline import AutonomousPixelPipeline

_PIPELINE = AutonomousPixelPipeline()


class OrchestratorHandler(BaseHTTPRequestHandler):
    """Lightweight HTTP JSON bridge for apps/web."""

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        if self.path == "/api/health":
            self._send_json(200, {"status": "ok", "service": "pixelmind-orchestrator"})
            return
        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path == "/api/generate":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length).decode("utf-8")
                data = json.loads(raw or "{}")
                prompt = str(data.get("prompt", "")).strip()
                if not prompt or len(prompt) > 500:
                    self._send_json(400, {"error": "prompt must be 1..500 characters"})
                    return
                res = _PIPELINE.run(prompt)
                frames = [res.refined_document]
                lower_p = prompt.lower()
                anim_keywords = [
                    "walk", "run", "anim", "fly", "flap", "wing", "idle", "fire", "flame",
                    "water", "wave", "bounce", "jump", "blink", "breathe", "swing",
                    "걷", "뛰", "애니", "날개", "날아", "흔들", "불꽃", "물결", "반짝", "점프", "숨",
                ]
                if any(k in lower_p for k in anim_keywords):
                    import copy
                    # Generate a 4-frame subtle bounce/stride animation cycle
                    for dy in (-2, 0, -2):
                        f_doc = copy.deepcopy(res.refined_document)
                        for layer in f_doc.get("layers", []):
                            shifted = {}
                            for key, col in layer.get("pixels", {}).items():
                                xs, ys = key.split(",")
                                nx, ny = int(xs), int(ys) + dy
                                if 0 <= ny < f_doc["height"]:
                                    shifted[f"{nx},{ny}"] = col
                            layer["pixels"] = shifted
                        frames.append(f_doc)

                self._send_json(
                    200,
                    {
                        "pngBase64": base64.b64encode(res.refined_png_bytes).decode("ascii"),
                        "document": res.refined_document,
                        "frames": frames,
                        "pqs": asdict(res.pqs),
                        "preservationVerified": res.preservation_verified,
                    },
                )
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})
            return
        self._send_json(404, {"error": "Not found"})


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), OrchestratorHandler)
    server.serve_forever()


if __name__ == "__main__":
    run_server()
