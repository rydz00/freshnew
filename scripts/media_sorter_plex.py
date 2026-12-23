#!/usr/bin/env python3

import os
import re
import glob
import shutil
import readline
from pathlib import Path

VIDEO_EXT = {
    ".mkv", ".mp4", ".avi", ".m4v", ".mov",
    ".wmv", ".mpg", ".mpeg", ".ts", ".webm", ".flv"
}

SUB_EXT = {
    ".srt", ".ass", ".ssa", ".sub", ".idx", ".vtt"
}

# TAB completion for directories
def complete_path(text, state):
    expanded = os.path.expanduser(text or "")
    matches = glob.glob(expanded + "*")

    matches = [
        p + "/" if os.path.isdir(p) else p
        for p in matches
        if os.path.isdir(p)
    ]

    matches.sort()

    try:
        return matches[state]
    except IndexError:
        return None

readline.set_completer(complete_path)
readline.parse_and_bind("tab: complete")
readline.set_completer_delims(" \t\n")

# Remove invalid filesystem characters
def sanitize(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name)
    name = re.sub(r"[._]+", " ", name)
    name = re.sub(r"\s+", " ", name)
    return name.strip(" .-_")

# Strip common release information
RELEASE_TAGS = re.compile(
    r"""(?ix)
    \b(
    480p|720p|1080p|2160p|4k|8k|
    bluray|blu-ray|brrip|bdrip|dvdrip|
    webrip|web-dl|webdl|hdtv|remux|
    x264|x265|h264|h265|hevc|av1|
    aac|ac3|eac3|dts|dts-hd|truehd|
    atmos|dd5\.1|ddp5\.1|hdr10|hdr|dv|
    proper|repack|limited|extended|unrated|
    yify|yts|rarbg|eztv
    )\b
    """
)

EPISODE = re.compile(
    r"^(.*?)[ ._-]+S(\d{1,2})E(\d{1,3})",
    re.I
)

EPISODE_ALT = re.compile(
    r"^(.*?)[ ._-]+(\d{1,2})x(\d{1,3})",
    re.I
)

YEAR = re.compile(r"\b(19\d{2}|20\d{2})\b")

def classify(stem):

    match = EPISODE.match(stem)

    if not match:
        match = EPISODE_ALT.match(stem)

    if match:
        show = sanitize(match.group(1))
        season = int(match.group(2))

        if show:
            return "show", show, season

    year_match = YEAR.search(stem)

    if year_match:
        year = year_match.group(1)
        title = sanitize(stem[:year_match.start()])
        title = sanitize(RELEASE_TAGS.sub("", title))

        if title:
            return "movie", f"{title} ({year})", None

    title = RELEASE_TAGS.split(stem)[0]
    title = sanitize(title)

    return "movie", title or sanitize(stem), None


def unique_target(target):

    if not target.exists():
        return target

    base = target.stem
    extension = target.suffix
    counter = 2

    while True:
        candidate = target.with_name(
            f"{base} ({counter}){extension}"
        )

        if not candidate.exists():
            return candidate

        counter += 1


print("\n================================")
print("       PLEX MEDIA ORGANIZER")
print("================================\n")

source_input = input(
    "Enter SOURCE directory (TAB to complete): "
).strip()

source = Path(source_input).expanduser().resolve()

if not source.is_dir():
    print("ERROR: Source directory does not exist.")
    raise SystemExit(1)

destination_input = input(
    "\nEnter DESTINATION parent directory: "
).strip()

destination = Path(destination_input).expanduser().resolve()

if source == destination:
    print("ERROR: Source and destination cannot be identical.")
    raise SystemExit(1)

movie_root = destination / "Movie"
shows_root = destination / "Shows"

print("\nScanning recursively...")

videos = []

for root, dirs, files in os.walk(source):

    # Never scan destination if it is inside source
    dirs[:] = [
        d for d in dirs
        if (Path(root) / d).resolve() != destination
        and not (Path(root) / d).resolve().is_relative_to(destination)
    ]

    for filename in files:
        path = Path(root) / filename

        if path.suffix.lower() in VIDEO_EXT:
            videos.append(path)

moves = []
used = set()

for video in videos:

    kind, name, season = classify(video.stem)

    if kind == "show":
        folder = shows_root / name / f"Season {season:02d}"
    else:
        folder = movie_root / name

    target = folder / (sanitize(video.stem) + video.suffix)
    target = Path(target)

    # Preserve original extension and sanitized filename
    moves.append((video, target))
    used.add(video.resolve())

    # Find matching subtitles
    for item in video.parent.iterdir():

        if not item.is_file():
            continue

        if item.suffix.lower() not in SUB_EXT:
            continue

        if item.stem.lower() == video.stem.lower():

            sub_target = folder / (
                sanitize(item.stem) + item.suffix
            )

            moves.append((item, sub_target))
            used.add(item.resolve())

print("\n================================")
print("          PREVIEW")
print("================================")

print(f"Videos found: {len(videos)}")
print(f"Total files:  {len(moves)}")

for src, dst in moves:
    print(f"\n{src}")
    print(f"  --> {dst}")

print("\nMovies destination:", movie_root)
print("Shows destination: ", shows_root)

answer = input(
    "\nType MOVE to organize files, or ENTER to cancel: "
).strip()

if answer != "MOVE":
    print("\nCancelled. Nothing moved.")
    raise SystemExit(0)

moved = 0
skipped = 0
errors = 0

for src, dst in moves:

    try:
        if not src.exists():
            print("SKIP (missing):", src)
            skipped += 1
            continue

        if dst.exists():
            dst = unique_target(dst)

        dst.parent.mkdir(parents=True, exist_ok=True)

        shutil.move(str(src), str(dst))

        print("MOVED:", src.name)
        moved += 1

    except OSError as error:
        print("ERROR:", src, error)
        errors += 1

print("\n================================")
print("       ORGANIZATION DONE")
print("================================")
print(f"Moved:   {moved}")
print(f"Skipped: {skipped}")
print(f"Errors:  {errors}")
print(f"\nMovies: {movie_root}")
print(f"Shows:  {shows_root}")

