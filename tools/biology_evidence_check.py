#!/usr/bin/env python3
"""Format check of a contribution to a biology problem (a pull request titled "Biology result: <id>").

    python3 -I tools/biology_evidence_check.py --author <login> --problem <id> [--root <checkout>] <file> [<file> ...]

Files are paths relative to --root (default: this repository), e.g. a checkout of the pull request; the problems and
the accepted statements are always read from the repository this script belongs to (main, on the trusted side). It
never runs anything: it checks where the files are, their names, sizes and encoding, and the format of claim.json,
against the problem's verification contract (problems/<id>.json):

  lean          Statements/<id>.lean (a formal statement, reviewed by a maintainer) or proofs/<id>.lean
  certified     evidence/<id>/<login>-<n>/ with run.py, claim.json {"interval": ["lo", "hi"]}, README.md
  reproducible  evidence/<id>/<login>-<n>/ with run.py, claim.json {"result": ..., "tolerance": "..."}, README.md
  review        evidence/<id>/<login>-<n>/ with review.md

Any contribution may add one note, notes/<id>/<login>-<n>.md (for a computation, the same <login>-<n> as its folder);
a pull request may also add only a note. The Lean files are compiled and audited by tools/guard.py; a computation is
re-run by tools/biology_run.sh. Ported from the site's tools/biology_evidence_check.py with this repository's paths.

Exit status 0 when the contribution can go to its check, 1 otherwise (the reasons are printed).
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import biology_check  # noqa: E402
import biology_claim  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MAX_TOTAL = 1_000_000
MAX_FILE = 500_000
FILES = {
    "certified": ({"run.py", "claim.json", "README.md"}, {"object.json"}),   # object.json: read by tools/checkers/<id>.py
    "reproducible": ({"run.py", "claim.json", "README.md"}, set()),
    "review": ({"review.md"}, set()),
}
# run.py runs without network in a sandbox anyway; these imports would only fail there, so they are refused early.
FORBIDDEN_IMPORT = re.compile(r"^\s*(?:import|from)\s+(socket|subprocess|urllib|http|requests|ctypes|multiprocessing|asyncio)\b", re.M)
LEAN_FORBIDDEN = re.compile(r"\bsorry\b|^\s*axiom\b|\bnative_decide\b|^\s*#eval\b|\bimplemented_by\b|\bextern\b", re.M)
LEAN_FORBIDDEN_STATEMENT = re.compile(r"^\s*axiom\b|\bnative_decide\b|^\s*#eval\b|\bimplemented_by\b|\bextern\b", re.M)
NOTE_RE = re.compile(r"^notes/([a-z0-9][a-z0-9-]{4,70})/([A-Za-z0-9-]+)-(\d+)\.md$")
HTML_RE = re.compile(r"<\s*/?\s*(script|iframe|object|embed|style)", re.I)
# The placeholder of the README.md / review.md skeleton that tools/oma.sh next writes ("Replace this text (at least 200
# characters): ..."): long enough on its own to pass the length rule, so a file that still holds it is refused.
SKELETON_RE = re.compile(r"Replace\s+this\s+text\s*\(\s*at\s+least\s+200\s+characters\s*\)", re.I)


def load_problem(pid, directory=None):
    d = directory or biology_check.DIR
    p = os.path.join(d, f"{pid}.json")
    if not biology_check.ID_RE.fullmatch(pid or "") or not os.path.isfile(p):
        return None
    try:
        obj = json.load(open(p, encoding="utf-8"))
    except Exception:
        return None
    return obj if not biology_check.check(obj, f"{pid}.json") else None


def check(files, author, pid, read=None, problem=None, statements_root=ROOT):
    """Errors for a contribution. files: list of (path, size); read(path) -> str (the file's text);
    problem: the problem's JSON (loaded from problems/ when None)."""
    errs = []
    prob = problem if problem is not None else load_problem(pid)
    if not prob:
        return [f"`{pid}` is not a biology problem of this repository (problems/<id>.json)"]
    if not biology_check.LOGIN_RE.fullmatch(author or ""):
        return ["unknown author"]
    if not files:
        return ["the pull request adds no file"]
    verify = prob["verify"]
    total = sum(s for _, s in files)
    if total > MAX_TOTAL:
        errs.append(f"{total} bytes in all, more than {MAX_TOTAL // 1000} KB")
    # object.json is exempt: a larger object goes to a maintainer (tools/biology_verify.py, exit 3); the 1 MB total stays
    big = [p for p, s in files if s > MAX_FILE and os.path.basename(p) != "object.json"]
    if big:
        errs.append("files larger than 500 KB: " + ", ".join(big))
    texts = {}
    for p, _ in files:
        if read is None:
            continue
        try:
            texts[p] = read(p)
        except UnicodeDecodeError:
            errs.append(f"{p}: not UTF-8 text (binary files are not accepted)")
        except OSError as e:
            errs.append(f"{p}: unreadable ({e.strerror})")

    # the optional note: notes/<id>/<login>-<n>.md, at most one, named after the author
    notes = [p for p, _ in files if p.startswith("notes/")]
    paths = [p for p, _ in files if not p.startswith("notes/")]
    note_key = None
    if len(notes) > 1:
        errs.append(f"at most one note per pull request: notes/{pid}/<your-login>-<n>.md")
    for p in notes:
        m = NOTE_RE.fullmatch(p)
        if not m or m.group(1) != pid:
            errs.append(f"{p}: a note is notes/{pid}/<your-login>-<n>.md")
            continue
        if m.group(2).lower() != author.lower():
            errs.append(f"the note must be named after you: notes/{pid}/{author}-<n>.md")
        note_key = f"{m.group(2)}-{m.group(3)}"
        t = texts.get(p)
        if t is not None and (len(t.strip()) < 20 or HTML_RE.search(t)):
            errs.append(f"{p}: a note is markdown text of at least 20 characters, no HTML scripts or embeds")
    if not paths:
        return errs  # a note on its own

    if verify == "lean":
        allowed = {f"Statements/{pid}.lean", f"proofs/{pid}.lean"}
        wrong = [p for p in paths if p not in allowed]
        if wrong or len(paths) != 1:
            errs.append(f"a Lean contribution adds exactly one file: Statements/{pid}.lean (the formal statement, first) "
                        f"or proofs/{pid}.lean (once the statement is accepted)")
        for p, t in texts.items():
            if p.startswith("notes/"):
                continue
            # a formal statement's theorem body is `sorry` (as for mathematics statements): sorry is refused in proofs only
            statement = p.startswith("Statements/")
            bad = LEAN_FORBIDDEN_STATEMENT.search(t) if statement else LEAN_FORBIDDEN.search(t)
            if bad:
                errs.append(f"{p}: " + ("axiom, native_decide, #eval, implemented_by and extern are not accepted in a statement" if statement
                                       else "sorry, axiom, native_decide, #eval, implemented_by and extern are not accepted"))
        if f"proofs/{pid}.lean" in paths and read is not None and not os.path.isfile(os.path.join(statements_root, f"Statements/{pid}.lean")):
            errs.append(f"no accepted statement Statements/{pid}.lean yet: submit the statement first")
        return errs

    dirs = {os.path.dirname(p) for p in paths}
    dre = re.compile(rf"^evidence/{re.escape(pid)}/([A-Za-z0-9-]+)-(\d+)$")
    m = dre.fullmatch(next(iter(dirs))) if len(dirs) == 1 else None
    if not m:
        errs.append(f"all files go in one folder evidence/{pid}/<your-login>-<n>/")
        return errs
    if m.group(1).lower() != author.lower():
        errs.append(f"the folder must be named after you: evidence/{pid}/{author}-<n>/")
    if note_key is not None and note_key != f"{m.group(1)}-{m.group(2)}":
        errs.append(f"the note goes with its folder: notes/{pid}/{m.group(1)}-{m.group(2)}.md")
    names = {os.path.basename(p) for p in paths}
    required, optional = FILES[verify]
    if names - required - optional:
        errs.append(f"unexpected files for the {verify} contract: " + ", ".join(sorted(names - required - optional)))
    if required - names:
        errs.append(f"missing for the {verify} contract: " + ", ".join(sorted(required - names)))

    by_name = {os.path.basename(p): t for p, t in texts.items() if not p.startswith("notes/")}
    if "claim.json" in by_name:
        try:
            claim = json.loads(by_name["claim.json"])
        except Exception:
            errs.append("claim.json is not valid JSON")
            claim = None
        if claim is not None:
            try:
                if verify == "certified":
                    if not isinstance(claim, dict) or "interval" not in claim or set(claim) - {"interval", "cell"}:
                        raise biology_claim.Refused('a certified claim is {"interval": ["lo", "hi"]}, with "cell": "<record>" where the problem has several')
                    biology_claim.interval(claim["interval"], "claimed")
                    if "cell" in claim:
                        biology_claim.cell_of(claim)
                else:
                    if not isinstance(claim, dict) or "result" not in claim or set(claim) - {"result", "tolerance"}:
                        raise biology_claim.Refused('a reproducible claim is {"result": ..., "tolerance": "1e-9"}')
                    biology_claim.tolerance(claim)
            except biology_claim.Refused as e:
                errs.append(f"claim.json: {e}")
    if "run.py" in by_name:
        bad = sorted(set(FORBIDDEN_IMPORT.findall(by_name["run.py"])))
        if bad:
            errs.append("run.py: no network or process modules (" + ", ".join(bad) + "): it runs in a sandbox without network")
    for n in ("README.md", "review.md"):
        if n in by_name and len(by_name[n].strip()) < 200:
            errs.append(f"{n}: too short to be read and checked (at least 200 characters)")
        if n in by_name and SKELETON_RE.search(by_name[n]):
            errs.append(f"{n}: still holds the skeleton's placeholder (\"Replace this text ...\"): write your own text in its place")
        if n in by_name and HTML_RE.search(by_name[n]):
            errs.append(f"{n}: no HTML scripts or embeds")
    return errs


def main(argv):
    ap = argparse.ArgumentParser(description="Format check of a biology contribution (never runs it).")
    ap.add_argument("--author", required=True)
    ap.add_argument("--problem", required=True)
    ap.add_argument("--root", default=ROOT, help="where the files are (a checkout of the pull request)")
    ap.add_argument("files", nargs="+")
    a = ap.parse_args(argv)
    files = []
    root = os.path.realpath(a.root)
    for p in a.files:
        full = os.path.realpath(os.path.join(root, p))
        if not full.startswith(root + os.sep) or os.path.islink(os.path.join(root, p)):
            print(f"{p}: outside the checkout or a symbolic link")
            return 1
        if not os.path.isfile(full):
            print(f"{p}: not a regular file")
            return 1
        files.append((p, os.path.getsize(full)))
    errs = check(files, a.author, a.problem, read=lambda p: open(os.path.join(root, p), encoding="utf-8").read())
    print("OK: ready for its check" if not errs else "Not accepted:\n  - " + "\n  - ".join(errs))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
