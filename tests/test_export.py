import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/wf-pixelizer/scripts"))
import wf_pixel_engine as engine


class GameExport(unittest.TestCase):
    def test_center(self):
        def info(x):
            return engine.render_base(json.dumps({"meta": {"center_x": x}, "grid": [".xx"] * 6,
                                                  "palette": {"x": "#223344"}}).encode())[1]
        self.assertEqual(info(2)["center_x"], 2)
        for invalid in (-1, 3, True, 1.5, None):
            with self.assertRaisesRegex(ValueError, "center_x"):
                info(invalid)

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sprite.json"
            dest = Path(tmp) / "out"
            cmd = [sys.executable, engine.__file__, "export-bases", "--front", path,
                   "--back", path, "--out-dir", dest, "--liedown", path]
            path.write_text('{"grid": [', encoding="utf8")
            bad = subprocess.run(cmd, capture_output=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn(b"front", bad.stderr)
            self.assertFalse(dest.exists())
            raw = json.dumps({"palette": {"x": "#223344", "s": "#00000033"},
                              "grid": [".xx", "xx.", ".s."]}).encode()
            path.write_bytes(raw)
            subprocess.check_output(cmd)
            first = {p.name: p.read_bytes() for p in dest.iterdir()}
            subprocess.check_output(cmd)
            self.assertEqual(first, {p.name: p.read_bytes() for p in dest.iterdir()})
            x, t = (34, 51, 68, 255), (0, 0, 0, 0)
            for name in ("front", "back", "liedown"):
                meta = json.loads(first["manifest.json"])["bases"][name]
                self.assertEqual((meta["width"], meta["height"], meta["baseline"], meta["colors"]),
                                 (3, 3, 2, 1))
                self.assertEqual(meta["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(engine._decode_png_rgba_stdlib(dest / meta["file"]),
                                 [t, x, x, x, x, t, t, t, t])
            subprocess.check_output(cmd + ["--shadow", "keep"])
            self.assertEqual(engine._decode_png_rgba_stdlib(dest / "front.png")[-2], (0, 0, 0, 51))

    def test_muzzle(self):
        layers = {name: ["....."] * 4 for name in engine.LAYER_ORDER}
        layers["head_face"] = ["x...x", "xxxxx", "oxxxo", ".xxx."]
        data = {"palette": {"x": "#000000", "o": "#fefe00"}, "layers": layers}
        self.assertTrue(engine.validate_sprite_json(data)["warnings"])
        data["meta"] = {"archetype": "beast_muzzle"}
        report = engine.validate_sprite_json(data)
        self.assertTrue(report["ok"])
        self.assertEqual(report["warnings"], [])
