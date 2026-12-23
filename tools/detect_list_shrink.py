#!/usr/bin/env python3
"""Detect empty/deleted/sharply shrunk service CIDR lists vs a git base (#52).

Threshold is MIN_LIST_RATIO from cidr_io (0.5), or the service's own value in
SERVICE_MIN_LIST_RATIO: a list
trips when it is gone, empty, or its non-empty CIDR line count falls below
that fraction of the pre-run count (same “more than 2×” bar as #49).

Prints comma-separated unique service folder names to stdout (empty if none).
Exit 0 unless a hard tool failure.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from cidr_io import MIN_LIST_RATIO, SERVICE_MIN_LIST_RATIO  # noqa: E402

# One shrink threshold for #52 — shared with write_service_lists (#49).
SHRINK_RATIO = MIN_LIST_RATIO

SERVICES_DIR = os.path.join(ROOT, "services")
LIST_NAME_RE = re.compile(r"^[^/]+\.(?:v6\.)?txt$")
PRIORITY_SERVICES_RE = re.compile(
    r"Запущено с input `services=([^`]+)`"
)
PRIORITY_BULLET_RE = re.compile(
    r"^-\s+\*\*([a-z0-9_]+)\*\*:", re.MULTILINE
)


def count_cidrs(text):
    n = 0
    for line in text.splitlines():
        s = line.strip()
        if not s or s.lstrip().startswith("#"):
            continue
        n += 1
    return n


def git_show(base, rel_path):
    proc = subprocess.run(
        ["git", "show", f"{base}:{rel_path}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    return proc.stdout


def list_base_paths(base):
    proc = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", base, "services"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    paths = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line.startswith("services/"):
            continue
        name = line.rsplit("/", 1)[-1]
        if LIST_NAME_RE.match(name):
            paths.append(line)
    return paths


def list_worktree_paths():
    paths = []
    if not os.path.isdir(SERVICES_DIR):
        return paths
    for entry in sorted(os.listdir(SERVICES_DIR)):
        folder = os.path.join(SERVICES_DIR, entry)
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if LIST_NAME_RE.match(name):
                paths.append(f"services/{entry}/{name}")
    return paths


def service_from_rel(rel_path):
    # services/<name>/<file>
    parts = rel_path.split("/")
    if len(parts) >= 2:
        return parts[1]
    return None


def detect_shrunk_services(base="HEAD"):
    """Return sorted unique service names whose lists emptied, vanished, or shrank."""
    base_paths = set(list_base_paths(base))
    work_paths = set(list_worktree_paths())
    # Only paths that existed before the run can shrink/empty/delete.
    candidates = sorted(base_paths)
    tripped = {}

    for rel in candidates:
        service = service_from_rel(rel)
        if not service:
            continue
        old_text = git_show(base, rel)
        if old_text is None:
            continue
        old_n = count_cidrs(old_text)
        abs_path = os.path.join(ROOT, rel)
        if rel not in work_paths or not os.path.isfile(abs_path):
            tripped[service] = tripped.get(service, [])
            tripped[service].append(f"{rel}: deleted (was {old_n})")
            continue
        with open(abs_path, encoding="utf-8") as f:
            new_text = f.read()
        new_n = count_cidrs(new_text)
        if old_n == 0:
            # Nothing to shrink from; ignore.
            continue
        if new_n == 0:
            tripped[service] = tripped.get(service, [])
            tripped[service].append(f"{rel}: empty (was {old_n})")
            continue
        ratio = SERVICE_MIN_LIST_RATIO.get(service, SHRINK_RATIO)
        if new_n < old_n * ratio:
            tripped[service] = tripped.get(service, [])
            tripped[service].append(
                f"{rel}: {new_n}/{old_n} lines "
                f"(< {ratio:g} × old)"
            )
    return sorted(tripped), tripped


def services_covered_in_issue_body(body):
    """Services already named as priority in an open audit-issue body."""
    if not body:
        return set()
    covered = set()
    m = PRIORITY_SERVICES_RE.search(body)
    if m:
        for part in m.group(1).split(","):
            name = part.strip()
            if name:
                covered.add(name)
    for m in PRIORITY_BULLET_RE.finditer(body):
        covered.add(m.group(1))
    return covered


def filter_uncovered(services, issue_bodies):
    covered = set()
    for body in issue_bodies:
        covered |= services_covered_in_issue_body(body)
    return [s for s in services if s not in covered]


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--base",
        default="HEAD",
        help="Git ref for pre-run lists (default: HEAD)",
    )
    p.add_argument(
        "--issue-body-file",
        action="append",
        default=[],
        help="Path to an open audit issue body; may repeat. "
        "Services already listed as priority there are omitted.",
    )
    p.add_argument(
        "--failed-file",
        default=None,
        help="File with service names whose update script failed (one per "
        "line). They count as shrunk: the #49 guard refuses to write a sharply "
        "smaller list, so a real shrink shows up as a failed script.",
    )
    p.add_argument(
        "--details",
        action="store_true",
        help="Print per-service reasons on stderr",
    )
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv if argv is not None else sys.argv[1:])
    services, details = detect_shrunk_services(base=args.base)
    if args.failed_file and os.path.isfile(args.failed_file):
        with open(args.failed_file, encoding="utf-8") as f:
            for line in f:
                name = line.strip()
                if not name:
                    continue
                details.setdefault(name, []).append("update script failed")
                if name not in services:
                    services.append(name)
        services = sorted(services)
    if args.details:
        for svc in services:
            for reason in details.get(svc, []):
                print(f"{svc}: {reason}", file=sys.stderr)

    bodies = []
    for path in args.issue_body_file:
        with open(path, encoding="utf-8") as f:
            bodies.append(f.read())
    if bodies:
        services = filter_uncovered(services, bodies)

    print(",".join(services))
    return 0


if __name__ == "__main__":
    sys.exit(main())
