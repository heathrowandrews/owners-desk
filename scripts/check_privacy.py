"""Check a release folder and, when requested, the commits on its current branch."""
from __future__ import annotations

import argparse
import os
import re
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = {
    "home path": r"(?i)(?:/(?:Users|home)/|[a-z]:[\\/]+Users[\\/]+)[\w.-]+",
    "private host": r"(?i)\b[\w.-]+\.(?:local|lan|internal|ts\.net)\b",
    "private network": r"\b(?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2,3}\b",
    "email": r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b",
    "phone number": r"(?<!\d)(?:\+1[ .-]?)?\(?\d{3}[). -]+\d{3}[ .-]+\d{4}(?!\d)",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:gh[pousr]_|github_pat_|sk-)[A-Za-z0-9_-]{16,}",
    "debug output": r"Traceback \(most recent call last\):|(?m:^fatal error:.*line \d+)",
    "em dash": r"\u2014",
}
PATTERNS = {name: re.compile(rule) for name, rule in RULES.items()}
CACHE = {"__pycache__", ".pytest_cache"}
PRIVATE_FILES = {".owners-desk", ".env", ".ds_store", "thumbs.db", "prefs.json", "notes.json", "inbox.json",
                 "local.json", "id_rsa", "id_ed25519", "credentials.json", "debug.log"}
PRIVATE_SUFFIXES = {".log", ".db", ".sqlite", ".sqlite3", ".key", ".pem", ".pyc", ".pyo", ".har", ".trace"}
PUBLISHER = "release@owners-desk.invalid"


def private_terms():
    location = os.environ.get("OWNERS_DESK_PRIVATE_TERMS")
    if not location:
        return []
    file = Path(location).expanduser().resolve()
    if file.is_relative_to(ROOT):
        raise ValueError("Keep the private term list outside the release.")
    return [line.strip().casefold() for line in file.read_text().splitlines() if line.strip()]


def text_checks(value, terms):
    # The release identity uses a reserved, non-deliverable project address.
    value = value.replace(PUBLISHER, "")
    labels = [key for key, rule in PATTERNS.items() if rule.search(value)]
    if any(term in value.casefold() for term in terms):
        labels.append("private term")
    return labels


def clean_png(data):
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    pos = 8
    while pos + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + 12 + length
        if end > len(data) or kind not in (b"IHDR", b"IDAT", b"IEND", b"PLTE", b"tRNS", b"sRGB"):
            return False
        if zlib.crc32(data[pos + 4:end - 4]) != struct.unpack_from(">I", data, end - 4)[0]:
            return False
        if kind == b"IEND":
            return length == 0 and end == len(data)
        pos = end
    return False


def check_file(name, data, terms):
    path = Path(name)
    labels = text_checks(name, terms)
    shown = "[private filename]" if labels else name
    if any(p.lower() in PRIVATE_FILES or p.lower().startswith(".env.") or p in CACHE for p in path.parts):
        labels.append("local state")
    if path.suffix.lower() in PRIVATE_SUFFIXES:
        labels.append("private file type")
    if path.suffix.lower() == ".png":
        if not clean_png(data):
            labels.append("unexpected PNG data or metadata")
    else:
        try:
            content = data.decode("utf-8")
        except UnicodeError:
            labels.append("unreviewed binary")
        else:
            labels.extend(text_checks(content, terms))
            if "\0" in content:
                labels.append("unreviewed binary")
    return [f"{shown} ({label})" for label in labels]


def working_files(root, terms, *, release=False):
    findings = []
    for base, dirs, files in os.walk(root):
        if Path(base) != root and (".git" in dirs or ".git" in files):
            findings.append("Remove the nested Git repository from the release folder.")
            dirs.clear()
            continue
        dirs[:] = [d for d in dirs if d != ".git" and (release or d not in CACHE)]
        for name in list(dirs) + files:
            p = Path(base) / name
            rel = p.relative_to(root).as_posix()
            if name == ".git" and p.parent == root:
                continue
            if p.is_symlink():
                findings.append("Review the symbolic link in the release folder.")
            elif p.is_file():
                findings.extend(check_file(rel, p.read_bytes(), terms))
    return findings


def history(root, terms):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE)

    if git("rev-parse", "--show-prefix").strip():
        return ["Run the history check at the root of the project repository."]
    if git("rev-parse", "--is-shallow-repository").strip() != b"false":
        return ["The commit history is incomplete. Use a full clone for the history check."]

    findings = []
    seen = set()
    for rev in git("rev-list", "HEAD").splitlines():
        commit = rev.decode("ascii")
        meta = git("cat-file", "commit", commit).decode("utf-8")
        findings.extend(f"Commit {commit[:8]} ({label})" for label in text_checks(meta, terms))
        for row in git("ls-tree", "-rz", commit).split(b"\0"):
            if not row or row in seen:
                continue
            seen.add(row)
            info, name = row.split(b"\t", 1)
            mode, kind, oid = info.split()
            if mode not in (b"100644", b"100755") or kind != b"blob":
                findings.append(f"Commit {commit[:8]} contains a link or external repository.")
                continue
            findings.extend(check_file(os.fsdecode(name), git("cat-file", "blob", oid), terms))
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true", help="Check each commit reachable from HEAD.")
    args = parser.parse_args()
    try:
        terms = private_terms()
        findings = working_files(ROOT, terms, release=args.history)
        if args.history:
            findings.extend(history(ROOT, terms))
    except (OSError, ValueError, subprocess.SubprocessError):
        sys.exit("Could not read the release, history, or private term list.")
    for item in sorted(set(findings)):
        print(item)
    if findings:
        return 1
    print("Privacy check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
