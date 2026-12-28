#!/usr/bin/env python3
"""Generate the synthetic benchmark corpus: benign text plus planted FAKE secrets.

All planted values are clearly fake synthetic examples (0000EXAMPLE style).
No real files and no real credentials are ever involved.
"""
import os
import random
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "corpus")

BENIGN_LINES = [
    "The quick brown fox jumps over the lazy dog near the river bank.",
    "let total = price * count + shipping",
    "fn page_count(rows) { return (rows + 24) / 25 }",
    "Meeting notes from Tuesday: roadmap, hiring, and lunch plans.",
    "Contact us at hello@example.com for more details about the event.",
    "The garden report lists tomatoes, basil, peppers, and cucumbers.",
    "Chapter four discusses sorting, searching, and graph traversal.",
    "Revenue grew steadily across the quarter in every region listed.",
    "Please bring a notebook, a pen, and the printed agenda with you.",
    "The museum opens at nine and closes at six on weekdays only.",
    "A gentle rain fell over the harbor while the ferries came and went.",
    "This module renders tables, charts, and summary cards for users.",
]

# Each planted line must trigger exactly one pattern in both scanners.
PLANTED = [
    'aws_key = "AKIA0000EXAMPLE000"',
    'gh = "ghp_0000EXAMPLE000000000"',
    "-----BEGIN PRIVATE KEY-----",
    'k = "sk-0000EXAMPLE0000"',
    'slack = "xoxb-0000-EXAMPLE-0000"',
    'g = "AIza0000EXAMPLE0000"',
    'jwt = "eyJ0000EXAMPLE.eyJ0000EXAMPLE.sig00"',
    'password = "hunter2-example-0000"',
]


def main() -> None:
    rng = random.Random(20261228)
    os.makedirs(ROOT, exist_ok=True)
    planted_at = {}
    # 40 planted secrets, spread over 40 distinct files, one per file.
    plant_files = rng.sample(range(2000), 40)
    for n, fidx in enumerate(plant_files):
        planted_at[fidx] = PLANTED[n % len(PLANTED)]

    total_bytes = 0
    for i in range(2000):
        sub = os.path.join(ROOT, f"dir{i % 20:02d}")
        os.makedirs(sub, exist_ok=True)
        path = os.path.join(sub, f"file{i:04d}.txt")
        lines = []
        target_lines = rng.randint(125, 175)
        for _ in range(target_lines):
            lines.append(rng.choice(BENIGN_LINES))
        if i in planted_at:
            pos = rng.randint(0, len(lines))
            lines.insert(pos, planted_at[i])
        data = ("\n".join(lines) + "\n").encode()
        with open(path, "wb") as fh:
            fh.write(data)
        total_bytes += len(data)

    # Edge cases both scanners must skip, each hiding a fake marker:
    edge = os.path.join(ROOT, "dir00")
    with open(os.path.join(edge, "binary.bin"), "wb") as fh:
        fh.write(b"\x00\x01\x02 binary AKIA0000EXAMPLE000\n" + b"x" * 500)
    with open(os.path.join(edge, "large.txt"), "wb") as fh:
        fh.write(b"benign filler line for a very large file\n" * 30000)
        fh.write(b'aws_key = "AKIA0000EXAMPLE000"\n')
    with open(os.path.join(edge, "latin1.txt"), "wb") as fh:
        fh.write("café fermé AKIA0000EXAMPLE000\n".encode("latin-1"))

    nfiles = sum(len(names) for _, _, names in os.walk(ROOT))
    total = sum(os.path.getsize(os.path.join(dp, f))
                for dp, _, names in os.walk(ROOT) for f in names)
    print(f"files={nfiles} bytes={total} planted=40")


if __name__ == "__main__":
    main()
