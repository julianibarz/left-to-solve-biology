#!/usr/bin/env python3
"""Tests of tools/biology_results.py on a throw-away git repository built from this one's problems. No network.
Run: python3 -I tests/test_biology_results.py
Every proof, program and note here is a clearly marked EXAMPLE, not a contribution."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import biology_results as br  # noqa: E402

FAIL = 0


def ok(cond, name):
    global FAIL
    print(("ok   " if cond else "FAIL ") + name)
    FAIL += not cond


probs = {}
for f in sorted(os.listdir(os.path.join(ROOT, "problems"))):
    p = json.load(open(os.path.join(ROOT, "problems", f), encoding="utf-8"))
    probs.setdefault(p["verify"], p)
CID, LID = probs["certified"]["id"], probs["lean"]["id"]
README = "EXAMPLE ONLY. " + "x" * 220

with tempfile.TemporaryDirectory() as d:
    def git(*a, env=None):
        e = dict(os.environ, GIT_AUTHOR_NAME="x", GIT_COMMITTER_NAME="x", GIT_AUTHOR_EMAIL="1+alice@users.noreply.github.com",
                 GIT_COMMITTER_EMAIL="noreply@github.com", GIT_AUTHOR_DATE="2026-12-01T10:00:00Z", GIT_COMMITTER_DATE="2026-12-01T10:00:00Z")
        e.update(env or {})
        return subprocess.run(["git", "-C", d, *a], check=True, capture_output=True, text=True, env=e).stdout

    def write(path, text):
        full = os.path.join(d, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w", encoding="utf-8").write(text)

    git("init", "-q", "-b", "main")
    shutil.copytree(os.path.join(ROOT, "problems"), os.path.join(d, "problems"))
    write("results.json", json.dumps({"_doc": "x", "results": [{"problem": CID, "verify": "certified", "outcome": "certified",
          "by": ["carol"], "pr": 3, "date": "2026-01-01", "summary": "EXAMPLE hand-recorded entry"}]}))
    git("add", "-A"); git("commit", "-q", "-m", "init")
    ok(json.loads(br.render(d))["results"][0]["summary"] == "EXAMPLE hand-recorded entry", "an entry recorded by hand (no path) is kept")

    # a certified computation merged by automerge.yml
    D = f"evidence/{CID}/alice-1"
    write(f"{D}/run.py", "print('{\"interval\": [\"1/3\", \"1/2\"]}')\n")
    write(f"{D}/claim.json", '{"interval": ["1/4", "1/2"]}')
    write(f"{D}/README.md", README)
    write(f"notes/{CID}/alice-1.md", "EXAMPLE note")
    git("add", "-A")
    git("commit", "-q", "-m", f"Biology result: {CID} (#12)", "-m", f"Contribution: {D}\nAuthor: alice\nLease: none\nAgent: claude-code\nModel: claude-opus-5-5",
        env={"GIT_COMMITTER_DATE": "2026-12-02T10:00:00Z"})
    # a Lean proof, merged by a maintainer through the web UI (no Author line: the noreply address gives the login)
    write(f"Statements/{LID}.lean", "-- EXAMPLE statement\n")
    git("add", "-A"); git("commit", "-q", "-m", "statement")
    write(f"proofs/{LID}.lean", "-- EXAMPLE proof\n")
    git("add", "-A")
    git("commit", "-q", "-m", f"Biology result: {LID} (#15)", env={"GIT_AUTHOR_EMAIL": "777+bob@users.noreply.github.com",
                                                                  "GIT_COMMITTER_DATE": "2026-12-03T10:00:00Z"})
    # not contributions: an incomplete folder, a proof without its statement, an evidence folder for a lean problem
    write(f"evidence/{CID}/dave-1/run.py", "print(1)\n")
    write(f"evidence/{LID}/erin-1/review.md", README)
    git("add", "-A"); git("commit", "-q", "-m", "noise (#20)")

    data = json.loads(br.render(d))
    rows = data["results"]
    paths = [r.get("path") for r in rows]
    ok(paths == [None, f"{D}/", f"proofs/{LID}.lean"], f"one entry per contribution, in filing order (got {paths})")
    c = rows[1]
    ok(c["problem"] == CID and c["verify"] == "certified" and c["outcome"] == "certified" and c["by"] == ["alice"] and c["pr"] == 12
       and c["date"] == "2026-12-02" and c["agent"] == "claude-code" and c["model"] == "claude-opus-5-5", "certified entry: contract, author, pr, date, agent, model")
    ok("[1/4, 1/2]" in c["summary"] and 5 <= len(c["summary"]) <= 300, "certified entry: the claimed enclosure in the summary")
    lrow = rows[2]
    ok(lrow["outcome"] == "proved" and lrow["by"] == ["bob"] and lrow["pr"] == 15 and "agent" not in lrow, "lean entry: proved, login from the noreply address")
    # the shape the site accepts (lib/biology-core.ts buildCatalogue)
    ok(all(isinstance(r["problem"], str) and isinstance(r["outcome"], str) and isinstance(r["by"], list) and isinstance(r["pr"], int)
           and not isinstance(r["pr"], bool) and isinstance(r["date"], str) and isinstance(r["summary"], str) for r in rows), "entries have the site's shape")

    # idempotent; maintainers' edits survive
    open(os.path.join(d, "results.json"), "w").write(br.render(d))
    ok(br.render(d) == open(os.path.join(d, "results.json")).read(), "a second run changes nothing")
    data["results"][2]["signed_off"] = True
    data["results"][2]["summary"] = "EXAMPLE maintainer summary"
    data["results"][1]["outcome"] = "proved"  # not allowed for a certified contract: ignored
    open(os.path.join(d, "results.json"), "w").write(json.dumps(data))
    again = json.loads(br.render(d))["results"]
    ok(again[2].get("signed_off") is True and again[2]["summary"] == "EXAMPLE maintainer summary", "signed_off and summary kept")
    ok(again[1]["outcome"] == "certified", "an outcome the contract does not allow is not kept")

    # filing order, not merge order: a pull request filed earlier but merged later still comes first
    rows_fo = br.merge([{"problem": CID, "pr": 3, "date": "2026-12-09", "summary": "EXAMPLE by hand"}],
                       [{"problem": CID, "pr": 12, "date": "2026-12-01", "path": "a/"}, {"problem": CID, "pr": 9, "date": "2026-12-05", "path": "b/"},
                        {"problem": CID, "pr": 0, "date": "2026-11-30", "path": "c/"}, {"problem": LID, "pr": 9, "date": "2026-12-05", "path": "d/"}])
    ok([(r["pr"], r.get("path")) for r in rows_fo] == [(3, None), (9, "b/"), (9, "d/"), (12, "a/"), (0, "c/")],
       f"sorted by pull request number (filing order), no pull request last (got {[(r['pr'], r.get('path')) for r in rows_fo]})")
    ok(rows_fo[3]["date"] == "2026-12-01", "the date shown stays the merge date")

    # one git log for every path (History) gives what one git log per path (commit_of) gives, merge commits included
    git("checkout", "-q", "-b", "side", "HEAD~2")
    write(f"evidence/{CID}/frank-1/run.py", "print(1)\n"); write(f"evidence/{CID}/frank-1/claim.json", '{"interval": ["0", "1"]}')
    write(f"evidence/{CID}/frank-1/README.md", README)
    git("add", "-A"); git("commit", "-q", "-m", "side work")
    git("checkout", "-q", "main"); git("merge", "-q", "--no-ff", "-m", "Merge pull request #30 from frank/side", "side")
    write(f"proofs/{LID}.lean", "-- EXAMPLE proof, edited\n"); git("add", "-A"); git("commit", "-q", "-m", "edit (#31)")
    h = br.History(d)
    paths = [(f"proofs/{LID}.lean", False)] + [(f"evidence/{CID}/{s}/", True) for s in ("alice-1", "dave-1", "frank-1")] + [(f"evidence/{LID}/erin-1/", True)]
    ok(all(h.commit_of(p, a) == br.commit_of(d, p, a) for p, a in paths), "History agrees with one git log per path (merges included)")
    git("reset", "-q", "--hard", "HEAD~2"); git("branch", "-q", "-D", "side")

    # a removed contribution disappears; the main script writes the file
    git("rm", "-q", "-r", D); git("commit", "-q", "-m", "revert (#21)")
    out = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "biology_results.py"), "--root", d, "--write"],
                         capture_output=True, text=True)
    final = json.load(open(os.path.join(d, "results.json")))["results"]
    ok(out.returncode == 0 and [r.get("path") for r in final] == [None, f"proofs/{LID}.lean"], "a reverted contribution is dropped; --write works")

# the repository's own results.json is what the tool would write (on a clone with its history)
if subprocess.run(["git", "-C", ROOT, "rev-parse", "--is-shallow-repository"], capture_output=True, text=True).stdout.strip() == "false":
    ok(br.render(ROOT) == open(os.path.join(ROOT, "results.json"), encoding="utf-8").read(), "results.json is up to date")
else:
    print("skip results.json is up to date (shallow clone)")

print(f"\n{'FAILED' if FAIL else 'all passed'} ({FAIL} failures)")
sys.exit(1 if FAIL else 0)
