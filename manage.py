"""Manage independent Codex adapters and pinned Cursor reference documents."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
ORIGIN = "https://github.com/cursor/plugins.git"
LOCK = "upstream.lock.json"
LICENSE_SHA256 = "702f5f331b56aff0e33d8c7826df5202559f894145eb70355c6477b55b5bb8a0"
PLUGINS = {
    "cli-for-agents": "cli-for-agent",
    "check-agent-compatibility": "agent-compatibility",
    "continual-learning": "continual-learning",
    "docs-canvas": "docs-canvas",
    "verify-this": "cursor-team-kit",
    "fix-ci": "cursor-team-kit",
    "check-compiler-errors": "cursor-team-kit",
    "run-smoke-tests": "cursor-team-kit",
    "thermo-nuclear-code-quality-review": "cursor-team-kit",
}
EXTRA = {
    "check-agent-compatibility": ("compatibility-scan-review", "startup-review",
                                  "validation-review", "docs-reliability-review"),
    "continual-learning": ("agents-memory-updater",),
}


def references(name):
    plugin = PLUGINS[name]
    yield "references/upstream.md", f"{plugin}/skills/{name}/SKILL.md"
    for agent in EXTRA.get(name, ()):
        yield f"references/{agent}.md", f"{plugin}/agents/{agent}.md"


FILES = {f"skills/portable-{name}/{path}": src
         for name in PLUGINS for path, src in references(name)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()


def regular(path):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"missing or redirected file: {path}")
    return path.read_bytes()


def git(cwd, *args):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1",
               GIT_ALLOW_PROTOCOL="https", GIT_NO_LAZY_FETCH="1")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY"):
        env.pop(key, None)
    return subprocess.check_output(["git", *args], cwd=cwd, env=env, timeout=120)


def read_snapshot(repo, commit):
    """Read only named documents as blobs. Never check out or execute upstream files."""
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("expected a full commit ID")
    data = {}
    for pkg in sorted(set(PLUGINS.values())):
        license_text = git(repo, "cat-file", "blob", f"{commit}:{pkg}/LICENSE")
        if sha(license_text) != LICENSE_SHA256:
            raise ValueError(f"review changed license in {pkg}")
        data["LICENSE"] = license_text
    for path, src in FILES.items():
        entry = git(repo, "ls-tree", commit, "--", src)
        if not entry.startswith(b"100644 blob "):
            raise ValueError(f"expected a regular document: {src}")
        ref = f"{commit}:{src}"
        if int(git(repo, "cat-file", "-s", ref)) > 262144:
            raise ValueError(f"unexpected document size: {src}")
        blob = git(repo, "cat-file", "blob", ref)
        if not blob.decode("utf-8").startswith("---\n") or b"\0" in blob:
            raise ValueError(f"unexpected document: {src}")
        data[path] = blob
    data[LOCK] = encoded({"origin": ORIGIN, "commit": commit,
                          "files": {src: sha(data[path]) for path, src in FILES.items()}})
    return data


def verify():
    pin = json.loads(regular(ROOT / LOCK))
    if (pin["origin"] != ORIGIN or not re.fullmatch("[a-f0-9]{40}", pin["commit"])
            or set(pin["files"]) != set(FILES.values())):
        raise ValueError("unexpected upstream manifest")
    if sha(regular(ROOT / "LICENSE")) != LICENSE_SHA256:
        raise ValueError("upstream license mismatch")
    for path, src in FILES.items():
        if sha(regular(ROOT / path)) != pin["files"][src]:
            raise ValueError(f"modified reference: {path}")
    for name in PLUGINS:
        folder = ROOT / "skills" / ("portable-" + name)
        text = regular(folder / "SKILL.md").decode()
        ui = regular(folder / "agents/openai.yaml").decode()
        if (not text.startswith(f"---\nname: {folder.name}\ndescription: ") or
                "$" + folder.name + " " not in ui or
                any(path not in text for path, _ in references(name))):
            raise ValueError(f"invalid adapter: {folder.name}")
    return pin


def update(apply):
    pin = verify()
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        head = git(repo, "ls-remote", "--exit-code", ORIGIN, "HEAD").decode().split()[0]
        print(f"pinned {pin['commit']}\nupstream {head}")
        if apply and apply != head:
            raise ValueError("HEAD changed or commit differs. Review again before applying.")
        if head == pin["commit"]:
            print("Already current.")
            return
        git(repo, "init", "--bare", "--quiet")
        git(repo, "fetch", "--quiet", "--no-tags", "--depth=1", ORIGIN, "HEAD")
        if git(repo, "rev-parse", "FETCH_HEAD").decode().strip() != head:
            raise ValueError("HEAD changed during fetch. Retry.")
        snapshot = read_snapshot(repo, head)
        print(f"https://github.com/cursor/plugins/compare/{pin['commit']}...{head}")
        changed = [p for p in FILES if snapshot[p] != regular(ROOT / p)]
        for path in changed:
            print("changed", path)
        if not apply:
            print(f"Review the diff, then run python manage.py update --apply {head}")
            return
        if verify() != pin:
            raise ValueError("local snapshot changed")
        for path in changed + [LOCK]:
            target = ROOT / path
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
                f.write(snapshot[path])
            Path(f.name).replace(target)
        verify()
        print(f"Updated {len(changed)} references. Run install --upgrade to sync local copies.")


def install(dest, upgrade=False):
    verify()
    dest = Path(os.path.abspath(dest.expanduser()))
    if dest.resolve() != dest or dest == ROOT / "skills":
        raise ValueError("choose a separate, non-redirected installation directory")
    pending = {}
    marker = ".portable-installed.json"
    for name in PLUGINS:
        target = dest / ("portable-" + name)
        paths = ["SKILL.md", "agents/openai.yaml", *(p for p, _ in references(name))]
        data = {key: regular(ROOT / "skills" / target.name / key) for key in paths}
        data["LICENSE"] = regular(ROOT / "LICENSE")
        old = None
        if os.path.lexists(target):
            if target.resolve() != target:
                raise ValueError(f"redirected skill: {target}")
            actual = {p.relative_to(target).as_posix() for p in target.rglob("*")}
            if actual != set(data) | {marker, "agents", "references"} or any(
                    p.resolve() != p for p in target.rglob("*")):
                raise ValueError(f"unmanaged files in {target}")
            old = {key: sha(regular(target / key)) for key in data}
            if encoded(old) != regular(target / marker):
                raise ValueError(f"preserve local changes in {target}")
            if old == {key: sha(value) for key, value in data.items()}:
                continue
            if not upgrade:
                raise ValueError(f"review changes and use --upgrade for {target}")
        data[marker] = encoded({key: sha(value) for key, value in data.items()})
        pending[target] = (data, old)
    dest.mkdir(parents=True, exist_ok=True)
    for target, (data, previous) in pending.items():
        with tempfile.TemporaryDirectory(dir=dest, prefix=".portable-") as tmp:
            stage = Path(tmp) / "new"
            for path, blob in data.items():
                file = stage / path
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(blob)
            if previous is not None:
                # Keep the backup outside the auto-cleaned staging directory
                # so even a failed rollback cannot delete a user's copy.
                backup = Path(tmp + "-backup")
                target.rename(backup)
            elif os.path.lexists(target):
                raise FileExistsError(target)
            try:
                if previous is not None:
                    actual = {p.relative_to(backup).as_posix(): sha(regular(p))
                              for p in backup.rglob("*") if not p.is_dir()}
                    if actual != {**previous, marker: sha(encoded(previous))}:
                        raise ValueError(f"changed during installation: {target}")
                stage.rename(target)
            except (OSError, ValueError, RuntimeError):
                if previous is not None and not os.path.lexists(target):
                    backup.rename(target)
                raise
            if previous is not None:
                for key in (*previous, marker):
                    (backup / key).unlink()
                for folder in ("references", "agents", ""):
                    (backup / folder).rmdir()
    print(f"Verified {len(PLUGINS)} skills, installed or updated {len(pending)}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="verify the pinned references and adapter layout offline")
    sync = commands.add_parser("update", help="compare with upstream HEAD, preview by default")
    sync.add_argument("--apply", metavar="REVIEWED_SHA", help="apply only the reviewed upstream commit")
    add = commands.add_parser("install", help="install local copies without network access")
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    add.add_argument("--dest", type=Path, default=home / "skills", help="destination skills directory")
    add.add_argument("--upgrade", action="store_true", help="replace previously installed, unedited copies")
    args = parser.parse_args()
    if args.command == "update":
        update(args.apply)
    elif args.command == "install":
        install(args.dest, args.upgrade)
    else:
        print("OK", len(PLUGINS), "skills,", len(FILES), "references,", verify()["commit"])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
        print("ERROR", error, file=sys.stderr)
        sys.exit(1)
