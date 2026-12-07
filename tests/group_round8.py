from pathlib import Path
from shutil import copy2
from io import BytesIO
from PIL import Image,ImageDraw,ImageFont
from docx import Document
from docx.shared import Inches,Pt
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
import re
r=Path.cwd()
folder=r/'04_交付'/'20261129_正文与配图说明'
source=folder/'风电场朝向选择_正文_2026-11-29.docx'
backup=r/'备份'/'20261129_费用对照重绘前';backup.mkdir(parents=True,exist_ok=True)
previous=folder/'风电场朝向选择_正文_2026-11-29_窄幅与费用对照版.docx'
if not (backup/previous.name).exists():copy2(previous,backup/previous.name)
d=Document(source);ps=d.paragraphs
media=[]
for sh in d.inline_shapes:
 data=d.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed].blob
 media.append(Image.open(BytesIO(data)).convert('RGB'))
def bundle(nums,grid):
 # Each row preserves original panel geometry. The tall paired-cost panel spans two rows.
 canvas=Image.new('RGB',(2400,grid),'white'); draw=ImageDraw.Draw(canvas)
 slots=[(1200*(i%2),600*(i//2),1200,600) for i in range(len(nums))]
 if len(nums)==8:
  slots[2]=(0,600,1530,750)
  slots[3]=(1530,600,870,750)
  for i in range(4,8):
   x0,y0,w0,h0=slots[i];slots[i]=(x0,y0+150,w0,h0)
 font=ImageFont.truetype('arialbd.ttf',51)
 for i,(n,(x,y,w,h)) in enumerate(zip(nums,slots)):
  im=media[n-1].copy();im.thumbnail((w-76,h-64),Image.Resampling.LANCZOS)
  canvas.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2+10))
  draw.text((x+24,y+8),chr(97+i),font=font,fill='#245372')
 b=BytesIO();canvas.save(b,format='PNG');b.seek(0);return b
# Use a peer panel for generation accommodation. Recover original Fig. 6g only.
old=Document(next((r/'04_交付').rglob('风电场朝向选择_正文_2026-11-21.docx')))
sh=old.inline_shapes[5]
a=Image.open(BytesIO(old.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed].blob)).convert('RGB')
w,h=a.size
a=a.crop((0,round(h*.838),w,h))
ImageDraw.Draw(a).rectangle((70,0,170,85),fill='white')
media.append(a)
# Add the cost–risk frontier as direct context for the increasing marginal costs.
sh=old.inline_shapes[8];a=Image.open(BytesIO(old.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed].blob)).convert('RGB')
w,h=a.size;a=a.crop((0,0,round(w*.51),round(h*.334)))
ImageDraw.Draw(a).rectangle((80,10,175,95),fill='white')
media.append(a)
def recovered(n, box, tag):
 sh=old.inline_shapes[n-1]
 im=Image.open(BytesIO(old.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed].blob)).convert('RGB')
 ww,hh=im.size
 box=tuple(round(v*f) for v,f in zip(box,(ww,hh,ww,hh)))
 draw=ImageDraw.Draw(im)
 draw.rectangle(tuple(round(v*f) for v,f in zip(tag,(ww,hh,ww,hh))),fill='white')
 media.append(im.crop(box))
# 16: stratified baseline cost; 17–19: distribution and valuation diagnostics.
recovered(4,(.535,.662,1,1),(.574,.67,.605,.69))
recovered(4,(0,.0,.535,.33),(.029,.001,.055,.022))
recovered(4,(0,.335,.50,.67),(.029,.335,.055,.355))
recovered(3,(0,0,.493,.331),(.03,.0,.065,.028))
# 20–21: heterogeneity by angle and local electricity–risk trade-offs.
recovered(6,(0,0,.591,.259),(.043,.0,.075,.024))
recovered(6,(0,.262,.590,.529),(.043,.261,.075,.286))
# 22–23: absolute-axis planning comparison and optimized mortality distribution.
recovered(8,(0,0,.591,.327),(.073,0,.109,.035))
recovered(9,(.53,.327,1,.672),(.53,.327,.65,.349))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'text.color':'#244d65','axes.labelcolor':'#244d65','xtick.color':'#244d65','ytick.color':'#244d65'})
bl='#245372'; te='#18857b'; pa='#a6c4d1'; go='#c38330'; grid='#dee8ec'
def panel(fig):
 buff=BytesIO();fig.savefig(buff,format='png',dpi=275,facecolor='white');buff.seek(0)
 media.append(Image.open(buff).convert('RGB'));plt.close(fig)
