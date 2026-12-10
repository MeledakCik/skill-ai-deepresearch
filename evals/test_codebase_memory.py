"""Exercise the distributed memory helper in disposable Git worktrees."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from scripts import sync


HELPER = sync.ROOT / "skills/codebase-memory/scripts/codebase_memory.py"


class MemoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name) / "repo"
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        self.source = self.repo / "order rules.txt"
        self.source.write_text("revision one\n", encoding="utf-8")

    def run_helper(self, *args, repo=None, ok=True):
        proc = subprocess.run([sys.executable, "-B", str(HELPER), "--repo", str(repo or self.repo), *args],
                              capture_output=True, text=True, timeout=10)
        if ok:
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)
        self.assertNotEqual(proc.returncode, 0)

    def test_recall_rechecks_uncommitted_changes_moves_and_replacements(self):
        self.assertEqual(self.run_helper("recall", "orders")["status"], "unknown")
        self.assertFalse((self.repo / ".git/domain-council-memory.sqlite3").exists())
        def save(note):
            self.run_helper("remember", "orders", "--path", self.source.name, "--note", note)
        save("Original")
        self.assertEqual(self.run_helper("recall", "orders")["status"], "anchor-unchanged")
        self.source.write_text("revision two", encoding="utf-8")
        self.assertEqual(self.run_helper("recall", "orders")["status"], "anchor-changed")
        save("Rechecked")
        self.assertEqual(self.run_helper("recall", "orders")["note"], "Rechecked")
        self.source.rename(self.repo / "renamed.txt")
        self.assertEqual(self.run_helper("recall", "orders")["status"], "anchor-missing")
        self.assertTrue(self.run_helper("forget", "orders")["removed"])
        self.assertFalse(self.run_helper("forget", "orders")["removed"])

    def test_external_or_metadata_paths_cannot_be_anchors(self):
        for path in ("../outside", str(self.source.resolve()), ".git/config"):
            with self.subTest(path=path):
                self.run_helper("remember", "escape", "--path", path, "--note", "no", ok=False)

    def test_linked_worktree_isolation(self):
        subprocess.run(["git", "-C", str(self.repo), "add", self.source.name], check=True)
        subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgsign=false", "commit", "-qm", "fixture"], check=True)
        sibling = self.repo.parent / "sibling"
        subprocess.run(["git", "-C", str(self.repo), "worktree", "add", "-qd", str(sibling)], check=True)
        self.run_helper("remember", "orders", "--path", self.source.name, "--note", "local")
        self.assertEqual(self.run_helper("recall", "orders", repo=sibling)["status"], "unknown")
        self.assertEqual(self.run_helper("recall")["keys"], ["orders"])
        self.assertEqual(self.run_helper("recall", "--after", "orders")["keys"], [])


class SkillPackageTests(unittest.TestCase):
    def test_hermes_zip_contains_registered_skills_and_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            sync.make_platform_zip("hermes", Path(tmp))
            with zipfile.ZipFile(next(Path(tmp).glob("*.zip"))) as archive:
                self.assertNotIn("skills/hermes-agent/SKILL.md", archive.namelist())
                for name in sync.SKILLS:
                    installed_name = "council-hermes-agent" if name == "hermes-agent" else name
                    entry = Path("skills") / installed_name / "SKILL.md"
                    body = archive.read(entry.as_posix()).decode("utf-8").replace("\r\n", "\n")
                    self.assertIn(f"\nname: {installed_name}\n", body)
                    self.assertIn(sync.CACHE_POLICY, body)
                    for row in body.splitlines():
                        if row.startswith("| `references/"):
                            link = row.split("`", 2)[1]
                            self.assertIn((entry.parent / link).as_posix(), archive.namelist())
                self.assertEqual(archive.read("skills/codebase-memory/scripts/codebase_memory.py"),
                                 (sync.ROOT / "scripts/codebase_memory.py").read_bytes())
