import base64
import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_ENGINE_DIST = (
    Path(__file__).resolve().parents[4] / "packages" / "pixel-engine" / "dist" / "index.js"
)


class PixelEngineBridge:
    """Executes PixelCommand lists deterministically via @pixelmind/pixel-engine."""

    def __init__(self, engine_dist_path: Optional[Path] = None) -> None:
        self.engine_dist_path = engine_dist_path or DEFAULT_ENGINE_DIST
        if not self.engine_dist_path.exists():
            raise FileNotFoundError(
                f"Built pixel-engine not found at {self.engine_dist_path}. Run `npm run build` first."
            )

    def execute_commands(
        self,
        commands: List[Dict[str, Any]],
        width: int = 32,
        height: int = 32,
        doc_id: str = "ai_doc",
        background: str = "transparent",
    ) -> Tuple[bytes, Dict[str, Any], List[Dict[str, Any]]]:
        payload = json.dumps(
            {
                "width": width,
                "height": height,
                "id": doc_id,
                "background": background,
                "commands": commands,
            }
        )

        # Inline ESM script that imports the built PixelEngine and runs commands
        script = (
            f"import {{ PixelEngine, exportBundle }} from {json.dumps(self.engine_dist_path.as_uri())};\n"
            "let input = '';\n"
            "process.stdin.on('data', c => input += c);\n"
            "process.stdin.on('end', () => {\n"
            "  const data = JSON.parse(input);\n"
            "  const engine = new PixelEngine({\n"
            "    id: data.id,\n"
            "    width: data.width,\n"
            "    height: data.height,\n"
            "    background: data.background\n"
            "  });\n"
            "  for (const cmd of data.commands) {\n"
            "    engine.execute(cmd);\n"
            "  }\n"
            "  const bundle = exportBundle(engine);\n"
            "  process.stdout.write(JSON.stringify({\n"
            "    pngBase64: Buffer.from(bundle.png).toString('base64'),\n"
            "    document: bundle.document,\n"
            "    actionHistory: bundle.actionHistory\n"
            "  }));\n"
            "});\n"
        )

        proc = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=payload,
            text=True,
            capture_output=True,
            check=True,
        )
        out = json.loads(proc.stdout)
        png_bytes = base64.b64decode(out["pngBase64"])
        return png_bytes, out["document"], out["actionHistory"]
