"""Generate visual comparisons from native measured complex curves."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from full_measure import EVID
from full_metrics import FREQS
data=np.load(EVID/'all_curves.npz')
fig,axs=plt.subplots(3,1,figsize=(10,9),sharex=True,layout='constrained')
colors=['#eab348','#56a8c4','#8bbf5e','#c983c8','#f37e68']
for ax,(band,fs) in zip(axs,FREQS.items()):
    for i,f in enumerate(fs):
        for g,ls in ((12,'-'),(-12,'--')):
            w=data[f'{band}_{i}_{g}'];ax.semilogx(w[:,0],w[:,1],color=colors[i],ls=ls,label=f'{f:g} Hz' if g>0 else None,lw=1.4)
    ax.axhline(0,color='#b5bdc6',lw=.6); ax.set_xlim(20,20000);ax.set_ylim(-14,14)
    ax.set_yticks([-12,-6,0,6,12]);ax.set_ylabel(band.upper()+' (dB)')
    ax.grid(which='both',alpha=.22);ax.legend(ncol=5,loc='upper right',fontsize=8)
    ax.set_facecolor('#161d26');ax.tick_params(colors='#c8d0db');ax.yaxis.label.set_color('#dce3ed')
fig.patch.set_facecolor('#161d26')
fig.suptitle("550A circuit simulation | ±12 dB, all 15 peak frequencies",color='#eef2f7')
axs[-1].set_xlabel("Frequency (Hz)",color='#dce3ed')
from matplotlib.ticker import FixedLocator,FuncFormatter
axs[-1].xaxis.set_major_locator(FixedLocator([20,50,100,200,500,1000,2000,5000,10000,20000]))
axs[-1].xaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x/1000:g}k' if x>=1000 else f'{x:g}'))
fig.savefig(EVID/'peak_curves.png',dpi=130,bbox_inches='tight',facecolor=fig.get_facecolor())
