import os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
p = os.path.join(AUD, "wt_yibo", "presentation", "WebPPL_final_presentation.pptx")
z = zipfile.ZipFile(p)
names = sorted([n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)], key=lambda n: int(re.findall(r"\d+", n)[-1]))
for n in names:
    x = z.read(n).decode("utf-8")
    paras = re.findall(r"<a:p>(.*?)</a:p>", x, flags=re.S)
    out("--- " + n)
    for para in paras:
        t = "".join(re.findall(r"<a:t>([^<]*)</a:t>", para))
        if t.strip():
            out("   ", t)
