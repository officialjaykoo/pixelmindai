import argparse
import json
from pathlib import Path
from .bridge.pixel_bridge import PixelEngineBridge
from .engines.critic import PixelCriticEngine
from .engines.evaluation import PixelEvaluationEngine
from .engines.p7_enhancements import render_ascii_grid


def main() -> None:
    parser = argparse.ArgumentParser(description="PixelMind AI Local CLI Runner")
    parser.add_argument("--commands", required=True, help="Path to commands JSON file")
    parser.add_argument("--width", type=int, default=64, help="Canvas width")
    parser.add_argument("--height", type=int, default=64, help="Canvas height")
    parser.add_argument("--out-dir", default="out", help="Output directory for PNG/Document/History")
    args = parser.parse_args()

    commands = json.loads(Path(args.commands).read_text(encoding="utf-8"))
    bridge = PixelEngineBridge()
    png_bytes, doc, history = bridge.execute_commands(
        commands=commands,
        width=args.width,
        height=args.height,
        doc_id=Path(args.commands).stem,
    )

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "output.png").write_bytes(png_bytes)
    (out_dir / "document.json").write_text(json.dumps(doc, indent=2), encoding="utf-8")
    (out_dir / "history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")

    issues = PixelCriticEngine().inspect(doc)
    pqs = PixelEvaluationEngine().evaluate(
        doc, expected_width=args.width, expected_height=args.height
    )

    print(f"Saved: {out_dir / 'output.png'}")
    print(f"PQS Total: {pqs.total} (craft={pqs.pixel_craft.score}, harmony={pqs.color_harmony.score}, compliance={pqs.compliance.score}, verified_weight={pqs.verified_weight_ratio})")
    print(f"Critic Issues: {len(issues)}")
    print("--- ASCII Preview ---")
    print(render_ascii_grid(doc))


if __name__ == "__main__":
    main()
