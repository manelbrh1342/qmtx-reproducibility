"""Concatenates the section PDFs X.1 to Y.7 into full_chapter_X1_Y7.pdf (with bookmarks). Rebuild a section with its own
make_*.py first, then run:  python results/rerun_2026-11/chapter/make_full_chapter.py"""
import os
import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = [("Setup", "setup_page/setup_page.pdf"),
         ("X.1 Mutants (behavioural, operator, structural)", "results_all_tests.pdf"),
         ("X.2 Per circuit", "x2_page/x2_page.pdf"),
         ("X.3 Time", "x3_page/x3_page.pdf"),
         ("X.4-X.6 Limitations, tools not compared, threats", "x456_page/x456_page.pdf"),
         ("Part B setup, Y.1 Mutants", "y1_page/y1_page.pdf"),
         ("Y.2 Time", "y2_page/y2_page.pdf"),
         ("Y.3 Time as the circuit grows", "y3_page/y3_page.pdf"),
         ("Y.4 Real faults (Bugs4Q)", "y4_page/y4_page.pdf"),
         ("Y.5-Y.7 Not compared, limitations, threats", "y567_page/y567_page.pdf")]
# Pack the section PDFs back to back: the blank space at the end of each source page, and between sections, is removed.
# The pages are cut only inside a blank band at least GAP pt high (between paragraphs, tables and figures), never through ink.
SCALE, GAP, MARGIN, SHORT = 2, 7, 36.85, 45
out, toc = pymupdf.open(), []
cur, ty = None, 0.0


def blank_rows(page):
    """per pixel row of the page: True if the row is entirely white"""
    pm = page.get_pixmap(matrix=pymupdf.Matrix(SCALE, SCALE), colorspace=pymupdf.csGRAY)
    w, h, s = pm.width, pm.height, pm.samples
    rows = [min(s[r * w:(r + 1) * w]) > 250 for r in range(h)]
    # table row borders: a row that is dark across most of the page width; a page may be cut right below it
    isline = [sum(1 for v in s[r * w:(r + 1) * w] if v < 130) > 0.5 * w for r in range(h)]
    imgrows = set()
    for info in page.get_image_info():
        bb = info["bbox"]
        imgrows.update(range(max(0, int(bb[1] * SCALE)), min(h, int(bb[3] * SCALE) + 2)))
    cutafter = {r for r in range(h - 1) if isline[r] and not isline[r + 1] and r not in imgrows}
    for info in page.get_image_info():              # a figure is one block: white bands inside an image are not cut points
        bb = info["bbox"]
        for r in range(max(0, int(bb[1] * SCALE)), min(h, int(bb[3] * SCALE) + 1)):
            rows[r] = False
    return rows, cutafter


def new_page():
    global cur, ty
    cur = out.new_page(width=595.276, height=841.89)
    ty = MARGIN


# 1. split every source page into blocks (ink separated by a blank band of at least GAP pt)
groups = []          # list of lists of (doc, pno, y0, y1, gap_above, section name or None)
for name, rel in PARTS:
    d = pymupdf.open(os.path.join(HERE, rel))
    pending = name
    for pno in range(d.page_count):
        blank, cutafter = blank_rows(d[pno])
        r, n = 0, len(blank)
        blocks = []
        while r < n:
            if blank[r]:
                r += 1
                continue
            r2, last_ink = r, r
            while r2 < n and (not blank[r2] or r2 - last_ink <= GAP * SCALE):
                if not blank[r2]:
                    last_ink = r2
                r2 += 1
            a = r
            for c in sorted(x for x in cutafter if r <= x < last_ink):
                blocks.append((a / SCALE, (c + 1) / SCALE))
                a = c + 1
            blocks.append((a / SCALE, (last_ink + 1) / SCALE))
            r = last_ink + 1
        prev = None
        for y0, y1 in blocks:
            gap = (y0 - prev) if prev is not None else GAP
            groups.append([(d, pno, y0, y1, gap, pending)])
            pending = None
            prev = y1
# 2. a block shorter than SHORT (a heading, a one-line intro) is kept together with the block that follows it
merged, acc = [], []
for g in groups:
    acc += g
    if sum(b[3] - b[2] for b in acc) >= SHORT:
        merged.append(acc)
        acc = []
if acc:
    merged.append(acc)
# 3. place the groups one after the other; a new page only when the next group does not fit
cur, ty = None, 0.0
W = 595.276
for gi, g in enumerate(merged):
    h = sum(b[3] - b[2] for b in g) + sum(b[4] for b in g[1:])
    if cur is None or ty + h > 841.89 - MARGIN + 0.5:
        assert cur is None or h <= 841.89 - 2 * MARGIN, "a block is taller than a page"
        new_page()
    top_gap = 0 if ty == MARGIN else min(g[0][4], 2 * GAP)
    if g[0][5] and ty != MARGIN:
        top_gap = 14                      # small extra space before a new section
    ty += top_gap
    y = ty
    for k, (d, pno, y0, y1, gap, sec) in enumerate(g):
        if sec:
            toc.append([1, sec, out.page_count])
        if k:
            y += gap
        pw = d[pno].rect.width
        cur.show_pdf_page(pymupdf.Rect(0, y, pw, y + (y1 - y0)), d, pno, clip=pymupdf.Rect(0, y0, pw, y1))
        y += y1 - y0
    ty = y
out.set_toc(toc)
dst = os.path.join(HERE, "full_chapter_X1_Y7.pdf")
out.save(dst)
print("wrote", dst, out.page_count, "pages")
