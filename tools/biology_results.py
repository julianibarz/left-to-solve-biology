#!/usr/bin/env python3
"""Regenerate results.json from the contributions merged into this repository (run by tools/biology_writer.py in
.github/workflows/writer.yml after merges to main; anyone can run it on a full clone).

    python3 -I tools/biology_results.py [--root DIR] [--write]      prints the new results.json, or writes it

An entry per accepted contribution, in the format the site reads (lib/biology-core.ts BiologyResult):
  proofs/<id>.lean               (lean problem with a Statements/<id>.lean)   outcome "proved"
  evidence/<id>/<login>-<n>/     run.py + claim.json + README.md              outcome "certified" or "reproduced"
                                 review.md                                    outcome "reviewed"
with "problem", "verify", "outcome", "by", "pr", "date", "summary", plus "path", "commit" and, when the merge commit
carries them, "agent" and "model". The pull request number is read from the merge commit's subject ("... (#12)"; 0 when
the change reached main without a pull request), the author from the evidence folder's name or the merge commit's
"Author: <login>" line (automerge.yml writes it into the merge ticket), else its GitHub noreply address.

Maintainers' edits survive a regeneration: for an entry with the same "path", "signed_off", "summary" and an
"outcome" the contract allows (e.g. "disproved") are kept, and "by" when it was set by hand. Entries without "path"
(recorded by hand) are kept as they are. Only git is needed; nothing is fetched. The output is deterministic, so a
second run changes nothing.
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import biology_check  # noqa: E402
import biology_claim  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DOC = ("Checked contributions to biology problems (lib/biology-core.ts BiologyResult). Regenerated from main by "
       "tools/biology_results.py (.github/workflows/writer.yml) after merges; a maintainer may add "
       "\"signed_off\": true or change \"summary\" on an entry, which later runs keep.")
ALLOWED = {"lean": ["proved", "disproved"], "certified": ["certified"], "reproducible": ["reproduced"], "review": ["reviewed"]}
PR_RE = re.compile(r"\(#(\d{1,7})\)\s*$")
TRAILER_RE = re.compile(r"^(Author|Agent|Model|Builds-on):[ \t]*(\S[^\r\n]{0,119})$", re.M)
NOREPLY_RE = re.compile(r"^(?:\d+\+)?([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))@users\.noreply\.github\.com$")
# whole tokens only: "#123456789" or "alice-12345" are not cut down to a shorter, wrong reference
BUILDS_ON_RE = re.compile(r"(?<![A-Za-z0-9#-])(?:#\d{1,7}|[A-Za-z0-9][A-Za-z0-9-]{0,38}-\d{1,4})(?![A-Za-z0-9-])")
SAFE_RE = re.compile(r"^[A-Za-z0-9 ._:/@+()\[\],-]{1,120}$")


def git(root, *args):
    return subprocess.run(["git", "-C", root, *args], check=True, capture_output=True, text=True).stdout


def commit_of(root, path, added):
    """(sha, date, subject, body, author email) of the commit that added `path` (the oldest add) or last changed it.
    One `git log` per path: kept as the reference for History (tests compare the two); scan() uses History."""
    fmt = "--format=%H%x00%cs%x00%ae%x00%s%x00%b%x1e"
    args = ["log", fmt] + (["--diff-filter=A"] if added else ["-1"]) + ["--", path]
    out = [c for c in git(root, *args).split("\x1e") if c.strip()]
    if not out:
        return None
    sha, date, email, subject, body = (out[-1] if added else out[0]).strip("\n").split("\x00", 4)
    return sha, date, subject, body, email


class History:
    """commit_of() for every contribution from ONE `git log` over proofs/ and evidence/ (newest first, no rename
    detection, so a file moved into a folder counts as added there, as with commit_of's own pathspec). commit_of()
    walks the whole history once per path: with 2,000 merged contributions that took minutes, past the workflow's
    time limit; this takes a second."""

    def __init__(self, root):
        fmt = "--format=%x1e%H%x00%cs%x00%ae%x00%s%x00%b%x1f"
        out = git(root, "-c", "core.quotePath=false", "log", fmt, "--name-status", "--no-renames", "--", "proofs", "evidence")
        self.last = {}   # path -> the newest commit that changed it
        self.added = {}  # evidence folder "evidence/<id>/<sub>/" -> the oldest commit that added a file in it
        for chunk in out.split("\x1e"):
            if "\x1f" not in chunk:
                continue
            head, files = chunk.split("\x1f", 1)
            sha, date, email, subject, body = head.strip("\n").split("\x00", 4)
            c = (sha, date, subject, body, email)
            for line in files.splitlines():
                st, _, path = line.partition("\t")
                if not path:
                    continue
                self.last.setdefault(path, c)
                parts = path.split("/")
                if st == "A" and len(parts) >= 4 and parts[0] == "evidence":
                    self.added["/".join(parts[:3]) + "/"] = c  # older commits come later: the last write is the oldest

    def commit_of(self, path, added):
        return self.added.get(path) if added else self.last.get(path)


def meta(commit):
    sha, date, subject, body, email = commit
    m = PR_RE.search(subject)
    tr = {k.lower(): v.strip() for k, v in TRAILER_RE.findall(body)}
    out = {"commit": sha, "date": date, "pr": int(m.group(1)) if m else 0}
    author = tr.get("author", "").lstrip("@")
    if not biology_check.LOGIN_RE.fullmatch(author):
        n = NOREPLY_RE.fullmatch(email or "")
        author = n.group(1) if n else ""
    out["author"] = author
    for k in ("agent", "model"):
        if k in tr and SAFE_RE.fullmatch(tr[k]) and not biology_check.BAD_RE.search(tr[k]):
            out[k] = tr[k]
    # credit for building on someone else's work: the pull requests (#12) or contributions (alice-1) it names
    refs = BUILDS_ON_RE.findall(tr.get("builds-on", ""))[:8]
    if refs:
        out["builds_on"] = refs
    return out


def short(x, n=40):
    return x if len(x) <= n else x[: n - 1] + "…"


def problems(root):
    d = os.path.join(root, "problems")
    out = {}
    for f in sorted(os.listdir(d)):
        if f.endswith(".json"):
            try:
                p = json.load(open(os.path.join(d, f), encoding="utf-8"))
            except Exception:
                continue
            if isinstance(p, dict) and not biology_check.check(p, f):
                out[p["id"]] = p
    return out


def scan(root):
    """The entries for every contribution on the checked-out tree, oldest first."""
    probs = problems(root)
    hist = History(root)
    entries = []
    pdir = os.path.join(root, "proofs")
    for f in sorted(os.listdir(pdir)) if os.path.isdir(pdir) else []:
        pid = f[:-5] if f.endswith(".lean") else ""
        p = probs.get(pid)
        if not p or p["verify"] != "lean" or not os.path.isfile(os.path.join(root, "Statements", f"{pid}.lean")):
            continue
        path = f"proofs/{f}"
        c = hist.commit_of(path, added=False)
        if not c:
            continue  # not committed
        m = meta(c)
        e = {"problem": pid, "verify": "lean", "outcome": "proved", "by": [m["author"]] if m["author"] else [],
             "pr": m["pr"], "date": m["date"], "summary": f"Lean proof of Statements/{pid}.lean, compiled and audited by tools/guard.py",
             "path": path, "commit": m["commit"]}
        entries.append((e, m))
    edir = os.path.join(root, "evidence")
    for pid in sorted(os.listdir(edir)) if os.path.isdir(edir) else []:
        p = probs.get(pid)
        if not p or p["verify"] == "lean":
            continue
        for sub in sorted(os.listdir(os.path.join(edir, pid))):
            m_dir = re.fullmatch(r"([A-Za-z0-9-]+)-(\d+)", sub)
            full = os.path.join(edir, pid, sub)
            if not m_dir or not os.path.isdir(full) or not biology_check.LOGIN_RE.fullmatch(m_dir.group(1)):
                continue
            names = set(os.listdir(full))
            v = p["verify"]
            if v in ("certified", "reproducible") and not {"run.py", "claim.json", "README.md"} <= names:
                continue
            if v == "review" and "review.md" not in names:
                continue
            path = f"evidence/{pid}/{sub}/"
            c = hist.commit_of(path, added=True)
            if not c:
                continue
            m = meta(c)
            summary = {"reproducible": "Computation re-run in the sandbox and reproduced within its tolerance",
                       "review": "Written argument, for review"}.get(v)
            if v == "certified":
                summary = "Certified enclosure of the quantity, re-run in the sandbox"
                try:
                    claim = json.load(open(os.path.join(full, "claim.json"), encoding="utf-8"))
                    biology_claim.interval(claim["interval"], "claimed")
                    lo, hi = claim["interval"]
                    summary = f"Certified enclosure [{short(lo.strip())}, {short(hi.strip())}] of the quantity, re-run in the sandbox"
                except Exception:
                    pass
            e = {"problem": pid, "verify": v, "outcome": ALLOWED[v][0], "by": [m_dir.group(1)], "pr": m["pr"],
                 "date": m["date"], "summary": summary, "path": path, "commit": m["commit"]}
            entries.append((e, m))
    out = []
    for e, m in entries:
        for k in ("agent", "model", "builds_on"):
            if k in m:
                e[k] = m[k]
        out.append(e)
    return out


def merge(old, new):
    """New entries, with the maintainers' edits of the old ones kept (matched by path); hand-recorded entries kept.
    Sorted by filing order (filing_order); each row's "date" stays the day it was merged."""
    by_path = {r["path"]: r for r in old if isinstance(r, dict) and isinstance(r.get("path"), str)}
    out = []
    for e in new:
        o = by_path.get(e["path"])
        if o:
            if o.get("signed_off") is True:
                e["signed_off"] = True
            if isinstance(o.get("summary"), str) and o["summary"].strip():
                s = o["summary"].strip()
                if 5 <= len(s) <= 300 and not biology_check.BAD_RE.search(s):
                    e["summary"] = s
            if o.get("outcome") in ALLOWED.get(e["verify"], []):
                e["outcome"] = o["outcome"]
            if not e["by"] and isinstance(o.get("by"), list) and all(isinstance(b, str) and biology_check.LOGIN_RE.fullmatch(b) for b in o["by"]):
                e["by"] = o["by"]
        out.append(e)
    manual = [r for r in old if isinstance(r, dict) and not isinstance(r.get("path"), str)]
    rows = manual + out
    rows.sort(key=filing_order)
    return rows


def filing_order(r):
    """Rows in the order their pull requests were filed (the pull request number), not merged: a result merged late
    never moves ahead of an earlier one. Rows without a pull request (0, or none recorded by hand) come last, by date."""
    pr = r.get("pr")
    filed = pr if isinstance(pr, int) and not isinstance(pr, bool) and pr > 0 else None
    return (filed is None, filed or 0, str(r.get("date", "")), str(r.get("problem", "")), str(r.get("path", "")))


def render(root):
    path = os.path.join(root, "results.json")
    old = []
    if os.path.isfile(path):
        try:
            old = json.load(open(path, encoding="utf-8")).get("results", [])
        except Exception:
            old = []
    data = {"_doc": DOC, "results": merge(old if isinstance(old, list) else [], scan(root))}
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description="Regenerate results.json from main.")
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    root = os.path.realpath(a.root)
    text = render(root)
    if a.write:
        with open(os.path.join(root, "results.json"), "w", encoding="utf-8") as f:
            f.write(text)
        print(f"results.json: {len(json.loads(text)['results'])} entries")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
