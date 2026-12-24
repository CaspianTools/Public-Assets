#!/usr/bin/env python3
"""
Which store pictures no longer show the app as it is?

  python store_images.py                       every picture: ok, or stale and why
  python store_images.py --reviewed "<key>"    looked at it, nothing visible changed

Reads play-store/images.json, which says what each picture shows and which files draw it:

  {
    "common": ["app/src/main/java/com/example/notes/ui/Theme.kt"],
    "images": {
      "fastlane/metadata/android/*/images/phoneScreenshots/1.png": {
        "kind": "phoneScreenshots",
        "shows": "The list of notes",
        "sources": ["app/src/main/java/com/example/notes/ui/ListScreen.kt"]
      }
    }
  }

A key is a file or a pattern, "sources" can be files or folders, and "common" counts for every
picture except those with "plain": true (a banner or an icon). A picture is stale when a source
was committed after the picture was. Commit first: files not committed yet are not compared.
Exits 1 when anything needs attention. Needs only Python and Git.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from play_common import KINDS, Problem, image_problems, load_settings


class Checker:
    def __init__(self, root):
        self.root = root
        self.manifest_path = root / "play-store" / "images.json"
        if self.git("rev-parse", "--is-shallow-repository") == "true":
            raise Problem("This is a shallow clone, so picture dates can't be trusted. Run: git fetch --unshallow")
        if not self.manifest_path.is_file():
            raise Problem(f"{self.manifest_path} not found. The top of store_images.py shows the format.")
        try:
            self.manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except ValueError as e:
            raise Problem(f"{self.manifest_path} is not valid JSON: {e}")

    def git(self, *args):
        r = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=self.root,
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise Problem(f"git {args[0]}: {r.stderr.strip()}")
        return r.stdout.strip()

    def is_ancestor(self, older, newer):
        return subprocess.run(["git", "merge-base", "--is-ancestor", older, newer],
                              cwd=self.root, capture_output=True).returncode == 0

    def mark_reviewed(self, key):
        images = self.manifest["images"]
        if key not in images:
            raise Problem(f'no picture "{key}". Known:\n  ' + "\n  ".join(images))
        images[key]["reviewed"] = self.git("rev-parse", "HEAD")
        self.manifest_path.write_text(json.dumps(self.manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"reviewed: {key}")

    def check(self, key, image):
        """-> the lines to print, the first starting with the picture's state."""
        kind = image.get("kind")
        if kind not in KINDS:
            return [f'BROKEN   {key}: "kind" must be one of {", ".join(KINDS)}']
        sources = image.get("sources", []) + ([] if image.get("plain") else self.manifest.get("common", []))
        gone = [s for s in sources if not (self.root / s).exists()]
        if gone:
            return [f"BROKEN   {key}: {', '.join(gone)} no longer exists, fix play-store/images.json"]
        files = sorted(p for p in self.root.glob(key) if p.is_file())
        if not files:
            return [f"MISSING  {key}", f"         {image.get('shows', '')}"]
        refused = [f"REFUSED  {f.relative_to(self.root).as_posix()}: {p}" for f in files for p in image_problems(kind, f)]
        changes = {}
        for f in files:
            # A set can be retaken in part, so each picture is judged from its own last commit.
            since = self.git("log", "-1", "--format=%H", "--", f.relative_to(self.root).as_posix())
            if not since or not sources:
                continue
            if image.get("reviewed") and self.is_ancestor(since, image["reviewed"]):
                since = image["reviewed"]
            for line in self.git("log", "--format=%h %as %s", f"{since}..HEAD", "--", *sources).splitlines():
                changes[line] = True
        if changes:
            return refused + [f"STALE    {key}", f"         {image.get('shows', '')}"] + \
                [f"         changed since: {c}" for c in changes]
        return refused or [f"ok       {key}"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--settings", default="play-store/settings.json")
    ap.add_argument("--reviewed", metavar="KEY", help="note that this picture still matches the app")
    args = ap.parse_args(argv)
    checker = Checker(load_settings(args.settings)["root"])
    if args.reviewed:
        checker.mark_reviewed(args.reviewed)
        return 0
    bad = 0
    for key, image in checker.manifest["images"].items():
        lines = checker.check(key, image)
        bad += not lines[0].startswith("ok")
        print("\n".join(lines))
    print(f"\n{bad} need attention." if bad else "\nEvery store picture is up to date.")
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Problem as e:
        sys.exit(str(e))
