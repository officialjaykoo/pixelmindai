import base64
import io
import json
import subprocess
import unittest
from pathlib import Path
from PIL import Image

ENGINE_DIST = Path(__file__).resolve().parents[3] / "packages" / "pixel-engine" / "dist" / "index.js"


def _render_gif_via_node(frames_cmds: list, width: int = 32, height: int = 32) -> bytes:
    payload = json.dumps({"width": width, "height": height, "frames": frames_cmds})
    script = (
        f"import {{ PixelEngine, exportAnimatedGIF }} from {json.dumps(ENGINE_DIST.as_uri())};\n"
        "let input = '';\n"
        "process.stdin.on('data', c => input += c);\n"
        "process.stdin.on('end', () => {\n"
        "  const data = JSON.parse(input);\n"
        "  const engines = data.frames.map(cmds => {\n"
        "    const e = new PixelEngine({ width: data.width, height: data.height });\n"
        "    for (const c of cmds) e.execute(c);\n"
        "    return e;\n"
        "  });\n"
        "  const gif = exportAnimatedGIF(engines, 120);\n"
        "  process.stdout.write(Buffer.from(gif).toString('base64'));\n"
        "});\n"
    )
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        input=payload,
        text=True,
        capture_output=True,
        check=True,
    )
    return base64.b64decode(proc.stdout)


class TestPillowGifDecoding(unittest.TestCase):
    def test_multiframe_transparent_and_opaque_gif_decoding(self):
        f1 = [
            {"commandId": "1", "timestamp": "t", "layer": "Main Body", "action": "set_pixel", "params": {"x": 2, "y": 2, "color": "#FF0000"}},
        ]
        f2 = [
            {"commandId": "2", "timestamp": "t", "layer": "Main Body", "action": "set_pixel", "params": {"x": 5, "y": 5, "color": "#00FF00"}},
        ]
        gif_bytes = _render_gif_via_node([f1, f2], 16, 16)
        img = Image.open(io.BytesIO(gif_bytes))

        self.assertEqual(img.format, "GIF")
        self.assertEqual(img.n_frames, 2)
        self.assertEqual(img.info.get("loop"), 0)

        # Frame 0: (2,2) red, (0,0) transparent
        img.seek(0)
        rgba0 = img.convert("RGBA")
        self.assertEqual(rgba0.getpixel((2, 2)), (255, 0, 0, 255))
        self.assertEqual(rgba0.getpixel((0, 0))[3], 0)

        # Frame 1: (5,5) green, (2,2) cleared to transparent
        img.seek(1)
        rgba1 = img.convert("RGBA")
        self.assertEqual(rgba1.getpixel((5, 5)), (0, 255, 0, 255))
        self.assertEqual(rgba1.getpixel((2, 2))[3], 0)

    def test_gif_quantization_decoding_up_to_1000_colors(self):
        for count in (16, 64, 254, 255, 256, 1000):
            cmds = []
            for i in range(count):
                r, g, b = (i * 37) % 256, (i * 73) % 256, (i * 113) % 256
                cmds.append({
                    "commandId": f"c_{i}",
                    "timestamp": "t",
                    "layer": "Main Body",
                    "action": "set_pixel",
                    "params": {"x": i % 32, "y": (i // 32) % 32, "color": f"#{r:02X}{g:02X}{b:02X}"},
                })
            gif_bytes = _render_gif_via_node([cmds], 32, 32)
            img = Image.open(io.BytesIO(gif_bytes))
            self.assertEqual(img.format, "GIF")
            self.assertEqual(img.size, (32, 32))


if __name__ == "__main__":
    unittest.main()
