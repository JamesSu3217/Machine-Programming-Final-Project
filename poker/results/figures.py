"""Produce 16:9 vector figures and 1920 by 1080 PNGs from the checked summaries."""
import pypdfium2 as pdfium
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor, Color
from reportlab.pdfbase.pdfmetrics import stringWidth

from summarize import read, check, PANELS, MODELS, ROOT, total
from integrate import verify

INK, MUTED, GRID, PALE = "#132B40", "#476075", "#D5DFE6", "#F2F6F8"
D, W, F, NEG = "#225AAB", "#007466", "#BA570C", "#A33D30"
WHITE = "#FFFFFF"
WIDTH, HEIGHT = 960,540
NAMES = ["01-accuracy","02-models","03-repairs","04-decisions","05-tokens","06-team"]
B,S = PANELS
MODE = [m+s for m in MODELS for s in ("","-think")]
TITLES = ["Original", "Supplement"]
STUDIES = ["15 boards  /  45 questions per setting","8 boards  /  16 questions per setting"]
FONT = ["Helvetica","Helvetica-Bold"]


def txt(x,y,s,size=13,color=INK,b=False,align="left",limit=None):
    s = str(s)
    width = stringWidth(s,FONT[int(b)],size)
    if limit is not None:
        check(width <= limit+0.1, (s,width,limit))
    x -= width*{"left":0,"center":.5,"right":1}[align]
    check(0<=x and x+width<=WIDTH and size<=y<=HEIGHT-2, (s,x,y))
    c.setFillColor(HexColor(color))
    c.setFont(FONT[int(b)],size)
    c.drawString(x,HEIGHT-y,s)


def box(x,y,w,h,color):
    c.setFillColor(HexColor(color) if isinstance(color,str) else color)
    c.rect(x,HEIGHT-y-h,w,h,stroke=0,fill=1)


def rule(x,y,x2,y2,color=GRID,width=.8):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(width)
    c.line(x,HEIGHT-y,x2,HEIGHT-y2)


def head(i,label,title,sub):
    box(0,0,WIDTH,HEIGHT,WHITE)
    box(40,28,19,4,W)
    txt(69,34,"MACHINE PROGRAMMING    /    "+label,11,W,True)
    txt(920,34,f"{i:02}    /    06",11,MUTED,True,"right")
    txt(40,75,title,26,INK,True,limit=880)
    txt(40,101,sub,14,MUTED,limit=880)


def foot(line1,line2):
    rule(40,476,920,476)
    txt(40,501,line1,12,INK,True,limit=880)
    txt(40,521,line2,11.5,MUTED,limit=880)
    c.showPage()


def pct(x,n):
    return f"{100*x/n:.1f}%"


def signed(x):
    if x and abs(x*4-round(x*4))<1e-8 and round(x*4)%2:
        return f"{x:+.2f}"
    return f"{x:+.1f}" if x else "0.0"


def shade(i,y,h):
    if i%2==0:
        box(40,y,880,h,PALE)


def label(i,y):
    code = MODE[i]
    if i%2==0:
        txt(49,y,MODELS[code],12.5,INK,True,limit=146)
    txt(205,y,("On" if i%2 else "Off"),12,MUTED,True,"center")


def panel(i,x,y):
    txt(x,y,TITLES[i],18,INK,True)
    txt(x,y+21,STUDIES[i],12,MUTED)


def chart1():
    head(1,"TEXAS HOLD'EM    /    ACCURACY","WebPPL led only after repairs on the supplement",
         "Share of correct showdown distributions across four models with thinking off and on. Invalid outputs count as misses.")
    for i,t in enumerate(panels):
        x = 40+i*452
        n = total(t,"n")
        panel(i,x,150)
        for j,(k,l,col) in enumerate([("direct_correct","Direct",D),("web_first","WebPPL first",F),
                                     ("web_correct","WebPPL final",W)]):
            y=211+j*68
            v=total(t,k)
            txt(x,y,l,14,col,True)
            txt(x+328,y,f"{v} / {n}",13,MUTED,False,"right")
            txt(x+425,y,pct(v,n),17,INK,True,"right")
            box(x,y+10,425,17,PALE)
            box(x,y+10,425*v/n,17,col)
        diff=100*(total(t,"web_correct")-total(t,"direct_correct"))/n
        rule(x,401,x+425,401)
        txt(x,444,signed(diff)+" pp",26,W if diff>0 else NEG,True)
        txt(x+130,442,"final WebPPL minus Direct",14,MUTED)
    foot("Feedback recovered 42 original answers and 21 supplementary answers. Direct received no feedback.",
         "Each bar starts at zero and spans up to 100%. Both evaluations use TVD at most 0.001. Pilots are excluded.")


