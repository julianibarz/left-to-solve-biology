#!/usr/bin/env python3
"""Tests of tools/biology_claim.py (claims vs output, exact arithmetic), tools/biology_evidence_check.py (format of a
contribution) and static checks of the workflows. No network; nothing is executed.
Run: python3 -I tests/test_biology_evidence.py
Every file content here is a clearly marked EXAMPLE, not a contribution."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import biology_claim as pc  # noqa: E402
import biology_evidence_check as ev  # noqa: E402

FAIL = 0


def ok(cond, name):
    global FAIL
    print(("ok   " if cond else "FAIL ") + name)
    FAIL += not cond


def cmp(claim, out):
    return pc.compare(claim, out)


# certified: exact containment
ok(cmp({"interval": ["1/4", "1/2"]}, 'log\n{"interval": ["1/3", "0.34"]}\n')[0], "certified: inside")
ok(cmp({"interval": ["1/3", "1/3"]}, '["1/3", "1/3"]')[0], "certified: a point interval, list output")
r = cmp({"interval": ["0.3334", "0.34"]}, '{"interval": ["1/3", "0.34"]}')
ok(not r[0] and r[1].startswith("not contained"), "certified: 1/3 < 0.3334 exactly, not contained")
r = cmp({"interval": [0.25, "1/2"]}, '{"interval": ["1/3", "0.34"]}')
ok(not r[0] and "floats are not trusted" in r[1], "certified: float endpoints in the claim refused")
r = cmp({"interval": ["1/4", "1/2"]}, '{"interval": [0.3, 0.4]}')
ok(not r[0] and "not a string" in r[1], "certified: float endpoints in the output refused")
r = cmp({"interval": ["1/2", "1/4"]}, '{"interval": ["1/3", "0.34"]}')
ok(not r[0] and "lo > hi" in r[1], "certified: reversed interval refused")
r = cmp({"interval": ["1/4", "1e5000"]}, '{"interval": ["1/3", "0.34"]}')
ok(not r[0] and "exponent" in r[1], "certified: huge exponents refused (no denial of service)")
ok(not cmp({"interval": ["1.5/2", "1"]}, '{"interval": ["1/3", "0.34"]}')[0], "certified: mixed decimal fraction refused")
r = cmp({"interval": ["1/0", "1"]}, '["1/3", "1/2"]')
ok(not r[0] and "refused" in r[1], "certified: division by zero refused")
ok(not cmp({"interval": ["0", "1"], "extra": 1}, '["0", "1"]')[0], "certified: extra keys refused")
# reproducible
ok(cmp({"result": {"e": -0.4431, "n": 3}, "tolerance": "1e-6"}, '{"e": -0.44310000001, "n": 3}') == (True, "reproduced"), "reproducible: within tolerance")
r = cmp({"result": {"e": -0.4431}, "tolerance": "1e-6"}, '{"e": -0.4432}')
ok(not r[0] and r[1].startswith("mismatch"), "reproducible: outside tolerance")
ok(not cmp({"result": [1, 2]}, "[1, 2, 3]")[0], "reproducible: lengths must match")
ok(not cmp({"result": True}, "1")[0], "reproducible: true is not 1")
ok(not cmp({"result": 1.0}, "NaN")[0], "reproducible: NaN refused")
ok(not cmp({"result": 1, "tolerance": 0.5}, "1")[0], "reproducible: tolerance must be a string")
ok(not cmp({"result": 1, "tolerance": "0.5"}, "1")[0], "reproducible: tolerance at most 0.1")
ok(not cmp({"result": 1}, "")[0], "no output")
ok(not cmp({"result": 1}, "not json")[0], "last line must be JSON")
ok(not cmp({"result": 1, "interval": ["0", "1"]}, "1")[0], "a claim is one kind or the other")

# evidence format, against real problems of this repository (the files below are examples)
probs = {}
for f in sorted(os.listdir(os.path.join(ROOT, "problems"))):
    p = json.load(open(os.path.join(ROOT, "problems", f), encoding="utf-8"))
    probs.setdefault(p["verify"], p)
CERT, LEANP = probs["certified"], probs["lean"]
pid = CERT["id"]
ok(ev.load_problem(pid) is not None and ev.load_problem("no-such-problem-xyz") is None, "load_problem reads problems/<id>.json")
D = f"evidence/{pid}/alice-1"
README = "EXAMPLE ONLY. " + "x" * 220


def files(d):
    return [(p, len(t.encode())) for p, t in d.items()], (lambda p: d[p])


GOOD = {f"{D}/run.py": "import math\nprint('{\"interval\": [\"0\", \"1\"]}')\n", f"{D}/claim.json": '{"interval": ["0", "1"]}', f"{D}/README.md": README}
f, rd = files(GOOD)
ok(ev.check(f, "alice", pid, rd) == [], "certified: a complete contribution passes")
ok(any("named after you" in e for e in ev.check(f, "bob", pid, rd)), "certified: the folder carries the author's login")
f1, rd1 = files(dict(GOOD, **{f"notes/{pid}/alice-1.md": "EXAMPLE note: plan and status of this attempt."}))
ok(ev.check(f1, "alice", pid, rd1) == [], "certified: with its matching note")
f1b, rd1b = files(dict(GOOD, **{f"notes/{pid}/alice-2.md": "EXAMPLE note: plan and status of this attempt."}))
ok(any("goes with its folder" in e for e in ev.check(f1b, "alice", pid, rd1b)), "certified: a note of another folder refused")
f1c, rd1c = files({f"notes/{pid}/alice-3.md": "EXAMPLE note: a PLAN for the team, three lemmas."})
ok(ev.check(f1c, "alice", pid, rd1c) == [], "a note on its own passes the format check")
f1d, rd1d = files({f"notes/{pid}/alice-3.md": "<script>x</script> EXAMPLE note text here"})
ok(any("no HTML" in e for e in ev.check(f1d, "alice", pid, rd1d)), "a note with a script refused")
f1e, rd1e = files({f"notes/{pid}/bob-3.md": "EXAMPLE note: plan and status of this attempt."})
ok(any("named after you" in e for e in ev.check(f1e, "alice", pid, rd1e)), "a note is named after its author")
f2, rd2 = files({f"{D}/run.py": "import socket\n", f"{D}/claim.json": '{"interval": [0, 1]}', f"{D}/README.md": "short"})
e = ev.check(f2, "alice", pid, rd2)
ok(any("socket" in x for x in e) and any("claim.json" in x for x in e) and any("too short" in x for x in e), "certified: network import, float claim and short README refused")
SKEL = f"# {pid}: the run\n\nProblem: https://example.org/p\n\nReplace this text (at least 200 characters): what run.py computes, the method, and why its output is a\nrigorous enclosure of the quantity (interval arithmetic, error bounds, every approximation accounted for),\nthe parameters and the expected run time. The person who reads run.py starts here.\n"
fs, rds = files(dict(GOOD, **{f"{D}/README.md": SKEL}))
ok(any("skeleton" in x for x in ev.check(fs, "alice", pid, rds)), "certified: the skeleton README placeholder is refused")
f3, rd3 = files(dict(GOOD, **{f"{D}/data.bin": "x"}))
ok(any("unexpected files" in x for x in ev.check(f3, "alice", pid, rd3)), "certified: extra files refused")
f3b, rd3b = files({k: v for k, v in GOOD.items() if not k.endswith("README.md")})
ok(any("missing" in x for x in ev.check(f3b, "alice", pid, rd3b)), "certified: README.md required")
f4, rd4 = files({f"{D}/run.py": "print(1)", f"{D}/claim.json": '{"result": 1}', f"{D}/README.md": README})
ok(not any("claim.json" in x for x in ev.check(f4, "alice", pid, rd4, dict(CERT, verify="reproducible"))), "reproducible: a result claim is accepted")
f5, rd5 = files({f"evidence/{pid}/alice-1/review.md": README, f"evidence/{pid}/alice-2/review.md": README})
ok(any("one folder" in x for x in ev.check(f5, "alice", pid, rd5, dict(CERT, verify="review"))), "review: one folder per contribution")
f6, rd6 = files({f"evidence/{LEANP['id']}/alice-1/run.py": "print(1)"})
ok(any("one folder" in x for x in ev.check(f6, "alice", pid, rd6)), "files of another problem refused")
f6b, rd6b = files({f"evidence/biology/{pid}/alice-1/run.py": "print(1)"})
ok(any("one folder" in x for x in ev.check(f6b, "alice", pid, rd6b)), "the site's old evidence/biology/ prefix refused")
ok(any("500 KB" in x for x in ev.check([(f"{D}/README.md", 600_000)], "alice", pid, None)), "size limit per file")
ok(not any("500 KB" in x for x in ev.check([(f"{D}/object.json", 600_000)], "alice", pid, None)), "object.json is exempt from the per-file limit (a maintainer decides a larger object)")
lid = LEANP["id"]
f7, rd7 = files({f"Statements/{lid}.lean": "theorem t : True := by\n  sorry\n"})
ok(ev.check(f7, "alice", lid, rd7) == [], "lean: a statement's body may be sorry")
f7c, rd7c = files({f"Statements/{lid}.lean": "axiom a : False\ntheorem t : True := by\n  sorry\n"})
ok(any("axiom" in x for x in ev.check(f7c, "alice", lid, rd7c)), "lean: no axiom in a statement")
f8, rd8 = files({f"proofs/{lid}.lean": "theorem t : True := by sorry\n"})
# an empty statements root: the rule is tested without depending on which statements main has (it stays green when
# the last one lands)
import tempfile  # noqa: E402
with tempfile.TemporaryDirectory() as no_statements:
    e = ev.check(f8, "alice", lid, rd8, statements_root=no_statements)
ok(any("sorry" in x for x in e) and any("statement first" in x for x in e), "lean: sorry refused; a proof needs an accepted statement")
with tempfile.TemporaryDirectory() as with_statement:
    os.makedirs(os.path.join(with_statement, "Statements"))
    open(os.path.join(with_statement, "Statements", f"{lid}.lean"), "w").write("-- EXAMPLE statement\n")
    e = ev.check(f8, "alice", lid, rd8, statements_root=with_statement)
ok(any("sorry" in x for x in e) and not any("statement first" in x for x in e), "lean: with its statement accepted, only the sorry is refused")
f8b, rd8b = files({f"biology/proofs/{lid}.lean": "theorem t : True := trivial\n"})
ok(any("exactly one file" in x for x in ev.check(f8b, "alice", lid, rd8b)), "lean: the site's old biology/proofs/ path refused")
ok(any("exactly one file" in x for x in ev.check(f, "alice", lid, rd)), "lean: an evidence folder refused for a Lean contract")
ok(ev.check(f, "alice", "no-such-problem-xyz", rd) != [], "unknown problem refused")

# the workflows: no secret but GITHUB_TOKEN, ubuntu-latest, timeouts, untrusted text only through env
WF = os.path.join(ROOT, ".github", "workflows")
wfs = {n: open(os.path.join(WF, n), encoding="utf-8").read() for n in sorted(os.listdir(WF)) if n.endswith(".yml")}
ok(set(wfs) >= {"check.yml", "automerge.yml", "writer.yml", "warm-cache.yml"}, "workflows: check, automerge, writer, warm-cache")
for n, wf in wfs.items():
    ok("pull_request_target" not in wf, f"{n}: never pull_request_target")
    ok(set(re.findall(r"secrets\.([A-Za-z_]+)", wf)) <= {"GITHUB_TOKEN"}, f"{n}: no secret beyond GITHUB_TOKEN")
    ok(wf.count("runs-on:") == wf.count("runs-on: ubuntu-latest") > 0, f"{n}: ubuntu-latest")
    ok(wf.count("timeout-minutes:") == wf.count("runs-on:"), f"{n}: every job has a timeout")
    ok("concurrency:" in wf, f"{n}: concurrency group")
    ok("strategy:" not in wf and "matrix:" not in wf, f"{n}: no matrix fan-out")
    ok(all(int(t) <= 40 for t in re.findall(r"timeout-minutes: (\d+)", wf)), f"{n}: short timeouts")
    ok(not re.search(r"open-math-agents|lefttosolve2", wf, re.I), f"{n}: never reads or calls the mathematics repository")
    ok(not re.search(r"\$\{\{[^}]*(pull_request\.(title|body)|head_commit\.message|user\.login)[^}]*\}\}", "\n".join(
        l for l in wf.splitlines() if re.match(r"^\s*run:|^\s{10,}\S", l) and not re.match(r"^\s*[A-Z_]+:", l))),
       f"{n}: untrusted text never expanded inside a script")
chk = wfs["check.yml"]
head = chk.split("jobs:")[0]
perms = head.split("permissions:\n", 1)[1].split("concurrency:")[0]
ok(perms.startswith("  contents: read\n") and ": write" not in perms, "check.yml: read-only token")
ok(chk.count("actions/checkout@") == chk.count("persist-credentials: false"), "check.yml: checkouts keep no credentials")
ok("git -C pr checkout HEAD^1 -- tools problems" in chk and "git checkout -q --detach HEAD^1" in chk and "git clean -ffdxq" in chk and 'git -C pr archive "$BASE" tools problems Statements' in chk
   and "git -C pr archive HEAD^1 tools problems Statements" in chk and "git -C pr show HEAD^1:tools/biology_cap.py" in chk,
   "check.yml: checkers and problems come from the base branch")
ok("base/tools/biology_evidence_check.py" in chk and "base/tools/biology_run.sh" in chk and "BIOLOGY_SANDBOX=docker" in chk,
   "check.yml: evidence checked and re-run in Docker with the base branch's tools")
ok("lake exe cache get" in chk and chk.count("actions/cache/restore@") == 1 and "actions/cache@" not in chk and "cache/save@" not in chk
   and "- name: Restore Lean toolchain and packages\n        if: github.event_name != 'pull_request'\n        uses: actions/cache/restore@" in chk,
   "check.yml: no cache in a pull request run (the Lean restore runs for a push only), none ever saved")
ok("group: check-${{ github.event.pull_request.number || github.ref }}\n  cancel-in-progress: true" in chk, "check.yml: one group per pull request, superseded runs cancelled")
ok("guard.py --static-only" in chk and chk.index("guard.py --static-only") < chk.index("  check:\n"), "check.yml: Lean text checks before any Lean install")
ok(all(f"  {j}:\n    needs: route\n" in chk for j in ("check", "evidence", "tests")), "check.yml: heavy jobs only after the cheap route job")
ok("tools/biology_cap.py" in chk and "issues?state=open&creator=$AUTHOR" in chk and "pulls?" not in chk, "check.yml: per-author cap from one API call")
am = wfs["automerge.yml"]
amh = am.split("jobs:")[0]
ok("workflows: [check]" in am and '"reproducible"' in am and "name: merge-ticket" in am and "gh workflow run writer.yml" in am,
   "automerge.yml: validates the green check of this head, evidence only with a reproducible verdict, hands a ticket to writer.yml")
ok(re.search(r'v\.get\("head_sha"\) == sha', am) and 'v.get("contract") == "certified"' in am, "automerge.yml: verdict bound to the head and the certified contract")
ok("contents: read" in amh and "contents: write" not in am and "gh pr merge" not in am and "git push" not in am,
   "automerge.yml: never writes main itself")
ok('if st != "added" or prev:' in am and 'if on_main(name):' in am and 'on_main(f"evidence/{pid}/{login}-{n}")' in am,
   "automerge.yml: only a new proof or folder not on main yet (the first valid one wins)")
wr = wfs["writer.yml"]
ok("group: main-writer\n  cancel-in-progress: false" in wr and "tools/biology_writer.py" in wr and "fetch-depth: 0" in wr,
   "writer.yml: the one writer of main, with history")
writers = [n for n, wf in wfs.items() if re.search(r"contents: write|gh pr merge|git push", wf)]
ok(writers == ["open-index.yml", "writer.yml"], f"only writer.yml writes main; open-index.yml its own branch (got {writers})")
oi = wfs["open-index.yml"]
otool = open(os.path.join(ROOT, "tools", "biology_open_index.py"), encoding="utf-8").read()
ok("gh pr merge" not in oi and "git push" not in oi and "python3 -I tools/biology_open_index.py --publish" in oi and "pull-requests: read" in oi
   and "ref: main" in oi and "workflow_run.event == 'pull_request'" in oi and "group: open-index\n  cancel-in-progress: false" in oi,
   "open-index.yml: from main, reads pull requests, publishes through the script only")
ok('if branch in ("main", "master")' in otool and 'f"{commit}:refs/heads/{branch}"' in otool and otool.count('"push"') == 1
   and 'default="desk-index"' in otool, "biology_open_index.py: pushes its own branch (desk-index), refuses main")
wtool = open(os.path.join(ROOT, "tools", "biology_writer.py"), encoding="utf-8").read()
ok("--match-head-commit" in wtool and "[skip ci]" in wtool and "--force" not in wtool and "+refs/heads/{self.branch}\"" not in wtool
   and '"push", "-q", "origin", f"HEAD:refs/heads/{self.branch}"' in wtool,
   "biology_writer.py: merges the validated head only; its push is never forced")
wc = wfs["warm-cache.yml"]
ok("pull_request" not in wc and "actions/cache/save@" in wc and "lake exe cache get" in wc and "--build-image" in wc,
   "warm-cache.yml: caches filled on main only")
key = re.findall(r"key: (lean-v1-[^\n]+)", chk)
ok(key and set(key) == set(re.findall(r"key: (lean-v1-[^\n]+)", wc)), "check.yml and warm-cache.yml: the same Lean cache key")
ok("bio-image" not in chk and "docker load" not in chk, "check.yml: the sandbox image is built in the run, never restored")

print(f"\n{'FAILED' if FAIL else 'all passed'} ({FAIL} failures)")
sys.exit(1 if FAIL else 0)
