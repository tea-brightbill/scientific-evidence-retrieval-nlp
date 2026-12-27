"""Scientific report for the pinned release. Narrative is specific to this analysis."""
from pathlib import Path
import csv,base64,html,json
from PIL import Image
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase.pdfmetrics import stringWidth
def read(n):return list(csv.DictReader(open('exploratory/'+n+'.csv',encoding='utf8')))

E=html.escape
out=Path('exploratory')
title='What changed after recalibration?'
pdf=Canvas(str(out/'Recalibration.pdf'),pagesize=(612,792),pageCompression=1,invariant=1)
pdf.setTitle(title)
pdf.setAuthor('Research Portfolio | Study 07')
pdf.setSubject('Paired exploratory comparison on the SciFact development split')
navy='#162E42';deep='#006760';slate='#43596B';light='#E6F4F1';rule='#CAD8E0'
sections=['Transitions','Probabilities','Evidence','Selective prediction']
web=['''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'''+title+''' | Study 07</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f6f7;font:112%/1.55 system-ui,sans-serif;color:#162e42;border-top:9px solid #006760}main,nav{max-width:56rem;margin:auto}
nav{padding:1.3rem;display:flex;flex-wrap:wrap;gap:.4rem 1.1rem}a,summary{color:#00615b;text-underline-offset:3px}a:focus-visible,summary:focus-visible,[tabindex]:focus-visible{outline:3px solid #9b440d;outline-offset:3px}
section{margin:0 auto 1.5rem;background:white;border-top:4px solid #006760;padding:clamp(1rem,5vw,3.1rem);overflow-wrap:anywhere}
h1,h2{font:700 clamp(1.8rem,5vw,2.5rem)/1.14 Georgia,serif;margin:.6rem 0 1rem}h1{font-size:clamp(2rem,6vw,3rem)}
h3,#p1 h2{color:#006760;font:700 1.27rem/1.3 system-ui;margin:1.4rem 0 .5rem}small{letter-spacing:.08em;color:#006760;font-weight:700}
.lead{color:#43596b;font-size:1.15rem}.note,figcaption{color:#43596b;font-size:.95rem}aside{padding:1.2rem;border-left:4px solid #006760;background:#e6f4f1;color:#00544f;font-weight:650}
figure{margin:1rem 0}img{display:block;width:100%;height:auto}details{margin:.75rem auto 1.4rem}summary{cursor:pointer;text-decoration:underline}
.scroll{overflow-x:auto;margin:.8rem 0}table{border-collapse:collapse;font-size:.91rem;width:100%;font-variant-numeric:tabular-nums}td,th{padding:.48rem .55rem;white-space:nowrap;text-align:right}
th:first-child{text-align:left}thead{color:#fff;background:#162e42}tbody tr:nth-child(even){background:#edf5f5}caption{text-align:left;font-weight:bold}#p20 div{margin:.65rem 0}
@media print{body,section{background:white;border:none}nav{display:none}section{break-before:page;margin:0;padding:0}figure,table{break-inside:avoid}#p1{break-before:auto}}
</style></head><body><nav aria-label="Study sections">''']
web+=['<a href="#p%d">%s</a>'%(i+1,v) for i,v in enumerate(sections)]+['</nav><main>']
num=0;L=44;W=524
def rect(x,y,w,h,col):
    pdf.setFillColor(HexColor(col));pdf.rect(x,y,w,h,fill=1,stroke=0)
def text(x,y,t,size=10,c=navy,font='Helvetica',align='left'):
    pdf.setFillColor(HexColor(c));pdf.setFont(font,size)
    (pdf.drawString if align=='left' else pdf.drawRightString)(x,y,t)
def done():
    print('Page',num,'bottom',round(y))
    assert y>=43,('overflow',num,y)
    web.append('</section>')
    rect(L,39,W,.65,rule)
    text(L,22,'STUDY 07      /      SCIFACT                                   EXPLORATORY SUPPLEMENT',8,slate,'Helvetica-Bold')
    text(L+W,22,f'{num:02d}    /    {len(sections)}',8.5,deep,'Helvetica-Bold','right')
    pdf.showPage()
