#!/usr/bin/env python3
"""
Send a version of an Android app to Google Play: texts, notes and pictures in every language, and
the bundle, together in one edit. Works for any app; what it needs to know is in
play-store/settings.json and the metadata folder that file names.

Run it from the project folder, in this order, never skipping a stage:

  1. python play_publish.py --dry-run
       Checks everything on this computer. No key, nothing sent.
  2. python play_publish.py --key KEY.json
       Uploads into an edit, lets Google check it, then deletes the edit. Nothing changes on Play.
  3. python play_publish.py --key KEY.json --commit --check-live
       The same, then asks for a typed phrase and SENDS IT FOR REVIEW. Unless Managed publishing
       is on in Play Console, Google publishes it as soon as it is approved.

  python play_publish.py --key KEY.json --check-live    compare Play with this folder, change nothing
  python play_publish.py --key KEY.json --pull          copy missing texts from Play into this folder

Needs Python 3.9 or newer. Every stage but the dry run also needs:
  python -m pip install google-api-python-client google-auth
"""
import argparse
import hashlib
import json
import re
import sys
import time
import zipfile
from pathlib import Path

from play_common import KINDS, MAX_SHOTS, SETS, Problem, image_info, image_problems, load_settings

TEXTS = (("title", "title.txt", 30), ("shortDescription", "short_description.txt", 80),
         ("fullDescription", "full_description.txt", 4000))
NOTE_LIMIT = 500
PHRASE = "send for review"
PERMISSION_HELP = (
    "The key's service account may not do this yet. In Play Console, Users and permissions, give it\n"
    "'Manage store presence' and the release permission for this app. A change can take some minutes.")


# ---- the bundle: version and package from its manifest (protobuf)
def _varint(buf, i):
    shift = value = 0
    while True:
        value |= (buf[i] & 0x7F) << shift
        i += 1
        if not buf[i - 1] & 0x80:
            return value, i
        shift += 7


def _fields(buf):
    i = 0
    while i < len(buf):
        key, i = _varint(buf, i)
        number, kind = key >> 3, key & 7
        if kind == 0:
            value, i = _varint(buf, i)
        elif kind in (1, 5):
            size = 8 if kind == 1 else 4
            value, i = buf[i:i + size], i + size
        elif kind == 2:
            size, i = _varint(buf, i)
            value, i = buf[i:i + size], i + size
        else:
            raise ValueError("unexpected data in the manifest")
        yield number, value


def _attribute(buf):
    """XmlAttribute: 2 is the name, 3 the value as text, 6 the compiled value."""
    parts = dict(_fields(buf))
    value = parts.get(3, b"").decode("utf-8")
    if not value and 6 in parts:
        item = dict(_fields(parts[6]))
        if 7 in item:  # a number, as decimal (6) or hexadecimal (7)
            number = dict(_fields(item[7]))
            value = str(number.get(6, number.get(7, "")))
        elif 2 in item:
            value = dict(_fields(item[2])).get(1, b"").decode("utf-8")
    return parts.get(2, b"").decode("utf-8"), value


def read_bundle(path):
    """(package, version code, version name) of an .aab."""
    try:
        with zipfile.ZipFile(path) as z:
            root = dict(_fields(z.read("base/manifest/AndroidManifest.xml")))[1]
        found = dict(_attribute(v) for n, v in _fields(root) if n == 4)
        return found["package"], int(found["versionCode"]), found.get("versionName", "")
    except (KeyError, IndexError, ValueError, zipfile.BadZipFile) as e:
        raise Problem(f"{path}: can't read the version from this bundle ({e!r})")


def find_bundle(settings):
    """The newest file the "bundle" setting matches, or None."""
    hits = [p for p in settings["root"].glob(settings["bundle"]) if p.is_file()]
    return max(hits, key=lambda p: p.stat().st_mtime) if hits else None


