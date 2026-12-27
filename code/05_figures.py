"""All graphics drawn from exported aggregate tables."""
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter,MaxNLocator
from matplotlib.colors import LinearSegmentedColormap
import numpy as np,pandas as pd,json
from pathlib import Path
P=Path("results")
def read(k):return pd.read_csv(P/(k+'.csv'))
def obj(k):return json.loads((P/(k+'.json')).read_text())
ink='#142f43';teal='#00756f';red='#aa4426';blue='#31659a';gray='#597181';gold='#956702';violet='#674f88'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'text.color':ink,
 'axes.edgecolor':'#9cb2bd','axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'axes.titleweight':'bold','axes.titlesize':12,'legend.frameon':False,
 'axes.axisbelow':True,'grid.color':'#d9e3e6','grid.linewidth':.8})
def save(name):
    plt.savefig('figures/'+name+'.png',dpi=190,bbox_inches='tight',pad_inches=.14,facecolor='white',metadata={'Software':'Study 07'})
    plt.close()
def rate(ax,which='y'):
    ax.grid(axis=which)
    (ax.yaxis if which=='y' else ax.xaxis).set_major_formatter(PercentFormatter(1,decimals=0))
rt=read('retrieval').query("cohort=='all'")
methods=['R0','R1','R2','R3','R4','R5','R6']
nms=['Overlap','Word TF-IDF','BM25','Character','LSA','MiniLM','Hybrid']
cols=[gray,blue,red,gold,violet,'#283c66',teal]
fig,ax=plt.subplots(figsize=(9.6,4))
for k,c,name,s in zip(methods,cols,nms,['v','s','o','^','X','D','P']):
    a=rt[rt.method==k]
    ax.plot(range(5),a.recall,label=name,marker=s,markersize=6,color=c,lw=2.6 if k in ['R2','R6'] else 1.6,ls='--' if k in ['R0','R3','R5'] else '-')
ax.set_xticks(range(5),['1','3','5','10','20']);ax.set(xlabel='Documents returned per claim',ylabel='Mean recall',ylim=(0,1.02));rate(ax)
ax.legend(loc='center left',bbox_to_anchor=(1,.5));ax.axvline(2,color='#98b5b8',lw=1,zorder=0)
save('01_recall')
fig,axes=plt.subplots(1,2,figsize=(10,3.7),sharey=True)
data=read('sentences')
for ax,mod,label in zip(axes,['oracle','top5'],['Given annotated documents','Hybrid top five']):
    for m,c,marker in zip(['Overlap','TFIDF','BM25','MiniLM','Logistic'],[gray,blue,red,violet,teal],['v','s','o','D','P']):
        q=data[(data.method==m)&(data['mode']==mod)]
        ax.plot(q.k,q.rate,label=m,color=c,marker=marker,lw=2,ls='--' if m in ['Overlap','MiniLM'] else '-')
    ax.set(title=label,xticks=[1,2,3],xlabel='Sentence budget per paper',ylim=(0,1.02))
    rate(ax)
axes[0].set_ylabel('Claims with a full set')
fig.legend(*axes[0].get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.5,-.18),ncol=5)
save('02_selection')
fig,axes=plt.subplots(1,2,figsize=(9.6,3.3))
for ax,key in zip(axes,['claim','calibrated']):
    mm=next(r for r in obj('classification') if r['name']==key and r['task']=='state')
    m=np.array(mm['matrix']);p=m/m.sum(axis=1,keepdims=True)
    ax.imshow(p,cmap=LinearSegmentedColormap.from_list('shade',['#f2f7f7','#00635e']),vmin=0,vmax=1)
    for (i,j),x in np.ndenumerate(m):
        ax.text(j,i,f'{x}\n{p[i,j]:.0%}',ha='center',va='center',color='white' if p[i,j]>.62 else ink,weight='bold')
    for axis in [ax.xaxis,ax.yaxis]:axis.set_ticks(range(3),['Support','Contr.','NEI'])
    ax.set(title='Claim alone' if key=='claim' else 'Calibrated pipeline',xlabel='Predicted state',ylabel='Reference')