def start(k,header,lead):
    global y,num
    if num:done()
    num+=1
    pdf.bookmarkPage(f'p{num}')
    pdf.addOutlineEntry(header,f'p{num}')
    rect(0,781,612,11,deep)
    text(L,746,'RESEARCH   /   07      +      '+k.upper(),9,deep,'Helvetica-Bold')
    text(568,746,'POST-PROTOCOL    /    v1.0',9,slate,'Helvetica-Bold','right')
    y=723
    h='h1' if num==1 else 'h2'
    web.append(f'<section id="p{num}"><small>07 &nbsp; / &nbsp; '+E(k.upper())+' &nbsp; • &nbsp; SCIFACT • EXPLORATORY</small><'+h+'>'+E(header)+'</'+h+'>')
    para(header,27 if num>1 else 25.5,30 if num>1 else 32,navy,'Times-Bold',7)
    para(lead,12.4,16.5,slate,'Helvetica',13)
    web.append('<p class="lead">'+E(lead)+'</p>')
def para(t,size=11,leading=14.5,col=navy,font='Helvetica',gap=9,offset=0):
    global y
    p=Paragraph(E(t),ParagraphStyle('Normal',fontName=font,fontSize=size,leading=leading,textColor=HexColor(col)))
    hh=p.wrap(W-2*offset,780)[1]
    p.drawOn(pdf,L+offset,y-hh)
    y-=hh+gap
def p(t):
    para(t,11.5,15.2);web.append('<p>'+E(t)+'</p>')
def sub(t):
    global y
    y-=3;para(t,13.5,16,deep,'Helvetica-Bold',5)
    tag='h2' if num==1 else 'h3'
    web.append('<'+tag+'>'+E(t)+'</'+tag+'>')
def note(t):
    para(t,9.5,12.3,slate,'Helvetica',9);web.append('<p class="note">'+E(t)+'</p>')
def call(t):
    global y
    z=Paragraph(E(t),ParagraphStyle('callout',fontName='Helvetica-Bold',fontSize=11.5,leading=15,textColor=HexColor(deep)))
    h=z.wrap(W-28,750)[1]+21
    rect(L,y-h,W,h,light);rect(L,y-h,3,h,deep);z.drawOn(pdf,L+14,y-h+11)
    y-=h+13
    web.append('<aside>'+E(t)+'</aside>')
def table(headers,rows,widths,h=21,sz=9.6):
    global y
    assert sum(widths)==524
    web.append('<div class="scroll" role="region" aria-label="Results table" tabindex="0"><table><thead><tr>'+''.join('<th scope="col">'+E(v)+'</th>' for v in headers)+'</tr></thead><tbody>')
    for i,r in enumerate([headers]+rows):
        x=L;y-=h
        rect(x,y,W,h,navy if not i else ('#EFF5F6' if i%2==0 else '#F9FBFC'))
        for j,(v,width) in enumerate(zip(r,widths)):
            font='Helvetica-Bold' if i*j==0 else 'Helvetica'
            assert stringWidth(v,font,sz)<width-8,(num,v,width)
            text(x+6 if not j else x+width-6,y+(h-sz)/2+1.7,v,sz,'#FFFFFF' if not i else navy,font,'left' if not j else 'r')
            x+=width
        if i:web.append('<tr><th scope="row">'+E(r[0])+'</th>'+''.join('<td>'+E(v)+'</td>' for v in r[1:])+'</tr>')
    y-=10;web.append('</tbody></table></div>')
