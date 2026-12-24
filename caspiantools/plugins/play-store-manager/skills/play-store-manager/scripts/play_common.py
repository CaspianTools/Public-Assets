"""Shared by play_publish.py and store_images.py: the project's settings, and Play's picture rules."""
import json
import os
import struct
from pathlib import Path

MB = 1024 * 1024
SETS = ("phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots")
SINGLES = ("featureGraphic", "icon")
KINDS = SETS + SINGLES
MAX_SHOTS = 8

# From https://support.google.com/googleplay/android-developer/answer/9866151, read December 2026.
# (shortest side, longest side, longest side as a multiple of the shortest)
SHOT_RULES = {
    "phoneScreenshots": (320, 3840, 2.3),
    "sevenInchScreenshots": (1080, 7680, 2.3),
    "tenInchScreenshots": (1080, 7680, 2.3),
}


class Problem(Exception):
    """Something to fix on this computer. Nothing has been sent to Play."""


def load_settings(path):
    """The settings, plus "root": the project folder, one level above play-store/."""
    path = Path(path).resolve()
    if not path.is_file():
        raise Problem(f"{path} not found. Run this from the project folder, or pass --settings.")
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise Problem(f"{path} is not valid JSON: {e}")
    if not settings.get("package"):
        raise Problem(f'{path}: "package" is missing')
    settings.setdefault("metadata", "fastlane/metadata/android")
    settings.setdefault("bundle", "app/build/outputs/bundle/release/app-release.aab")
    settings.setdefault("defaultLanguage", "en-US")
    settings.setdefault("track", "production")
    settings["root"] = path.parent.parent
    return settings


def image_info(path):
    """(mime type, width, height, has alpha) of a PNG or JPEG, else None."""
    data = Path(path).read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 25:
        width, height = struct.unpack(">II", data[16:24])
        return "image/png", width, height, data[25] in (4, 6)
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data) and data[i] == 0xFF:
            marker = data[i + 1]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                height, width = struct.unpack(">HH", data[i + 5:i + 9])
                return "image/jpeg", width, height, False
            i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    return None


def image_problems(kind, path):
    """What Play would refuse about one picture."""
    info = image_info(path)
    if not info:
        return ["not a PNG or JPEG"]
    mime, width, height, alpha = info
    size = os.path.getsize(path)
    if kind == "icon":
        problems = []
        if mime != "image/png" or (width, height) != (512, 512):
            problems.append(f"{width}x{height}, must be a 512x512 PNG")
        if size > MB:
            problems.append("over 1 MB")
        return problems
    problems = ["has an alpha channel, flatten it to RGB"] if alpha else []
    if kind == "featureGraphic":
        if (width, height) != (1024, 500):
            problems.append(f"{width}x{height}, must be 1024x500")
        return problems
    shortest, longest, ratio = SHOT_RULES[kind]
    if min(width, height) < shortest or max(width, height) > longest:
        problems.append(f"{width}x{height}, each side must be {shortest} to {longest} px")
    if max(width, height) > ratio * min(width, height):
        problems.append(f"{width}x{height}, the long side is over {ratio} times the short side")
    if size > 8 * MB:
        problems.append("over 8 MB")
    return problems
