"""Regenerate the report figures Fig. 2-4 (fall-rate heat map, accuracy against fall rate, variation between training seeds)
from the stored result tables; no simulator needed.

  python scripts/report_figs.py results_summary/extra_experiments docs/report_figures

<results_dir> needs c3_seeds5/, net_seeds_c3/ and report_extras/cells.csv (all in results_summary/extra_experiments).
Writes fig_fall_rates.png, fig_acc_vs_fall.png and fig_seed_variation.png into <output_dir>.
(Fig. 5, the signals over time, is drawn by scripts/signal_figs_sensors.py from per-step logs.)"""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import sys
R=sys.argv[1].rstrip('/')+'/'; OUT=sys.argv[2].rstrip('/')+'/'
conds=['nominal','noisy','dropout','delay','harsh']
CL=['Nominal','Noisy','Dropout','Delay','Harsh']
col={'p1_ekf':'#7f7f7f','p1_ekf_v2':'#8c6d31','p2_tcn':'#1f77b4','p3_aware':'#d62728'}
lab={'p1_ekf':'P1 EKF','p1_ekf_v2':'P1 v2','p2_tcn':'P2 TCN','p3_aware':'P3 control-aware'}
mk={'p1_ekf':'s','p1_ekf_v2':'D','p2_tcn':'o','p3_aware':'^'}
plt.rcParams.update({'font.size':7.5,'font.family':'DejaVu Sans','axes.linewidth':.6})

def panel(ax,df,percs,title):
    n=len(percs); w=0.8/n
    for ci,c in enumerate(conds):
        for pi,p in enumerate(percs):
            v=df[(df.condition==c)&(df.perception==p)].sort_values('train_seed').fall_rate.values
            x=ci+(pi-(n-1)/2)*w
            jit=np.linspace(-w*.28,w*.28,len(v))
            ax.scatter(x+jit,v,s=9,color=col[p],marker=mk[p],alpha=.55,linewidths=0,zorder=3)
            ax.hlines(v.mean(),x-w*.42,x+w*.42,color=col[p],lw=1.8,zorder=4)
    ax.set_xticks(range(5)); ax.set_xticklabels(CL)
    ax.set_ylim(-4,104); ax.set_ylabel('Fall rate (%)'); ax.set_title(title,fontsize=8,loc='left')
    ax.grid(axis='y',lw=.3,alpha=.5); ax.set_axisbelow(True)
    for s in ('top','right'): ax.spines[s].set_visible(False)
    for ci in range(1,5): ax.axvline(ci-.5,color='#ddd',lw=.5)

a=pd.read_csv(R+'c3_seeds5/tables/c3_per_training_seed.csv')
b=pd.read_csv(R+'net_seeds_c3/tables/c3_per_training_seed.csv')
fig,axs=plt.subplots(2,1,figsize=(7.2,3.9),sharey=True,sharex=True)
panel(axs[0],a,['p1_ekf','p1_ekf_v2','p2_tcn','p3_aware'],'(a) Six PPO training seeds (fixed estimator networks)')
panel(axs[1],b,['p1_ekf','p2_tcn','p3_aware'],'(b) Six estimator-network seeds (PPO retrained)')
axs[1].set_ylabel('Fall rate (%)')
h=[plt.Line2D([],[],marker=mk[p],color=col[p],ls='',ms=4,alpha=.7,label=lab[p]) for p in ['p1_ekf','p1_ekf_v2','p2_tcn','p3_aware']]
h.append(plt.Line2D([],[],color='k',lw=1.8,label='mean of six seeds'))
fig.legend(handles=h,loc='lower center',ncol=5,frameon=False,fontsize=7,bbox_to_anchor=(0.5,-0.015))
fig.tight_layout(rect=(0,0.05,1,1),h_pad=0.8)
fig.savefig(OUT+'fig_seed_variation.png',dpi=300)

# ---- accuracy vs falls (M3 seed 0, C1-C3)
c=pd.read_csv(R+'report_extras/cells.csv')
c=c[c.perception.isin(['p1_ekf','p2_tcn','p3_aware','p1_ekf_v2'])&c.controller.isin(['c1_gait','c2_impedance','c3_ppo'])]
# main matrix contains p1,p2,p3; v2 matrix for v2 (seed 0)
m=c[((c.matrix=='main')&c.perception.isin(['p1_ekf','p2_tcn','p3_aware']))|((c.matrix=='v2')&(c.perception=='p1_ekf_v2'))]
print(m.groupby(['perception']).size())
fig,axs=plt.subplots(1,3,figsize=(7.2,2.15),sharey=True)
names={'c1_gait':'C1 gait-based','c2_impedance':'C2 adaptive impedance','c3_ppo':'C3 PPO'}
for ax,ct in zip(axs,['c1_gait','c2_impedance','c3_ppo']):
    d=m[m.controller==ct]
    for p in ['p1_ekf','p1_ekf_v2','p2_tcn','p3_aware']:
        e=d[d.perception==p]
        ax.scatter(e.angle_rmse,e.fall_pct,s=16,color=col[p],marker=mk[p],alpha=.75,linewidths=0,label=lab[p])
    ax.set_xscale('log'); ax.set_xlim(0.012,0.45)
    ax.set_xticks([0.02,0.05,0.1,0.2,0.4]); ax.set_xticklabels(['0.02','0.05','0.1','0.2','0.4']); ax.minorticks_off()
    ax.set_title(names[ct],fontsize=8,loc='left')
    ax.set_xlabel('Angle RMSE (rad, log axis)'); ax.grid(lw=.3,alpha=.5); ax.set_axisbelow(True)
    for s in ('top','right'): ax.spines[s].set_visible(False)
    ax.set_ylim(-4,104)
