"""Scientific report for the pinned release. Narrative is specific to this analysis."""
from pathlib import Path
import csv,base64,html,json
from PIL import Image
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase.pdfmetrics import stringWidth
def read(n):return list(csv.DictReader(open('results/'+n+'.csv',encoding='utf8')))

E=html.escape
out=Path('report')
title='Retrieving and verifying scientific evidence'
pdf=Canvas(str(out/'Study.pdf'),pagesize=(612,792),pageCompression=1,invariant=1)
pdf.setTitle(title)
pdf.setAuthor('Research Portfolio | Study 07')
pdf.setSubject('Retrieval, rationale recovery and error attribution on SciFact')
navy='#162E42';deep='#006760';slate='#43596B';light='#E6F4F1';rule='#CAD8E0'
sections=['Abstract','Prior evidence','Provenance','Design','Indexing','Retrieval','Robustness','Sentences','Decisions','Classification','Failures','Official scores','Calibration','Abstention','Language','Computation','Limitations','Verification','Conclusions','References']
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
    text(L,22,'STUDY 07      /      SCIFACT                                   SCIENTIFIC NLP',8,slate,'Helvetica-Bold')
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
    text(568,746,'SCIFACT    /    DEVELOPMENT',9,slate,'Helvetica-Bold','right')
    y=723
    h='h1' if num==1 else 'h2'
    web.append(f'<section id="p{num}"><small>07 &nbsp; / &nbsp; '+E(k.upper())+' &nbsp; • &nbsp; SCIFACT</small><'+h+'>'+E(header)+'</'+h+'>')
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
    size,leading=(11,14.5) if num in (8,10,19) else (11.8,16.2)
    para(t,size,leading);web.append('<p>'+E(t)+'</p>')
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
    path=Path('figures/'+k+'.png');im=Image.open(path);height=im.height*w/im.width
    pdf.drawImage(str(path),L+(W-w)/2,y-height,w,height)
    y-=height+3
    para(cap,9.4,12,slate,'Helvetica',11)
    web.append('<figure><img alt="'+E(alt[int(k[:2])-1])+'" src="data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()+'"><figcaption>'+E(cap)+'</figcaption></figure>')

def ref(label,url):
    global y
    assert stringWidth(label,"Helvetica-Bold",10)<W,label
    text(L,y-10,label,10,deep,'Helvetica-Bold')
    pdf.linkURL(url,(L,y-14,L+W,y+2),relative=0,thickness=0)
    y-=17;web.append('<div><a href="'+E(url)+'">'+E(label)+'</a></div>')


def js(n):return json.loads(Path('results',n+'.json').read_text(encoding='utf8'))
def pct(x):return f'{100*float(x):.1f}%'
def delta(x):return f'{100*float(x):+.2f}'
def r3(x):return f'{float(x):.3f}'
def fmt(x):return f'{int(float(x)):,}'
def one(items,**kw):return next(r for r in items if all(str(r[k])==str(v) for k,v in kw.items()))
def ci(k,s='group'):
    r=one(read('intervals'),metric=k,sample=s)
    return delta(r['lo'])+' to '+delta(r['hi'])
def band(k):
    r=one(read('intervals'),metric=k,sample='group')
    return pct(r['lo'])+' to '+pct(r['hi'])
def amount(k):return one(read('intervals'),metric=k,sample='group')['estimate']
def rt(m,k=5,co='all'):return one(read('retrieval'),method=m,k=k,cohort=co)
def sent(m='Logistic',k=3,scope='top5'):return one(read('sentences'),method=m,mode=scope,k=k)
def cm(task='state',name='calibrated'):return one(js('classification'),task=task,name=name)
def dep(s='all'):return one(read('decomposition'),stratum=s)
cl=cm();dc=dep();off=js('official');sel=read('selective');half=sel[0]
rec=rt('R6');b=rt('R2');dense=rt('R5')
alt=[
'Mean recall increases with depth. Fusion leads at five and character search leads at twenty.',
'Complete rationale coverage by budget within annotated papers and within hybrid results.',
'Confusion matrices for claim-only prediction and the calibrated pipeline, with counts and row percentages.',
'First losses from missing papers through polarity mistakes, and claims meeting the combined criterion.',
'Binned assigned and observed frequencies for the winning class and the three individual states.',
'Error at increasing confidence-ranked coverage. Markers indicate the training-derived cutoffs.',
'Failure to meet the combined criterion with and without each of nine linguistic or structural flags.',
'Preprocessing time and batch retrieval cost, with separate axes on logarithmic scales.']
methods={'R0':'Overlap','R1':'Word TF-IDF','R2':'BM25','R2split':'BM25 split','R3':'Character','R4':'LSA','R5':'MiniLM','R6':'Hybrid'}
start('Abstract',title,'Where does a scientific verification pipeline lose the evidence? A paired evaluation of document search, sentence selection and claim decisions on SciFact.')
sub('Question')
p('How often can a system find a relevant paper, recover an acceptable set of sentences and identify the relationship between those sentences and a scientific claim? We distinguish these events because a plausible label can conceal an evidence failure.')
sub('Design')
p('We indexed 5,183 titles and abstracts, used 809 claims for training and assessed 300 labeled development claims. The primary endpoint compared hybrid and BM25 macro recall at five among the 188 claims with annotated evidence. Grouped internal predictions set the probability mappings and confidence cutoffs. Paired intervals resampled related claims together.')
sub('Findings')
p(f'Hybrid recall was {pct(rec["recall"])} versus {pct(b["recall"])} for BM25 and {pct(dense["recall"])} for MiniLM. The difference of {delta(amount("R6_minus_R2"))} percentage points was uncertain (95% interval {ci("R6_minus_R2")}, including zero). At least one annotated paper appeared for {dc["hit"]} claims. A complete rationale appeared for {dc["localized"]}.')
p(f'The fully specified system returned a correct label with a complete rationale for {dc["success"]} of 188 eligible claims. Official abstract label-plus-rationale F1 was {r3(off["abstract_rationalized"]["f1"])}. Across all 300 claims, three-state accuracy was {pct(cl["accuracy"])}. Contradiction recall was only 6 of 64. The nominal half-coverage rule kept {half["n"]} decisions with {pct(half["accuracy"])} accuracy.')
call('Retrieval missed all annotated evidence for 15 claims. Another 106 failed after an annotated paper was available. The largest single loss was a wrong relationship label despite complete evidence.')
note('Study 07  /  Retrospective benchmark analysis  /  Portfolio v1.0. The development labels are public. Neither clinical validity nor performance on hidden test claims was assessed.')
start('Prior evidence','Search is only the first decision','The literature motivates three separate tests of a prediction. Did the system find the paper, locate the necessary passage and interpret the relationship?')
sub('Scientific verification')
p('Wadden and colleagues constructed claims from scientific citation contexts and annotated evidence at the abstract and sentence levels [1–3]. Their VeriSci pipeline reported 46.5 abstract label-plus-rationale F1 on the open hidden-test setting and 72.7 with oracle abstracts [1, Table 4, percentages]. Those figures motivated controlled comparisons here. The splits, learners and decision rules differ.')
p('MultiVerS uses broader document context and weak supervision [4]. In SciFact-Open, the authors reported MultiVerS abstract label F1 of 72.5 on the original setting and 52.4 in the open setting [5, Table 5]. The latter task changes the search space and does not require rationales. Neither number is a target for this development analysis.')
sub('Lexical and semantic evidence')
p('Term weighting and BM25 provide interpretable baselines [6,7]. Sentence-BERT and dense passage retrieval motivate comparing texts via independent vectors [8,9]. Here, a compact general encoder stands in for semantic retrieval [10]. Rank fusion avoids treating lexical and dense scores as commensurate [11].')
sub('Meaning, confidence and judgment gaps')
p('General inference corpora distinguish entailment, contradiction and neutrality [12]. SciBERT illustrates the value of scientific pretraining [13]. Retrieval-augmented systems make evidence availability consequential [14]. This study uses discriminative readers and generates no biomedical answers.')
p('Calibration and selective classification address different aspects of confidence [15,16]. Incomplete judgments can also distort system comparisons [17]. A model may be confident about the benchmark while failing to retrieve the annotated reason.')
note('Prior results were known before fitting. This study makes no claim of algorithmic novelty. Bracketed references link to the sources on the final page.')
start('Provenance','What is annotated?','The unit of reference is a claim paired with an abstract. Each signed pair can have several acceptable evidence sets.')
table(['Source unit','Training','Development','Hidden test'],[
 ['Claim IDs','809','300','300'],['Support / contradict','332 / 173','124 / 64','Unknown'],['No evidence annotation','304','112','Unknown'],['Distinct cited pairs','919','339','Unavailable'],['Signed pairs','564','209','Unavailable'],['Rationale sets','957','338','Unavailable'],['Sentence memberships','1,025','366','Unavailable']],[196,100,117,111])
p('The official AllenAI release provided 1,409 unique claim IDs and 5,183 unique document IDs with 45,952 sentences. No title, abstract or sentence was empty. Case-folded, whitespace-normalized abstract bodies had no exact duplicates. Near-duplicate papers were not adjudicated.')
p('The archive digest, all 24 member records and the upstream Git object identifiers are preserved. The reader checked the archive before copying the four main files. Supplementary folds were excluded. The 300 test claims lack reference labels and received no predictions.')
sub('An annotation is narrower than a citation')
p('Among 339 distinct development citations, 130 have no signed evidence annotation. Claim 1245 repeats one citation to document 7662395. We preserved the source and counted that link once. Every signed pair is cited. Ten positive claims have several evidence documents. No conflicting signs were observed.')
p('Eighty-five development pairs have alternative rationales. For example, claim 248 and paper 1568684 accept either indices 1 and 3 together or index 4 alone. Indices start at zero. A union of the indices would impose a false requirement.')
note('Claims and annotations are credited to Wadden et al. and AllenAI under CC BY 4.0. The SciFact S2ORC database is available under ODC-By 1.0. Article text remains outside the package. See Sources.md for terms and archive fingerprints.')
start('Design','Dependence crosses the split','The official development partition is an internal benchmark. Many of its underlying publications also occur in training.')
sub('Grouping by shared source material')
p('We linked claims sharing a citation, signed document or highly similar wording. Similarity was cosine at least 0.85 using within-word boundary character 3–5 grams and training IDF. The proxy detected 104 train-development pairs. There were eight excess normalized duplicate claim records overall, including two exact train-development pairs, both labeled NEI.')
p('In total, 181 distinct cited documents and 110 signed documents were shared across training and development. Of 300 final claims, 196 have a connection to training and 112 share a signed paper. No test example entered these groups. A separate test-inclusive duplicate audit was used only to document membership.')
table(['Benchmark subset','Support','Contradict','NEI','Total'],[
 ['Connected to training','77','47','72','196'],['No observed connection','47','17','40','104'],['All development','124','64','112','300']],[185,86,96,74,83])
sub('Internal selection and uncertainty')
p('The exact train-development pairs were IDs 870/871 and 1291/1292. We preserved all partitions. Five stratified training folds kept each of 490 training components together. Fold sizes were 163, 160, 163, 162 and 161. All supervised transformations were trained inside the corresponding fold. Unsupervised indexes used the fixed document corpus.')
p('Each of 2,000 bootstrap draws sampled 247 within-development components with replacement, retaining every member and applying the same weights to both sides of a comparison. The largest component held four claims. Eligible denominators vary across draws. The 95% intervals use percentile endpoints and condition on the fitted system.')
note('The disconnected sensitivity is descriptive. Connectedness uses observable links, which can miss paraphrases, common populations or latent citation families. Only the hybrid versus BM25 recall difference at five was primary.')
start('Indexing','A shared corpus, seven rankers','Each query searches every document. The primary contrast changes the ranking rule while holding corpus, queries, relevance judgments and depth constant.')
sub('Lexical representations')
p('We prefixed the title to each abstract. Unicode normalization, case folding and a scientific token pattern preserve many abbreviations, internal hyphens, percentages, decimals, inequality symbols and directional cues. No stop list removes negation. A sensitivity splits hyphenated tokens.')
p('R0 measures distinct query coverage. R1 uses cosine on word unigrams and bigrams, log-scaled frequencies and smoothed inverse document frequencies. R2 uses BM25 with one contribution per unique query term, k1 = 1.2, b = 0.75 and positive inverse document weight ln((N + 1)/(df + 0.5)). R3 hashes boundary-padded character 3–5 grams into 262,144 unsigned columns before TF-IDF weighting.')
sub('Semantic representations')
p('R4 projects word unigram TF-IDF into 128 normalized dimensions using randomized truncated SVD. R5 independently encodes each input with the frozen all-MiniLM-L6-v2 encoder, pools token states over the attention mask and normalizes to a 384-dimensional unit vector. Search is exact by dot product.')
p('The encoder retained up to 256 tokens, including special tokens. That limit cut 3,681 of 5,183 paper inputs and none of the 1,109 labeled claims. Lexical indexes used complete text. The comparison incorporates this practical asymmetry.')
sub('Fusion and outcomes')
p('R6 sums 1/(60 + rank) across full BM25 and MiniLM lists. Higher scores win, with smaller numeric IDs first on ties. The primary outcome averages each positive claim’s recovered fraction. A hit needs one annotated paper. Full recovery needs every annotated paper. MRR uses the first hit, MAP rewards all relevant ranks and binary nDCG discounts later gains.')
note('The encoder card lists S2ORC training pairs. We found no explicit SciFact supervision in that list. Unrecorded exposure is possible. No development judgments were used for selecting an encoder or tuning fusion.')
start('Document retrieval','Depth changes the ranking','At the prespecified depth, hybrid search has the highest mean recall. Character matching leads at twenty. The first-ranked document favors BM25 among the seven main methods.')
fig('01_recall','Figure 1. Macro recall on the same 188 evidence-positive claims at five discrete cutoffs. The vertical line marks the registered depth. The split-token sensitivity is reported separately.')
table(['Method','At 1','At 3','At 5','At 10','At 20','MRR','MAP'],[[name]+[pct(rt(k,j)['recall']) for j in [1,3,5,10,20]]+[r3(rt(k)[x]) for x in ['mrr','map']] for k,name in methods.items() if k!='R2split'],[113,59,59,59,59,59,58,58],19,9.25)
p('At depth five, 173 hybrid hits translate to a 92.0% hit rate but 89.6% mean recall because recovery can be partial. At depth twenty, character search reaches 96.3% mean recall, narrowly ahead of fusion at 95.8%.')
p('The 112 claims with no signed document have no recall denominator. They remain in the final decision and official precision calculations. Unjudged papers receive no gain even if scientifically related.')
start('Robustness','Most queries tie at five','Hybrid search improves the recovered fraction for 11 claims relative to BM25, leaves 174 unchanged and reduces it for three. The size and precision of the average difference both matter.')
table(['Paired contrast at five','Difference (pp)','95% interval (pp)'],[
 ['Hybrid minus BM25, grouped',delta(amount('R6_minus_R2')),ci('R6_minus_R2')],
 ['Hybrid minus MiniLM, grouped',delta(amount('R6_minus_R5')),ci('R6_minus_R5')],
 ['Hybrid minus BM25, claim draws',delta(amount('R6_minus_R2')),ci('R6_minus_R2','claim')]],[235,122,167])
p('The grouped comparison is primary. Individual claim resampling ignores links. Relative to MiniLM, hybrid search improves 14 claims and loses ground on nine. Comparisons beyond the primary one are descriptive and have no multiplicity adjustment.')
sub('Finding one paper versus all papers')
table(['Method at five','Any hit','All found','nDCG','Linked recall','Disjoint recall'],[[methods[k],pct(rt(k)['hit']),pct(rt(k)['all_found']),r3(rt(k)['ndcg']),pct(rt(k,5,'linked')['recall']),pct(rt(k,5,'disjoint')['recall'])] for k in ['R1','R2','R2split','R3','R5','R6']],[114,68,74,62,99,107])
p('Fusion finds some evidence for 173 of 188 claims and all annotated papers for 164. The connected stratum contains 124 positives and the disconnected stratum 64. Different claim mix and reference multiplicity can change these averages. Search has no supervised access to the citation links.')
p('Splitting hyphenated tokens changes BM25 recall at five from 86.3% to 85.7%, despite improving first rank and depth twenty. We retained the frozen tokenizer and candidate list. The observed performance does not justify retuning either on these claims.')
note('pp denotes percentage points. Intervals reflect query groups under fixed search rules. External transport is unmeasured.')


start('Sentence recovery','A paper can contain several answers','A claim receives complete-set credit when at least one annotated paper contains every sentence of one valid alternative within the chosen budget.')
fig('02_selection','Figure 2. Coverage over all 188 eligible claims. The right panel retains retrieval misses as failures. The left panel deliberately supplies the annotated documents.')
table(['Three sentences','Gold docs','Top five','P','R','F1','Multi / 10'],[[m,pct(sent(m,3,'oracle')['rate']),pct(sent(m)['rate'])]+[r3(sent(m)[k]) for k in ['precision','recall','f1']]+[sent(m)['multi']] for m in ['Overlap','TFIDF','BM25','MiniLM','Logistic']],[119,80,73,56,56,56,84],19)
p(f'The logistic selector recovered a complete set for {sent()["claims_complete"]} claims in the hybrid results, including {sent()["single"]} of 178 with a singleton option. Among {sent()["observed_gold"]} retrieved reference papers, the first eligible sentence averaged rank {float(sent()["mean_first"]):.2f}. Conditional ranks cannot capture missed papers.')
note('Gold docs and Top five give complete-claim rates. Precision, recall and F1 pool individual member indices across returned papers for positive claims. The multi column counts claims requiring at least two sentences. Full-set official credit is assessed separately.')
start('Decision models','How the system chooses one paper','Which paper should supply the answer, and what relationship should the reader assign? The pipeline fits these two decisions separately.')
sub('Separate targets')
p('The sentence classifier distinguishes 1,025 annotated memberships from the remaining sentences of 564 training evidence pairs. It uses overlap, scores, within-paper ranks, position and scientific language features. At evaluation it selects the highest three in each candidate, breaking ties by smaller sentence index.')
p('The citation model learns from 564 annotated and 355 unmarked cited pairs. It combines title overlap, whole-document scores and unsupervised sentence summaries. The text features never include citation flags. The highest citation logit wins among the five hybrid papers, with retrieval order breaking ties. Unjudged retrieved papers are never manufactured into training negatives.')
p('The sign reader learns from the shortest complete alternative per signed training pair, ties by source order. It combines word and phrase coverage, acronyms, numeric overlap, negation, direction and four sentence similarities. A linear SVM provides a secondary comparison. At deployment the logistic reader uses the selected passages.')
sub('From five papers to three probabilities')
p('Using grouped out-of-fold base logits, a logistic map estimates evidence presence g from the winning citation logit. A second map estimates conditional support q on annotated training claims, including those where retrieval missed the reference paper. The three probabilities are gq for support, g(1 - q) for contradiction and 1 - g for NEI. The largest probability wins.')
p('An NEI decision emits no evidence. Otherwise the output is one paper with the chosen sign and sentences. This cap preserves interpretability but can miss additional evidence. We retain all candidate signs, including disagreements. No development judgment selects among them.')
note('Regularized logistic models use C = 0.08 on standardized pair features and C = 2 for claim-only TF-IDF. The SVM uses C = 0.025. Probability maps use C = 1. Full specifications and feature order are in Model_cards.md.')
start('Classification','Which answer did the model give?','A supplied-evidence sign, a citation annotation and a whole-claim state have separate reference populations. Comparing them as if they measured the same task would overstate performance.')
fig('03_states','Figure 3. Reference by prediction for 300 development claims. Each cell gives the count and percentage of its row. Contr. denotes contradiction. NEI means no evidence annotation.')
def classrow(name,t,k):
    m=cm(t,k)
    return [name,str(m['n']),pct(m['accuracy']),r3(m['macro'])]+[r3(x) for x in m['f1']]+['–']*(3-len(m['f1']))
table(['Task and model','n','Accuracy','Macro F1','F1 S','F1 C','F1 NEI'],[classrow(n,t,k) for n,t,k in [
 ('Gold sign / majority','polarity','majority'),('Gold sign / claim only','polarity','claim'),('Gold sign / logistic','polarity','logistic'),('Gold sign / SVM','polarity','svm'),('Selected sign / logistic','polarity','selected'),
 ('State / majority','state','majority'),('State / claim only','state','claim'),('State / raw product','state','raw'),('State / calibrated','state','calibrated')]],[166,39,71,73,55,55,65],18,9.1)
p(f'The citation gate classified {pct(cm("citation","logistic")["accuracy"])} of 339 cited pairs correctly (macro F1 {r3(cm("citation","logistic")["macro"])}). Its majority reference attained {pct(cm("citation","majority")["accuracy"])}. This restricted check cannot estimate how often arbitrary unmarked papers are relevant.')
note('S = support, C = contradiction. Sign rows use 209 annotated pairs. Selected sign still supplies the documents. All state rows use 300 claims. Accuracy equals micro F1 for these single-label tasks.')
start('Error decomposition','Where the evidence was lost','Of 121 complete-verification failures, 106 (87.6%) occurred after at least one annotated paper was retrieved. Each claim is counted at the first unmet condition.')
fig('04_losses','Figure 4. First outcome under the full-coverage rule. A candidate-choice loss means a complete set existed in the five, but the chosen paper and indices did not provide it.')
table(['Controlled opportunity','Matches / 188','Rate','95% interval'],[[name,dc[k],pct(amount(k)),band(k)] for name,k in [
 ('A   Supplied papers and sets','A'),('B   Supplied papers, selected text','B'),('C   Retrieved papers, supplied sets','C'),('D   Retrieved papers and selected text','D'),('Final   One calibrated decision','success')]],[225,92,73,134],20)
p(f'Under A–D, any qualifying paper with a correct forced sign suffices. D minus A was {delta(amount("D_minus_A"))} points ({ci("D_minus_A")}). The final rule also selects one candidate and recalibrates its sign. It can correct or reverse a forced decision.')
note('A and C use reference knowledge. They describe conditional opportunities. They are neither deployable systems nor mathematical ceilings on an adaptive classifier. The plotted losses use the final rule.')
start('Official scores','Grounding requires the right reason','Official SciFact criteria pool signed outputs and reference counts. Our claim-level success indicator asks whether the single emitted paper earns the joint credit.')
table(['Criterion','Credit','Returned','Gold','P','R','F1'],[[lab]+[str(off[k][f]) for f in ['correct','predicted','reference']]+[r3(off[k][f]) for f in ['precision','recall','f1']] for k,lab in [('abstract_label','Paper + sign'),('abstract_rationalized','Paper + sign + set'),('sentence_selection','Sentence selection'),('sentence_label','Sentence + sign')]],[156,59,76,57,55,55,66])
sub('Which denominator applies?')
p(f'The 188 positive claims have 209 signed papers. They contain 338 valid alternatives and 366 sentence memberships. Among 300 decisions, the system returned {off["abstract_label"]["predicted"]} signed papers. In official precision, signed returns on claims without annotations still enter the denominator. A correct NEI adds no official recall credit.')
p('Paper label credit requires the correct document and sign. The joint criterion adds a complete alternative within the first three returned indices. A sentence earns selection credit only when the entire set containing it was recovered. Signed sentence credit also requires the correct relationship. We reproduced all four rows with the AllenAI scorer [3].')
sub('From classification to grounded success')
p(f'Among positive claims, {dc["correct"]} final labels matched, {dc["emitted_correct_doc"]} also used a correct paper and {dc["success"]} satisfied the full criterion. Across all claims, accuracy was {pct(dc["accuracy"])} (95% interval {band("accuracy")}). Requiring joint success for positives and a correct NEI otherwise reduced this to {pct(dc["grounded"])} ({band("strict")}).')
p('Three-state accuracy exceeded the claim-only reference by 14.33 percentage points (paired interval +7.95 to +20.90). When the correct documents and rationales were supplied, pair-level logistic sign accuracy was 68.4% (60.8% to 75.4%), close to the 66.0% majority reference.')
call(f'Official joint abstract F1 was {r3(off["abstract_rationalized"]["f1"])}. The paired component bootstrap interval was {band("official_joint_f1")}, expressed on a percentage scale.')
note('A signed output on an unmarked paper fails this benchmark even if the paper may contain useful evidence. No independent review established irrelevance.')
start('Confidence','How well do probabilities match outcomes?','Calibration used training claims only. It can adjust the frequency of assigned labels, but it cannot recover an omitted paper or restore missing sentences.')
fig('05_reliability','Figure 5. Nonempty probability bins of width 0.1. The dotted line indicates equality. Marker area increases with the number of claims. Thinly populated bins are unstable.')
def cal(m,t='maximum'):return one(read('calibration'),model=m,target=t)
table(['Version','Log loss','Brier','Top ECE','S ECE','C ECE','NEI ECE'],[[name]+[r3(cal(k)[j]) for j in ['logloss','brier','ece']]+[r3(cal(k,t)['ece']) for t in cl['classes']] for name,k in [('Raw product','raw'),('Calibrated','p')]],[119,71,62,72,65,65,70],21)
p('Log loss penalizes confident mistakes. Brier sums the three squared probability errors per claim and then averages, with range 0 to 2. Expected calibration error (ECE) averages absolute within-bin gaps weighted by bin mass. Top ECE uses the winning probability and decision correctness.')
p('The calibrated product reduced Brier score and log loss. All three class-specific ECE values fell, yet maximum-probability ECE rose. Overall accuracy increased by just one decision. Calibration changed the preferred state and reduced correct contradiction decisions from 22 to 6.')
note('S and C denote support and contradiction. Individual class curves use one-versus-rest outcomes. ECE depends on the binning rule and sample size. Lower values are preferred for all table metrics.')
start('Abstention','Which claims would be withheld?','The maximum state probability ranks claims for review. Coverage targets came from training predictions. Their realized development coverage can differ.')
fig('06_risk','Figure 6. Cumulative label error as lower-confidence claims are admitted. Small retained samples at the left can be volatile. Markers show the four frozen calibrated rules.')
table(['Target','Kept','Coverage','Accuracy','Strict','Withheld S / C / NEI'],[[a['target']+'%',a['n'],pct(a['coverage']),pct(a['accuracy']),pct(a['grounded']),' / '.join(a['withheld_'+k] for k in cl['classes'])] for a in sel],[69,53,82,78,70,172],19)
p(f'At nominal 50% coverage, {half["positive"]} accepted claims had annotated evidence. Of these, {half["miss"]} had no annotated paper in the five and {half["wrong_after_miss"]} of those had an incorrect label. Only {half["joint"]} accepted positive claims met the full criterion. The rule withheld {half["withheld"]} predictions. Withholding is distinct from assigning NEI.')
p(f'Area under the risk-coverage curve was {r3(cal("raw")["aurc"])} before and {r3(cal("p")["aurc"])} after calibration. This is mean prefix error, with lower claim ID first on a tie. Lower values are preferable.')
note('Strict accuracy also requires a complete correctly signed paper for accepted positive claims. S / C / NEI are the true benchmark classes of withheld claims. No cutoff is endorsed for deployment.')
start('Language audit','Patterns in unsuccessful claims','The flags are reproducible text and annotation properties. They do not diagnose the scientific cause of an error.')
fig('07_flags','Figure 7. Fraction without a complete correctly signed return among 188 positives. Each row compares a flag with its complement. Counts give the flagged denominator. Groups overlap.')
p('Negation and direction use fixed English cue lists. Numbers are digit-leading tokens. Acronyms use an uppercase pattern. Multiple-sentence necessity requires every alternative in every annotated document to have length above one. These rules can miss scope, units, synonyms and domain abbreviations.')
p('Disjoint numbers require nonempty numeric sets with no common value. Opposing cues require opposite directional indicators. High overlap covers at least 65% of unique claim tokens. These three properties depend on selected text, so they can be consequences of retrieval. The contradiction subset also conditions on the reference sign.')
p('Only 2 of 12 high-overlap contradictions achieved joint success, with eight first losses at polarity. Of 17 numeric claims, two succeeded. These small overlapping groups warrant caution.')
note('The explorer exposes every development ID, including successes. No human-adjudicated mechanism, patient subgroup effect, formal hypothesis test or entity-level contradiction is inferred from these flags.')
start('Computation','Cost depends on what is cached','All inference ran locally on a Windows CPU. We used one numerical-library thread and up to two ONNX inference threads. The timings are observations from one workstation.')
fig('08_compute','Figure 8. Log scales. *For MiniLM the left panel gives document encoding only. Hybrid preparation loads two saved rank arrays. Search at right includes sorting but excludes query encoding, file export and upstream component work.')
enc=js('embeddings');fc=js('feature_cost');cost=js('model_cost')[-1]
table(['MiniLM inputs','Count','Truncated','Wall (s)','CPU (s)','Vectors (MiB)'],[[r['type'].capitalize(),fmt(r['n']),fmt(r['truncated']),f'{r["seconds"]:.1f}',f'{r["cpu"]:.1f}',f'{r["bytes"]/2**20:.1f}'] for r in enc],[130,65,79,76,75,99],19)
p(f'Length-sorted batches of up to 24 produced private memory-mapped vectors. The graph occupied 90.4 MB. Text features for {fmt(fc["pairs"])} ordinary and diagnostic pairs took {fc["seconds"]:.1f} seconds. The final batch of {fmt(cost["scored_pairs"])} pairs took {cost["batch_s"]:.2f} seconds after feature construction, excluding reference-sign diagnostics.')
note('Each retrieval batch covered 1,109 queries. Sparse preparation includes query transformation. Lexical work overlapped embedding. Timings exclude shared setup and vary with contention. RSS samples and matrix sizes in the exported tables are different measures of memory use.')


start('Limitations','What transfers beyond SciFact?','The analysis measures agreement with recorded evidence in a closed collection. An external scientific review requires a wider search, source appraisal and human interpretation.')
sub('Judgment coverage')
p('Citations were part of the process that produced each claim. Annotation density is consequently uneven. A cited abstract without marked evidence provides a defined training example for the gate. A random other paper generally has no comparable assessment. Optimizing for a recorded citation can miss a useful alternative source [5,17].')
p('An NEI reference indicates absence of recorded support or contradiction here. It does not demonstrate that the question is unanswered in the literature. The evaluation cannot establish treatment effects, medical recommendations or the credibility of the source publications.')
sub('Transport, supervision and dependence')
p('The public development partition has been used by the research community. Related claims and overlapping documents limit independence even with grouped training folds. The disconnected analysis changes the mix of claims. Neither a held subject population nor an external benchmark was sampled.')
p('MiniLM may have encountered overlapping scientific sources. It is a general similarity encoder with truncated inputs. The supervised reader has no explicit entity alignment, factual knowledge engine, statistical appraisal or cross-sentence entailment training. Strong search scores do not resolve sign ambiguity.')
sub('Limits of the estimates')
p('Component bootstraps hold parameters, calibration, retrieval corpus and reference annotations fixed. They do not include refitting uncertainty or missing judgments. Few claims require multiple sentences. Calibration bins and flag strata can be sparse. Interpret the secondary comparisons as descriptive.')
note('This analysis used no hidden evaluation, external validation or additional human adjudication. No clinical endorsement is implied. Exposure to prior scores was documented before comparative fitting.')
start('Reproducibility','How to inspect a result','A reviewer can trace an aggregate score to a claim, its ranked papers and its alternative evidence sets using numeric records alone.')
sub('Source and relationship checks')
p('SQLite keys link claims to distinct cited documents, documents to zero-based sentence rows and each rationale to its own membership rows. Separate design, ranking, prediction and performance tables preserve the analysis stages. The raw archive reader checked paper titles, all sentence bodies, all labeled citation links and every evidence index against the relational copy.')
p('An independent term-counter implementation rebuilt word TF-IDF and BM25 on the entire corpus for development IDs 1, 268, 552, 830 and 1163, selected by a fixed stride through sorted IDs. All top twenty lists and annotated ranks agreed. The largest absolute score difference was below 0.000000000001.')
sub('Audit without a model download')
p('Run verify.py in a clean extract with NumPy. It checks release fingerprints and the separately identified exploratory calculations. The original full audit of ranks, fusion, scoring and paired distributions remains available with --full. Upstream scoring also ran on locally formatted predictions.')
p('For a fresh build, obtain the pinned data and model separately, then follow Reproduce.md. The corpus, private SQLite database, model files and machine-specific logs are intentionally absent. The source ledger and model card describe what to acquire.')
sub('Authorship and responsibility')
p('The owner directed the study and retains responsibility for interpretation and release. Codex assisted with implementation, computation and validation. ChatGPT assisted with planning and independently reconstructed numerical results from exported evidence. It did not regenerate embeddings or refit models from source texts. This was neither external peer review nor prospective or clinical validation.')
note('The full-rank files, per-claim metrics and complete alternatives allow inspection of both successes and failures. Source-level checks require the separately obtained archive.')
start('Interpretation','What search can and cannot deliver','The benchmark separates a useful document ranking from a defensible claim-level answer. Those capabilities require different evidence.')
sub('Small gains in retrieval')
p('Fusion improved recall at five by 3.30 percentage points over BM25. Its paired 95% interval includes zero. The smaller 2.79-point advantage over MiniLM is also uncertain. The data support keeping strong lexical comparators rather than declaring a general winner.')
sub('Large losses after retrieval')
p('Among 188 evidence-positive claims, 153 had a complete rationale available in the five candidates. Only 67 met the final combined criterion. After those 153 opportunities, 24 were lost to candidate choice, 28 to an NEI decision and 34 to sign error. Finding a paper therefore leaves substantial uncertainty about the answer.')
p('Among the 64 positives without a training link, 26 achieved joint success (40.6%), compared with 41 of 124 connected positives (33.1%). Three-state accuracy was 57.7% versus 59.2%. The subgroup contrast does not isolate the effect of repeated papers.')
sub('A trade-off hidden by overall accuracy')
p('Calibration slightly increased accuracy and improved log loss, yet contradiction recall fell from 22 of 64 to 6 of 64. Macro F1 fell from 0.549 to 0.487. The half-coverage rule retained 163 claims and improved observed accuracy, while withholding 39 of 64 contradictions. Reduced risk came with a change in who was answered.')
sub('Using the evidence atlas')
p('Select a claim and compare the ranked references. Check whether the chosen document was annotated, whether one complete set was present, and whether the final sign agreed. Switch the confidence rule to see which answers would be withheld. The rankings and probabilities are precomputed.')
call('The defensible unit of review is the claim together with its source, its selected passage and the uncertainty surrounding the decision. Inspect the paper before relying on an answer.')
note('The separate exploratory supplement examines the probability and decision tradeoff identified after review. It retains the registered calibrated rule. No output was submitted to an external benchmark service.')
start('References','Scientific and technical sources','Numbers in the text correspond to the linked publications and versioned technical records below. The report itself can be read without an internet connection.')
for j,(label,url) in enumerate(json.loads(Path('docs/References.json').read_text(encoding='utf8')),1):
    if j in [1,6,12,15]:sub({1:'Benchmark and scientific verification',6:'Retrieval and representations',12:'Language understanding and evidence use',15:'Reliability and incomplete judgments'}[j])
    ref(f'[{j}]  '+label,url)
note('Attribution and licensing details are in docs/Sources.md. Numeric outputs, version information, the frozen plan, model cards and verification scripts accompany this edition.')
done()
assert num==len(sections)
pdf.save()
web.append('</main></body></html>')
(out/'Study.html').write_text(''.join(web),encoding='utf8')

