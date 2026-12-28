#!/usr/bin/env python3
"""Python baseline for the Blood secret scanner pilot.

Benchmark tooling only. Implements exactly the same logic as main.blood:
same pattern order, same size cap (1,000,000 bytes), same binary check
(first 8192 bytes for a NUL), same strict UTF-8 requirement, same
depth-first name-sorted directory walk. Reports only path:line:pattern_name.
"""
import os
import sys

SIZE_CAP = 1_000_000


def contains_ci(line: str, needle: str) -> bool:
    return needle in line.lower()


def contains_token_prefix(line: str, prefix: str) -> bool:
    start = 0
    while True:
        i = line.find(prefix, start)
        if i < 0:
            return False
        if i == 0:
            return True
        prev = line[i - 1]
        if not (prev.isascii() and prev.isalnum()):
            return True
        start = i + 1


GENERIC_KEYS = ("password", "passwd", "api_key", "apikey", "api-key",
                "secret", "access_token", "auth_token")


def has_generic_assignment(line: str) -> bool:
    if "=" not in line and ":" not in line:
        return False
    low = line.lower()
    return any(k in low for k in GENERIC_KEYS)


def scan_line(line: str):
    out = []
    if "AKIA" in line:
        out.append("aws_access_key")
    if any(p in line for p in ("ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_")):
        out.append("github_token")
    if "-----BEGIN" in line and "PRIVATE KEY" in line:
        out.append("private_key_header")
    if contains_token_prefix(line, "sk-"):
        out.append("openai_style_key")
    if any(p in line for p in ("xoxb-", "xoxa-", "xoxp-", "xoxr-", "xoxs-")):
        out.append("slack_token")
    if "AIza" in line:
        out.append("google_api_key")
    if contains_token_prefix(line, "eyJ") and "." in line:
        out.append("jwt")
    if has_generic_assignment(line):
        out.append("generic_assignment")
    return out


def file_report(path: str) -> str:
    try:
        size = os.path.getsize(path)
    except OSError:
        return ""
    if size > SIZE_CAP:
        return ""
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        return ""
    if b"\x00" in data[:8192]:
        return ""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return ""
    out = []
    for idx, line in enumerate(text.splitlines()):
        for name in scan_line(line):
            out.append(f"{path}:{idx + 1}:{name}\n")
    return "".join(out)


def collect_files(dirpath: str, out: list) -> None:
    for name in sorted(os.listdir(dirpath)):
        path = os.path.join(dirpath, name)
        if os.path.isdir(path) and not os.path.islink(path):
            collect_files(path, out)
        elif os.path.isfile(path) and not os.path.islink(path):
            out.append(path)


def scan_path(root: str) -> str:
    if os.path.isdir(root):
        files: list = []
        collect_files(root, files)
        return "".join(file_report(f) for f in files)
    return file_report(root)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.stdout.write("usage: scan.py <dir-or-file>\n")
        sys.exit(1)
    sys.stdout.write(scan_path(sys.argv[1]))
