import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import professional_consistent_animation as forge

class Spec(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(forge.make_spec("[non-English text removed for publication] [non-English text removed for publication]"), forge.make_spec("[non-English text removed for publication] [non-English text removed for publication]"))
    def test_different_seed(self):
        self.assertNotEqual(forge.make_spec("[non-English text removed for publication]")["seed"], forge.make_spec("[non-English text removed for publication]")["seed"])
    def test_biome_keywords(self):
        self.assertEqual(forge.make_spec("[non-English text removed for publication] [non-English text removed for publication]")["levels"][0]["biome"], "forest")
        self.assertEqual(forge.make_spec("snowy cave")["levels"][0]["biome"], "snow")
        self.assertEqual(forge.make_spec("[non-English text removed for publication] [non-English text removed for publication]")["levels"][0]["biome"], "volcano")
    def test_levels_grow_rotate(self):
        s = forge.make_spec("[non-English text removed for publication]", levels=3)
        self.assertLess(s["levels"][0]["width"], s["levels"][2]["width"])
        self.assertEqual(len({lv["biome"] for lv in s["levels"]}), 3)
    def test_all_reachable(self):
        for req in ("[non-English text removed for publication] [non-English text removed for publication]", "[non-English text removed for publication] [non-English text removed for publication]", "[non-English text removed for publication] [non-English text removed for publication]", "[non-English text removed for publication] [non-English text removed for publication]", "x"):
            for lv in forge.make_spec(req, levels=5)["levels"]:
                reach = forge.bfs_reachable(lv["tiles"], lv["spawn"])
                self.assertIn(tuple(lv["goal"]), reach)
                self.assertIn(tuple(lv["key"]), reach)
                for kind in ("coins", "gems", "hearts"):
                    for p in lv[kind]:
                        self.assertIn(tuple(p), reach)
    def test_enemies_valid(self):
        for lv in forge.make_spec("[non-English text removed for publication]", levels=3)["levels"]:
            self.assertTrue(lv["enemies"])
            for e in lv["enemies"]:
                self.assertIn(e["type"], forge.ENEMY_COLORS)
                self.assertEqual(lv["tiles"][e["y"]][e["x"]], 0)
                self.assertNotEqual([e["x"], e["y"]], lv["spawn"])
    def test_lock_fields(self):
        for ch in forge.make_spec("[non-English text removed for publication]", count=8)["characters"]:
            for k in ("ears","hat","pattern","eyes","extra","body_dark","body_light","outline"):
                self.assertIn(k, ch)
            self.assertEqual(ch["lock"]["animations"], {"idle":4,"walk":4})
    def test_shade(self):
        self.assertEqual(forge.shade("#808080", 0.5), "#404040")
        self.assertEqual(forge.shade("#000000", 2), "#ffffff")
    def test_invalid(self):
        for args in [("",), ("x",99), ("x",3,99), ("x",0)]:
            with self.assertRaises(ValueError):
                forge.make_spec(*args)
    def test_json(self):
        json.dumps(forge.make_spec("[non-English text removed for publication]"), ensure_ascii=False)

class Art(unittest.TestCase):
    def setUp(self):
        self.c = forge.make_spec("[non-English text removed for publication]")["characters"][0]
    def test_views_expressions_differ(self):
        self.assertEqual(len({forge.character_svg(self.c, v) for v in forge.VIEWS}), 4)
        self.assertEqual(len({forge.character_svg(self.c, "front", e)
                              for e in forge.EXPRESSIONS}), 5)
    def test_animation_frames_differ(self):
        for anim in ("idle","walk"):
            frames = {forge.character_svg(self.c,"front","neutral",anim,f) for f in range(4)}
            self.assertGreaterEqual(len(frames), 3, anim)
    def test_shading_outline(self):
        svg = forge.character_svg(self.c)
        self.assertIn("linearGradient", svg); self.assertIn(self.c["outline"], svg)
    def test_enemy_art(self):
        for kind, color in forge.ENEMY_COLORS.items():
            self.assertIn("<svg", forge.enemy_svg(kind, color))

class Build(unittest.TestCase):
    def test_build_qc(self):
        with tempfile.TemporaryDirectory() as d:
            s, r = forge.build("[non-English text removed for publication] [non-English text removed for publication]", d, 3, 3)
            self.assertTrue(r["ok"], r["errors"])
            self.assertGreater(r["checks_total"], 80)
            self.assertEqual(r["checks_passed"], r["checks_total"])
    def test_game_features_no_network(self):
        with tempfile.TemporaryDirectory() as d:
            forge.build("[non-English text removed for publication]", d, 1, 2)
            h = (Path(d)/"game.html").read_text(encoding="utf-8")
            for token in ("AudioContext","localStorage","pointerdown",
                          "requestAnimationFrame","enemies","hasKey"):
                self.assertIn(token, h)
            for bad in ("http://","https://","fetch("):
                self.assertNotIn(bad, h)
    def test_deterministic_files(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            forge.build("[non-English text removed for publication]", a, 2, 2); forge.build("[non-English text removed for publication]", b, 2, 2)
            self.assertEqual((Path(a)/"game.html").read_bytes(),
                             (Path(b)/"game.html").read_bytes())
            self.assertEqual((Path(a)/"spec.json").read_bytes(),
                             (Path(b)/"spec.json").read_bytes())

if __name__ == "__main__":
    unittest.main()
