import zipfile, re, html, sys
sys.stdout = open(r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\scripts_construction\pptx_text_out.txt', 'w', encoding='utf-8')
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\presentation'
for name in ['WebPPL_final_presentation.pptx', 'template_dataset_and_results.pptx']:
    z = zipfile.ZipFile(R + '\\' + name)
    slides = sorted([n for n in z.namelist() if re.match(r'ppt/slides/slide\d+\.xml$', n)], key=lambda n: int(re.findall(r'\d+', n)[-1]))
    notes = sorted([n for n in z.namelist() if re.match(r'ppt/notesSlides/notesSlide\d+\.xml$', n)], key=lambda n: int(re.findall(r'\d+', n)[-1]))
    print('#####', name, 'slides', len(slides), 'notes', len(notes), 'media', len([n for n in z.namelist() if n.startswith('ppt/media/')]))
    for n in slides + notes:
        x = z.read(n).decode('utf-8')
        paras = re.findall(r'<a:p>(.*?)</a:p>|<a:p [^>]*>(.*?)</a:p>', x, re.S)
        out = []
        for a, b in paras:
            t = ''.join(re.findall(r'<a:t>(.*?)</a:t>', a or b, re.S))
            if t.strip(): out.append(html.unescape(t))
        print('---', n.split('/')[-1]); 
        for t in out: print('   ', t)

