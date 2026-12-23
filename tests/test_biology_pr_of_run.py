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


def pr(n, owner, ref, state="open", user=None, base="main"):
    return {"number": n, "state": state, "user": {"login": user or owner}, "base": {"ref": base},
            "head": {"ref": ref, "repo": {"full_name": f"{owner}/left-to-solve-biology"}}}


def runb(pulls, repo, branch, base="main"):
    r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "biology_pr_of_run.py"), "--repo", repo, "--branch", branch,
                        "--base", base], input=json.dumps(pulls), capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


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
hijack = pr(16, "alice", "proof-x", user="mallory")  # mallory opens a second pull request from alice's own branch
ok(runb([victim, hijack], "alice/left-to-solve-biology", "proof-x") == (0, "12"), "a copier's pull request from the victim's branch: the owner's wins")
ok(runb([victim, pr(17, "alice", "proof-x", user="mallory", base="desk-index")], "alice/left-to-solve-biology", "proof-x") == (0, "12"),
   "a pull request against another base branch is ignored with --base")
ok(runb([pr(12, "alice", "proof-x", user="mallory"), pr(16, "alice", "proof-x", user="bob")], "alice/left-to-solve-biology", "proof-x") == (0, ""),
   "several, none by the fork owner: nothing")
ok(run([victim, None, 7], "alice/left-to-solve-biology", "proof-x") == (0, "12"), "junk entries in the listing are skipped")
wf = open(os.path.join(ROOT, ".github", "workflows", "automerge.yml"), encoding="utf-8").read()
ok("tools/biology_pr_of_run.py --repo \"$HEAD_REPO\" --branch \"$HEAD_BRANCH\"" in wf and "select(.state == \"open\")" not in wf,
   "automerge.yml uses it, with the run's head repository and branch")
ok('-f base=main -f head="${HEAD_REPO%%/*}:$HEAD_BRANCH"' in wf and wf.count('--base main < pulls.json') == 2 and wf.index('-f head=') < wf.index('commits/$SHA/pulls'),
   "automerge.yml asks for the fork's pull request by head first (commits/<sha>/pulls is [] for a fork's commit)")
ok(run([victim, copy, pr(15, "alice", "proof-y")], "alice/left-to-solve-biology", "proof-x") == (0, "12"),
   "a head listing with other branches still gives only the run's own branch")
ok("HEAD_BRANCH: ${{ github.event.workflow_run.head_branch }}" in wf, "the branch reaches the script through the environment only")

print()
print("all passed (0 failures)" if not FAIL else f"FAILED ({FAIL} failures)")
sys.exit(1 if FAIL else 0)
