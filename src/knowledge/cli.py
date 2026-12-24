"""CLI for managing the Candidate Knowledge Base."""

from __future__ import annotations

import argparse
import sys

from src.knowledge.seed_import import import_seed
from src.knowledge.store import KnowledgeStore
from src.knowledge.updater import build_source_profile, check_staleness, propose_add_text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jobapply-kb", description="Candidate Knowledge Base CLI")
    parser.add_argument("--root", default="knowledge/private", help="KB root directory")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("seed", help="Import initial seed into knowledge/private/")
    add_p = sub.add_parser("add", help="Propose a new fact from free text")
    add_p.add_argument("text", help="Free-text fact to structure and queue")
    sub.add_parser("pending", help="List pending proposed changes")
    app_p = sub.add_parser("approve", help="Approve a pending change by ID")
    app_p.add_argument("change_id")
    rej_p = sub.add_parser("reject", help="Reject a pending change by ID")
    rej_p.add_argument("change_id")
    sub.add_parser("check-staleness", help="Check for stale or conflicting facts")
    build_p = sub.add_parser("build", help="Compile verified KB into source_profile.json")
    build_p.add_argument("--out", default="source_profile.json")

    args = parser.parse_args(argv)
    store = KnowledgeStore(args.root)

    if args.cmd == "seed":
        import_seed(store)
        print("Seed imported into", store.root)
    elif args.cmd == "add":
        chg = propose_add_text(store, args.text)
        print(f"Queued pending change {chg.id} -> {chg.target_file}")
    elif args.cmd == "pending":
        for c in store.load_pending_changes():
            if c.status == "pending":
                print(f"{c.id} [{c.action}] {c.target_file}: {c.fact.text if c.fact else c.reason}")
    elif args.cmd == "approve":
        ok = store.resolve_change(args.change_id, "approve")
        print("Approved" if ok else "Change not found")
        return 0 if ok else 1
    elif args.cmd == "reject":
        ok = store.resolve_change(args.change_id, "reject")
        print("Rejected" if ok else "Change not found")
        return 0 if ok else 1
    elif args.cmd == "check-staleness":
        warnings = check_staleness(store)
        if not warnings:
            print("No staleness issues found.")
        else:
            for w in warnings:
                print("WARNING:", w)
    elif args.cmd == "build":
        build_source_profile(store, args.out)
        print("Built", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
