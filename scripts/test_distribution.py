"""Exercise the actual release builders in an isolated directory."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
import unittest
import sync


class Distribution(unittest.TestCase):
    def test_skill_catalog_and_verified_reference_metadata(self):
        self.assertEqual(len(sync.SKILLS), 37)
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
        body, expected_version = sync.frontmatter(sync.SRC.read_text(encoding="utf-8"))
        sections = sync.sections(body)
        with TemporaryDirectory() as tmp:
            for target, spec in sync.PLATFORM_ARCHIVES.items():
                with self.subTest(target=target):
                    sync.make_platform_zip(target, Path(tmp))
                    with ZipFile(Path(tmp) / f"{sync.ROOT.name}-{target}.zip") as bundle:
                        self.assertIsNone(bundle.testzip())
                        names = set(bundle.namelist())
                        self.assertEqual(len(bundle.namelist()), len(names))
                        self.assertTrue(set(spec["required"]).issubset(names))
                        for helper in ("scripts/number_check.py", "scripts/tool_policy.py", "scripts/task_plan.py",
                                       "scripts/mental_math.py", "scripts/counting.py"):
                            self.assertEqual(bundle.read(helper), (sync.ROOT / helper).read_bytes())
                        if "AGENTS.md" in names:
                            self.assertNotIn(b"## Git publishing preference", bundle.read("AGENTS.md"))

                        roots = [prefix for prefix in ("skills", ".gemini/skills", ".github/skills", ".opencode/skills")
                                 if prefix in spec["include"]]
                        self.assertTrue(roots)
                        aliases = spec.get("skill_aliases", {})
                        for skill_root in roots:
                            for skill_name, skill_spec in sync.SKILLS.items():
                                package_name = aliases.get(skill_name, skill_name)
                                skill_path = f"{skill_root}/{package_name}/SKILL.md"
                                with self.subTest(root=skill_root, skill=skill_name):
                                    self.assertIn(skill_path, names)
                                    skill_body = bundle.read(skill_path).decode("utf-8")
                                    self.assertIn(f"name: {package_name}", skill_body.splitlines()[:8])
                                    for key in skill_spec["refs"]:
                                        reference = sync.ref_filename(key, sections[key])
                                        self.assertIn(f"{skill_root}/{package_name}/references/{reference}", names)

                        manifest = {
                            "claude": ".claude-plugin/plugin.json",
                            "codex": ".codex-plugin/plugin.json",
                            "gemini": "gemini-extension.json",
                        }.get(target)
                        if manifest:
                            with self.subTest(manifest=manifest):
                                self.assertEqual(json.loads(bundle.read(manifest))["version"], expected_version)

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