fig.subplots_adjust(wspace=.45)
save('03_states')
fig,ax=plt.subplots(figsize=(9.6,3.75))
d=read('decomposition').iloc[0]
names=['Retrieval miss','Incomplete rationale','Candidate choice','NEI on evidence','Wrong polarity','Joint success']
a=d[['retrieval','selection','candidate','NEI','polarity','success']].to_numpy(float)
ax.barh(range(len(a)),a,color=[red,red,red,red,red,teal],height=.64)
ax.set_yticks(range(len(a)),names);ax.invert_yaxis()
ax.set(xlim=(0,max(a)*1.28),xlabel='Evidence-positive claims');ax.xaxis.set_major_locator(MaxNLocator(integer=True,nbins=6));ax.grid(axis='x')
for j,x in enumerate(a):ax.text(x+max(a)*.02,j,f'{int(x)}  ({x/188:.1%})',va='center',weight='bold')
save('04_losses')
fig,axes=plt.subplots(1,2,figsize=(9.6,3.6),sharey=True)
reli=read('reliability')
for ax,names,colors,title in zip(axes,[['raw','p'],['SUPPORT','CONTRADICT','NEI']],[[gray,teal],[blue,red,teal]],['Maximum probability','Class probabilities after calibration']):
    ax.plot([0,1],[0,1],color='#7c9299',linestyle=':')
    for i,(name,col) in enumerate(zip(names,colors)):
        q=reli[(reli.target=='maximum')&(reli.model==name)] if name in ['raw','p'] else reli[(reli.target==name)&(reli.model=='p')]
        ax.plot(q.predicted,q.observed,color=col,lw=1.2,label={'raw':'Raw','p':'Calibrated'}.get(name,name.title() if name!='NEI' else name))
        ax.scatter(q.predicted,q.observed,color=col,s=12+q.n*.55,marker=['o','s','^'][i])
    ax.set(title=title,xlim=(-.025,1.03),ylim=(-.035,1.04),xlabel='Mean assigned probability')
    ax.legend(loc='upper left',fontsize=9)
    rate(ax);rate(ax,'x')
axes[0].set_ylabel('Observed frequency')
save('05_reliability')
fig,ax=plt.subplots(figsize=(9.6,3.45))
risk=read('risk')
for m,c,name in zip(['raw','p'],[gray,teal],['Raw','Calibrated']):
    q=risk[risk.model==m];ax.plot(q.coverage,q.risk,label=name,color=c,linewidth=1.8)
se=read('selective')
ax.scatter(se.coverage,1-se.accuracy,color=red,s=42,zorder=4,label='Training cutoffs')
ax.set(xlim=(0,1.015),ylim=(0,1.02),xlabel='Fraction retained',ylabel='Error among retained claims');rate(ax);rate(ax,'x');ax.legend(ncol=3,loc='upper center')
save('06_risk')
fig,ax=plt.subplots(figsize=(9.6,4.4))
tax=read('taxonomy');nam=['Negation','Direction','Numeric token','Acronym','Disjoint numbers','Opposing cues','High overlap','High overlap + contradiction','Multiple sentences required']
for j,(v,c,s) in enumerate([(1,red,'o'),(0,blue,'D')]):
    q=tax[tax.value==v]
    x=1-q.success/q.n;y=np.arange(len(x))+(j-.5)*.21
    ax.scatter(x,y,color=c,label='Flag present' if v else 'Flag absent',s=48,marker=s)
    if j==0:
        for i,(a,n) in enumerate(zip(x,q.n)):ax.text(1.05,i,f'{n} flagged',va='center',fontsize=9)
ax.set_yticks(range(len(nam)),nam);ax.invert_yaxis()
ax.set(xlim=(-.02,1.02),xlabel='Fraction without joint success');rate(ax,'x')
ax.legend(loc='lower center',bbox_to_anchor=(.5,1),ncol=2)
save('07_flags')
fig,axes=plt.subplots(1,2,figsize=(9.6,3.65),sharey=True)
rc={a['id']:a for a in obj('retrieval_cost')};ec=obj('embeddings')
for ax,vals,title in zip(axes,[[rc[k]['prep_s'] if k!='R5' else ec[1]['seconds'] for k in methods],
                              [rc[k]['batch_ms_per_query'] for k in methods]],['Index + query preparation (s)*','Batch search per query (ms)']):
    y=np.arange(len(methods));ax.barh(y,vals,color=cols,height=.59)
    ax.set_yticks(y,nms);ax.set_xscale('log');ax.grid(axis='x');ax.set_title(title)
    ax.set_xlim(min(vals)*.4,max(vals)*10)
    for i,v in enumerate(vals):ax.text(v*1.1,i,f'{v:.3g}',va='center',fontsize=9.5)
axes[0].invert_yaxis()
save('08_compute')
print('Eight article figures written')

