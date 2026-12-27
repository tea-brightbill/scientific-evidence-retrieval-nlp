"""One common count scale. Outlines mark losses of correct contradictions."""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
rows=list(csv.DictReader(open('exploratory/transitions.csv',encoding='utf8')))
L=['SUPPORT','CONTRADICT','NEI']
ink='#122f43';teal='#006760';rust='#a13912'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':ink,'axes.labelcolor':ink,
                     'xtick.color':ink,'ytick.color':ink})
fig,axes=plt.subplots(1,3,figsize=(10.6,3.45))
cmap=LinearSegmentedColormap.from_list('counts',['#f3f6f6','#9acfca','#006760'])
for k,(ax,cl) in enumerate(zip(axes,L)):
    m=np.array([[int(r[c]) for c in L] for r in rows if r['reference']==cl])
    im=ax.imshow(m,cmap=cmap,vmin=0,vmax=72,aspect='equal')
    ax.set_xticks(range(3),['S','C','NEI'])
    ax.set_yticks(range(3),['S','C','NEI'])
    ax.set_title(['Support','Contradiction','NEI'][k]+f'   /   {m.sum()}',fontsize=12.5,color=ink,pad=10,fontweight='bold')
    ax.set_xlabel('Calibrated decision',fontsize=10.5,labelpad=6)
    if not k:ax.set_ylabel('Raw decision',fontsize=11)
    ax.tick_params(length=0,pad=5)
    for s in ax.spines.values():s.set_visible(False)
    for (i,j),v in np.ndenumerate(m):
        mark=k==1 and i==1 and j!=1
        ax.add_patch(Rectangle((j-.48,i-.48),.96,.96,fill=False,edgecolor=rust if mark else 'white',lw=2 if mark else 1.3))
        ax.text(j,i,str(v),fontsize=15,ha='center',va='center',fontweight='bold' if v>0 else 'regular',
                color=rust if mark else 'white' if v>=53 else ink if v else '#617484')
fig.subplots_adjust(left=.085,right=.975,wspace=.28,bottom=.2,top=.855)
fig.savefig('exploratory/01_transitions.png',dpi=210,bbox_inches='tight',pad_inches=.12,metadata={'Software':'Study 07'})
plt.close(fig)
