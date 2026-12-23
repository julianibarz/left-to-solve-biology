#!/usr/bin/env python3
"""The pull request a check run belongs to, for automerge.yml when the run's own list is empty (a fork's pull request).

    gh api -X GET repos/<repo>/pulls -f state=open -f head=<head owner>:<head branch> \
        | python3 -I tools/biology_pr_of_run.py --repo <head owner/name> --branch <head branch>

(automerge.yml asks by head first: commits/<sha>/pulls answers [] for a commit only on a fork; it is kept as a fallback.)

Prints the number of the one open pull request whose head is that repository's branch (the run's head_repository and
head_branch), or nothing. Matching on the commit alone is not enough once the repository is public: anyone can push the
same commit to a fork and open a second pull request with it. Two open pull requests on one commit then made automerge
skip the first author's green check (nothing re-runs it), while the copier opened a third pull request with the same file
under another commit and had it merged and credited first.
"""
import argparse
import json
import sys


def pick(pulls, repo, branch):
    if not isinstance(pulls, list):
        return ""
    hits = []
    for p in pulls:
        head = (p or {}).get("head") or {}
        full = ((head.get("repo") or {}).get("full_name") or "")
        if p.get("state") == "open" and head.get("ref") == branch and full.lower() == repo.lower() and repo:
            hits.append(p.get("number"))
    n = hits[0] if len(hits) == 1 else None
    return str(n) if isinstance(n, int) and not isinstance(n, bool) and n > 0 else ""


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--branch", required=True)
    a = ap.parse_args(argv)
    try:
        pulls = json.load(sys.stdin)
    except ValueError:
        pulls = None
    print(pick(pulls, a.repo, a.branch))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