axs[0].set_ylabel('Fall rate (%)')
fig.legend(handles=h[:4],loc='lower center',ncol=4,frameon=False,fontsize=7,bbox_to_anchor=(0.5,-0.03))
fig.tight_layout(rect=(0,0.08,1,1),w_pad=0.8)
fig.savefig(OUT+'fig_acc_vs_fall.png',dpi=300)
print(m[m.perception=='p1_ekf_v2'].head(3).to_string())


# ---- Fig. 2 (fall-rate heat map)
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
c=pd.read_csv(sys.argv[1].rstrip('/')+'/report_extras/cells.csv')
m=c[((c.matrix=='main')&c.perception.isin(['p1_ekf','p2_tcn','p3_aware']))|((c.matrix=='v2')&(c.perception=='p1_ekf_v2'))]
rows=[('p1_ekf','P1 EKF'),('p1_ekf_v2','P1 v2 EKF'),('p2_tcn','P2 TCN'),('p3_aware','P3 Control-aware')]
ctl=[('c1_gait','C1 Gait-based'),('c2_impedance','C2 Adaptive impedance'),('c3_ppo','C3 PPO')]
cond=['nominal','noisy','dropout','delay','harsh']; CL=['Nominal','Noisy','Dropout','Delay','Harsh']
M=np.zeros((4,15))
for i,(p,_) in enumerate(rows):
    for j,(k,_) in enumerate(ctl):
        for q,cd in enumerate(cond):
            v=m[(m.perception==p)&(m.controller==k)&(m.condition==cd)].fall_pct.values
            assert len(v)==1; M[i,j*5+q]=v[0]
exp=np.array([[0,100,0,0,100,0,100,0,60,100,30,90,20,90,90],
[0,0,0,0,0,0,10,0,40,20,60,100,70,70,70],
[0,10,0,0,10,0,0,0,10,10,10,30,20,30,30],
[0,40,0,0,0,0,0,0,0,0,30,30,50,20,0]])
print('matches report Fig.2 numbers:',(M==exp).all())
plt.rcParams.update({'font.size':7.5,'font.family':'DejaVu Sans'})
cm=LinearSegmentedColormap.from_list('f',['#ffffff','#fdd9a0','#e8743b','#a3201e'])
fig,ax=plt.subplots(figsize=(7.2,1.75))
xs=np.arange(15)+np.repeat([0,0.35,0.7],5)
for i in range(4):
    for x,v in zip(xs,M[i]):
        ax.add_patch(plt.Rectangle((x-.5,i-.5),1,1,facecolor=cm(v/100),edgecolor='white',lw=1.2))
        ax.text(x,i,f'{v:.0f}',ha='center',va='center',fontsize=7.5,color='white' if v>=60 else 'black')
ax.set_xlim(-.5,xs[-1]+.5); ax.set_ylim(3.5,-.5)
ax.set_yticks(range(4)); ax.set_yticklabels([r[1] for r in rows])
ax.set_xticks(xs); ax.set_xticklabels(CL*3,fontsize=6.5)
ax.xaxis.tick_top()
for j,(k,n) in enumerate(ctl):
    ax.text(xs[j*5+2],-1.5,n,ha='center',va='bottom',fontsize=8,fontweight='bold')
for s in ax.spines.values(): s.set_visible(False)
ax.tick_params(length=0)
sm=plt.cm.ScalarMappable(cmap=cm,norm=plt.Normalize(0,100))
cb=fig.colorbar(sm,ax=ax,orientation='horizontal',fraction=.08,pad=.04,aspect=40,shrink=.3,anchor=(0.0,1))
cb.set_label('Fall rate (%)',fontsize=7); cb.ax.tick_params(labelsize=6.5)
fig.subplots_adjust(left=.155,right=.995,top=.76,bottom=.20)
fig.savefig(sys.argv[2].rstrip('/')+'/fig_fall_rates.png',dpi=300)
