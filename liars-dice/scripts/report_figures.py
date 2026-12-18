"""Create standalone vector figures, 300 dpi PNGs and a figure book. Needs reportlab and pdftoppm."""
import json
import subprocess
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from scripts.cross_model import OUT, read, RUNS, METHODS, LEVELS

S = json.loads((OUT/'summary.json').read_text())
R = read(OUT/'scores.jsonl')
D = OUT/'figures'
D.mkdir(exist_ok=True)
W,H = 660,350
ink, muted, grid = '#142D42','#496177','#CFDCE4'
blue, teal, orange, red = '#3958AA','#007B72','#A35212','#A42B4A'
names = ['Haiku 4.5','Sonnet 4.6','DeepSeek V3.2']
for face, file in [('Reg','Vera.ttf'),('Bold','VeraBd.ttf')]:
    import reportlab
    pdfmetrics.registerFont(TTFont(face,str(Path(reportlab.__file__).parent/'fonts'/file)))

def text(x,y,s,size=11,color=ink,bold=False,align='left'):
    font='Bold' if bold else 'Reg'
    width=pdfmetrics.stringWidth(s,font,size)
    left=x-(width if align=='right' else width/2 if align=='center' else 0)
    assert left>=0 and left+width<=W, s
    c.setFillColor(HexColor(color)); c.setFont(font,size); c.drawString(left,H-y,s)

def box(x,y,w,h,color):
    c.setFillColor(HexColor(color)); c.rect(x,H-y-h,w,h,fill=1,stroke=0)

def head(title,sub):
    text(18,27,title,18,ink,True)
    text(18,47,sub,10.7,muted)
    box(18,59,624,1,grid)

def foot(a,b):
    box(18,303,624,1,grid)
    text(18,321,a,10,muted)
    text(18,337,b,10,muted)

def main_fig():
    head('Probability estimates and decisions','48 cases per method and model. Labels show correct answers out of 48.')
    for j,(key,label) in enumerate([('passes','A   Probability within 0.000001'),('decisions','B   Correct decision')]):
        x=165+j*251
        text(x,83,label,11.5,ink,True)
        for i in range(5):
            box(x+44*i,94,.65,177,grid)
            text(x+44*i,287,str(i*12),9.5,muted,align='center')
        for i,model in enumerate(RUNS):
            y=102+60*i
            if j==0:text(18,y+21,names[i],12,ink,True)
            for k,method in enumerate(METHODS):
                data=S[model+'_'+method]['all'][key]
                n=data['1e-06'] if j==0 else data
                end=176*n/48
                yy=y+k*19
                box(x,yy,end,13,[blue,teal][k])
                text(x+end+5,yy+10.5,str(n),10.5,ink,True)
    for i,label in enumerate(['Direct','WebPPL']):
        box(18,73+i*17,11,11,[blue,teal][i]);text(35,83+i*17,label,10,ink)
    foot('Direct uses one unambiguous probability object, even with surrounding prose. This recovers all 48 Sonnet answers.',
         'A probability of 0.5 or higher implies acceptance. Failed executions count as incorrect for both outcomes.')

def errors():
    head('Where WebPPL predictions failed','Each cell represents one generated program. The first eight positions recur across bidding policies.')
    for j,(label,col,mark) in enumerate([('Passed','#CDE9E4',''),('Wrong probability',orange,'×'),('Execution failure',red,'!')]):
        x=[18,155,360][j]
        box(x,72,15,15,col);text(x+7.5,84,mark,11,'#FFFFFF',True,'center')
        text(x+21,84,label,10.7)
    for i in range(16):text(200+25*i,107,f'{i+1:02}',9,muted,True,'center')
    text(18,107,'Model',9,muted,True);text(117,107,'Policy',9,muted,True)
    text(623,107,'Pass',9,muted,True,'center')
    for i,model in enumerate(RUNS):
        for j,level in enumerate(LEVELS):
            y=114+i*63+j*18
            if j==1:text(18,y+11,names[i],10.8,ink,True)
            text(117,y+11,['Random','Truth','Private'][j],10)
            subset=[r for r in R if r['model']==model and r['method']=='webppl' and r['level']==level]
            for k,r in enumerate(subset):
                col,mark={'pass':('#CDE9E4',''),'numeric_mismatch':(orange,'×'),'execution_error':(red,'!')}[r['original']]
                x=200+k*25
                box(x-11,y,22,15,col)
                text(x,y+11.8,mark,11,'#FFFFFF',True,'center')
            text(623,y+11,str(sum(r['original']=='pass' for r in subset)),10,ink,True,'center')
    foot('Random bids are independent of the dice. Truth uses both hands. Private uses only the bidder’s hand.',
         'The threshold is 0.000001 absolute error. A passing probability alone does not verify the entire program.')