def fig(k,cap,w=W):
    global y
    path=Path('exploratory/'+k+'.png');im=Image.open(path);height=im.height*w/im.width
    pdf.drawImage(str(path),L+(W-w)/2,y-height,w,height)
    y-=height+3
    para(cap,9.4,12,slate,'Helvetica',11)
    web.append('<figure><img alt="'+E(alt[int(k[:2])-1])+'" src="data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()+'"><figcaption>'+E(cap)+'</figcaption></figure>')


alt=['Raw rows to calibrated columns by reference. Of 22 correct contradictions, 13 switched to support, six remained contradictions and three switched to NEI.']
def pct(x):return f'{float(x):.1%}'
def score(x):return f'{float(x):.3f}'
def delta(x):return f'{float(x):+.4f}'
labels=['SUPPORT','CONTRADICT','NEI']
def lab(k):return {'SUPPORT':'Support','CONTRADICT':'Contradiction','NEI':'NEI','ALL':'All'}[k]
def version(k):return 'Calibrated' if k=='calibrated' else 'Raw'
perf=read('performance')
start('Exploratory supplement',title,'Overall accuracy rose by one correct answer across 300 claims. The model changed 78 labels and lost 16 correct contradictions.')
p('Independent review of the original results prompted this post-protocol question. We compared two stored probability triplets for each of 300 SciFact development claims. The selected papers, sentences, fitted models and confidence rules remained fixed. The calibrated decision remains the registered primary rule.')
fig('01_transitions','Figure S1. Panels group claims by reference label. Each cell counts claims moving from a raw row to a calibrated column. S = support, C = contradiction. Outlines mark previously correct contradictions that were lost. Darker cells indicate larger counts on one common scale.')
sub('Which decisions changed?')
table(['Reference','Kept correct','Lost','Corrected','Wrong switch','Wrong same'],
 [[lab(r['reference'])]+[r[k] for k in ['correct_retained','correct_lost','corrected','wrong_changed','wrong_same']] for r in read('changes')],
 [111,86,58,77,100,92],20,9.3)
p('The classifier corrected 31 errors and lost 30 correct labels. A further 17 errors changed category. Thirty-one contradiction calls became support and 47 signed decisions became NEI. No support decision became contradiction and no NEI decision became signed.')
call('Of the 22 correctly classified contradictions, only six remained correct. Thirteen switched to support and three to NEI. No missed contradiction was recovered.')
note('NEI denotes no signed annotation in SciFact. It is a benchmark state. The separate confidence rule can withhold any state, including NEI. This supplement does not assess scientific truth.')
start('Classification','Probability scores and hard decisions','The same claim can receive a better probability for its true class while another class still wins. Proper scores use probability values. Accuracy depends only on the largest value.')
sub('Confusion counts and class performance')
def classrow(a,b):
    assert a['reference']==b['reference'] and a['rule']==b['rule']
    return [version(a['rule'])+' / '+lab(a['reference'])]+[a[k] for k in labels]+[score(b[k]) for k in ['precision','recall','f1']]
table(['Rule / reference','S','C','NEI','Precision','Recall','F1'],
 [classrow(a,b) for a,b in zip(read('confusion'),read('classes'))],[166,42,43,50,80,72,71],20,9.6)
note('Count columns are predicted labels. Row totals are 124, 64 and 112 for each rule. Precision divides correct predictions by calls of that class. Recall divides by its reference count.')
table(['Rule','Correct','Accuracy','Macro F1','Brier','Log loss'],
 [[version(r['rule']),r['correct'],pct(r['accuracy']),score(r['macro_f1']),score(r['brier']),score(r['logloss'])] for r in perf],
 [108,72,84,88,78,94])
p('Brier is the average sum of three squared probability errors. Log loss averages the negative natural logarithm of the reference probability. Both fell. The gain of 18 correct NEI labels offset 16 fewer correct contradictions and one fewer correct support decision. Equal weighting of the three class F1 scores exposes this imbalance.')
sub('How a sign can reverse')
p('Let G and H be the winning candidate’s stored gate and support logits. Raw probabilities use g = sigmoid(G) and q = sigmoid(H). The fitted maps instead use g = sigmoid(0.7961 G - 0.6312) and q = sigmoid(0.6236 H + 0.4337). The three probabilities are gq, g(1 - q) and 1 - g.')
p('Support outranks contradiction when H reaches zero under the raw rule, but already at -0.696 under calibration. A signed label also needs g times max(q, 1 - q) to reach 1 - g. At an even sign split the required gate logit G rises from 0.693 to 1.664. Both changes can remove a contradiction call.')
note('The boundaries illustrate the accepted mappings, rounded for presentation. All computations use the stored coefficients at full precision. No refitting or threshold search was performed.')
start('Evidence and uncertainty','Fewer signed answers, fewer full matches','A complete return requires the chosen paper, the correct sign and all indices of at least one acceptable rationale within the three selected sentences.')
table(['Rule','Signed','S + set','C + set','Total','Precision','Recall','F1'],
 [[version(r['rule'])]+[r[k] for k in ['signed','joint_support','joint_contradict','joint']]+[score(r[k]) for k in ['joint_precision','joint_recall','joint_f1']] for r in perf],
 [99,55,56,56,53,78,62,65],21)
p('The denominator for precision fell from 210 to 163 signed returns. Recall uses all 209 annotated claim-paper pairs. Official abstract label-plus-rationale F1 is twice the complete count divided by signed returns plus 209. Both rules agree with the pinned AllenAI scorer.')
p('With at most one signed return per claim, complete success among 188 annotated claims fell from 79 (42.0%) to 67 (35.6%). Strict accuracy credits correct NEI decisions too. Adding 67 versus 85 correct NEI calls brings strict accuracy to 146/300 (48.7%) versus 152/300 (50.7%).')
sub('Paired changes on a 0 to 1 outcome scale')
names=['Official joint F1','Complete rate','Contradiction recall','Macro F1','Label accuracy']
table(['Metric','Raw','Calibrated','Change','95% interval'],
 [[n,score(r['raw']),score(r['calibrated']),delta(r['difference']),delta(r['lower'])+' to '+delta(r['upper'])] for n,r in zip(names,read('paired_intervals'))],
 [136,65,86,82,155],21,9.6)
p('Changes subtract raw from calibrated within each of the same 2,000 draws of 247 related-claim groups. We recomputed ratios from counts in each draw. All five contrasts were defined in every draw. The percentile interval for joint F1 includes zero. The complete-rate difference uses a common eligible denominator and its interval excludes zero.')
p('These intervals are exploratory, conditional on fitted systems and existing judgments, without multiplicity correction. They cannot establish superiority or a general failure of recalibration.')
note('In the registered pipeline, 106 of 121 failures (87.6%) followed retrieval of at least one annotated paper. At depth five, fusion improved recall over BM25 for 11 claims, tied for 174 and reduced it for three. The registered difference of +3.30 percentage points retains its interval of -0.43 to +7.20.')
start('Selective prediction','Who remained after abstention?','At nominal half coverage the model retained 163 of 300 claims and labeled 117 correctly. Its 71.8% accuracy concealed a large difference between reference classes.')
def selrow(r):
    return [r['nominal']+'%',lab(r['reference']),r['eligible'],r['accepted'],r['withheld'],pct(r['coverage']),r['correct'],pct(r['recall_accepted']),pct(r['correct_per_eligible']),r['joint'] or '–']
table(['Target','Reference','N','Kept','Held','Cover','Right','R kept','R all','Joint'],
 [selrow(r) for r in read('selective_by_class')],[48,87,35,42,39,58,44,62,60,49],19,8.9)
note('N is the full reference-class count. Held means withheld. Cover is kept / N. R kept divides correct labels by accepted claims in that class. R all divides by N. Joint counts correct complete returns. NEI has no eligible rationale.')
call('The nominal 50% rule accepted 25 of 64 contradictions. It called 14 support, 10 NEI and only one contradiction. Conditional recall was 4.0%. The rule recovered just 1.6% of the original contradiction class.')
p('Among the same 163 retained claims, 68 of 74 NEI and 48 of 64 support claims were correct. These classes were more often retained and dominated correct answers. The 163 retained decisions are a different set from the 163 signed returns at full coverage.')
p('The calibrated confidence thresholds were 0.57013, 0.49468, 0.44292 and zero. They were fixed on training predictions. Actual class coverage differs from the nominal targets. No threshold here is recommended for deployment.')
note('Scope and credit. SciFact, Wadden et al. (2020), Allen Institute for AI. See the main report and docs/Sources.md for references and licenses. The exploratory tables, code, independent R checks and scoring comparison accompany this supplement.')
done()
assert num==len(sections)
pdf.save()
web.append('</main></body></html>')
(out/'Recalibration.html').write_text(''.join(web),encoding='utf8')
