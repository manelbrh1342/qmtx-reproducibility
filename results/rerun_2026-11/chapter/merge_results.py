"""Builds results_all_tests.pdf: the X.1 behavioural page (x1_page.html) followed directly, with no page break, by the
operator and structural page (operator_structural.html). The two pages' HTML are joined (styles and bodies, image paths
re-pointed) so no blank space is left between them. Both source PDFs are kept.
Run after their generators: python results/rerun_2026-11/chapter/merge_results.py   (needs Chrome)"""
import os, re, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))


def parts(folder, name):
    h = open(os.path.join(HERE, folder, name), encoding="utf-8").read()
    css = re.search(r"<style>(.*)</style>", h, re.S).group(1)
    body = re.search(r"<body>(.*)</body>", h, re.S).group(1).replace('src="figures/', 'src="%s/figures/' % folder)
    return css, body


c1, b1 = parts("x1_page", "x1_page.html")
c2, b2 = parts("operator_structural", "operator_structural.html")
c2 = re.sub(r"@page \{[^}]*\}", "", c2)          # same page setup as x1
assert b1.count("<h2>") == 1 and "Operator tests" in b2 and "Structural tests" in b2
html = ('<!doctype html><html><head><meta charset="utf-8"><title>Results by test type</title><style>%s\n%s</style></head>'
        '<body>%s\n%s</body></html>' % (c1, c2, b1, b2))
hp = os.path.join(HERE, "results_all_tests.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "results_all_tests.pdf")
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
print("wrote", pdf)