def precision():
    head('How the scoring rule changes the result','Each row uses the same 48 responses throughout. Cell values are numbers of passing cases.')
    for j,col in enumerate(['Original','0.000001','0.001','0.01','0.05']):
        text(274+81*j,105,col,10.5,ink,True,'center')
    text(18,105,'Model',10.5,ink,True);text(145,105,'Method',10.5,ink,True)
    text(274,82,'Strict',10,muted,True,'center')
    text(476,82,'Unified extraction · absolute error tolerance',10,muted,True,'center')
    box(318,89,318,1,grid)
    for i,model in enumerate(RUNS):
        y=118+i*61
        text(18,y+30,names[i],11.2,ink,True)
        for j,m in enumerate(METHODS):
            a=S[model+'_'+m]['all']
            yy=y+j*26
            text(145,yy+16,['Direct','WebPPL'][j],11,[blue,teal][j],True)
            for k,v in enumerate([a['original'].get('pass',0),*a['passes'].values()]):
                x=274+k*81
                color=['#F0F3F6','#DFEEED','#A4D6D0','#4C9C96','#006760'][0 if v==0 else 1 if v<12 else 2 if v<30 else 3 if v<40 else 4]
                box(x-38,yy,76,24,color)
                text(x,yy+16,str(v),11.5,ink if v<40 else '#FFFFFF',True,'center')
    foot('Original requires a valid output in the requested format and absolute error at most 0.000001.',
         'Unified scoring accepts one probability object in prose. WebPPL still requires successful execution.')

def cost():
    head('Output length differs across models','Total generated tokens for 48 responses per method, as reported by Bedrock.')
    for k in range(6):
        x=202+k*73
        box(x,88,.7,181,grid);text(x,284,f'{k*4}k' if k else '0',10,muted,align='center')
    for i,model in enumerate(RUNS):
        y=95+i*63
        text(18,y+24,names[i],11.5,ink,True)
        for j,m in enumerate(METHODS):
            t=S[model+'_'+m]['all']['output_tokens']
            col=[blue,teal][j]
            text(130,y+12+21*j,['Direct','WebPPL'][j],10.2,col,True)
            box(202,y+21*j,t*73/4000,15,col)
            text(208+t*73/4000,y+12+21*j,f'{t:,}',10,ink,True)
    foot('Sonnet supplied extra text in Direct responses. Haiku and DeepSeek returned much shorter answers.',
         'Tokenizers and prices vary by model. Counts exclude input tokens and local execution time.')

figs=[('01_accuracy',main_fig),('02_webppl_errors',errors),('03_tolerance',precision),('04_tokens',cost)]
if __name__=='__main__':
    book=Canvas(str(OUT/'figures.pdf'),pagesize=(W,H),invariant=1)
    book.setTitle('Liar’s Dice V2 | Cross-model results')
    for name,draw in figs:
        pdf=D/(name+'.pdf')
        c=Canvas(str(pdf),pagesize=(W,H),invariant=1)
        c.setTitle(name);draw();c.showPage();c.save()
        c=book;draw();c.showPage()
        subprocess.run(['pdftoppm','-singlefile','-png','-r','300',str(pdf),str(D/name)],check=True)
    book.save()
