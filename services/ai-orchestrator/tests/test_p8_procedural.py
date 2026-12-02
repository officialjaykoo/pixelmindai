import unittest
from app.bridge.pixel_bridge import PixelEngineBridge
from app.engines.procedural_sprite import ProceduralSpriteGenerator


class TestProceduralSprite(unittest.TestCase):
    def test_procedural_sprite_generates_outline_and_shading(self):
        gen = ProceduralSpriteGenerator()
        cmds = gen.generate(width=64, height=64, seed=77)
        self.assertGreater(len(cmds), 20)

        layers = {c["layer"] for c in cmds}
        self.assertIn("Outline", layers)
        self.assertIn("Main Body", layers)

        bridge = PixelEngineBridge()
        png_bytes, doc, _ = bridge.execute_commands(cmds, width=64, height=64, doc_id="proc_test")
        self.assertTrue(png_bytes.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(doc["width"], 64)
        self.assertEqual(doc["height"], 64)


if __name__ == "__main__":
    unittest.main()
