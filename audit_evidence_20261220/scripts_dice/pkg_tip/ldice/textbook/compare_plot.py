"""Draw paired 72-question results from the offline comparison table."""
import csv
from .compare72 import OUT, MODELS


def main():
    with (OUT/'comparison.csv').open() as file:
        rows=list(csv.DictReader(file))
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 620" width="1120" height="620">',
         '<rect width="1120" height="620" fill="white"/>',
         '<g font-family="Arial, Helvetica, sans-serif" fill="#162e43">']
    def label(x,y,text,size=15,bold=400,color='#162e43'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" fill="{color}">{text}</text>')
    label(32,44,'Liar’s Dice   /   72 matched questions',26,700)
    colors=['#4866b3','#00796b']
    for i,method in enumerate(['Direct','Original WebPPL']):
        label(810+i*110,42,'■  '+method,16,700,colors[i])
    for x,title in [(32,'THINKING'),(120,'MODEL'),(320,'FINAL ACCURACY'),(590,'TOKENS / QUESTION'),(860,'API COST / 72 (USD)')]:
        label(x,92,title,14,700,'#526679')
    for i in range(6):
        y=108+73*i
        if i%2==0:
            svg.append(f'<rect x="20" y="{y}" width="1080" height="73" fill="#f3f6fa"/>')
        if i%3==0:
            label(32,y+42,rows[i*2]['setting'],17,700)
        label(120,y+42,MODELS[i%3],16,600)
        for j in range(2):
            r=rows[i*2+j]
            cy=y+24+26*j
            for k,(key,fmt) in enumerate([('accuracy','.1%'),('avg_tokens',',.0f'),('usd','.3f')]):
                v=float(r[key])
                ceiling=1 if k==0 else max(float(z[key]) for z in rows)
                x=320+k*270
                width=175*v/ceiling
                svg.append(f'<rect x="{x}" y="{cy-6}" width="{width:.2f}" height="12" rx="2" fill="{colors[j]}"/>')
                label(x+width+6,cy+5,format(v,fmt),14,600,colors[j])
    label(32,580,'Bars share a zero baseline and a common scale within each column. Final scores and usage include eligible repairs.',15)
    label(32,602,'Costs use published API rates and recorded cache hits. Token counts use each provider’s tokenizer.',15)
    svg.append('</g></svg>')
    (OUT/'comparison.svg').write_text('\n'.join(svg))


if __name__=='__main__':
    main()