# ---- the metadata folder
def read_text(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip() if path.is_file() else None


def natural(path):
    """10.png comes after 2.png."""
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", path.name.lower())]


def read_language(folder, code):
    images = {}
    for kind in KINDS:
        if kind in SETS:
            files = [p for p in (folder / "images" / kind).glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg")]
        else:
            files = [p for ext in ("png", "jpg", "jpeg") for p in [folder / "images" / f"{kind}.{ext}"] if p.is_file()][:1]
        if files:
            images[kind] = sorted(files, key=natural)
    return {"code": folder.name, "texts": {key: read_text(folder / name) for key, name, _ in TEXTS},
            "note": read_text(folder / "changelogs" / f"{code}.txt"), "images": images}


def read_metadata(settings, code):
    base = settings["root"] / settings["metadata"]
    if not base.is_dir():
        raise Problem(f"{base} not found. Set \"metadata\" in the settings, or fill it with --pull.")
    return [read_language(d, code) for d in sorted(base.iterdir()) if d.is_dir() and not d.name.startswith(".")]


def check_language(lang, want_listing, want_release):
    """-> (problems, warnings)"""
    code, problems, warnings = lang["code"], [], []
    if code == "in" or not re.fullmatch(r"[a-z]{2,3}(-[A-Z]{2}|-\d{3})?", code):
        problems.append("the folder name is not a Play language code (Indonesian is id, not in)")
    if want_listing:
        for key, name, limit in TEXTS:
            text = lang["texts"][key]
            if not text:
                problems.append(f"{name} is missing or empty")
            elif len(text) > limit:
                problems.append(f"{name} has {len(text)} characters, the limit is {limit}")
        for kind, files in lang["images"].items():
            for f in files:
                problems += [f"{kind}/{f.name}: {p}" for p in image_problems(kind, f)]
            if kind in SETS and len(files) > MAX_SHOTS:
                problems.append(f"{kind}: {len(files)} pictures, the limit is {MAX_SHOTS}")
            if kind == "phoneScreenshots" and len(files) < 2:
                problems.append(f"{kind}: only {len(files)}, Play wants at least 2")
            elif kind in SETS[1:] and len(files) < 4:
                warnings.append(f"{kind}: only {len(files)}, Google asks for at least 4")
    if want_release:
        if not lang["note"]:
            warnings.append("no release note for this version")
        elif len(lang["note"]) > NOTE_LIMIT:
            problems.append(f"the release note has {len(lang['note'])} characters, the limit is {NOTE_LIMIT}")
    return problems, warnings


# ---- the key
def check_key(path):
    """Refuse a key inside any Git project: one commit there and it has leaked."""
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise Problem(f"key not found: {path}")
    if any((parent / ".git").exists() for parent in path.parents):
        raise Problem(f"{path} is inside a Git project. Move the key outside every project folder.\n"
                      "If it was ever committed, delete it in Google Cloud and make a new one.")
    try:
        info = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        info = {}
    if not isinstance(info, dict) or info.get("type") != "service_account":
        raise Problem(f"{path} is not a service account key")
    return path


# ---- Google Play
class Play:
    """One app on Play. `edits` is the edits() part of the Android Publisher API, version 3."""

    def __init__(self, edits, package):
        self.edits, self.package, self.edit = edits, package, None

    def call(self, request, what):
        """Run a request, waiting and trying again when Google is busy."""
        for attempt in range(5):
            try:
                return request.execute()
            except Exception as e:
                status = int(getattr(getattr(e, "resp", None), "status", 0) or 0)
                if status in (429, 500, 502, 503, 504) and attempt < 4:
                    wait = 3 * 2 ** attempt
                    print(f"    {what}: Google answered {status}, trying again in {wait} s")
                    time.sleep(wait)
                    continue
                if status in (401, 403):
                    print(f"\n{what}: Google answered {status}.\n{PERMISSION_HELP}\n")
                raise

    def where(self, **more):
        return dict(packageName=self.package, editId=self.edit, **more)

    def open(self):
        self.edit = self.call(self.edits.insert(packageName=self.package, body={}), "open an edit")["id"]

    def discard(self):
        """Throw the edit away. Quiet on failure: Google drops an unfinished edit by itself."""
        if self.edit:
            try:
                self.edits.delete(**self.where()).execute()
            except Exception:
                print("  (the unfinished edit could not be deleted; it was never sent, and it expires by itself)")
            self.edit = None

    def listings(self):
        found = self.call(self.edits.listings().list(**self.where()), "read the texts").get("listings", [])
        return {item["language"]: item for item in found}

    def hashes(self, code, kind):
        found = self.call(self.edits.images().list(**self.where(language=code, imageType=kind)), f"{code} {kind}")
        return [i.get("sha256") for i in found.get("images", [])]

    def track(self, name):
        return self.call(self.edits.tracks().get(**self.where(track=name)), f"read the {name} track").get("releases", [])


def connect(key, package):
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError:
        raise Problem("Google's library is missing. Run: python -m pip install google-api-python-client google-auth")
    credentials = service_account.Credentials.from_service_account_file(
        str(key), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return Play(build("androidpublisher", "v3", credentials=credentials, cache_discovery=False).edits(), package)


def media(path, mime, resumable=False):
    from googleapiclient.http import MediaFileUpload
    return MediaFileUpload(str(path), mimetype=mime, resumable=resumable)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def upload_listing(play, langs):
    """Send what differs from Play. -> what was changed, in words."""
    live, changed = play.listings(), []
    for lang in langs:
        code, now = lang["code"], live.get(lang["code"], {})
        if any((now.get(k) or "").replace("\r\n", "\n").strip() != v for k, v in lang["texts"].items()):
            body = dict(now, language=code, **lang["texts"])  # keeps what we don't manage, such as a video
            play.call(play.edits.listings().update(**play.where(language=code, body=body)), f"{code} texts")
            changed.append(f"{code} texts")
        for kind, files in lang["images"].items():
            if play.hashes(code, kind) == [sha256(f) for f in files]:
                continue
            images = play.edits.images()
            play.call(images.deleteall(**play.where(language=code, imageType=kind)), f"{code} {kind}")
            for f in files:
                play.call(images.upload(**play.where(language=code, imageType=kind,
                                                     media_body=media(f, image_info(f)[0]))), f"{code} {f.name}")
            count = len(play.hashes(code, kind))
            if count != len(files):
                raise RuntimeError(f"{code} {kind}: sent {len(files)}, Play has {count}")
            changed.append(f"{code} {kind} ({len(files)})")
        print(f"  {code}: done")
    return changed


def describe(release):
    share = f" to {release['userFraction']:.0%} of users" if "userFraction" in release else ""
    return f"{release.get('name', '?')} {release.get('versionCodes', [])}: {release.get('status')}{share}"


def add_release(play, track, bundle, version, notes, rollout):
    _, code, name = version
    have = play.call(play.edits.bundles().list(**play.where()), "list the bundles").get("bundles", [])
    if code in [b["versionCode"] for b in have]:
        print(f"  version code {code} is already on Play, the bundle is not sent again")
    else:
        print(f"  sending {bundle.name} ...")
        sent = play.call(play.edits.bundles().upload(**play.where(
            media_body=media(bundle, "application/octet-stream", resumable=True))), "send the bundle")
        if sent["versionCode"] != code:
            raise RuntimeError(f"Play read version code {sent['versionCode']}, expected {code}")
    for release in play.track(track):
        print(f"  on {track} now: {describe(release)}")
    release = {"name": f"{code} ({name})", "versionCodes": [str(code)], "status": "completed", "releaseNotes": notes}
    if rollout < 1:
        release.update(status="inProgress", userFraction=rollout)
    play.call(play.edits.tracks().update(**play.where(track=track, body={"track": track, "releases": [release]})),
              f"set the {track} track")
    return release


def check_live(play, langs, track, version, notes):
    """Compare Play with the folder, changing nothing. -> how many things differ."""
    play.open()
    differs = []
    try:
        live = play.listings()
        for lang in langs:
            code = lang["code"]
            if code not in live:
                differs.append(f"{code}: not on Play")
                continue
            differs += [f"{code}: {key} differs" for key, text in lang["texts"].items()
                        if text and (live[code].get(key) or "").replace("\r\n", "\n").strip() != text]
            for kind, files in lang["images"].items():
                theirs = play.hashes(code, kind)
                if len(theirs) != len(files):
                    differs.append(f"{code}: {kind}, {len(theirs)} on Play and {len(files)} here")
                elif theirs != [sha256(f) for f in files]:
                    differs.append(f"{code}: {kind}, not the same pictures as here")
        extra = sorted(set(live) - {lang["code"] for lang in langs})
        if extra:
            print(f"  on Play but not here: {', '.join(extra)}")
        releases = play.track(track)
        for release in releases:
            print(f"  {track}: {describe(release)}")
        if version:
            mine = next((r for r in releases if str(version[1]) in r.get("versionCodes", [])), None)
            if not mine:
                differs.append(f"version code {version[1]} is not on {track}")
            else:
                theirs = {n["language"]: n["text"].replace("\r\n", "\n").strip() for n in mine.get("releaseNotes", [])}
                differs += [f"{n['language']}: release note differs" for n in notes if theirs.get(n["language"]) != n["text"]]
    finally:
        play.discard()
    for d in differs:
        print(f"  DIFFERS  {d}")
    print("Play matches this folder." if not differs else f"{len(differs)} difference(s).")
    print("Google doesn't tell scripts about its review: see Publishing overview in Play Console.")
    return len(differs)


def pull(play, settings):
    """Write Play's texts into the folder where there are none. Never overwrites a file."""
    base = settings["root"] / settings["metadata"]
    play.open()
    try:
        live = play.listings()
    finally:
        play.discard()
    for code, item in sorted(live.items()):
        for key, name, _ in TEXTS:
            path, theirs = base / code / name, (item.get(key) or "").replace("\r\n", "\n").strip()
            ours = read_text(path)
            if ours is None and theirs:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(theirs + "\n", encoding="utf-8")
                print(f"  {code}/{name}: added")
            elif ours is not None and ours != theirs:
                print(f"  {code}/{name}: differs from Play, left as it is here")
    print(f"{len(live)} language(s) on Play.")


def confirmed(summary):
    print("\n" + "=" * 70)
    print("THIS SENDS IT TO GOOGLE FOR REVIEW. Unless Managed publishing is on,")
    print("Google publishes it as soon as it is approved.")
    for line in summary:
        print(f"  {line}")
    print("A draft saved by hand in Play Console may be replaced.")
    print("=" * 70)
    try:
        return input(f'Type "{PHRASE}" to send, anything else to stop: ').strip() == PHRASE
    except EOFError:
        return False


def share(text):
    value = float(text)
    if not 0 < value <= 1:
        raise argparse.ArgumentTypeError("must be above 0 and at most 1, for example 0.2 for 20%")
    return value


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--settings", default="play-store/settings.json")
    ap.add_argument("--key", help="service account key (JSON), kept outside every Git project")
    ap.add_argument("--track", help="production, beta, alpha or internal (default: from the settings)")
    ap.add_argument("--rollout", type=share, default=1.0, help="share of users who get it first, e.g. 0.2")
    ap.add_argument("--listing-only", action="store_true", help="texts and pictures, no release")
    ap.add_argument("--release-only", action="store_true", help="bundle and notes, no texts or pictures")
    ap.add_argument("--listing-ahead", action="store_true",
                    help="allow --listing-only --commit: the page changes without a new version")
    ap.add_argument("--dry-run", action="store_true", help="check on this computer only")
    ap.add_argument("--commit", action="store_true", help="SEND FOR REVIEW, after a typed phrase")
    ap.add_argument("--check-live", action="store_true", help="compare Play with this folder")
    ap.add_argument("--pull", action="store_true", help="copy missing texts from Play")
    args = ap.parse_args(argv)
    if args.listing_only and args.release_only:
        ap.error("--listing-only and --release-only leave nothing to do")
    if args.dry_run and (args.commit or args.check_live or args.pull):
        ap.error("--dry-run never contacts Play")
    if args.pull and (args.commit or args.check_live):
        ap.error("--pull runs on its own")
    if args.listing_only and args.commit and not args.listing_ahead:
        ap.error("this would change the page before the version it describes. Send both together, "
                 "or add --listing-ahead if the owner wants only the page changed.")
    if not args.dry_run and not args.key:
        ap.error("--key is needed, or use --dry-run")
    return args


def main(argv=None, make_play=connect):
    args = parse_args(argv)
    settings = load_settings(args.settings)
    package, track = settings["package"], args.track or settings["track"]
    if args.pull:
        pull(make_play(check_key(args.key), package), settings)
        return 0

    looking = args.check_live and not args.commit
    want_listing, want_release = not args.release_only, not args.listing_only
    bundle = find_bundle(settings)
    version = read_bundle(bundle) if want_release and bundle else None
    if want_release and not looking and not version:
        raise Problem(f"no bundle at {settings['bundle']}. Build the release first, or use --listing-only.")
    if version and version[0] != package:
        raise Problem(f"{bundle} is {version[0]}, not {package}")

    langs = read_metadata(settings, version[1] if version else 0)
    notes = [{"language": lang["code"], "text": lang["note"]} for lang in langs if lang["note"]]
    problems, warnings = [], []
    if not any(lang["code"] == settings["defaultLanguage"] for lang in langs):
        problems.append(f"no folder for the default language, {settings['defaultLanguage']}")
    for lang in langs:
        bad, odd = check_language(lang, want_listing, version is not None)
        problems += [f"{lang['code']}: {p}" for p in bad]
        warnings += [f"{lang['code']}: {w}" for w in odd]

    print(f"{package}, {len(langs)} language(s)")
    if version:
        print(f"  version {version[2]}, code {version[1]}, from {bundle.relative_to(settings['root'])}")
    if want_listing:
        pictures = sum(len(files) for lang in langs for files in lang["images"].values())
        print(f"  listing: texts, and {pictures} pictures (only what differs from Play is sent)")
    if want_release and not looking:
        print(f"  release: {track}, {args.rollout:.0%} of users, notes in {len(notes)} language(s)")
    for w in warnings:
        print(f"WARNING  {w}")
    for p in problems:
        print(f"PROBLEM  {p}")
    if problems and not looking:
        raise Problem(f"{len(problems)} problem(s) to fix. Nothing was sent to Play.")
    if args.dry_run:
        print("Dry run passed. Nothing was sent to Play.")
        return 0

    play = make_play(check_key(args.key), package)
    if looking:
        return 1 if check_live(play, langs if want_listing else [], track, version, notes) else 0

    play.open()
    try:
        summary = []
        if want_listing:
            summary.append("page: " + (", ".join(upload_listing(play, langs)) or "nothing differs"))
        if want_release:
            release = add_release(play, track, bundle, version, notes, args.rollout)
            summary.append(f"{track}: {describe(release)}, notes in {len(notes)} language(s)")
        play.call(play.edits.validate(**play.where()), "Google's check")
        print("Google's check passed.")
        if not args.commit:
            print("\n".join(f"  {line}" for line in summary))
            print("Rehearsal only: the edit is deleted, nothing changed on Play.")
            return 0
        if not confirmed(summary):
            print("Stopped. Nothing changed on Play.")
            return 1
        play.call(play.edits.commit(**play.where()), "send for review")
        play.edit = None
        print("Sent for review.")
    finally:
        play.discard()
    if args.check_live:
        return 1 if check_live(play, langs if want_listing else [], track, version, notes) else 0
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    try:
        sys.exit(main())
    except Problem as e:
        sys.exit(f"\n{e}")
