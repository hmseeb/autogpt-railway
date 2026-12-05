#!/usr/bin/env python3
"""Every place that names the upstream release names the same one.

The CI workflow's UPSTREAM_TAG decides which images get built; template.json
decides which images deployers run; the readme and listing copy tell them which
release they got. A bump that misses one ships a template pointing at a tag
that was never built, or docs naming the wrong release.

    python3 test/test_version_pins.py
"""
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGET = "autogpt-platform-beta-v0.12.2"
REGISTRY = "ghcr.io/hmseeb/autogpt-railway-"


class VersionPinTest(unittest.TestCase):
    def test_workflow_builds_target(self):
        wf = (ROOT / ".github/workflows/build.yml").read_text()
        self.assertIn(f"UPSTREAM_TAG: {TARGET}\n", wf)

    def test_template_images_on_target(self):
        t = json.loads((ROOT / "template.json").read_text())
        ours = {n: s["image"] for n, s in t["services"].items() if s["image"].startswith(REGISTRY)}
        self.assertEqual(set(ours), {"backend", "frontend"})
        for name, image in ours.items():
            self.assertEqual(image, f"{REGISTRY}{name}:{TARGET}", name)
        self.assertIn(TARGET, t["$upstream"])

    def test_frontend_matches_upstream_0_12_compose(self):
        t = json.loads((ROOT / "template.json").read_text())
        v = t["services"]["frontend"]["variables"]
        self.assertEqual(v["KEEP_ALIVE_TIMEOUT"], "620000")
        self.assertEqual(v["BETTER_AUTH_INTERNAL_URL"], "http://localhost:3000")

    def test_docs_name_only_target(self):
        for doc in ("README.md", "TEMPLATE_OVERVIEW.md"):
            text = (ROOT / doc).read_text()
            tags = set(re.findall(r"autogpt-platform-beta-v[0-9.]+[0-9]", text))
            self.assertEqual(tags, {TARGET}, doc)


if __name__ == "__main__":
    unittest.main()
