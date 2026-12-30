"""Offline tests using a temporary source tree, destination and Git history."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import manage


class PortableSkills(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.dest = self.base / "installed skills"
        root = self.base / "source"
        shutil.copytree(manage.ROOT / "skills", root / "skills")
        for name in ("LICENSE", manage.LOCK):
            shutil.copyfile(manage.ROOT / name, root / name)
        redirect = patch.object(manage, "ROOT", root)
        redirect.start()
        self.addCleanup(redirect.stop)

    def test_install_is_idempotent_and_preserves_other_skills(self):
        other = self.dest / "my-skill/SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_bytes(b"personal")
        manage.install(self.dest)
        manage.install(self.dest)
        self.assertEqual(len(list(self.dest.glob("portable-*/SKILL.md"))), 9)
        self.assertEqual(other.read_bytes(), b"personal")
        edited = self.dest / "portable-verify-this/SKILL.md"
        edited.write_bytes(b"local edit")
        with self.assertRaises(ValueError):
            manage.install(self.dest, upgrade=True)
        self.assertEqual(edited.read_bytes(), b"local edit")

    def test_conflict_prevents_partial_install(self):
        third_party = self.dest / "portable-fix-ci"
        third_party.mkdir(parents=True)
        with self.assertRaises(ValueError):
            manage.install(self.dest)
        self.assertEqual(list(self.dest.iterdir()), [third_party])

    def test_modified_reference_blocks_sync(self):
        (manage.ROOT / next(iter(manage.FILES))).write_bytes(b"modified")
        with self.assertRaises(ValueError):
            manage.verify()

    def test_preview_reviewed_update_and_upgrade(self):
        manage.install(self.dest)
        repo = self.base / "local-origin"
        repo.mkdir()
        real_git = manage.git
        real_git(repo, "init", "-q")
        for pkg in set(manage.PLUGINS.values()):
            (repo / pkg).mkdir()
            shutil.copyfile(manage.ROOT / "LICENSE", repo / pkg / "LICENSE")
        for path, src in manage.FILES.items():
            (repo / src).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(manage.ROOT / path, repo / src)
        key = "skills/portable-verify-this/references/upstream.md"
        entry = manage.ROOT / "skills/portable-verify-this/SKILL.md"
        adapter = entry.read_bytes()
        new_text = (manage.ROOT / key).read_bytes() + b"\nNew example\n"
        (repo / manage.FILES[key]).write_bytes(new_text)
        (repo / "unrelated.txt").write_text("unrelated")
        real_git(repo, "-c", "core.autocrlf=false", "add", ".")
        real_git(repo, "-c", "user.name=Tests", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "Example update")
        head = real_git(repo, "rev-parse", "HEAD").decode().strip()

        def local_git(cwd, *args):
            # Only this test fixture is allowed to fetch a file URL.
            if manage.ORIGIN in args:
                args = tuple(str(repo) if arg == manage.ORIGIN else arg for arg in args)
                return subprocess.check_output(["git", "-c", "protocol.file.allow=always", *args], cwd=cwd)
            return real_git(cwd, *args)

        with patch.object(manage, "git", local_git):
            before = manage.verify()
            manage.update(None)
            self.assertEqual(manage.verify(), before)
            with self.assertRaises(ValueError):
                manage.update("0" * 40)
            manage.update(head)
        self.assertEqual(manage.verify()["commit"], head)
        self.assertEqual(entry.read_bytes(), adapter)
        self.assertFalse((manage.ROOT / "unrelated.txt").exists())
        with self.assertRaises(ValueError):
            manage.install(self.dest)
        manage.install(self.dest, upgrade=True)
        self.assertEqual((self.dest / Path(key).relative_to("skills")).read_bytes(), new_text)


if __name__ == "__main__":
    unittest.main()
