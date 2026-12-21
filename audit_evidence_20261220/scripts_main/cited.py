import re, sys, os, glob
root = sys.argv[1]
tex = ""
for p in glob.glob(os.path.join(root, "sections", "*.tex")) + [os.path.join(root, "main.tex")]:
    tex += open(p, encoding="utf-8").read()
keys = set()
for m in re.finditer(r"\\cite[tp]?\*?(?:\[[^\]]*\])*\{([^}]*)\}", tex):
    for k in m.group(1).split(","):
        keys.add(k.strip())
bib = open(os.path.join(root, "references.bib"), encoding="utf-8").read()
entries = {}
for m in re.finditer(r"@(\w+)\{([^,]+),(.*?)\n\}\s*", bib, re.S):
    entries[m.group(2).strip()] = (m.group(1), m.group(3))
print("cited keys:", len(keys), "bib entries:", len(entries), "missing in bib:", sorted(k for k in keys if k not in entries))
def field(body, name):
    m = re.search(name + r"\s*=\s*[\{\"](.*?)[\}\"],?\s*\n", body, re.S)
    return re.sub(r"\s+", " ", m.group(1)) if m else ""
for k in sorted(keys):
    if k in entries:
        t, b = entries[k]
        print("%-24s | %s | %s | %s | %s %s" % (k, field(b, "title")[:90], field(b, "author")[:40], field(b, "(?:booktitle|journal|howpublished)")[:45], field(b, "year"), field(b, "(?:eprint|doi|url)")[:40]))