def chart2():
    head(2,"TEXAS HOLD'EM    /    PAIRED COMPARISONS","The largest method gaps appeared with thinking off",
         "Final WebPPL minus Direct accuracy in percentage points. Each interval resamples whole boards with all their variants.")
    txt(49,152,"Model",12,MUTED,True)
    txt(205,152,"Thinking",11,MUTED,True,"center")
    for j,x in enumerate([254,601]):
        txt(x,137,TITLES[j],15,INK,True)
        for k in [-100,0,100]:
            txt(x+126+k*1.23,159,str(k) if k<100 else "+100",10.5,MUTED,False,"center")
        txt(x+314,159,"Gap",11,MUTED,True,"right")
    for i in range(8):
        y=185+35*i
        if i//2%2==0:
            box(40,y-16,880,34.9,PALE)
        label(i,y+5)
        for j,x in enumerate([254,601]):
            mid=x+126
            r=panels[j][i]
            delta,lo,hi=[float(r[k]) for k in ("delta_pp","low_pp","high_pp")]
            color=W if delta>0 else NEG if delta<0 else INK
            rule(mid,y-17,mid,y+18,MUTED,.9)
            a,b=mid+lo*1.23,mid+hi*1.23
            rule(a,y,b,y,color,2)
            for pos in (a,b):
                rule(pos,y-4,pos,y+4,color,1.3)
            c.setFillColor(HexColor(color))
            c.circle(mid+delta*1.23,HEIGHT-y,4.3,stroke=0,fill=1)
            txt(x+314,y+5,signed(delta),13,color,True,"right")
    foot("Left of zero favors Direct. Right of zero favors WebPPL. A dot with no visible interval has identical board differences.",
         "Paired 95% percentile intervals from 10,000 draws. Original has 15 boards and supplement has eight. One sample per condition.")


def chart3():
    head(3,"TEXAS HOLD'EM    /    EXECUTION","Repairs recovered over half of initially invalid programs",
         "Each bar represents all WebPPL trials for one model across both thinking settings. A valid but wrong answer ends the trial.")
    parts=[("Correct first",D),("Recovered",W),("Valid but wrong",F),("Still invalid",NEG)]
    for x,(s,col) in zip([40,211,365,561],parts):
        box(x,126,13,13,col)
        txt(x+20,137,s,12.5,INK,True)
    txt(790,138,"Recovered / tried",11.5,MUTED,True,"center")
    txt(919,138,"Extra tokens",11.5,MUTED,True,"right")
    for i,p in enumerate(panels):
        y0=171+i*153
        n=2*int(p[0]["n"])
        txt(40,y0,f"{TITLES[i]}    /    {n} trials per model",13,INK,True)
        for j,m in enumerate(MODELS):
            t=p[2*j:2*j+2]
            y=y0+14+29*j
            txt(40,y+15,MODELS[m],12.5,MUTED,True)
            pos=194
            for v,(_,col) in zip([total(t,"web_first"),total(t,"recovered"),
                                  total(t,"web_valid")-total(t,"web_correct"),n-total(t,"web_valid")],parts):
                wid=514*v/n
                box(pos,y,wid,20,col)
                if wid>=22:
                    txt(pos+wid/2,y+14,v,11.5,WHITE,True,"center")
                pos+=wid
            den=total(t,"repaired")
            txt(790,y+15,f"{total(t,'recovered')} / {den}" if den else "N/A",13,INK,True,"center")
            txt(919,y+15,f"{total(t,'repair_tokens'):,}",12.5,INK,False,"right")
    foot("Original recovered 42/62 repaired trials in 90 calls. Supplement recovered 21/37 repaired trials in 56 calls.",
         "Recovery counts trials receiving feedback. Extra tokens include all feedback calls, even unsuccessful ones. Narrow segments omit labels.")


def chart4():
    head(4,"TEXAS HOLD'EM    /    DECISION QUALITY","A better probability score can still yield fewer correct actions",
         "Correctness of the implied call or fold decision. Each column uses the same cases for both methods.")
    for i,t in enumerate(panels):
        x=40+452*i
        panel(i,x,147)
        for j,(l,den,met) in enumerate([("All trials","n","decisions"),("Both outputs valid","paired_valid","paired_decisions")]):
            y=204+122*j
            n=total(t,den)
            txt(x,y,l,14,INK,True)
            txt(x+421,y,f"n = {n}",12,MUTED,False,"right")
            for k,(m,l,color) in enumerate([("direct","Direct",D),("web","WebPPL final",W)]):
                v=total(t,m+"_"+met)
                ypos=y+20+k*33
                txt(x,ypos+13,l,12.5,color,True)
                box(x+94,ypos,208,15,PALE)
                box(x+94,ypos,208*v/n,15,color)
                txt(x+420,ypos+13,f"{v}   {pct(v,n)}",13,INK,True,"right")
    foot("On the supplement, Direct led by six decisions overall. WebPPL led by three on the 111 jointly valid pairs.",
         "Bars run from 0 to 100%. The subset excludes invalid outputs. Only the full denominator measures end-to-end decision accuracy.")

