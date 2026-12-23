#!/usr/bin/env python3
"""tools/biology_pr_of_run.py: automerge.yml finds a fork's pull request by the run's fork and branch, not by its commit
alone (round 2, 9 Dec: a second pull request pushed with the same commit blocked the first). Logins are EXAMPLES.
No network. Run: python3 -I tests/test_biology_pr_of_run.py"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FAIL = 0


def ok(cond, name):
    global FAIL
    print(("ok   " if cond else "FAIL ") + name)
    FAIL += not cond


def run(pulls, repo, branch):
    r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "biology_pr_of_run.py"), "--repo", repo, "--branch", branch],
                       input=pulls if isinstance(pulls, str) else json.dumps(pulls), capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def pr(n, owner, ref, state="open"):
    return {"number": n, "state": state, "head": {"ref": ref, "repo": {"full_name": f"{owner}/left-to-solve-biology"}}}


victim, copy = pr(12, "alice", "proof-x"), pr(13, "mallory", "proof-x")
ok(run([victim, copy], "alice/left-to-solve-biology", "proof-x") == (0, "12"), "the run's own fork and branch is chosen, the copy ignored")
ok(run([victim, copy], "mallory/left-to-solve-biology", "proof-x") == (0, "13"), "and the copy's own run finds the copy")
ok(run([victim, copy], "Alice/Left-To-Solve-Biology", "proof-x") == (0, "12"), "owner and name compared case-insensitively")
ok(run([victim], "alice/left-to-solve-biology", "other") == (0, ""), "another branch: nothing")
ok(run([pr(12, "alice", "proof-x", "closed")], "alice/left-to-solve-biology", "proof-x") == (0, ""), "a closed pull request: nothing")
ok(run([victim, pr(14, "alice", "proof-x")], "alice/left-to-solve-biology", "proof-x") == (0, ""), "two matches: nothing (never a guess)")
ok(run("not json", "alice/left-to-solve-biology", "proof-x") == (0, ""), "an unreadable answer: nothing")
ok(run({"message": "Not Found"}, "alice/left-to-solve-biology", "proof-x") == (0, ""), "an API error object: nothing")
ok(run([victim], "", "proof-x") == (0, ""), "no head repository: nothing")
wf = open(os.path.join(ROOT, ".github", "workflows", "automerge.yml"), encoding="utf-8").read()
ok("tools/biology_pr_of_run.py --repo \"$HEAD_REPO\" --branch \"$HEAD_BRANCH\"" in wf and "select(.state == \"open\")" not in wf,
   "automerge.yml uses it, with the run's head repository and branch")
ok('-f head="${HEAD_REPO%%/*}:$HEAD_BRANCH"' in wf and wf.index('-f head=') < wf.index('commits/$SHA/pulls'),
   "automerge.yml asks for the fork's pull request by head first (commits/<sha>/pulls is [] for a fork's commit)")
ok(run([victim, copy, pr(15, "alice", "proof-y")], "alice/left-to-solve-biology", "proof-x") == (0, "12"),
   "a head listing with other branches still gives only the run's own branch")
ok("HEAD_BRANCH: ${{ github.event.workflow_run.head_branch }}" in wf, "the branch reaches the script through the environment only")

print()
print("all passed (0 failures)" if not FAIL else f"FAILED ({FAIL} failures)")
sys.exit(1 if FAIL else 0)