def dots(labels,counts,cols,n,denom=None):
 f,ax=plt.subplots(figsize=(5.2,2.8))
 allx=np.concatenate([np.arange(n) for _ in labels])
 for k,(label,val,col) in enumerate(zip(labels,counts,cols)):
  x=np.arange(n);y=x//(n//3+1);x=x%(n//3+1)
  ax.scatter(x,y+k*4,s=15,c=[col if i<val else '#e4ebee' for i in range(n)],lw=0)
  ax.text(-1,k*4+1,label,ha='right',va='center',fontsize=9)
  ax.text(n//3+2,k*4+1,f'{val}/{n}',ha='left',va='center',fontsize=9,weight='bold')
 ax.set(xlim=(-9,n//3+10),ylim=(-1,4*len(labels)-.5));ax.invert_yaxis();ax.axis('off')
 f.subplots_adjust(left=.08,right=.98,bottom=.04,top=.97);panel(f)
# 24: top mortality farms split by their damage-intensity ranks.
f,ax=plt.subplots(figsize=(5.2,2.85));n=np.arange(54);sg=np.repeat([0,1,2],[14,18,22])
colors=[pa,'#d9e4e8',te]
for i,(name,num) in enumerate(zip(['Lowest quartile','Middle quartiles','Highest quartile'],[14,18,22])):
 j=sg==i;ax.scatter(n[j]%18,n[j]//18,c=colors[i],s=55,lw=0,label=f'{name}  ({num})')
ax.set(xlim=(-.8,17.8),ylim=(-.7,2.7));ax.invert_yaxis();ax.axis('off')
ax.legend(loc='lower center',bbox_to_anchor=(.5,-.19),frameon=False,ncol=2,fontsize=8)
ax.set_title('54 farms with the highest collision mortality',fontsize=10,pad=5)
f.subplots_adjust(bottom=.23,top=.85,left=.065,right=.95);panel(f)
# 25: the observed risk-reduction categories from the approved results.
f,ax=plt.subplots(figsize=(5.2,2.85));v=[3,137,51,23]
cols=['#e4ebee',pa,bl,te]
wedges,_=ax.pie(v,colors=cols,startangle=105,wedgeprops={'width':.31,'edgecolor':'white'})
ax.text(0,0,'214 farms',ha='center',va='center',weight='bold')
ax.legend(wedges,[f'{label}  ({n})' for label,n in zip(['Unchanged','>0 to <5%','5 to <10%','≥10%'],v)],loc='center left',bbox_to_anchor=(.98,.5),frameon=False,fontsize=9)
f.subplots_adjust(left=.055,right=.67,top=.99,bottom=.01);panel(f)
# 26: both seasons compared at equal passage total, directly isolating direction.
dots(['+1°','+5°','+10°'],[19,23,27],[bl,bl,te],125)
# 27: two ±10° alternatives both meet the generation constraint (n=212).
f,ax=plt.subplots(figsize=(5.2,2.85))
sizes=[80,11,121];cs=[te,pa,'#e5ecef']
ax.pie(sizes,colors=cs,startangle=90,wedgeprops={'width':.32,'edgecolor':'white'})
ax.text(0,0,'212 farms',ha='center',va='center',weight='bold')
ax.legend(['Risk crosses baseline  (80)','Higher generation, higher risk  (11)','Other paired responses  (121)'],loc='center left',bbox_to_anchor=(.94,.5),frameon=False,fontsize=8)
f.subplots_adjust(left=.015,right=.57,top=.98,bottom=.02);panel(f)
# 28: connected dots make the 1.64 ratio legible without a second column graphic.
f,ax=plt.subplots(figsize=(5.2,2.65));x=[7.808,12.79];y=[0,1]
ax.plot(x,y,color=pa,lw=1.35,zorder=1);ax.scatter(x,y,c=[bl,te],s=93,zorder=2)
for xx,yy,t in zip(x,y,['7.81','12.79']):ax.text(xx+.34,yy,t,va='center',weight='bold')
ax.text(10.0,.62,'1.64×',ha='center',va='bottom',fontsize=11)
ax.set(yticks=y,yticklabels=['Existing generation','Retrofit'],xlim=(5.5,15),ylim=(-.35,1.35),xlabel='Cost (€ billion)');ax.grid(axis='x',color=grid)
f.tight_layout();panel(f)
# 29: one paired contrast per portfolio size. 
f,ax=plt.subplots(figsize=(5.2,2.75));yy=np.arange(4);lo=[2.14,4.99,9.29,13.92];hi=[5,10,15,18]
ax.hlines(yy,lo,hi,color=pa,lw=2);ax.scatter(lo,yy,color=bl,s=45,label='Lowest cost first');ax.scatter(hi,yy,color=te,s=45,label='Cost and potential')
for i,(a,b) in enumerate(zip(lo,hi)):
 ax.text(a-.35,i,f'{a:.2f}',ha='right',va='center',fontsize=8)
 ax.text(b+.35,i,f'{b:.0f}',va='center',fontsize=8)
ax.set(yticks=yy,yticklabels=[27,65,109,152],xlabel='Mean risk reduction (%)',ylabel='Farms retrofitted',xlim=(0,20.3),ylim=(-.55,3.55));ax.grid(axis='x',color=grid)
ax.legend(loc='upper left',bbox_to_anchor=(0,1.13),frameon=False,ncol=2,fontsize=8)
f.tight_layout();panel(f)
# 30: a dot comparison of the two variance shares.
f,ax=plt.subplots(figsize=(5.2,2.52)); vals=[71.2,28.8]; yy=[1,0]
ax.axvline(50,color=pa,ls=':',lw=1);ax.scatter(vals,yy,c=[bl,te],s=135,zorder=3)
for x,y in zip(vals,yy):ax.text(x+3,y,f'{x:.1f}%',va='center',weight='bold')
ax.set(xlim=(0,97),ylim=(-.43,1.43),yticks=yy,yticklabels=['Electricity generation','Collision mortality'],xlabel='Contribution to between-farm variance (%)')
ax.grid(axis='x',color=grid);f.tight_layout();panel(f)
# 31: two 214-site tile arrays, preserving the spring/autumn denominators.
f,ax=plt.subplots(figsize=(5.2,2.8)); i=np.arange(214)
for k,(name,n) in enumerate([('Spring',140),('Autumn',134)]):
 ax.scatter(i%43,i//43+k*6.6,s=7.8,marker='s',c=[te if j<n else '#e0e9ed' for j in i],lw=0)
 ax.text(-1.4,k*6.6+2,name,ha='right',va='center')
 ax.text(44,k*6.6+2,f'{n}/214',ha='left',va='center',weight='bold')
ax.set(xlim=(-10,54),ylim=(-.85,11.5));ax.invert_yaxis();ax.axis('off');f.tight_layout();panel(f)
f,ax=plt.subplots(figsize=(6,2.8));x=np.arange(4);count=np.array([5,16,24,27]);total=np.array([32,31,31,31]);frac=100*count/total
ax.scatter(x,frac,color=bl,marker='s',s=52,label='Farms reaching the target');ax.set(ylim=(0,108),xticks=x,xticklabels=['Q1 · Low','Q2','Q3','Q4 · High'],ylabel='Farms reaching target (%)',xlabel='Migration-direction concentration');ax.grid(axis='y',color='#e1e9ed')
for i,z in enumerate(frac):ax.text(i,z+2,f'{count[i]}/{total[i]}',ha='center',fontsize=9)
cost=ax.twinx();cost.spines['right'].set_visible(True);cost.scatter(x,[22.80,18.64,18.25,21.75],color=te,label='Median cost among qualifying farms');cost.set(ylim=(0,39),ylabel='Median retrofit cost (€m)')
h1,l1=ax.get_legend_handles_labels();h2,l2=cost.get_legend_handles_labels();ax.legend(h1+h2,l1+l2,loc='upper left',frameon=False,fontsize=8)
f.tight_layout();panel(f)

import pandas as pd
q=r/'03_审查与验证'
prior=(q/'20261118_论点恢复与图1环绕修订/1121_fig5.py').read_text('utf-8-sig')
prior_ns={'__file__':str(q/'20261118_论点恢复与图1环绕修订/1121_fig5.py')}
exec(prior[:prior.index('plus=land')],prior_ns)
ds=prior_ns['base'].sort_values('C')
ds=ds.assign(LCOE_EUR_MWh=ds.LCOE,baseline_social_cost_EUR_MWh=ds.LCOE+ds.C)
assert len(ds)==216 and np.isclose(ds.baseline_social_cost_EUR_MWh.median(),46.14,atol=.01)
# 33: linked farm-level costs, ordered by added external damage.
f,ax=plt.subplots(figsize=(6.7,3.15))
ix=np.arange(1,217);aa=ds.LCOE_EUR_MWh;bb=ds.baseline_social_cost_EUR_MWh
ax.vlines(ix,aa,bb,color='#a6c9cc',lw=.76);ax.scatter(ix,aa,s=5.5,color=bl,label='Generation cost');ax.scatter(ix,bb,s=6,color=te,label='Including collision damage')
ax.set(yscale='log',xlim=(0,217),xticks=[1,54,108,162,216],xlabel='Farms ranked by external damage per MWh',ylabel='Cost (€/MWh)');ax.grid(axis='y',color=grid);ax.legend(loc='upper left',frameon=False,fontsize=9)
f.tight_layout();panel(f)
c=pd.read_csv(r/'04_交付'/'20261109_逐度与帕累托优化修订稿'/'216场逐场每一度方向风险发电与成本.csv')
c=c.loc[~c.farm_id.isin([2929,3416]) & c.rotation_from_current_deg.abs().le(10) & c.AEP_MWh_y_model.ge(.99*c.baseline_AEP_MWh_y_model)]
chosen=c.sort_values(['farm_id','risk_reduction_pct_vs_current'],ascending=[True,False]).drop_duplicates('farm_id')
chosen=prior_ns['small'];xx=chosen.rotation_from_current_deg.to_numpy();zz=chosen.risk.to_numpy()
assert ((xx>0).sum(),(xx<0).sum(),(xx==0).sum())==(118,93,3)
assert ((zz>1e-10).sum(),(zz>=5).sum(),(zz>=10).sum())==(211,74,23)
# 34: angle-specific risk distribution, one point per farm.
f,ax=plt.subplots(figsize=(6.7,3.15));rng=np.random.default_rng(509)
ax.axvspan(-10.6,-.5,color='#edf3f7');ax.axvspan(.5,10.6,color='#e7f4f0')
for cond,col in [(xx<0,bl),(xx>0,te),(xx==0,go)]:
 ax.scatter(xx[cond]+rng.uniform(-.25,.25,int(cond.sum())),zz[cond],s=17,color=col,alpha=.77,edgecolors='none',zorder=3)
ax.axhline(np.median(zz),ls=':',lw=1,color='#80969e');ax.text(0,28,'93 farms                       3                      118 farms',ha='center',fontsize=10,weight='bold')
ax.set(xlim=(-10.6,10.6),ylim=(-1,30),xticks=[-10,-5,0,5,10],xlabel='Selected rotation from current axis (°)',ylabel='Risk reduction (%)');ax.grid(axis='y',color=grid)
f.tight_layout();panel(f)
# 35: compare both ±10° options for each site on the same risk axis.
pp=pd.read_csv(q/'20261118_论点恢复与图1环绕修订/二论点2_等幅反向跨角度核验.csv');pp=pp.loc[pp.angle.eq(10)].copy()
pick=pp.AEPchange>pp.AEPchange_minus
xv=np.where(pick,pp.risk,pp.risk_minus);yv=np.where(pick,pp.risk_minus,pp.risk)
assert len(pp)==212 and (xv<yv).sum()==91 and pp.reversal.sum()==80
f,ax=plt.subplots(figsize=(5.1,3.55)); sides=np.r_[xv,yv];lm=np.abs(sides).max()*1.09;rev=pp.reversal.to_numpy()
ax.axvline(0,c=pa,lw=.7);ax.axhline(0,c=pa,lw=.7);ax.plot([-lm,lm],[-lm,lm],c='#91a8b6',ls=':',lw=.9)
ax.scatter(xv[~rev],yv[~rev],s=16,c=bl,alpha=.59,edgecolors='none',label='Other responses');ax.scatter(xv[rev],yv[rev],s=19,c=te,alpha=.83,edgecolors='none',label='80 cross baseline')
ax.set(xlim=(-lm,lm),ylim=(-lm,lm),xlabel='Risk reduction: higher-generation side (%)',ylabel='Risk reduction: opposite side (%)')
ax.legend(frameon=False,loc='lower right',fontsize=8);f.tight_layout();panel(f)
from matplotlib.colors import LinearSegmentedColormap
ink='#293b47'; sea='#167d72'; clay='#ad583c'; straw='#d59c4c'; soft='#e8e3d9'
rng=np.random.default_rng(19)
def rain(ax,v,x,col,half=.28):
 v=np.asarray(v); d=ax.violinplot(v,positions=[x+.12],widths=half*2,showextrema=False)
 for obj in d['bodies']:
  ver=obj.get_paths()[0].vertices;ver[:,0]=np.maximum(ver[:,0],x+.12)
  obj.set_facecolor(col);obj.set_edgecolor(col);obj.set_alpha(.38)
 ax.boxplot(v,positions=[x],widths=.17,showfliers=False,patch_artist=True,boxprops={'facecolor':'white','edgecolor':col},medianprops={'color':ink,'lw':1.7},whiskerprops={'color':col},capprops={'color':col})
 ax.scatter(x-.15+rng.uniform(-.10,.03,len(v)),v,s=9,color=col,alpha=.4,edgecolors='none',zorder=3)
# 36: full mortality × intensity rank matrix (216 sites).
ds=ds.copy()
ds['death_q']=pd.qcut(ds.D.rank(method='first'),4,labels=False)
ds['damage_q']=pd.qcut(ds.C.rank(method='first'),4,labels=False)
mat=pd.crosstab(ds.death_q,ds.damage_q).to_numpy()
assert mat.sum()==216 and (mat[3,0],mat[3,3])==(14,22),mat
f,ax=plt.subplots(figsize=(4.85,3.5))
cm=LinearSegmentedColormap.from_list('count',['#f5eee1','#e0af76',clay,ink])
ax.imshow(mat,aspect='auto',cmap=cm,vmin=0,vmax=mat.max()+2)
for iy,ix in np.ndindex(4,4):
 ax.text(ix,iy,str(mat[iy,ix]),ha='center',va='center',color='white' if mat[iy,ix]>.57*mat.max() else ink,fontsize=12,weight='bold')
ax.set(xticks=range(4),yticks=range(4),xticklabels=['Low','Q2','Q3','High'],yticklabels=['Low','Q2','Q3','High'],xlabel='External damage per MWh quartile',ylabel='Collision mortality quartile')
ax.invert_yaxis();f.tight_layout();panel(f)
# 37: show likelihood and extent of improvement using actual site distribution.
f,ax=plt.subplots(figsize=(5.1,3.4))
rain(ax,zz,0,sea,.30)
qs=np.quantile(zz,[.25,.5,.75]);ax.axhspan(qs[0],qs[2],color='#eaf2ec');ax.axhline(5,color=straw,lw=.8,ls=':');ax.axhline(10,color=clay,lw=.8,ls=':')
ax.text(.36,18,'211 / 214 lower risk',color=ink,weight='bold',fontsize=10)
ax.text(.36,10.6,'23 farms ≥10%',color=clay,fontsize=9)
ax.text(.36,5.6,'74 farms ≥5%',color='#865428',fontsize=9)
ax.set(xlim=(-.36,1.24),ylim=(-.75,28),xticks=[],ylabel='Risk reduction (%)');ax.spines['bottom'].set_visible(False);ax.grid(axis='y',color='#e9e8e3')
f.tight_layout();panel(f)
# 38: sitewise dominance over conditional collision probability; seasons share axis/units.
de=pd.read_csv(q/'20261118_论点恢复与图1环绕修订/二论点3_穿越量与条件碰撞分解.csv')
de['ratio']=np.log10((de.passage_component.abs()+1e-15)/(de.conditional_component.abs()+1e-15))
assert [(x.ratio>0).sum() for k,x in [('spring',de[de.season.eq('spring')]),('autumn',de[de.season.eq('autumn')])]]==[140,134]
f,ax=plt.subplots(figsize=(5.4,3.4))
lim=max(3,np.abs(de.ratio).max()+.1);ax.axhspan(0,lim,color='#e9f2ed');ax.axhline(0,color=ink,ls=':',lw=1)
for i,(season,col,n) in enumerate([('spring',sea,140),('autumn',clay,134)]):
 v=de.loc[de.season.eq(season),'ratio'];rain(ax,v,i,col)
 ax.text(i+.22,lim*.85,f'{n}/214',color=col,ha='center',weight='bold')
ax.set(xticks=[0,1],xticklabels=['Spring','Autumn'],ylim=(-lim,lim),xlim=(-.38,1.63),ylabel='log₁₀(|passage effect| / |probability effect|)')
ax.grid(axis='y',color='#e4e9e5');f.tight_layout();panel(f)
# 39: same 214 farms before/after; each dot is an individual site.
basevals=ds.loc[~ds.farm_id.isin([2929,3416]),'D']
day=pd.read_csv(q/'20261107_216场有效观测日口径/216场逐场死亡数_有效观测日口径.csv').set_index('farm_id')
milp=pd.read_csv(q/'20261112_AEP约束统一重算/214陆上场址_逐场MILP最优解.csv')
mx=milp.loc[milp.cost_scenario.eq('central'),'target_mean_site_risk_reduction_pct'].max()
last=milp[milp.cost_scenario.eq('central')&np.isclose(milp.target_mean_site_risk_reduction_pct,mx,atol=1e-6)].set_index('farm_id')
rr=last.rotation_deg if 'rotation_deg' in last else last.rotation_from_current_deg
full=prior_ns['land'].merge(rr.rename('chosen_angle'),left_on='farm_id',right_index=True)
after=full.loc[full.rotation_from_current_deg.eq(full.chosen_angle)].set_index('farm_id').D
before=ds.set_index('farm_id').loc[after.index,'D']
assert len(after)==214 and np.isclose(after.median(),.135,atol=.0015)
f,ax=plt.subplots(figsize=(4.9,3.75))
for b0,a1 in zip(np.log10(before),np.log10(after)):
 ax.plot([0,1],[b0,a1],color='#bed0c8',alpha=.26,lw=.45,zorder=0)
rain(ax,np.log10(before),0,ink);rain(ax,np.log10(after),1,sea)
ax.set(xlim=(-.35,1.55),xticks=[0,1],xticklabels=['Current','Selected'],yticks=[-2,-1,0,1,2],yticklabels=['0.01','0.1','1','10','100'],ylabel='Deaths per valid radar day (log scale)')
ax.grid(axis='y',color='#e8ebe8');f.tight_layout();panel(f)
from matplotlib.ticker import ScalarFormatter
plt.rcParams.update({'font.size':11,'axes.labelsize':12,'xtick.labelsize':10,'ytick.labelsize':10,'axes.labelcolor':ink,'text.color':ink,'xtick.color':ink,'ytick.color':ink})
def new():
 return plt.subplots(figsize=(5.0,3.05))
def finish(f,ax,axis='y'):
 ax.grid(axis=axis,color='#e7ebe9',lw=.7);ax.set_axisbelow(True);f.tight_layout();panel(f)
# 40 — station deletion check for the full-sample partition.
dlog=np.log(ds.D);elog=-np.log(ds.E);clog=dlog+elog
def share(idx):
 t=clog[idx];return 100*np.cov(elog[idx],t)[0,1]/np.var(t,ddof=1)
rad=ds.radar.to_numpy();st=np.unique(rad)
vv=np.array([share(rad!=z) for z in st]);assert len(vv)==18 and sum(vv>50)==17
f,ax=new();y=np.arange(len(vv));seq=np.argsort(vv)
ax.axvspan(50,100,color='#eef4ed');ax.axvline(50,ls=':',color=clay);ax.scatter(vv[seq],y,c=np.where(vv[seq]>50,sea,clay),s=28)
ax.axvline(71.2,color=ink,lw=1.15)
ax.text(72,1.2,'Full sample 71.2%',fontsize=9)
ax.set(xlim=(min(39,vv.min()-3),100),yticks=[],ylabel='18 leave-one-radar-out estimates',xlabel='Generation share of between-farm variance (%)')
finish(f,ax,'x')
# 41 — high mortality sites can occupy all four damage intensity groups.
hi=ds[ds.death_q.eq(3)];counts=hi.damage_q.value_counts().sort_index().to_numpy()
f,ax=new()
for i,col in enumerate([sea,'#77a69a','#d6a05d',clay]):
 v=hi.loc[hi.damage_q.eq(i),'E'].to_numpy()
 ax.scatter(i+rng.uniform(-.18,.18,len(v)),v,c=col,s=28,alpha=.77,edgecolors='white',lw=.4)
 ax.hlines(np.median(v),i-.24,i+.24,color=ink,lw=1.7)
ax.set(yscale='log',xticks=range(4),xticklabels=[f'{x}\n(n={n})' for x,n in zip(['Low','Q2','Q3','High'],counts)],xlabel='External damage per MWh quartile',ylabel='MWh per valid radar day')
finish(f,ax)
# 42 — all sites, paired levels on a common grid.
f,ax=new()
ax.scatter(ds.LCOE,ds.LCOE+ds.C,s=37,c=np.log10(ds.C),cmap=LinearSegmentedColormap.from_list('damage',['#9bbfb1',sea,clay]),alpha=.72,edgecolors='white',lw=.23)
xx0=np.linspace(20,120,100);ax.plot(xx0,xx0,ls=':',lw=1,color=ink)
ax.set(xlabel='Generation cost (€/MWh)',ylabel='Cost including damage (€/MWh)',yscale='log',xlim=(ds.LCOE.min()*.84,ds.LCOE.max()*1.15),ylim=(ds.LCOE.min()*.85,(ds.LCOE+ds.C).max()*1.1))
ax.text(.96,.94,'216 paired sites',transform=ax.transAxes,ha='right',fontsize=10)
finish(f,ax)
# 43 — IQR spread comparison on a unitless scale, from actual site values.
f,ax=new()
for pos,(v,col,lab) in enumerate([(ds.D,clay,'Mortality'),(ds.E,sea,'Generation')]):
 vals=np.log10(v/np.quantile(v,.25));rain(ax,vals,pos,col)
 lo,hi0=np.quantile(vals,[.25,.75]);ax.text(pos+.20,hi0+.12,f'{10**(hi0-lo):.1f}×',color=col,weight='bold')
ax.set(xticks=[0,1],xticklabels=['Collision mortality','Generation'],ylabel='log₁₀(value / lower quartile)',xlim=(-.4,1.62))
finish(f,ax)
# 44 — complete 216-site joint ordering; ranks are comparable across outcomes.
f,ax=new();rng0=np.arange(1,len(ds)+1)
ax.scatter(ds.D.rank(),ds.C.rank(),c=np.log10(ds.E),cmap=LinearSegmentedColormap.from_list('g',['#d8aa74',clay,sea]),s=11,alpha=.82)
ax.axvspan(162.5,218,color='#f5eee4',zorder=-1);ax.axhline(54.5,color='#a0aea7',ls=':');ax.axhline(162.5,color='#a0aea7',ls=':')
ax.text(198,28,'14',weight='bold',ha='center');ax.text(198,193,'22',weight='bold',ha='center')
ax.set(xlim=(0,218),ylim=(0,218),xlabel='Farm rank by collision mortality',ylabel='Farm rank by external damage per MWh')
finish(f,ax)
# 45 — generation–ecology trade-off of the actual selected layouts.
f,ax=new();lost=(chosen.AEP_MWh_y_model/chosen.baseline_AEP_MWh_y_model-1)*100
ax.axvspan(-1,0,color='#f2ede3');ax.axvline(0,c=ink,ls=':',lw=1)
ax.scatter(lost,zz,s=25,c=np.where(lost>=0,sea,clay),alpha=.70,edgecolors='white',lw=.35)
ax.annotate('211 sites reduce risk',(.04,.97),xycoords='axes fraction',va='top',weight='bold',fontsize=9)
ax.set(xlim=(min(-1,lost.min()-.05),lost.max()+.08),ylim=(-.7,29),xlabel='Annual generation change (%)',ylabel='Collision-risk reduction (%)')
finish(f,ax)
# 46 — show exact selected angular counts with a compact area-coded dot strip.
f,ax=new();ac=pd.Series(xx).value_counts().sort_index()
for i,(ang,n) in enumerate(ac.items()):
 ax.scatter(ang,0,s=n*4.9+18,c=sea if ang>0 else clay if ang<0 else '#777f85',edgecolors='white',lw=.5)
 if abs(ang)==10 or ang==0:ax.text(ang,.16,str(n),ha='center',fontsize=10,weight='bold')
ax.axvline(0,c='#a8afaa',ls=':');ax.set(xticks=[-10,-5,0,5,10],yticks=[],xlim=(-11.7,11.7),ylim=(-.56,.71),xlabel='Selected angle from each farm’s current axis (°)')
ax.text(-5.5,.51,'93 farms',ha='center',color=clay,weight='bold');ax.text(5.5,.51,'118 farms',ha='center',color=sea,weight='bold')
ax.text(0,-.36,'Marker area increases with farm count',ha='center',fontsize=9)
finish(f,ax,'x')
# 47 — actual candidate range, quantile bands + individual extreme-response tails.
f,ax=new()
gridA=c if False else prior_ns['land']
gridA=gridA.loc[gridA.rotation_from_current_deg.between(-10,10)].copy()
pA=gridA.pivot(index='farm_id',columns='rotation_from_current_deg',values='AEPchange')
levels=pA.quantile([.05,.25,.5,.75,.95]).to_numpy()
ad=pA.columns.to_numpy()
ax.fill_between(ad,levels[0],levels[4],color='#e4eee9',label='5th–95th percentile')
ax.fill_between(ad,levels[1],levels[3],color='#b4d2c7',label='25th–75th percentile')
ax.plot(ad,levels[2],color=sea,lw=1.5,label='Median')
ax.axhline(-1,color=clay,lw=1,ls=':',label='−1% constraint')
ax.set(xticks=[-10,-5,0,5,10],xlabel='Candidate rotation (°)',ylabel='Annual generation change (%)');ax.legend(fontsize=8,frameon=False,loc='lower center',ncol=2)
finish(f,ax)
# 48 — separate both components on the same log scale, with seasons overlaid.
f,ax=new()
for season,col,marker in [('spring',sea,'o'),('autumn',clay,'^')]:
 v=de.loc[de.season.eq(season)]
 u0=np.log10(v.conditional_component.abs().clip(lower=1e-15));u1=np.log10(v.passage_component.abs().clip(lower=1e-15))
 ax.scatter(u0,u1,alpha=.48,s=19,marker=marker,color=col,edgecolors='none',label=f'{season.title()} · {(u1>u0).sum()}/214')
ax.plot([-13,0],[-13,0],color='#556668',lw=1,ls=':')
ax.set(xlabel='log₁₀(|conditional probability effect|)',ylabel='log₁₀(|passage effect|)');ax.legend(fontsize=8,frameon=False,loc='upper left')
finish(f,ax)
# 49 — which of the same 125 sites reverses between seasons at each angle.
season=pd.read_csv(q/'20261118_论点恢复与图1环绕修订/等量方向谱对照.csv')
qt=season.pivot(index='farm_id',columns='angle',values='opposite').sort_index()
assert qt.sum().tolist()==[19,23,27]
order=np.lexsort(tuple(qt.to_numpy().T[::-1]));qq=qt.to_numpy()[order].T.astype(float)
f,ax=new();ax.imshow(qq,aspect='auto',interpolation='nearest',cmap=ListedColormap(['#e8ede8',clay]),extent=(.5,125.5,2.5,-.5),vmin=0,vmax=1)
ax.set(xlim=(.5,145),xticks=[1,25,50,75,100,125],yticks=[0,1,2],yticklabels=['+1°','+5°','+10°'],xlabel='125 farms with equal spring and autumn passage totals')
for j,n in enumerate([19,23,27]):ax.text(129,j,f'{n}/125',color=clay,va='center',weight='bold')
f.tight_layout();panel(f)
# 50 — complete paired alternatives classified relative to baseline.
cat=np.array([[sum((xv<0)&(yv>0)),sum((xv>=0)&(yv>0))],[sum((xv<0)&(yv<=0)),sum((xv>=0)&(yv<=0))]])
assert cat.sum()==212 and cat[0,0]==80
f,ax=new();ax.imshow(cat,aspect='auto',cmap=LinearSegmentedColormap.from_list('trade',['#eaf0e9','#d19563',clay]),vmin=0,vmax=cat.max())
for iy,ix in np.ndindex(2,2):ax.text(ix,iy,str(cat[iy,ix]),ha='center',va='center',weight='bold',fontsize=16,color='white' if cat[iy,ix]>.55*cat.max() else ink)
ax.set(xticks=[0,1],xticklabels=['Risk higher','Risk no higher'],yticks=[0,1],yticklabels=['Risk lower','Risk no lower'],xlabel='Higher-generation side vs current axis',ylabel='Opposite side vs current axis')
f.tight_layout();panel(f)
# 51 — common-scale blocks make the observed 1.64× ratio visible.
f,ax=new();vals=[7.808,12.79]
for i,(v,label,col) in enumerate(zip(vals,['20-year generation','Retrofit investment'],[sea,clay])):
 whole=int(v);ax.scatter(np.arange(whole),np.full(whole,i),marker='s',s=66,c=col)
 ax.scatter([whole],[i],marker='s',s=(v-whole)*66,c=col)
 ax.text(13.1,i,f'€{v:.2f}bn',va='center',weight='bold',color=col)
ax.set(yticks=[0,1],yticklabels=['20-year generation','Retrofit investment'],xticks=[],xlim=(-.6,17),ylim=(-.53,1.53));ax.invert_yaxis();ax.spines[['left','bottom']].set_visible(False)
ax.text(5.8,1.34,'One full square = €1 billion',ha='center',fontsize=9)
f.tight_layout();panel(f)
# 52 — all planning scenarios share one monetary axis with the retrofit reference.
f,ax=new();vx=[.06743,.13486,.6743,13.486];oy=np.arange(4)
ax.axvspan(.045,1,color='#eff4ec');ax.scatter(vx[:3],oy[:3],color=sea,s=72,marker='o');ax.scatter(vx[3:],oy[3:],color=clay,s=87,marker='D')
for i,v in enumerate(vx):ax.text(v*1.15,i,f'{v:.3g}',va='center',color=clay if i==3 else ink)
ax.set(xscale='log',xlim=(.045,29),yticks=oy,yticklabels=['0.5% fee','1% fee','5% fee','Full relocation'],xlabel='Portfolio cost (€ billion, log scale)');ax.invert_yaxis()
finish(f,ax,'x')
# 53 — area fixes corresponding to the three increments, not a smoothed curve.
f,ax=new();dx=[(5,10,156),(10,15,296),(15,18,643)]
for (a0,b0,v),col in zip(dx,['#b3cfc0','#65a596',clay]):
 ax.add_patch(plt.Rectangle((a0,0),b0-a0,v,facecolor=col,edgecolor='white'))
 ax.text((a0+b0)/2,v+19,str(v),ha='center',weight='bold')
ax.set(xlim=(4.5,18.5),ylim=(0,746),xticks=[5,10,15,18],xlabel='Mean reduction target (%)',ylabel='€ million per percentage point')
finish(f,ax)
# 54 — show economics and feasibility on their own axes, no dual-y ambiguity.
f,ax=new();a0=np.array([5/32,16/31,24/31,27/31])*100;cost0=[22.80,18.64,18.25,21.75]
for i,(a1,b0,col,label0) in enumerate(zip(cost0,a0,[clay,'#c78d59','#80ab91',sea],['Q1','Q2','Q3','Q4'])):
 ax.scatter(a1,b0,s=124,c=col,edgecolors='white',lw=.8);ax.annotate(label0,(a1,b0),xytext=(7,4),textcoords='offset points',weight='bold')
ax.set(xlim=(16.7,25),ylim=(0,100),xlabel='Median retrofit cost among qualifying farms (€m)',ylabel='Farms reaching 10% reduction (%)')
finish(f,ax)
# 55 — same 5940 case expressed as the retrofit premium plus shared ecological cost.
wsrc=(q/'20261118_论点恢复与图1环绕修订/1121_定点核校/panels.py').read_text('utf-8-sig')
stage={'pd':pd,'np':np,'r':r,'q':q};exec(wsrc[wsrc.index("m=q/'20261112"):wsrc.index('def fa(')],stage)
assert stage['fid']==5940
h0=stage['h'];res0=stage['res'];fee0=stage['fee'];z0=stage['zero'];m0=stage['moved'];valid=stage['eligible']
f,ax=new();res1=np.where(valid&m0,res0+.01*fee0,np.nan)
ax.plot(h0,res1,color=sea,lw=1.6)
base0=res0[~m0].item();ax.axhline(base0,color='#8c7766',ls=':',lw=1)
ax.fill_between(h0,res1,base0,where=res1<base0,color='#d5e8dc',alpha=.86)
j=np.nanargmin(res1);ax.scatter(h0[j],res1[j],color=sea,s=36,zorder=4)
ax.scatter(z0.heading_deg,base0,marker='D',color='#8c7766',s=29,zorder=4)
ax.annotate('€3.44m at 54.7°',(h0[j],res1[j]),xytext=(14,13),textcoords='offset points',fontsize=9)
ax.text(.99,.94,f'Post-build premium: +€{fee0*.99:.2f}m',transform=ax.transAxes,ha='right',color=clay,weight='bold',fontsize=9)
ax.set(xlim=(0,180),xticks=[0,45,90,135,180],xlabel='Array axis, clockwise from north (°)',ylabel='Planning + residual damage (€m)',ylim=(2.9,7.0))
finish(f,ax)
# Consistent ink, warm comparison, and teal benefit throughout the redrawn panels.
warm='#ae593f'; cool='#177e73'; grey='#55636c'; muted='#dbe5e1'
plt.rcParams.update({'font.size':10,'axes.labelsize':11,'xtick.labelsize':10,'ytick.labelsize':10})
def standard(xlabel,ylabel=None):
 f,ax=plt.subplots(figsize=(5.30,2.55))
 ax.set(xlabel=xlabel,ylabel=ylabel);return f,ax
def labeled_dots(ax,x,y,text,col):
 ax.scatter(x,y,c=col,s=57,zorder=3,edgecolors='white',lw=.6)
 for u,v,t in zip(x,y,text):ax.annotate(t,(u,v),xytext=(6,0),textcoords='offset points',va='center',fontsize=9,weight='bold')
# 56: robust station deletion contributions, ordered by the measured share.
f,ax=standard('Generation contribution to variance (%)','Radar station omitted')
ax.axvspan(50,100,color='#edf3ef');ax.axvline(50,ls=':',color=grey);ax.axvline(71.2,c=grey,lw=.9)
seq=np.argsort(vv);ys=np.arange(18)
ax.hlines(ys,50,vv[seq],color='#c3d2cb',lw=.85)
ax.scatter(vv[seq],ys,s=28,c=np.where(vv[seq]>50,cool,warm),zorder=3)
ax.set(xlim=(max(0,vv.min()-6),99),ylim=(-1,18.4),yticks=[0,8,17],yticklabels=['1','9','18'])
ax.text(73,1,'All sites  71.2%',fontsize=9)
finish(f,ax,'x')
# 57: paired cost distributions on common log x, with actual quartiles and medians.
f,ax=standard('Unit electricity cost (€/MWh, log scale)')
groups=[ds.LCOE.to_numpy(),(ds.LCOE+ds.C).to_numpy()]
for i,(v,col) in enumerate(zip(groups,[grey,cool])):
 qq0=np.quantile(v,[.25,.5,.75])
 ax.scatter(v,i+rng.uniform(-.13,.13,len(v)),color=col,s=10,alpha=.34,edgecolors='none')
 ax.hlines(i+.19,qq0[0],qq0[2],lw=4,color=col);ax.scatter(qq0[1],i+.19,marker='D',c=col,s=44)
 ax.annotate(f'€{qq0[1]:.2f}',(qq0[1],i+.19),xytext=(6,5),textcoords='offset points',fontsize=9,weight='bold')
ax.set(xscale='log',ylim=(-.4,1.47),yticks=[0,1],yticklabels=['Generation cost','Including damage'])
finish(f,ax,'x')
# 58: distributions for the high-mortality cohort, preserving all 54 observations.
f,ax=standard('Generation per valid radar day (MWh, log scale)','Damage per MWh quartile')
for i,col in enumerate([cool,'#80ae9b','#d9ad72',warm]):
 v=hi.loc[hi.damage_q.eq(i),'E'].to_numpy();z=np.quantile(v,[.25,.5,.75])
 ax.scatter(v,i+rng.uniform(-.13,.13,len(v)),s=22,c=col,alpha=.72,edgecolors='white',lw=.45)
 ax.hlines(i+.20,z[0],z[2],lw=3,color=col);ax.scatter(z[1],i+.20,c=col,marker='D',s=38)
ax.set(xscale='log',ylim=(-.38,3.49),yticks=range(4),yticklabels=[f'{k}  ·  {n}' for k,n in zip(['Low','Q2','Q3','High'],counts)])
finish(f,ax,'x')
# 59: site-level response with a marginal view of AEP where observations bunch at zero.
f,ax=standard('Annual generation change (%)','Risk reduction (%)')
ax.axvspan(-1,0,color='#f4ede4');ax.axvline(0,c=grey,ls=':',lw=.85)
ax.scatter(lost,zz,s=22,c=np.where(lost>=0,cool,warm),alpha=.66,edgecolors='white',lw=.25)
ax.axhline(0,c=grey,lw=.72)
ax.axhline(5,color=cool,lw=.65,ls=':')
ax.axhspan(5,10,color='#dcebe4',alpha=.32);ax.axhline(10,color='#a9b9b0',lw=.75,ls=':')
ax.set(xscale='symlog',xlim=(-1.1,max(1.1,lost.max()*1.1)),ylim=(-.8,28))
ax.set_xscale('symlog',linthresh=.035)
ax.set_xticks([-1,-.1,0,.1,1],labels=['−1','−0.1','0','0.1','1'])
ax.text(.97,.94,'211 / 214 lower risk',transform=ax.transAxes,ha='right',va='top',weight='bold')
ax.text(.97,.82,'74 sites reduce risk by ≥5%',transform=ax.transAxes,ha='right',fontsize=8,color=cool)
finish(f,ax)
# 60: negative and positive choices on one ordered angle axis.
f,ax=standard('Selected rotation from current axis (°)','Selected farms')
ac=pd.Series(xx).value_counts().sort_index()
ax.axvspan(-10.8,-.5,color='#f4ebe4');ax.axvspan(.5,10.8,color='#e7f0eb')
ax.vlines(ac.index,0,ac,color=np.where(ac.index>0,cool,warm),lw=1.4)
ax.scatter(ac.index,ac,c=np.where(ac.index>0,cool,warm),s=23)
ax.scatter([0],[3],marker='D',c=grey,s=27,zorder=4)
ax.set(xlim=(-10.9,10.9),ylim=(0,83),xticks=[-10,-5,0,5,10],yticks=[0,25,50,75])
ax.text(-6,64,'93 farms',color=warm,ha='center',weight='bold');ax.text(6,64,'118 farms',color=cool,ha='center',weight='bold')
finish(f,ax)
# 61: comparable percentile intervals at five candidate directions.
f,ax=standard('Rotation from current axis (°)','Annual generation change (%)')
sub=pA.loc[:,[-10,-5,0,5,10]].quantile([.05,.25,.50,.75,.95])
for ang in sub:
 a1,b1,m1,c1,d1=sub[ang]
 ax.vlines(ang,a1,d1,color=grey,lw=1.1);ax.vlines(ang,b1,c1,color=cool,lw=7)
 ax.scatter(ang,m1,c='white',edgecolors=cool,s=35,zorder=3)
ax.axhline(0,color=grey,ls=':',lw=.8);ax.axhline(-1,color=warm,lw=.75,ls=':')
ax.set(xlim=(-11.1,11.1),xticks=sub.columns)
ax.text(.97,.05,'Outer: P5–P95  ·  Thick: P25–P75',transform=ax.transAxes,ha='right',fontsize=8)
finish(f,ax)
# 62: magnify the density core; a full-span overview preserves all tails.
f,ax=standard('log₁₀ |conditional collision contribution|','log₁₀ |passage contribution|')
vals=[]
for name,col,mark in [('spring',cool,'o'),('autumn',warm,'^')]:
 t=de.loc[de.season.eq(name)]
 xx1=np.log10(t.conditional_component.abs().clip(lower=1e-15)); yy1=np.log10(t.passage_component.abs().clip(lower=1e-15))
 vals.append((xx1,yy1,col,mark,f'{name.title()}  {(yy1>xx1).sum()}/214'))
allv=np.concatenate([np.r_[a,b] for a,b,*_ in vals]);lo,hi1=np.quantile(allv,[.025,.99]);lo-=.15;hi1+=.12
for x0,y0,col,mark,lab in vals:ax.scatter(x0,y0,c=col,marker=mark,s=17,alpha=.50,edgecolors='none',label=lab)
ax.plot([lo,hi1],[lo,hi1],c=grey,ls=':',lw=.85)
ax.set(xlim=(lo,hi1),ylim=(lo,hi1));ax.legend(frameon=False,fontsize=8,loc='upper left')
ins=ax.inset_axes([.66,.08,.30,.33],facecolor='#fafbf9')
for x0,y0,col,mark,_ in vals:ins.scatter(x0,y0,c=col,marker=mark,s=3,alpha=.52,edgecolors='none')
ins.set(xticks=[],yticks=[],title='Full range');ins.title.set_fontsize(7)
finish(f,ax)
# 63: joint spring/autumn signs distinguish reversal from unchanged cases.
f,ax=standard('Rotation from current axis (°)','Spring vs autumn')
m=[]
for ang in [1,5,10]:
 z=season[season.angle.eq(ang)]
 opp=int(z.opposite.sum());m.append([opp,125-opp])
m=np.array(m).T
ax.imshow(m,aspect='auto',cmap=LinearSegmentedColormap.from_list('sign',['#edf2ec','#b6ccc0',cool]),vmin=0,vmax=125)
for i,j in np.ndindex(m.shape):ax.text(j,i,f'{m[i,j]}/125',ha='center',va='center',color='white' if m[i,j]>70 else ink,fontsize=13,weight='bold')
ax.set(xticks=[0,1,2],xticklabels=['+1°','+5°','+10°'],yticks=[0,1],yticklabels=['Opposite','No reversal'])
f.tight_layout();panel(f)
# 64: place each complete ±10° comparison into the relevant quadrant.
f,ax=standard('Risk reduction on higher-generation side (%)','Reduction on opposite side (%)')
lim=max(np.abs(xv).max(),np.abs(yv).max())*1.03
ax.fill_between([-lim,0],0,lim,color='#e9f1eb')
ax.axhline(0,c=grey,lw=.8);ax.axvline(0,c=grey,lw=.8);ax.plot([-lim,lim],[-lim,lim],ls=':',lw=.65,color='#89928f')
rev=pp.reversal.to_numpy()
ax.scatter(xv[~rev],yv[~rev],s=17,c=grey,alpha=.42,edgecolors='none')
ax.scatter(xv[rev],yv[rev],s=24,c=cool,alpha=.72,edgecolors='none')
ax.set(xlim=(-lim,lim),ylim=(-lim,lim));ax.text(.04,.93,'80 sites cross baseline',transform=ax.transAxes,color=cool,weight='bold')
ax.text(.04,.83,'Higher output, higher risk on that side',transform=ax.transAxes,fontsize=8,color=cool)
f.tight_layout();panel(f)
# 65: illustrate two actual cost components on a shared monetary scale.
f,ax=standard('Cost (€ billion)')
ax.axvspan(7.808,12.79,color='#f5e9df')
ax.hlines([1,0],0,[7.808,12.79],color=[cool,warm],lw=2)
labeled_dots(ax,[7.808,12.79],[1,0],['7.81','12.79'],[cool,warm])
ax.annotate('1.64×',(10.18,.51),ha='center',color=warm,weight='bold')
ax.set(xlim=(0,15),ylim=(-.45,1.45),yticks=[0,1],yticklabels=['Retrofit investment','20-year generation'])
finish(f,ax,'x')
# 66: fee fractions and monetary amount on the same log axis.
f,ax=standard('Cost for the same target layout (€ billion)')
x0=[.06743,.13486,.6743,13.486]; y0=np.arange(4)[::-1]
ax.axvspan(.045,1,color='#e8f2ed');ax.axvline(1,c=grey,ls=':',lw=.75)
labeled_dots(ax,x0,y0,['0.067','0.135','0.674','13.49'],[cool,cool,cool,warm])
ax.set(xscale='log',xlim=(.046,28),ylim=(-.39,3.4),yticks=y0,yticklabels=['Planning · 0.5%','Planning · 1%','Planning · 5%','Post-build relocation'])
finish(f,ax,'x')
# 67: discrete interval costs with endpoints visible.
f,ax=standard('Additional cost (€m per percentage point)','Reduction target interval')
v=[156,296,643];yy=[2,1,0]
ax.hlines(yy,0,v,color='#c5d5cc',lw=1.6)
labeled_dots(ax,v,yy,['156','296','643'],[cool,cool,warm])
ax.set(xlim=(0,746),ylim=(-.48,2.48),yticks=yy,yticklabels=['5% to 10%','10% to 15%','15% to 18%'])
finish(f,ax,'x')
# 68: observed group values with an explicit four-category key.
f,ax=standard('Median retrofit cost among qualifying farms (€m)','Farms reaching 10% reduction (%)')
for j,(px,py,co,n,N) in enumerate(zip(cost0,a0,[warm,'#c28c64','#72a792',cool],[5,16,24,27],[32,31,31,31])):
 ax.scatter(px,py,marker=['o','s','^','D'][j],s=80,color=co,edgecolors='white',lw=.6)
 ax.annotate(f'Q{j+1}  {n}/{N}',(px,py),xytext=(6,4),textcoords='offset points',fontsize=9,weight='bold')
ax.set(xlim=(16.9,25),ylim=(0,100))
finish(f,ax)
# 69: comparable heading curves, separate ranges with identical tick spacing.
f,axs=plt.subplots(2,1,figsize=(5.3,2.85),sharex=True)
for k,(ax,fee,col) in enumerate(zip(axs,[fee0,fee0*.01],[warm,cool])):
 v=np.where(valid&m0,res0+fee,np.nan)
 ax.plot(h0,v,color=col,lw=1.35)
 i=np.nanargmin(v);ax.scatter(h0[i],v[i],s=24,c=col,zorder=3)
 ax.axvline(h0[i],c='#9caeaa',ls=':',lw=.75);ax.grid(axis='y',color='#e5ebe7')
 ax.set(ylim=(23.5,28.0) if k==0 else (2.8,7.3),yticks=[24,26,28] if k==0 else [3,5,7])
 ax.text(.99,.86,('Post-build' if k==0 else 'Planning')+f'   €{v[i]:.2f}m',ha='right',transform=ax.transAxes,color=col,fontsize=9,weight='bold')
 if k==1:
  ax.axhline(base0,color=grey,ls=':',lw=.65)
  ax.scatter(z0.heading_deg,base0,s=22,marker='D',color=grey,zorder=4)
axs[-1].set(xlim=(0,180),xticks=[0,45,90,135,180],xlabel='Array axis, clockwise from north (°)')
f.supylabel('20-year cost (€m)',fontsize=10);f.tight_layout(pad=.6);panel(f)
# 70: distribution and robustness on the same 0–100% share scale.
f,ax=standard('Generation contribution to between-farm variance (%)')
vert=np.linspace(-.12,.12,len(vv))
ax.axvspan(50,100,color='#eaf2ec')
ax.axvline(50,ls=':',lw=1,c=grey)
ax.scatter(np.sort(vv),vert,s=27,c=np.where(np.sort(vv)>50,cool,warm),edgecolors='none')
ax.scatter([71.2],[1],marker='D',s=77,c=ink)
ax.annotate('71.2%',(71.2,1),xytext=(9,0),textcoords='offset points',va='center',weight='bold')
ax.set(xlim=(31,99),ylim=(-.45,1.4),yticks=[0,1],yticklabels=['18 radar omissions','Full sample'])
ax.text(52,.36,'17 of 18 above 50%',color=cool,fontsize=9)
finish(f,ax,'x')
# 71: empirical ranked pairs by added damage, with reference medians.
f,ax=standard('216 farms ranked by added damage per MWh','Unit cost (€/MWh)')
ds2=ds.sort_values('C');iii=np.arange(1,217);bb0=ds2.LCOE.to_numpy();bb1=(ds2.LCOE+ds2.C).to_numpy()
ax.vlines(iii,bb0,bb1,lw=.6,color='#bfd9cf')
ax.scatter(iii,bb0,c=grey,s=7,label='Generation')
ax.scatter(iii,bb1,c=cool,s=8,label='Including damage')
ax.axhline(np.median(bb1),color=warm,ls=':',lw=.9)
ax.annotate('€46.14/MWh median',(104,np.median(bb1)),xytext=(0,25),textcoords='offset points',ha='center',fontsize=8,arrowprops={'arrowstyle':'-','color':warm,'lw':.7})
ax.set(yscale='log',xlim=(0,217),xticks=[1,54,108,162,216])
ax.legend(loc='upper left',frameon=False,fontsize=8)
finish(f,ax)
# 72: same angle axis and farm-count magnitude, split by sign.
f,ax=standard('Selected rotation from current axis (°)','Farm count by rotation side')
ac=pd.Series(xx).value_counts().sort_index()
for side,col,lbl in [(-1,warm,'Negative rotation'),(1,cool,'Positive rotation')]:
 v=ac[ac.index*side>0]; ny=v.to_numpy()*side
 ax.vlines(v.index,0,ny,color=col,lw=1.05)
 ax.scatter(v.index,ny,s=22,c=col,label=lbl)
ax.scatter(0,0,c=grey,s=24,marker='D',zorder=4);ax.text(.44,6,'3 unchanged',fontsize=8)
ax.axhline(0,c=grey,lw=.65)
ax.annotate('93 total',(-5,-55),ha='center',color=warm,weight='bold')
ax.annotate('118 total',(5,55),ha='center',color=cool,weight='bold')
ax.set(xlim=(-11,11),ylim=(-79,82),xticks=[-10,-5,0,5,10],yticks=[-75,-50,-25,0,25,50,75],yticklabels=['75','50','25','0','25','50','75'])
finish(f,ax)
# 73: selected-angle generation response by candidate angle, as site densities.
f,ax=standard('Candidate rotation from current axis (°)','Annual generation change (%)')
for ang in [-10,-5,0,5,10]:
 v=pA[ang].to_numpy()
 if ang==0:
  ax.scatter(0,0,c=grey,s=29,zorder=5);continue
 rain(ax,v,ang,cool if ang>0 else warm,half=.66)
ax.axhline(-1,color=warm,lw=.9,ls=':');ax.axhline(0,c=grey,lw=.8)
ax.set(xlim=(-11.25,11.25),ylim=(min(-1.06,pA[[-10,-5,5,10]].to_numpy().min()*.96),pA[[-10,-5,5,10]].to_numpy().max()*1.07),xticks=[-10,-5,0,5,10])
finish(f,ax)
# 74: interval-sized overlap of the seasonal reversal sets.
f,ax=standard('Farms with reversal under equal seasonal passage','Candidate rotation')
tot=[19,23,27]; yy=[2,1,0]
for j,(n,y) in enumerate(zip(tot,yy)):
 ids=np.arange(n)
 ax.scatter(ids%14, y+(ids//14)*.18,c=[warm,cool,cool][j],marker='s',s=41)
 ax.text(14.0,y+.08,f'{n} / 125',weight='bold',va='center')
ax.set(xlim=(-.75,18.8),ylim=(-.45,2.58),yticks=yy,yticklabels=['+1°','+5°','+10°'],xticks=[])
ax.spines[['left','bottom']].set_visible(False)
f.tight_layout();panel(f)
# 75: source-specific baseline and cost marks after the author requested clearer shapes.
f,ax=standard('Cost of the portfolio (€ billion)')
vals=np.array([7.808,12.79]); ypos=np.array([0,1])
ax.axvspan(vals[0],vals[1],color='#f4e7dd');ax.scatter(vals,ypos,s=[155,240],c=[cool,warm],edgecolors='white',zorder=3)
ax.plot(vals,ypos,c='#9b786a',ls=':',lw=1)
for x0,y0,txt0 in zip(vals,ypos,['€7.81bn','€12.79bn']):ax.annotate(txt0,(x0,y0),xytext=(7,6),textcoords='offset points',fontsize=9,weight='bold')
ax.text(10.4,.39,'1.64×',weight='bold',color=warm)
ax.set(xlim=(4.9,15.8),ylim=(-.45,1.5),yticks=ypos,yticklabels=['20-year generation','New retrofit'])
finish(f,ax,'x')
# 76: percentage of an identical relocation benchmark and absolute amounts.
f,ax=standard('Share of full relocation cost (%; log scale)')
x0=[.5,1,5,100]; row=[3,2,1,0]
ax.hlines(row,.32,x0,colors=['#bed4c9']*3+['#d6b2a3'],lw=2)
labeled_dots(ax,x0,row,['€0.067bn','€0.135bn','€0.674bn','€13.49bn'],[cool,cool,cool,warm])
ax.set(xscale='log',xlim=(.32,245),ylim=(-.35,3.35),yticks=row,yticklabels=['Early · low','Early · central','Early · high','After construction'],xticks=[.5,1,5,100],xticklabels=['0.5','1','5','100'])
finish(f,ax,'x')
# 77: marginal cost as the position and area of an independently measured interval.
f,ax=standard('Additional reduction interval','€m per additional percentage point')
yy=[156,296,643];xx0=[0,1,2]
ax.scatter(xx0,yy,c=[cool,cool,warm],s=[135,218,410],edgecolors='white',lw=.8,zorder=3)
for x2,y2 in zip(xx0,yy):ax.text(x2+.14,y2,str(y2),va='center',weight='bold')
ax.set(xlim=(-.55,2.6),ylim=(0,740),xticks=xx0,xticklabels=['5 → 10%','10 → 15%','15 → 18%'])
finish(f,ax)
# 78: feasibility and cost on separate, aligned quantitative axes.
f,axs=plt.subplots(1,2,figsize=(5.3,2.55),sharey=True)
qs=np.arange(4);cols=[warm,'#c08f66','#75a28d',cool]
for ax,values,xlabel in zip(axs,[a0,cost0],['Share reaching 10% (%)','Median cost (€m)']):
 ax.scatter(values,qs,c=cols,s=58,zorder=3);ax.grid(axis='x',c='#e8ebe8')
 ax.set(xlabel=xlabel,yticks=qs,yticklabels=['Q1','Q2','Q3','Q4'],ylim=(-.4,3.42))
axs[0].set(xlim=(0,103));axs[1].set(xlim=(16,24));f.tight_layout(pad=.65);panel(f)
# 79: common full monetary scale with gains from choosing a different heading.
f,ax=standard('Array axis, clockwise from north (°)','20-year cost (€m)')
for fee,col,name in [(fee0,warm,'After construction'),(.01*fee0,cool,'Before construction')]:
 v=np.where(valid&m0,res0+fee,np.nan);i=np.nanargmin(v)
 ax.plot(h0,v,color=col,lw=1.6,label=name)
 ax.scatter(h0[i],v[i],c=col,s=35,zorder=3)
 ax.annotate(f'€{v[i]:.2f}m',(h0[i],v[i]),xytext=(8,(-13 if fee==fee0 else 8)),textcoords='offset points',color=col,fontsize=9,weight='bold')
ax.set(xticks=[0,45,90,135,180],ylim=(0,31),xlim=(0,180))
ax.scatter(z0.heading_deg,base0,c=grey,marker='D',s=24,zorder=3)
ax.legend(fontsize=8,frameon=False,loc='center right')
finish(f,ax)
# 80: show the two complementary contributions on one scale and add the sensitivity strip.
f,ax=plt.subplots(figsize=(5.3,2.55));figgrey='#4a555b'
ax.barh(1,71.2,left=0,height=.33,color=cool)
ax.barh(1,28.8,left=71.2,height=.33,color=warm)
ax.text(35.6,1,'Generation  71.2%',ha='center',va='center',color='white',fontsize=10,weight='bold')
ax.text(85.6,1,'Mortality  28.8%',ha='center',va='center',color='white',fontsize=9.2,weight='bold')
z=np.sort(vv);jb=np.linspace(-.13,.13,len(z))
ax.scatter(z,.23+jb,c=np.where(z>=50,cool,warm),s=22,edgecolors='white',lw=.37,zorder=3)
ax.axvline(50,ls=':',color=figgrey,lw=.9,ymin=.04,ymax=.53)
ax.text(1,.43,'Leave one radar out',color=figgrey,fontsize=9)
ax.text(1,-.09,'Generation contributed more in 17 of 18 checks',color=figgrey,fontsize=9)
ax.set(xlim=(0,100),ylim=(-.25,1.35),xticks=[0,25,50,75,100],yticks=[],xlabel='Share of between-farm variance (%)')
ax.spines['left'].set_visible(False);f.tight_layout(pad=.7);panel(f)
# 81: compare amount and excess using a single zero-based cost ruler.
f,ax=standard('Cost (€ billion)')
a1,b1=7.808,12.79
for y,u,col in [(1,a1,cool),(0,b1,warm)]:
 ax.hlines(y,0,u,color=col,lw=9,alpha=.80)
 ax.scatter(u,y,c=col,s=33,zorder=4)
 ax.text(u+.28,y,f'{u:.2f}',va='center',color=ink,weight='bold')
ax.annotate('',xy=(b1,.51),xytext=(a1,.51),arrowprops={'arrowstyle':'<->','color':warm,'lw':1.2})
ax.text((b1+a1)/2,.64,'€4.98bn more',ha='center',color=warm,fontsize=9,weight='bold')
ax.set(xlim=(0,14.5),ylim=(-.35,1.37),yticks=[1,0],yticklabels=['20-year generation','New retrofit'])
finish(f,ax,'x')
# 82: compare all planning fees with retrofit in a single horizontal monetary measure.
f,ax=standard('Adjustment cost for the same layout (€ million)')
amount=[67.43,134.86,674.30,13485.93]
yy=[3,2,1,0]; ax.axvspan(40,1000,color='#eaf2ec')
for k,(v,y) in enumerate(zip(amount,yy)):
 col=cool if k<3 else warm
 ax.scatter(v,y,s=62 if k<3 else 94,marker='o' if k<3 else 'D',c=col,linewidth=.6,edgecolor='white',zorder=3)
 ax.text(v*1.13,y,format(v,',.0f'),va='center',fontsize=9,color=ink,weight='bold')
ax.set(xscale='log',xlim=(40,30500),ylim=(-.42,3.42),yticks=yy,yticklabels=['Planning · 0.5%','Planning · 1%','Planning · 5%','After construction'])
finish(f,ax,'x')
# 83: each interval is plotted as an independent cost increment, with no fitted derivative.
f,ax=standard('Average risk-reduction target (%)','€m per extra percentage point')
for (l,r0,z,col) in [(5,10,156,'#7eaa99'),(10,15,296,cool),(15,18,643,warm)]:
 ax.hlines(z,l,r0,color=col,lw=8,alpha=.90)
 ax.plot([l,r0],[z,z],'|',color=col,ms=10)
 ax.text((l+r0)/2,z+22,f'{z}',ha='center',color=col,weight='bold')
ax.set(xlim=(4.4,18.6),ylim=(0,750),xticks=[5,10,15,18],yticks=[0,200,400,600])
finish(f,ax)
# 84: four concentration groups on one cost axis and their explicit qualifying denominators.
costdat=pd.read_csv(q/'20261118_论点恢复与图1环绕修订/方向集中度_共同削减目标逐场核对.csv')
costdat=costdat.loc[costdat.target.eq(10)&~costdat.farm_id.isin([2929,3416])].copy()
costdat['group']=pd.qcut(costdat.hhi,4,labels=[1,2,3,4])
den=[32,31,31,31];hit=[5,16,24,27]
assert len(costdat)==125 and costdat.groupby('group',observed=True).cost.count().tolist()==hit
f,ax=standard('Minimum retrofit cost (€m, log scale)')
for j,col in enumerate([warm,'#bd845d','#72a18d',cool]):
 v=costdat.loc[costdat.group.eq(j+1),'cost'].dropna().to_numpy()/1e6
 assert np.isclose(np.median(v),cost0[j],atol=.01)
 lo0,md,hi0=np.quantile(v,[.25,.5,.75])
 ax.scatter(v,j+rng.uniform(-.10,.09,len(v)),s=12,color=col,alpha=.65,edgecolors='none')
 ax.hlines(j+.15,lo0,hi0,color=col,lw=3.2);ax.scatter(md,j+.15,marker='D',s=37,color=col,zorder=4)
ax.set(xscale='log',ylim=(-.42,3.43),yticks=range(4),yticklabels=[f'Q{i+1} · {k}/{n}' for i,(k,n) in enumerate(zip(hit,den))])
ax.invert_yaxis()
finish(f,ax,'x')
# 85: stage-specific costs compared with the 20-year cost of leaving the existing layout in place.
f,ax=standard('Array axis, clockwise from north (°)','20-year cost (€m)')
for fee,col,lab in [(fee0,warm,'After construction'),(.01*fee0,cool,'Before construction')]:
 yy=np.where(valid&m0,res0+fee,np.nan);ix=np.nanargmin(yy)
 ax.plot(h0,yy,color=col,lw=1.6)
 ax.scatter(h0[ix],yy[ix],s=32,c=col,zorder=4)
 ax.text(101,27.9 if fee==fee0 else 8.65,f'{lab} · €{yy[ix]:.2f}m min.',color=col,ha='center',fontsize=8.6,weight='bold')
 if fee==fee0:
  upper=yy
 else:
  lower=yy
ax.fill_between(h0,lower,upper,color='#e8d2c6',alpha=.5)
ax.fill_between(h0,lower,base0,where=lower<base0,color='#8ebfab',alpha=.48)
ax.axhline(base0,color=grey,lw=.86,ls=':')
ax.scatter(z0.heading_deg,base0,marker='D',color=grey,s=24,zorder=4)
ax.text(176,1.05,'Keep current: €5.80m',ha='right',fontsize=8.4,color=grey)
ax.text(120,16.1,'€20.74m relocation premium',ha='center',fontsize=8.6,color=warm,weight='bold')
ax.set(xlim=(0,180),ylim=(0,32),xticks=[0,45,90,135,180],yticks=[0,10,20,30])
finish(f,ax)
# 86: both variance contributions, observed full-sample markers and radar-omission ranges.
f,ax=standard('Contribution to between-farm variance (%)')
for y,v,full,col in [(1,vv,71.2,cool),(0,100-vv,28.8,warm)]:
 vv1=np.sort(v)
 ax.hlines(y,vv1.min(),vv1.max(),color=col,lw=1.3,alpha=.55)
 ax.scatter(vv1,y+np.resize([-.059,0,.059],18),s=21,facecolors='white',edgecolors=col,lw=.85,zorder=3)
 ax.scatter(full,y,marker='D',s=65,c=col,edgecolors='white',zorder=4)
 ax.annotate(f'{full:.1f}%',(full,y),xytext=(0,11),textcoords='offset points',ha='center',color=col,weight='bold')
ax.axvline(50,color=grey,ls=':',lw=.8)
ax.set(xlim=(0,100),ylim=(-.41,1.57),yticks=[0,1],yticklabels=['Collision mortality','Generation'],xticks=[0,25,50,75,100])
finish(f,ax,'x')
# 87: common angle scale; widen and emphasize the actual stems.
f,ax=standard('Selected rotation from current axis (°)','Farms on either side')
ac=pd.Series(xx).value_counts().sort_index()
for side,col in [(-1,warm),(1,cool)]:
 v=ac[ac.index*side>0]; y=v.to_numpy()*side
 ax.axvspan(-10.35,-.38,color='#f3e8e0',zorder=0) if side<0 else ax.axvspan(.38,10.35,color='#e4f0ea',zorder=0)
 ax.vlines(v.index,0,y,color=col,lw=1.8);ax.scatter(v.index,y,c=col,s=37,zorder=4)
 ax.text(5.5*side,57*side,('118' if side>0 else '93')+' farms',ha='center',color=col,weight='bold')
ax.axhline(0,c=grey,lw=.75);ax.scatter(0,0,s=35,marker='D',color=grey,zorder=4)
ax.annotate('3 unchanged',(0,0),xytext=(0,17),textcoords='offset points',ha='center',fontsize=8)
ax.set(xlim=(-10.43,10.43),ylim=(-72,80),xticks=[-10,-5,0,5,10],yticks=[-60,-30,0,30,60],yticklabels=[60,30,0,30,60]);finish(f,ax)
# 88: full distributions with a nonlinear symmetric vertical scale to expand the centre.
f,ax=standard('Candidate rotation (°)','Annual generation change (%)')
for j,angle in enumerate([-10,-5,0,5,10]):
 v=pA[angle].to_numpy()
 if angle==0:ax.scatter(j,0,c=grey,s=39,zorder=5);continue
 trans=np.sign(v)*np.log10(1+abs(v)/.03)
 rain(ax,trans,j,cool if angle>0 else warm,half=.34)
marks=np.array([-1,-.3,-.1,-.03,0,.03,.1,.3,1])
y=np.sign(marks)*np.log10(1+abs(marks)/.03)
ax.set(xlim=(-.40,4.54),xticks=range(5),xticklabels=['−10','−5','0','+5','+10'],yticks=y,yticklabels=[f'{n:g}' for n in marks])
ax.axhline(0,c=grey,lw=.75);ax.axhline(y[0],c=warm,lw=.85,ls=':');finish(f,ax)
# 89: open margins for the evidence label; use an identical nonlinear transform on both axes.
f,ax=standard('Reduction on higher-generation side (%)','Reduction on opposite side (%)')
def stretch(x):return np.sign(x)*np.log10(1+np.abs(x)/1.5)
x1,y1=stretch(xv),stretch(yv);vmax=max(np.abs(x1).max(),np.abs(y1).max())+.045
ax.fill_between([-vmax,0],0,vmax,color='#e7f1ec')
ax.axvline(0,c=grey,lw=.63);ax.axhline(0,c=grey,lw=.63);ax.plot([-vmax,vmax],[-vmax,vmax],ls=':',lw=.65,c='#83918a')
rev=pp.reversal.to_numpy()
ax.scatter(x1[~rev],y1[~rev],s=23,c=grey,alpha=.47,edgecolors='white',lw=.22)
ax.scatter(x1[rev],y1[rev],s=27,c=cool,alpha=.77,edgecolors='white',lw=.23)
tx=np.array([-20,-5,0,5,20]);ax.set(xlim=(-vmax,vmax),ylim=(-vmax,vmax),xticks=stretch(tx),yticks=stretch(tx),xticklabels=tx,yticklabels=tx)
ax.set_title('80 sites cross the current-layout risk level',loc='left',color=cool,fontsize=9,pad=6)
finish(f,ax)
# 90: area-proportional comparison identifies the gap without using two parallel bars.
f,ax=plt.subplots(figsize=(5.3,2.55))
from matplotlib.patches import Circle
for x0,v,col,txt in [(1.0,7.808,cool,'20-year generation'),(3.27,12.79,warm,'New retrofit')]:
 rad=.80*np.sqrt(v/12.79)
 ax.add_patch(Circle((x0,1),rad,facecolor=col,edgecolor='none',alpha=.88))
 ax.text(x0,1,f'€{v:.2f}bn',ha='center',va='center',color='white',weight='bold',fontsize=11)
 ax.text(x0,.005,txt,ha='center',va='top',fontsize=9)
ax.annotate('1.64×',xy=(2.36,1),xytext=(1.72,1),ha='left',va='center',color=ink,weight='bold')
ax.set(xlim=(.03,4.21),ylim=(-.28,1.94),aspect='equal');ax.axis('off')
f.tight_layout(pad=.25);panel(f)
# 91: absolute cost comparison on one log ruler, staged by horizontal lanes.
f,ax=standard('Portfolio adjustment cost (€ million, log scale)')
for y,label,bounds,col in [(1,'Before construction',(67.43,674.30),cool),(0,'After construction',(13485.93,13485.93),warm)]:
 ax.axhspan(y-.24,y+.24,color='#edf4ef' if y else '#f5eae4')
 ax.hlines(y,*bounds,color=col,lw=2)
for v,lab,dy in [(67.43,'€67m',9),(134.86,'€135m',-17),(674.30,'€674m',9)]:
 ax.scatter(v,1,s=45,c=cool,zorder=4);ax.annotate(lab,(v,1),xytext=(0,dy),textcoords='offset points',ha='center',fontsize=9,color=cool,weight='bold')
ax.scatter(13485.93,0,s=75,marker='D',c=warm,zorder=4)
ax.annotate('€13.49bn',(13485.93,0),xytext=(-4,9),textcoords='offset points',ha='right',color=warm,weight='bold')
ax.set(xscale='log',xlim=(38,29000),ylim=(-.32,1.36),yticks=[0,1],yticklabels=['After construction','Before construction'],xticks=[100,1000,10000],xticklabels=['100','1,000','10,000'])
finish(f,ax,'x')
# 92: graph the increment as three short segments; slope is the tabulated marginal cost.
f,ax=standard('Extra reduction (percentage points)','Extra cost (€ million)')
for interval,n,unit,col in [('5% → 10%',5,156,'#79a594'),('10% → 15%',5,296,cool),('15% → 18%',3,643,warm)]:
 ax.plot([0,n],[0,n*unit],marker='o',markevery=[1],ms=5,color=col,lw=1.9,label=interval)
 ax.annotate(str(unit),(n,n*unit),xytext=(5,0),textcoords='offset points',va='center',color=col,fontsize=9,weight='bold')
ax.set(xlim=(0,6.25),ylim=(0,2200),xticks=[0,1,2,3,4,5])
ax.legend(frameon=False,loc='upper left',fontsize=8,title='Target interval',title_fontsize=8)
finish(f,ax)
# 93: join the four qualification rates to the individual cost observations with a shared row.
f,axs=plt.subplots(1,2,figsize=(5.3,2.55),sharey=True,gridspec_kw={'width_ratios':[1,1.5]})
for j,(k,n,col) in enumerate(zip(hit,den,[warm,'#bd845d','#72a18d',cool])):
 a1=100*k/n;v=costdat.loc[costdat.group.eq(j+1),'cost'].dropna().to_numpy()/1e6
 axs[0].hlines(j,0,a1,color=col,lw=2);axs[0].scatter(a1,j,c=col,s=45,zorder=4)
 axs[0].text(a1+3,j,f'{k}/{n}',va='center',fontsize=8,color=ink)
 axs[1].scatter(v,j+rng.uniform(-.09,.09,len(v)),c=col,s=13,alpha=.68,edgecolors='none')
 axs[1].scatter(np.median(v),j+.15,c=col,marker='D',s=34,zorder=4)
for ax in axs:ax.grid(axis='x',color='#e8ebe8')
axs[0].set(xlim=(0,116),xticks=[0,50,100],xlabel='Farms reaching 10% (%)',yticks=range(4),yticklabels=['Q1','Q2','Q3','Q4'],ylim=(-.34,3.38))
axs[0].invert_yaxis()
axs[1].set(xscale='log',xlabel='Cost at 10% target (€m)')
f.tight_layout(pad=.6);panel(f)
# 94: retain the circle/diamond grammar and add the middle-half interval.
f,ax=standard('Contribution to between-farm variance (%)')
for y,v,full,col in [(1,vv,71.2,cool),(0,100-vv,28.8,warm)]:
 vv1=np.sort(v);q0,q1=np.quantile(vv1,[.25,.75])
 ax.hlines(y,vv1.min(),vv1.max(),color=col,lw=1.35,alpha=.6)
 ax.hlines(y,q0,q1,color=col,lw=6,alpha=.26)
 ax.scatter(vv1,y+np.resize([-.059,0,.059],18),s=21,facecolors='white',edgecolors=col,lw=.85,zorder=3)
 ax.scatter(full,y,marker='D',s=65,c=col,edgecolors='white',zorder=4)
 ax.annotate(f'{full:.1f}%',(full,y),xytext=(0,11),textcoords='offset points',ha='center',color=col,weight='bold')
ax.axvline(50,color=grey,ls=':',lw=.8)
ax.text(98,.48,'17 of 18 omissions: generation > 50%',ha='right',color=grey,fontsize=8.5)
ax.set(xlim=(0,100),ylim=(-.41,1.57),yticks=[0,1],yticklabels=['Collision mortality','Generation'],xticks=[0,25,50,75,100])
finish(f,ax,'x')
# 95: keep the high-mortality distribution and print each group's generation median.
f,ax=standard('Generation per valid radar day (MWh, log scale)','Damage per MWh quartile')
for i,col in enumerate([cool,'#80ae9b','#d9ad72',warm]):
 v=hi.loc[hi.damage_q.eq(i),'E'].to_numpy();z=np.quantile(v,[.25,.5,.75])
 ax.scatter(v,i+rng.uniform(-.13,.13,len(v)),s=22,c=col,alpha=.72,edgecolors='white',lw=.45)
 ax.hlines(i+.13,z[0],z[2],lw=3,color=col);ax.scatter(z[1],i+.13,c=col,marker='D',s=38)
 ax.annotate(f'{z[1]:.1f}',(z[1],i+.13),xytext=(1,6),textcoords='offset points',ha='center',color=col,fontsize=8.5,weight='bold')
ax.set(xscale='log',ylim=(-.41,3.58),yticks=range(4),yticklabels=[f'{k}  ·  {n}' for k,n in zip(['Low','Q2','Q3','High'],counts)])
finish(f,ax,'x')
# 96: aggregate visual crowding into count cells with symmetric transformed generation.
from matplotlib.colors import PowerNorm
f,ax=standard('Annual generation change (%)','Risk reduction (%)')
def nearzero(x):return np.sign(x)*np.log10(1+abs(x)/.035)
ux=nearzero(lost); tx=np.array([-1,-.3,-.1,0,.1,.3,1])
hb=ax.hexbin(ux,zz,gridsize=(21,14),mincnt=1,cmap=LinearSegmentedColormap.from_list('hex',['#daebe2',cool,'#123d36']),norm=PowerNorm(.70),linewidths=.18,edgecolors='white')
ax.axvline(0,color=grey,ls=':',lw=.8);ax.axhline(5,color=warm,ls=':',lw=.75)
ax.plot([0],[0],color=warm,marker='D',ms=4,zorder=4)
ax.set(xlim=(nearzero(-1.12),nearzero(max(1.18,lost.max()+.14))),ylim=(-.7,28),xticks=nearzero(tx),xticklabels=[f'{k:g}' for k in tx])
ax.text(.98,.94,'211 / 214 reduce risk',transform=ax.transAxes,ha='right',va='top',weight='bold')
ax.text(.98,.80,'3 at the original layout',transform=ax.transAxes,ha='right',va='top',fontsize=8,color=warm)
cb=f.colorbar(hb,ax=ax,aspect=17,pad=.02);cb.set_label('Farms',fontsize=9);cb.ax.tick_params(labelsize=8)
finish(f,ax)
# 97: reference level and excess read cumulatively; only the full value is labeled retrofit.
f,ax=standard('Cost (€ billion)')
base1,end1=7.808,12.790
ax.barh([1],[base1],height=.29,color=grey,zorder=3)
ax.barh([0],[base1],height=.29,color='#c6ddd4',zorder=3)
ax.barh([0],[end1-base1],left=[base1],height=.29,color=warm,zorder=3)
ax.axvline(base1,color=grey,ls=':',lw=.8)
ax.text(.36,1,'€7.81bn',color='white',va='center',weight='bold')
ax.text((base1+end1)/2,0,'+€4.98bn',color='white',ha='center',va='center',weight='bold')
ax.text(end1+.18,0,'€12.79bn',va='center',fontsize=8.8,weight='bold')
ax.set(xlim=(0,15.4),ylim=(-.42,1.43),yticks=[0,1],yticklabels=['New retrofit','20-year generation'])
finish(f,ax,'x')
# 98: on a common monetary scale; a detail view is reserved for the planning costs.
f,ax=standard('Cost of achieving identical layouts (€ billion)')
ax.barh([0,1],[13.48593,.13486],color=[warm,cool],height=.30)
ax.set(xlim=(0,15.3),ylim=(-.35,2.26),yticks=[0,1],yticklabels=['Post-build relocation','Planning · 1%'])
ax.text(13.58,0,'13.49',va='center',fontsize=9,weight='bold',color=warm)
ax.text(.42,1,'0.135',va='center',fontsize=9,weight='bold',color=cool)
ins=ax.inset_axes([.37,.50,.59,.46],facecolor='#f2f6f3')
t=[.06743,.13486,.67430];ins.scatter(t,[0,1,2],c=cool,s=19)
for v,y in zip(t,[0,1,2]):ins.text(v+.036,y,f'{v:.3f}',va='center',fontsize=7)
ins.set(xlim=(0,.86),ylim=(-.46,2.43),yticks=[0,1,2],yticklabels=['0.5%','1%','5%'],xticks=[0,.4,.8]);ins.tick_params(labelsize=7,length=2)
ins.set_title('Planning scenarios (€bn)',fontsize=8,loc='left',pad=2)
finish(f,ax,'x')
# 99: one plot: jitter is horizontal only, the y level is the measured qualification rate.
f,ax=standard('Minimum retrofit cost (€m, log scale)','Farms reaching 10% reduction (%)')
rate=100*np.array(hit)/np.array(den)
for j,(p0,col) in enumerate(zip(rate,[warm,'#be8a61','#77a496',cool])):
 v=costdat.loc[costdat.group.eq(j+1),'cost'].dropna().to_numpy()/1e6
 aa0,mm,bb=np.quantile(v,[.25,.5,.75])
 ax.axhline(p0,c='#e7eeea',lw=.78,zorder=0)
 ax.scatter(v,np.repeat(p0,len(v)),s=18,c=col,alpha=.47,edgecolors='none')
 ax.hlines(p0,aa0,bb,color=col,lw=3.3,zorder=2)
 ax.scatter(mm,p0,c=col,marker='D',edgecolors='white',lw=.6,s=52,zorder=4)
 ax.annotate(f'Q{j+1} · {hit[j]}/{den[j]}',(mm,p0),xytext=(0,7),textcoords='offset points',ha='center',color=col,fontsize=8.4,weight='bold')
ax.set(xscale='log',ylim=(0,108),yticks=[0,25,50,75,100])
finish(f,ax)
# 100: both scales expand the dense core without dropping the tails.
f,ax=plt.subplots(figsize=(3.52,3.02))
ax.set(xlabel='Annual generation change (%)',ylabel='Risk reduction (%)')
ux=nearzero(lost); ry=np.log1p(zz/2.0)
tx=np.array([-1,-.3,-.06,0,.06,.3,1]);ty=np.array([0,1,3,5,10,20,30])
hb=ax.hexbin(ux,ry,gridsize=(20,13),mincnt=1,cmap=LinearSegmentedColormap.from_list('compact',['#dae9e2','#56a18a',cool,'#13483b']),norm=PowerNorm(.82),linewidths=.18,edgecolors='white')
assert int(hb.get_array().sum())==214
ax.axvline(0,color=grey,ls=':',lw=.74);ax.axhline(np.log1p(2.5),color=warm,ls=':',lw=.73)
ax.set(xlim=(nearzero(min(lost.min()-.035,-1.06)),nearzero(max(lost.max()+.055,1.04))),ylim=(-.068,np.log1p(15.7)),xticks=nearzero(tx),xticklabels=[f'{v:g}' for v in tx],yticks=np.log1p(ty/2),yticklabels=ty)
ax.set_title('211 reduce risk · 3 keep the original layout',loc='left',pad=5,fontsize=9,color=ink)
cb=f.colorbar(hb,ax=ax,aspect=15,pad=.025);cb.set_label('Farms',fontsize=9);cb.ax.tick_params(labelsize=8)
finish(f,ax)
# 101: one neutral amount ruler; label each amount and their increment independently.
f,ax=standard('Cost (€ billion)')
left,right=7.808,12.790
ax.axvspan(0,left,ymin=.36,ymax=.58,color='#e6efea')
ax.hlines(0,0,14.4,color='#96a5a3',lw=1)
ax.hlines(0,left,right,color=warm,lw=5,zorder=3)
ax.scatter([left,right],[0,0],s=84,c=[cool,warm],marker='o',edgecolors='white',lw=.8,zorder=4)
ax.text(left-.17,.30,'20-year generation\n€7.81bn',ha='right',va='center',color=cool,fontsize=10,weight='bold')
ax.text(right,.32,'New retrofit\n€12.79bn',ha='center',va='center',color=warm,fontsize=10,weight='bold')
ax.annotate('',xy=(right,-.22),xytext=(left,-.22),arrowprops={'arrowstyle':'<->','lw':.85,'color':warm})
ax.text((left+right)/2,-.37,'€4.98bn more · 1.64×',ha='center',color=warm,fontsize=9.5,weight='bold')
ax.set(xlim=(0,15.1),ylim=(-.58,.57),yticks=[],xticks=[0,3,6,9,12,15])
ax.spines['left'].set_visible(False);finish(f,ax,'x')
# 102: same target layout, absolute monetary values and stage ratios on three aligned comparisons.
f,ax=standard('Adjustment cost (€ million, log scale)')
fees=np.array([67.42965,134.8593,674.2965]);end=13485.93
ys=[2,1,0]
ax.axvspan(28,1000,color='#eff4ef');ax.axvline(end,c=warm,lw=.95,ls=':')
for y,v,mult in zip(ys,fees,[200,100,20]):
 ax.hlines(y,v,end,color='#9ebfb4',lw=2.1)
 ax.scatter(v,y,c=cool,s=54,edgecolors='white',lw=.5,zorder=4)
 ax.scatter(end,y,c=warm,s=63,marker='D',edgecolors='white',lw=.5,zorder=4)
 ax.text(v*1.06,y+.15,f'€{v:,.0f}m',va='bottom',color=cool,fontsize=8.5,weight='bold')
 ax.text(np.sqrt(v*end),y-.19,f'{mult}×',ha='center',va='top',color=warm,fontsize=9,weight='bold')
ax.text(end,2.47,'Build first, then relocate\n€13.49bn',ha='right',va='center',color=warm,fontsize=8.5,weight='bold')
ax.set(xscale='log',xlim=(39,22500),ylim=(-.43,2.74),yticks=ys,yticklabels=['Planning · 0.5%','Planning · 1%','Planning · 5%'],xticks=[100,1000,10000],xticklabels=['100','1,000','10,000'])
finish(f,ax,'x')
# 103: a vertical cost bridge, with the excess above the generation benchmark.
f,ax=plt.subplots(figsize=(4.75,2.62))
e0,e1=7.808,12.790
ax.bar([0,1,2],[e0,e1-e0,e1],bottom=[0,e0,0],width=.48,color=[cool,'#d5a485',warm],zorder=3)
ax.hlines([e0,e1],[.24,1.24],[.76,1.76],color='#a4aaa4',linestyles=':',lw=1)
for xx0,yy0,txt in [(0,e0+.22,'7.81'),(1,(e0+e1)/2,'+4.98'),(2,e1+.22,'12.79')]:
 ax.text(xx0,yy0,txt,ha='center',va='bottom' if xx0!=1 else 'center',color=ink,weight='bold')
ax.set(xlim=(-.48,2.48),ylim=(0,14.3),xticks=[0,1,2],xticklabels=['Existing\ngeneration','Cost\ndifference','New\nretrofit'],ylabel='Cost (€ billion)',yticks=[0,4,8,12])
finish(f,ax)
# 104: vertical monetary scale, three fee assumptions within one open planning envelope.
f,ax=plt.subplots(figsize=(4.85,2.72))
from matplotlib.patches import Rectangle
fee_m=[67.43,134.86,674.30]; retrofit=13485.93
ax.add_patch(Rectangle((-.18,fee_m[0]),.36,fee_m[-1]-fee_m[0],facecolor='#e4f0e9',edgecolor='none'))
for y,lab in zip(fee_m,['0.5%  ·  €67m','1%  ·  €135m','5%  ·  €674m']):
 ax.scatter(0,y,color=cool,s=43,edgecolors='white',lw=.55,zorder=3)
 ax.annotate(lab,(0,y),xytext=(10,0),textcoords='offset points',va='center',color=cool,fontsize=8.7)
ax.scatter(1,retrofit,color=warm,s=67,marker='D',edgecolors='white',lw=.55,zorder=4)
ax.annotate('€13.49bn',(1,retrofit),xytext=(0,-13),textcoords='offset points',ha='center',color=warm,weight='bold',fontsize=9.7)
ax.set(yscale='log',xlim=(-.30,1.36),ylim=(39,24600),xticks=[0,1],xticklabels=['Plan the layout','Relocate after building'],ylabel='Adjustment cost (€m, log scale)',yticks=[100,1000,10000],yticklabels=['100','1,000','10,000'])
finish(f,ax)
# 105: overlap of two cost benchmarks, expressed by proportional square areas.
f,ax=plt.subplots(figsize=(5.0,2.62))
a1,b1=7.808,12.790; L=1.92; H=L*np.sqrt(a1/b1)
ax.add_patch(Rectangle((.14,.09),L,L,facecolor='#e9cabb',edgecolor=warm,lw=1))
ax.add_patch(Rectangle((.14,.09),H,H,facecolor='#b6d5c9',edgecolor=cool,lw=1.1))
ax.text(.14+H/2,.09+H/2,'7.81',ha='center',va='center',fontsize=16,color='#165b53',weight='bold')
ax.text(1.96,1.82,'12.79',ha='right',va='center',fontsize=13,color='#7e3928',weight='bold')
ax.hlines([1.44,.60],2.18,2.47,color=[warm,cool],lw=1.7)
ax.text(2.55,1.44,'New retrofit',va='center',fontsize=10);ax.text(2.55,.60,'20-year generation',va='center',fontsize=10)
ax.text(2.55,1.03,'1.64×  ·  €4.98bn more',color=warm,weight='bold',fontsize=9)
ax.text(.14,-.14,'Square areas represent € billion',color=grey,fontsize=8.7)
ax.set(xlim=(0,4.25),ylim=(-.25,2.13),aspect='equal');ax.axis('off')
f.tight_layout(pad=.12);panel(f)
# 106: cost ladder on a common logarithmic scale; each linked step is a scenario, not time.
f,ax=plt.subplots(figsize=(5.0,2.62))
costs=[67.42965,134.8593,674.2965,13485.93]; xpos=np.arange(4)
for i,v in enumerate(costs):
 col=cool if i<3 else warm
 ax.hlines(v,i-.31,i+.31,color=col,lw=4)
 ax.text(i,v*1.27,f'{v:,.0f}',ha='center',va='bottom',fontsize=9.5,color=col,weight='bold')
 if i<3:ax.vlines(i+.31,v,costs[i+1],color='#c2b6ac',lw=.72,ls=':')
ax.axvspan(-.48,2.46,color='#edf3ee',zorder=0)
ax.set(yscale='log',xlim=(-.47,3.46),ylim=(38,29000),xticks=xpos,xticklabels=['0.5%','1%','5%','Full\nrelocation'],yticks=[100,1000,10000],yticklabels=['100','1,000','10,000'],ylabel='Adjustment cost (€m, log scale)')
ax.text(1,4750,'Choose the layout before building',ha='center',color=cool,fontsize=8.6)
finish(f,ax)
# 107: ratios as positions on one rule, with the two real amounts labeled directly.
f,ax=plt.subplots(figsize=(5,2.6))
ax.set(xlim=(.72,1.91),ylim=(-.65,1.35),xlabel='Multiple of the 20-year generation cost')
ax.axvspan(1,12.79/7.808,color='#f4e9e2',zorder=0);ax.axvline(1,color=cool,ls=':',lw=1)
ax.hlines(0,.78,1.84,color='#aab4ae',lw=1.05)
ax.scatter([1],[0],marker='D',c=cool,s=94,edgecolors='white',lw=.65,zorder=4)
xr=12.79/7.808
ax.scatter([xr],[0],marker='D',c=warm,s=94,edgecolors='white',lw=.65,zorder=4)
ax.annotate('€7.81bn\n20-year generation',(1,0),xytext=(0,23),textcoords='offset points',ha='center',fontsize=9,color=cool,weight='bold')
ax.annotate('€12.79bn\nNew retrofit',(xr,0),xytext=(0,23),textcoords='offset points',ha='center',fontsize=9,color=warm,weight='bold')
ax.text((1+xr)/2,-.29,'+€4.98bn',color=warm,weight='bold',ha='center')
ax.set(xticks=[1,1.25,1.5,xr,1.85],xticklabels=['1×','1.25×','1.50×','1.64×','1.85×'],yticks=[])
ax.spines['left'].set_visible(False);f.tight_layout(pad=.6);panel(f)
# 108: same denominator, with the small planning range shown on its own clearly marked scale.
f,(ax,detail)=plt.subplots(2,1,figsize=(5,2.6),gridspec_kw={'height_ratios':[.78,1.35],'hspace':.52})
ax.set(xlim=(0,100),ylim=(0,1),xticks=[0,25,50,75,100],yticks=[])
ax.hlines(.36,0,100,lw=7,color='#dfc4b7');ax.hlines(.36,0,5,lw=7,color=cool)
ax.scatter([100],[.36],color=warm,marker='D',s=27,zorder=4,clip_on=False)
ax.text(98,.77,'Full relocation · €13.49bn',ha='right',color=warm,fontsize=9,weight='bold')
ax.text(2,.77,'Planning range',ha='left',color=cool,fontsize=8.5,weight='bold')
ax.spines['left'].set_visible(False)
detail.set(xlim=(0,5.8),ylim=(-.45,2.63),yticks=[2,1,0],yticklabels=['0.5%','1%','5%'],xticks=[0,1,2,3,4,5],xlabel='Share of full relocation cost (%)')
detail.axvspan(0,5,facecolor='#edf3ee')
for y,v,lab in zip([2,1,0],[.5,1,5],['€67m','€135m','€674m']):
 detail.hlines(y,0,v,color=cool,lw=1.6);detail.scatter(v,y,c=cool,s=26,zorder=3)
 detail.text(v+.13,y,lab,va='center',color=cool,fontsize=8.3)
detail.spines['left'].set_visible(False)
f.subplots_adjust(left=.13,right=.955,bottom=.19,top=.96,hspace=.62)
panel(f)
anchors={}
for p in ps:
 t=p.text
 for k,s in [(2,'将候鸟碰撞造成'),(3,'碰撞风险下降主要'),(4,'相比优先改造')]:
  if t.startswith(s): anchors[k]=p

def repl(p,old,new):
 t=p.text
 if old not in t:return
 s=t.index(old);e=s+len(old);i=0
 for z in p.runs:
  original=z.text;j=i+len(original)
  if i<e and j>s:z.text=original[:max(s-i,0)]+(new if i<=s else '')+original[max(e-i,0):]
  i=j
# Reassign references using their source strings to avoid cascades and preserve run formats.
refmap={3:'2a',4:'2b',5:'2c',6:'3a',7:'3b',8:'3d',9:'4a',10:'4b',11:'4d',12:'4e',13:'4f'}
orig=Document(source)
for op,p in zip(orig.paragraphs,ps):
 if not op.text or op.text.startswith('图'):continue
 # The loops above changed only run text. Restore those runs and substitute original citations once.
 for rr,oo in zip(p.runs,op.runs):rr.text=oo.text
 if op.text.startswith('本文将'):
  repl(p,'荷兰秋季的雷达复合图进一步展示了迁徙活动在场址周围的空间分布（图1、2）。','雷达环带、样本筛选与春秋迁徙方位见图1。')
 else:
  for m in reversed(list(re.finditer(r'图(\d+)',op.text))):
   n=int(m[1])
   if n in refmap:repl(p,m[0],'图'+refmap[n])
for i,p in enumerate(ps):
 if re.match(r'图(?:[2-9]|1[0-3])｜',p.text):
  for node in (ps[i-1]._p,p._p):node.getparent().remove(node)
for k,ns,height,cap in [
(2,[94,44,71,43,18,95],1800,'图2｜候鸟碰撞损害与单位电量社会成本。a，发电量和碰撞死亡数对场际差异的贡献，菱形为全样本结果，空心点为逐一剔除雷达覆盖场址后的结果，粗线为这些结果的四分位范围。b，216场的死亡数与单位电量外部生态损害排名。c，按新增生态损害排序的216场单位电量成本，细线连接各场计入损害前后的成本。d，死亡数与发电量相对于各自下四分位数的分布。e，单位电量外部生态损害的累积分布。f，死亡数最高的54场按单位电量外部生态损害分组的发电量分布，粗线为四分位范围，菱形为中位数。'),
(3,[100,87,88,62,74,89],1800,'图3｜小幅朝向调整的风险、发电与鸟流响应。a，所选朝向的发电变化与风险降幅，六边形颜色表示场址数，横轴在零附近展开，纵轴展开低降幅区。b，所选转角的场址数，按转角正负分列。c，五个候选转角的发电量变化，点为场址、箱体为四分位范围，侧边为分布密度，纵轴在零附近展开。d，转动+1°后两类贡献绝对值的对照。主图放大密集区，内嵌图保留全部点。e，125场在两季鸟流总量相同条件下，春秋风险响应相反的场址数，每个方块代表一场。f，左右10°均满足发电约束的212场；青绿色点为发电较高一侧增险、另一侧降险的80场，两轴均在零附近展开。'),
(4,[107,108,15,92,99,29,85,39],2550,'图4｜风场朝向选择的规划与改造成本。a，以现状20年发电成本现值为1，对照最大可行削减方案的一次性迁改费用。b，同一目标布局的三档规划费用及全额迁机费用。上栏采用以全额迁机费用为100%的共同刻度，下栏放大规划费用区间。c，低、中、高工程费用情景下的风险削减—最低费用前沿。d，各目标区间的新增风险削减量与新增费用，线段坡度及端点旁数字表示每多削减一个百分点的费用（百万欧元）。e，按迁徙来向集中度分组，纵轴为10%风险削减达标率，横轴为达标场址的最低改造费用，采用对数刻度。点为场址，粗线为四分位范围，菱形为中位数。f，固定改造场数时两种选址策略的风险降幅。g，5940号场各主轴方位在建设前和建成后实施的费用与20年剩余生态损害现值之和，两条曲线使用同一金额刻度，棕色带表示同一朝向的建后迁机增量费用，菱形为维持现状。h，现状与全角度最大可行减碰方案下的逐场死亡数分布，点为场址，箱体为四分位范围。')]:
 p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
 p.add_run().add_picture(bundle(ns,height),width=Inches(6.4))
 c=d.add_paragraph(cap,style='Caption');c.paragraph_format.keep_together=True;c.paragraph_format.keep_with_next=False;c.paragraph_format.first_line_indent=Pt(0)
 rr=c.runs[0];rr.font.name='Times New Roman';rr.font.size=Pt(8.5);rr._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体')
 anchors[k]._p.addnext(p._p);p._p.addnext(c._p)
out=folder/'风电场朝向选择_正文_2026-11-29_费用对照重绘版.docx';d.save(out)
guide=folder/'风电场朝向选择_图件说明_2026-11-29.docx'
g=Document(guide);oldg=g.paragraphs[1];oldg.runs[0].text='正文图1交代研究范围，图2至图4分别对应三个结论。以下按原图号保留完整图组，用于逐场查询、分季对照和情景核查。'
for p in g.paragraphs:
 if p.text.startswith('正文保留原d，完整'):p.runs[0].text='完整图组用于比较荷兰春秋迁徙的空间分布。'
for pp in g.paragraphs:
 if '作为逐场示例' in pp.text:pp.runs[0].text='此处保留全部216个场址的逐场成本对照。'
g.save(folder/'风电场朝向选择_图件说明_2026-11-29_费用对照重绘版.docx')
from zipfile import ZipFile
latest=Document(previous)
def embedded(doc):
 sh=doc.inline_shapes[0];return doc.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed]
outdoc=Document(out);target=str(embedded(outdoc).partname)[1:]
tmp=out.with_suffix('.tmp')
with ZipFile(out) as za,ZipFile(tmp,'w') as zb:
 for info in za.infolist():zb.writestr(info,embedded(latest).blob if info.filename==target else za.read(info))
tmp.replace(out)
assert embedded(Document(out)).blob==embedded(latest).blob
z=Document(out);assert len(z.inline_shapes)==4
assert [p.text.split('｜')[0] for p in z.paragraphs if re.match(r'图\d+｜',p.text)]==['图1','图2','图3','图4']
print(out)

























