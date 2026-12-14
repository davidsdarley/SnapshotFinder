#!/usr/bin/env python3

# target destination: /run/media/davidsdarley/TomoDB_d7
# /run/media/davidsdarley/<diskName>/tomography

# python3 find_files.py /run/media/davidsdarley/TomoDB_d8/tomography snapshot -i -o CollectedData/matches.txt
"""Recursively find files whose names contain a given string.

Read-only: this script only lists matching paths. It never opens,
modifies, moves, or deletes any file it finds.

Usage:
    python3 find_files.py <start_dir> <search_string> [-i] [-o OUTPUT]

Examples:
    python3 find_files.py /data/snapshots 2024-01
    python3 find_files.py /data/snapshots report -i
    python3 find_files.py /data/snapshots .log -o CollectedData/matches.txt
"""


import argparse
import os
import shutil
import sys
import time

# Colours are only used when writing to a real terminal.
_COLOR = sys.stdout.isatty()
GREEN = "\033[32m" if _COLOR else ""
YELLOW = "\033[33m" if _COLOR else ""
BOLD = "\033[1m" if _COLOR else ""
RESET = "\033[0m" if _COLOR else ""


class Progress:
    """A single status line on stderr that redraws in place while searching."""

    def __init__(self):
        self.enabled = sys.stderr.isatty()
        self.dirs = 0
        self.files = 0
        self.matches = 0
        self.start = time.monotonic()
        self._last_draw = 0.0
        self._spinner = "|/-\\"
        self._spin_i = 0

    def clear(self):
        if self.enabled:
            sys.stderr.write("\r\033[K")
            sys.stderr.flush()

    def update(self, current_dir, force=False):
        if not self.enabled:
            return
        now = time.monotonic()
        if not force and now - self._last_draw < 0.1:  # redraw at most 10x/sec
            return
        self._last_draw = now
        self._spin_i = (self._spin_i + 1) % len(self._spinner)
        status = (
            f"{self._spinner[self._spin_i]} {self.dirs:,} folders | "
            f"{self.files:,} files | {self.matches:,} matches | "
            f"{now - self.start:.0f}s | "
        )
        width = shutil.get_terminal_size((80, 20)).columns - 1
        room = width - len(status)
        if room > 5 and len(current_dir) > room:
            current_dir = "..." + current_dir[-(room - 3):]
        line = (status + current_dir)[:width]
        sys.stderr.write("\r\033[K" + line)
        sys.stderr.flush()


def find_files(start_dir, search_string, ignore_case=False, progress=None):
    """Yield full paths of files under start_dir whose name contains search_string."""
    needle = search_string.lower() if ignore_case else search_string

    def on_error(err):
        if progress:
            progress.clear()
        print(f"{YELLOW}Warning: cannot read {err.filename}: {err.strerror}{RESET}",
              file=sys.stderr)

    for dirpath, _dirnames, filenames in os.walk(start_dir, onerror=on_error):
        if progress:
            progress.dirs += 1
            progress.update(dirpath)
        for name in filenames:
            if progress:
                progress.files += 1
            haystack = name.lower() if ignore_case else name
            if needle in haystack:
                if progress:
                    progress.matches += 1
                yield os.path.join(dirpath, name)


def main():
    parser = argparse.ArgumentParser(
        description="Recursively find files whose names contain a given string."
    )
    parser.add_argument("start_dir", help="Directory to start searching from")
    parser.add_argument("search_string", help="Text to look for in file names")
    parser.add_argument(
        "-i", "--ignore-case", action="store_true", help="Case-insensitive match"
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Also write the results to this file (refuses to overwrite an existing file)",
    )
    args = parser.parse_args()

    if not os.path.isdir(args.start_dir):
        sys.exit(f"Error: '{args.start_dir}' is not a directory")

    if args.output and os.path.exists(args.output):
        sys.exit(f"Error: output file '{args.output}' already exists; choose a new name")

    print(f"Searching {args.start_dir} for file names containing "
          f"'{args.search_string}'{' (ignoring case)' if args.ignore_case else ''}...",
          file=sys.stderr)

    progress = Progress()
    matches = []
    try:
        for path in find_files(args.start_dir, args.search_string,
                               args.ignore_case, progress):
            matches.append(path)
            progress.clear()
            print(f"{GREEN}{BOLD}MATCH{RESET} {GREEN}{path}{RESET}" if _COLOR else path,
                  flush=True)
            progress.update(os.path.dirname(path), force=True)
    except KeyboardInterrupt:
        progress.clear()
        print(f"\n{YELLOW}Interrupted - showing partial results.{RESET}", file=sys.stderr)

    progress.clear()
    elapsed = time.monotonic() - progress.start
    print(f"\nDone: {len(matches):,} matching file(s) found "
          f"({progress.files:,} files in {progress.dirs:,} folders, {elapsed:.1f}s).",
          file=sys.stderr)

    if args.output:
        with open(args.output, "x") as f:  # "x" mode: create only, never overwrite
            f.write("\n".join(sorted(matches)) + ("\n" if matches else ""))
        print(f"Results written to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
