"""Exercise the actual release builders in an isolated directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
import unittest
import sync


class Distribution(unittest.TestCase):
    def test_skill_catalog_and_verified_reference_metadata(self):
        self.assertEqual(len(sync.SKILLS), 28)
        body, _ = sync.frontmatter(sync.SRC.read_text(encoding="utf-8"))
        sections = sync.sections(body)
        for name, spec in sync.SKILLS.items():
            skill = (sync.ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            with self.subTest(skill=name):
                self.assertLessEqual(len(spec["description"]), sync.DESC_LIMIT)
                self.assertEqual(skill.splitlines()[1], f"name: {name}")
                for key in spec["refs"]:
                    reference = sync.ROOT / "skills" / name / "references" / sync.ref_filename(key, sections[key])
                    content = reference.read_text(encoding="utf-8")
                    if key in sync.LAST_VERIFIED:
                        self.assertTrue(content.startswith(f"---\nlast_verified: {sync.LAST_VERIFIED[key]}\n---\n\n"))

    def test_bundles(self):
        with TemporaryDirectory() as tmp:
            for target in sync.PLATFORM_ARCHIVES:
                with self.subTest(target=target):
                    sync.make_platform_zip(target, Path(tmp))
                    with ZipFile(Path(tmp) / f"{sync.ROOT.name}-{target}.zip") as bundle:
                        self.assertIsNone(bundle.testzip())
                        self.assertEqual(len(bundle.namelist()), len(set(bundle.namelist())))
                        if "AGENTS.md" in bundle.namelist():
                            self.assertNotIn(b"## Git publishing preference", bundle.read("AGENTS.md"))
                        for name in bundle.namelist():
                            if name.endswith("/mcp-workspace/SKILL.md"):
                                ref = name[:-8] + "references/part-z4-computer-and-phone-actions.md"
                                self.assertIn(ref, bundle.namelist())

    def test_local_files_stay_local(self):
        with TemporaryDirectory() as tmp, patch.object(sync, "ROOT", Path(tmp)):
            root = Path(tmp)
            samples = ["SKILL.md", ".env.local", "saved.key", "private.zip", "build/output.md", "node_modules/lib.mjs"]
            for name in samples:
                file = root / "fixture" / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("fixture")
            try:
                (root / "fixture/link.txt").symlink_to(root / "fixture/saved.key")
            except OSError:
                pass
            sync.write_zip(root / "out.zip", ["fixture"], ["fixture/SKILL.md"], "Fixture")
            with ZipFile(root / "out.zip") as bundle:
                self.assertEqual(bundle.namelist(), ["fixture/SKILL.md"])
            self.assertTrue(all((root / "fixture" / name).exists() for name in samples))


if __name__ == "__main__":
    unittest.main()