def chart5():
    head(5,"TEXAS HOLD'EM    /    TOKEN USAGE","GLM drove the token savings on the supplement",
         "Total tokens per trial, including input, output and any feedback. WebPPL change is relative to Direct in the same setting.")
    txt(49,152,"Model",12,MUTED,True)
    txt(205,152,"Thinking",11,MUTED,True,"center")
    for j,x in enumerate([250,600]):
        txt(x,133,TITLES[j],15,INK,True)
        for offset,name,color in [(56,"Direct",D),(152,"WebPPL",W),(306,"Change",INK)]:
            txt(x+offset,154,name,12,color,True,"right")
    for i in range(8):
        y=185+35*i
        if i//2%2==0:
            box(40,y-16,880,35,PALE)
        label(i,y+5)
        for j,x in enumerate([250,600]):
            t=panels[j][i]
            n=int(t["n"])
            a,b=int(t["direct_tokens"])/n,int(t["web_tokens"])/n
            change=(b/a-1)*100
            txt(x+56,y+5,f"{a:,.0f}",13,D,True,"right")
            txt(x+152,y+5,f"{b:,.0f}",13,W,True,"right")
            zero=x+201
            rule(zero,y-17,zero,y+18,MUTED,.8)
            box(zero+min(change*.31,0),y-5,abs(change)*.31,11,NEG if change>0 else W)
            txt(x+316,y+5,signed(change)+"%",12,INK,True,"right")
    foot("Excluding GLM with thinking on, the supplement used 316,579 Direct tokens and 319,619 WebPPL tokens.",
         "Left bars indicate savings. Right bars indicate additional tokens. Tokenizers vary by provider. Token totals are not monetary costs.")


def chart6():
    head(6,"TEAM COMPARISON    /    TASK-SPECIFIC GRADING","The WebPPL advantage varied by task and model",
         "Final WebPPL minus Direct accuracy, in percentage points. Positive numbers favor WebPPL. Compare methods within each task.")
    cols=[("E1","Textbook","362 trials"),("matched-72","Liar's Dice","72 trials"),
          (B,"Poker original","45 trials"),(S,"Poker supplement","16 trials")]
    txt(49,151,"Model",12,MUTED,True)
    txt(205,151,"Thinking",11,MUTED,True,"center")
    for j,(_,title,n) in enumerate(cols):
        x=328+j*168
        txt(x,137,title,14,INK,True,"center")
        txt(x,156,n,11.5,MUTED,False,"center")
    for i,code in enumerate(MODE):
        y=185+35*i
        if i%2==0:
            rule(40,y-18,236,y-18)
        label(i,y+5)
        for j,(ds,_,_) in enumerate(cols):
            x=328+j*168
            r=team.get((ds,code))
            if not r:
                txt(x,y+5,"No full run",12,MUTED,False,"center")
                continue
            gap=float(r["delta_pp"])
            base=HexColor(W if gap>=0 else NEG)
            a=.06+.88*min(abs(gap)/85,1)
            col=Color(*[1-a*(1-k) for k in (base.red,base.green,base.blue)])
            box(x-82,y-16,164,32,col)
            txt(x,y+5,signed(gap),14,WHITE if a>.69 else INK,True,"center")
    foot("Textbook and Dice grade a scalar. Poker grades the full distribution. GLM's Dice pilot is excluded.",
         "Textbook counts repeated samples on harder items. The two poker datasets are separate. Repair rules differ across tasks.")


def main():
    global panels, team, c
    records=read("summary.csv")
    combined=read("team_comparison.csv")
    verify(combined)
    team={(r["dataset"],r["model"]):r for r in combined}
    panels=[[next(r for r in records if r["dataset"]==ds and r["model"]==m) for m in MODE] for ds in PANELS]
    folder=ROOT/"figures"
    folder.mkdir(exist_ok=True)
    doc=folder/"figures.pdf"
    c=Canvas(str(doc),pagesize=(WIDTH,HEIGHT),invariant=1)
    c.setTitle("Texas Hold'em | Direct and WebPPL")
    c.setAuthor("Machine Programming | Poker experiments")
    for draw in (chart1,chart2,chart3,chart4,chart5,chart6):
        draw()
    c.save()
    with pdfium.PdfDocument(str(doc)) as pdf:
        check(len(pdf)==len(NAMES),"page count")
        for i,name in enumerate(NAMES):
            pdf[i].render(scale=2).to_pil().save(folder/(name+".png"))


if __name__=="__main__":
    main()
