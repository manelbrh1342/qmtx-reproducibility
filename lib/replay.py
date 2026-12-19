"""Stage 1 (replay): rebuild the chapter from the archived raw outputs and compare it with the published PDF.

How it works
------------
Every section of the chapter is produced by a generator script (results/rerun_2026-11/chapter/*/make_*.py) that reads
archived raw outputs of the tools and writes an HTML page, a PDF page and figures NEXT TO ITSELF. Those scripts are run
here UNMODIFIED, inside a mirror tree:

    <package>/work/mirror/
        results/rerun_2026-11/chapter/   real COPY of the generators (so their output lands here, not in the original)
        everything else                  directory junctions to the originals (read only use)

The generators find their inputs through paths relative to their own location, so they read the originals through the
junctions and write only into the copy. The page PDFs are then joined exactly as make_full_chapter.py does, and the text
of every page of the rebuilt PDF is compared with the text of the published PDF.
"""
import os, re, shutil, subprocess, sys, json, time

CHAPTER_PAGES = [  # (label, generator relative to chapter dir) in the order of make_full_chapter.py
    ("Setup", "setup_page/make_setup_page.py"),
    ("X.1 behavioural", "x1_page/make_x1_page.py"),
    ("X.1 operator+structural", "operator_structural/make_page.py"),
    ("X.1 merge", "merge_results.py"),
    ("X.2", "x2_page/make_x2_page.py"),
    ("X.3", "x3_page/make_x3_page.py"),
    ("X.4-X.6", "x456_page/make_x456_page.py"),
    ("Y.1", "y1_page/make_y1_page.py"),
    ("Y.2", "y2_page/make_y2_page.py"),
    ("Y.3", "y3_page/make_y3_page.py"),
    ("Y.4", "y4_page/make_y4_page.py"),
    ("Y.5-Y.7", "y567_page/make_y567_page.py"),
    ("assemble", "make_full_chapter.py"),
]


def _junction(link, target):
    if os.name == "nt":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", link, target], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("mklink failed: " + r.stdout + r.stderr)
    else:
        os.symlink(target, link, target_is_directory=True)


def _remove_mirror(mirror):
    """Remove junctions first (rmdir only deletes the link), then the real files. Never recurses into the originals."""
    if not os.path.lexists(mirror):
        return
    for r, dirs, _ in os.walk(mirror, topdown=True):
        for d in list(dirs):
            p = os.path.join(r, d)
            if os.path.islink(p) or (os.name == "nt" and os.path.isjunction(p)):
                os.rmdir(p)
                dirs.remove(d)
    shutil.rmtree(mirror, ignore_errors=False)


def build_mirror(root, pkg):
    mirror = os.path.join(pkg, "work", "mirror")
    _remove_mirror(mirror)
    os.makedirs(os.path.join(mirror, "results", "rerun_2026-11"))
    skip_top = {".git", "results", "__pycache__", "work", "output", "lib", "inputs", "vendor", "environments", "qtest_wheel"}
    for n in os.listdir(root):
        p = os.path.join(root, n)
        if n in skip_top:
            continue
        if os.path.isdir(p):
            _junction(os.path.join(mirror, n), p)
    for n in os.listdir(os.path.join(root, "results")):
        p = os.path.join(root, "results", n)
        q = os.path.join(mirror, "results", n)
        if n == "rerun_2026-11":
            continue
        if os.path.isdir(p):
            _junction(q, p)
        else:
            shutil.copy2(p, q)
    r11 = os.path.join(root, "results", "rerun_2026-11")
    for n in os.listdir(r11):
        p, q = os.path.join(r11, n), os.path.join(mirror, "results", "rerun_2026-11", n)
        if n == "chapter":
            # copy only the generators and their small static inputs; skip generated pdf/png/html so that nothing stale is reused
            def ignore(d, names):
                return [x for x in names if x.lower().endswith((".pdf", ".png", ".html"))]
            shutil.copytree(p, q, ignore=ignore)
        elif os.path.isdir(p):
            _junction(q, p)
        else:
            shutil.copy2(p, q)
    return mirror


def page_text(pdf):
    import pymupdf
    d = pymupdf.open(pdf)
    out = []
    for p in d:
        out.append(re.sub(r"\s+", " ", p.get_text()).strip())
    return out


def run(root, pkg, log=print):
    py = sys.executable
    mirror = build_mirror(root, pkg)
    chap = os.path.join(mirror, "results", "rerun_2026-11", "chapter")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", PYTHONUTF8="1", MPLBACKEND="Agg")
    steps = []
    for label, rel in CHAPTER_PAGES:
        script = os.path.join(chap, rel)
        t0 = time.time()
        r = subprocess.run([py, "-B", script], cwd=os.path.dirname(script), env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=1800)
        ok = r.returncode == 0
        steps.append(dict(step=label, script=rel, ok=ok, seconds=round(time.time() - t0, 1),
                          tail=(r.stdout + r.stderr)[-600:] if not ok else ""))
        log("  [%s] %-24s %s (%.0fs)" % ("ok" if ok else "FAIL", label, rel, time.time() - t0))
        if not ok:
            log("      " + (r.stdout + r.stderr)[-500:].replace("\n", "\n      "))
    outdir = os.path.join(pkg, "output", "replay")
    os.makedirs(outdir, exist_ok=True)
    new_pdf = os.path.join(chap, "full_chapter_X1_Y7.pdf")
    result = dict(steps=steps, pages=[])
    if os.path.exists(new_pdf):
        shutil.copy2(new_pdf, os.path.join(outdir, "full_chapter_X1_Y7.rebuilt.pdf"))
        ref = page_text(os.path.join(pkg, "inputs", "full_chapter_X1_Y7.pdf"))
        new = page_text(new_pdf)
        result["ref_pages"], result["new_pages"] = len(ref), len(new)
        for i in range(max(len(ref), len(new))):
            a = ref[i] if i < len(ref) else None
            b = new[i] if i < len(new) else None
            same = a == b
            d = ""
            if not same and a is not None and b is not None:
                # first differing position, to point at the number or word that moved
                k = next((j for j in range(min(len(a), len(b))) if a[j] != b[j]), min(len(a), len(b)))
                d = "published: ...%s...  rebuilt: ...%s..." % (a[max(0, k - 60):k + 60], b[max(0, k - 60):k + 60])
            result["pages"].append(dict(page=i + 1, identical_text=same, first_difference=d))
    json.dump(result, open(os.path.join(outdir, "replay_result.json"), "w"), indent=1)
    # keep the rebuilt page PDFs and html for inspection, then drop the mirror (junctions removed first)
    keep = os.path.join(outdir, "pages")
    if os.path.exists(keep):
        shutil.rmtree(keep)
    shutil.copytree(chap, keep, ignore=shutil.ignore_patterns("*.py", "*.json", "*.csv", "*.txt", "__pycache__"))
    _remove_mirror(mirror)
    return result
