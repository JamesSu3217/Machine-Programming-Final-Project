"""Static checks for the paper sources (no TeX installation needed). Run: python check_latex.py"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = [os.path.join(ROOT, "main.tex")] + sorted(glob.glob(os.path.join(ROOT, "sections", "*.tex")))
text = {f: open(f, encoding="utf-8").read() for f in files}
bib = open(os.path.join(ROOT, "references.bib"), encoding="utf-8").read()
keys = set(re.findall(r"@\w+\{([^,\s]+),", bib))
problems = 0


def strip_listings(t):
    return re.sub(r"\\begin\{lstlisting\}.*?\\end\{lstlisting\}", "", t, flags=re.S)


cited, labels, refs = set(), set(), set()
for f, t in text.items():
    body = re.sub(r"(?<!\\)%.*", "", strip_listings(t))
    for m in re.finditer(r"\\cite[tp]?\*?(?:\[[^\]]*\])*\{([^}]*)\}", body):
        cited |= {k.strip() for k in m.group(1).split(",")}
    labels |= set(re.findall(r"\\label\{([^}]*)\}", body))
    refs |= set(re.findall(r"\\(?:ref|eqref|autoref)\{([^}]*)\}", body))
    depth = 0
    for i, ch in enumerate(body):
        if ch in "{}" and (i == 0 or body[i - 1] != "\\"):
            depth += 1 if ch == "{" else -1
            if depth < 0:
                print("unbalanced } in", os.path.basename(f), "near", repr(body[max(0, i - 40):i + 1]))
                problems += 1
                depth = 0
    if depth:
        print("unbalanced braces in", os.path.basename(f), "depth", depth)
        problems += 1
    for env in set(re.findall(r"\\begin\{(\w+\*?)\}", body)):
        b, e = body.count("\\begin{%s}" % env), body.count("\\end{%s}" % env)
        if b != e:
            print("environment", env, "begin/end mismatch in", os.path.basename(f), b, e)
            problems += 1
    for i, line in enumerate(strip_listings(t).splitlines(), 1):
        bad = [c for c in line if ord(c) > 127]
        if bad:
            print("non-ASCII in %s:%d: %r" % (os.path.basename(f), i, "".join(bad)))
            problems += 1
    for m in re.finditer(r"\\(?:input|include|includegraphics)(?:\[[^\]]*\])?\{([^}]*)\}", body):
        p = os.path.join(ROOT, m.group(1))
        if not any(os.path.exists(p + ext) for ext in ("", ".tex", ".pdf")):
            print("missing file:", m.group(1), "in", os.path.basename(f))
            problems += 1
    for i, line in enumerate(body.splitlines(), 1):
        if re.search(r"(?<![\\\w])[#&](?![^$]*\$)", line) and "tabular" not in t:
            pass
for k in sorted(cited - keys):
    print("citation key not in bib:", k)
    problems += 1
for r in sorted(refs - labels):
    print("undefined reference:", r)
    problems += 1
print("cited %d keys, %d labels, %d refs; %d problems" % (len(cited), len(labels), len(refs), problems))
