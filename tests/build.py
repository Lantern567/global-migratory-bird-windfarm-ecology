from pathlib import Path
from io import BytesIO
from shutil import copy2
import math,re
from PIL import Image,ImageDraw,ImageFont
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.shared import Inches,Pt
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
r=Path.cwd()
src=next((r/'04_交付').rglob('风电场朝向选择_正文_2026-11-21.docx'))
backup=r/'备份'/'20261129_正文单图修订前'
backup.mkdir(parents=True,exist_ok=True)
if not (backup/src.name).exists():copy2(src,backup/src.name)
d=Document(src); ps=d.paragraphs
original=[]
for sh in d.inline_shapes:
 original.append(Image.open(BytesIO(d.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed].blob)).convert('RGB'))
assert len(original)==10
out=r/'04_交付'/'20261129_正文与配图说明'
out.mkdir(exist_ok=True)
w=Path(__file__).parent
blue='#245372'; teal='#18857b'; gold='#bb8124'; pale='#a0bdca'
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'text.color':blue,'axes.labelcolor':blue,'xtick.color':blue,'ytick.color':blue,'axes.axisbelow':True,'font.family':'DejaVu Sans'})
def blob(im):
 b=BytesIO();im.save(b,format='PNG');b.seek(0);return b
def crop(n,box,white=()):
 im=original[n-1].copy(); f=ImageDraw.Draw(im)
 for b in white:f.rectangle(tuple(round(v*s) for v,s in zip(b,im.size*2)),fill='white')
 return blob(im.crop(tuple(round(v*s) for v,s in zip(box,im.size*2))))
def chart(num,labels,values,xlabel,colors,lab=None):
 f,ax=plt.subplots(figsize=(6.0,2.4)); y=np.arange(len(values))
 ax.barh(y,values,height=.46,color=colors)
 ax.set(yticks=y,yticklabels=labels,ylim=(-.55,len(y)-.45),xlim=(0,max(values)*1.22),xlabel=xlabel);ax.invert_yaxis();ax.grid(axis='x',color='#e1e9ed')
 for i,v in enumerate(values):ax.text(v+max(values)*.022,i,lab[i] if lab else f'{v:g}',va='center',weight='bold',fontsize=10)
 f.tight_layout(pad=.9);p=w/f'{num}.png';f.savefig(p,dpi=340);plt.close(f);return p
m=original[0].copy(); scale=m.width/860
draw=ImageDraw.Draw(m)
for y,deg,col in [(493,42,'#2377b1'),(524,233,'#ba801b')]:
 cx,cy=190*scale,y*scale;theta=math.radians(deg);dx,dy=math.sin(theta),-math.cos(theta)
 xx,yy=cx+12*scale*dx,cy+12*scale*dy
 draw.line((cx-11*scale*dx,cy-11*scale*dy,xx,yy),fill=col,width=round(2.5*scale))
 draw.polygon([(xx,yy),(xx-8*scale*dx-4*scale*dy,yy-8*scale*dy+4*scale*dx),(xx-8*scale*dx+4*scale*dy,yy-8*scale*dy-4*scale*dx)],fill=col)
p4=chart(3,['Electricity generation','Collision mortality'],[71.2,28.8],'Contribution to between-farm variance (%)',[blue,teal],['71.2%','28.8%'])
p6=chart(6,['Risk lower','Risk unchanged'],[211,3],'Wind farms',[teal,pale])
p7=chart(7,['Increasing angle','Decreasing angle','Original axis'],[118,93,3],'Wind farms',[teal,blue,pale])
p8=chart(8,['Spring','Autumn'],[140,134],'Farms where the passage contribution is larger',[blue,teal],['140 / 214','134 / 214'])
p9=chart(9,['Retrofit','Existing generation'],[12.790,7.808],'Cost (€ billion)',[teal,blue],['12.79','7.81'])
p11=chart(11,['5% to 10%','10% to 15%','15% to 18%'],[156,296,643],'Additional cost per percentage point (€ million)',[pale,blue,teal])
f,ax=plt.subplots(figsize=(6,2.8));x=np.arange(4);count=np.array([5,16,24,27]);total=np.array([32,31,31,31]);frac=100*count/total
ax.bar(x,frac,color=pale,width=.45,label='Farms reaching the target');ax.set(ylim=(0,108),xticks=x,xticklabels=['Q1 · Low','Q2','Q3','Q4 · High'],ylabel='Farms reaching target (%)',xlabel='Migration-direction concentration');ax.grid(axis='y',color='#e1e9ed')
for i,z in enumerate(frac):ax.text(i,z+2,f'{count[i]}/{total[i]}',ha='center',fontsize=9)
cost=ax.twinx();cost.spines['right'].set_visible(True);cost.plot(x,[22.80,18.64,18.25,21.75],'-o',color=teal,label='Median cost among qualifying farms');cost.set(ylim=(0,39),ylabel='Median retrofit cost (€m)')
h1,l1=ax.get_legend_handles_labels();h2,l2=cost.get_legend_handles_labels();ax.legend(h1+h2,l1+l2,loc='upper left',frameon=False,fontsize=8)
f.tight_layout();p12=w/'12.png';f.savefig(p12,dpi=340);plt.close(f)
f,ax=plt.subplots(figsize=(6,2.55)); x=np.array([27,65,109,152]); ax.plot(x,[5,10,15,18],'-o',color=teal,label='Cost and risk-reduction potential'); ax.plot(x,[2.14,4.99,9.29,13.92],'-s',color=blue,label='Lowest-cost farms first');ax.set(xlabel='Farms selected for retrofit',ylabel='Mean risk reduction (%)',xticks=x,ylim=(0,21));ax.legend(loc='upper left',frameon=False,fontsize=8);ax.grid(axis='y',color='#e1e9ed');f.tight_layout();p13=w/'13.png';f.savefig(p13,dpi=340);plt.close(f)
g2=original[1].copy();sw,hh=g2.size
# Keep the old autumn density overview and its actual shared scale.
def rect(im,b):
 return im.crop(tuple(round(v*s) for v,s in zip(b,im.size*2)))
base=rect(g2,(0,.493,.345,.914));bar=rect(g2,(0,.924,.345,.993))
g2s=Image.new('RGB',(base.width,base.height+bar.height),'white');g2s.paste(base,(0,0));g2s.paste(bar,(0,base.height));ImageDraw.Draw(g2s).rectangle((round(.34*base.width),0,round(.43*base.width),24),fill='white')
# Retain one old-cost panel with the common legend and axis.
g5=original[4]; body=rect(g5,(0,.522,.326,.985)); legend=rect(g5,(.269,.006,.74,.034));z=Image.new('RGB',(max(body.width,legend.width),body.height+legend.height+32),'white');z.paste(legend,((z.width-legend.width)//2,0));z.paste(body,((z.width-body.width)//2,legend.height+28));ImageDraw.Draw(z).rectangle((round(.119*z.width),legend.height+28,round(.18*z.width),legend.height+64),fill='white')
oldcap=ps[11].text.replace('左下角列出春秋平均迁徙方位，以正北为0°，顺时针计。','左下角箭头表示春秋平均迁徙方位，以正北为0°顺时针计，长度仅作示意。')
rows=[
(8,blob(m),oldcap,6.35),
(8,blob(g2s),'图2｜荷兰秋季夜间迁徙高峰夜鸟密度。单位为只/km²，栅格分辨率为500 m。该图显示案例区域迁徙密度的空间分布，数据来源为Hoekstra等。',2.85),
(17,p4,'图3｜发电量与碰撞死亡数对单位电量外部生态损害场际差异的贡献。样本为216个场址，柱长表示对数方差贡献。',5.1),
(18,crop(4,(.525,.355,1,.661)),'图4｜各场址碰撞死亡数与单位电量外部生态损害。每个点代表一个场址，样本为216场。两项指标均采用对数轴。',3.85),
(19,blob(z),'图5｜36个场址计入碰撞损害前后的单位电量成本。空心点为平准化发电成本，实心点为计入碰撞损害后的单位电量社会成本核算指标。其余场址的逐场对照载于图件说明。',3.2),
(28,p6,'图6｜小幅选向后的场址风险变化。214个陆上场址分别在现状主轴±10°内选向，年发电量损失上限为1%。',5.1),
(29,p7,'图7｜小幅选向后低风险朝向相对现状主轴所在的一侧。转向符号以各场自己的现状主轴为参照。',5.1),
(30,p8,'图8｜转动+1°时鸟流穿越量改变对碰撞数变化的作用。柱长为穿越量变化的贡献绝对值超过条件碰撞概率变化贡献的场址数。',5.1),
(36,p9,'图9｜最大可行削减方案与现状发电资源成本的比较。迁改为中间费用情景下的一次性投入，现状发电成本为20年现值。',5.1),
(37,crop(8,(.594,.022,.991,.321),[(.69,.011,.72,.04)]),'图10｜同一目标布局在建设前和建成后实施的费用。214场采用相同目标朝向。建设前费用按全额迁机费用的0.5%、1%和5%计，横轴为对数刻度。',3.85),
(40,p11,'图11｜提高风险削减目标的边际治理成本。柱高为相邻目标间每多削减一个百分点的最低费用增量，采用中间费用情景。',5.1),
(41,p12,'图12｜迁徙来向集中度、10%风险削减目标达标率与达标费用。柱及其标注表示各集中度组内达标比例及场数，折线表示达标场址最低迁改费用的中位数。',5.1),
(42,p13,'图13｜相同改造场数下两种选址策略的风险削减效果。纵轴为214个陆上场址的等权平均碰撞风险降幅。',5.1),
]
def edit(index,old,new):
 p=ps[index]
 for run in p.runs:
  if old in run.text:
   run.text=run.text.replace(old,new);return
 full=p.text
 if old not in full:raise ValueError((index,old))
 start=full.index(old);end=start+len(old);pos=0
 for run in p.runs:
  t=run.text; stop=pos+len(t)
  if pos<end and stop>start:
   run.text=t[:max(0,start-pos)]+(new if pos<=start else '')+t[max(0,end-pos):]
  pos=stop
edit(8,'（图2）','（图1、2）')
edit(8,'荷兰的春秋季雷达复合图进一步展示了迁徙活动在场址周围的空间分布','荷兰秋季的雷达复合图进一步展示了迁徙活动在场址周围的空间分布')
edit(15,'（表1，图4a）','（表1）')
edit(15,'分别为71.2%和28.8%。','分别为71.2%和28.8%（图3）。')
edit(15,'（图4b、c）','（表1）')
edit(18,'图4d','图4')
edit(28,'214个陆上场址中有211场可在年发电量损失不超过1%的条件下降低模型碰撞风险，3场维持现状。','214个陆上场址中有211场可在年发电量损失不超过1%的条件下降低模型碰撞风险，3场维持现状（图6）。')
edit(28,'逐度比较时，同一场址在不同朝向上的发电增量和避免的碰撞损害均随转角变化（图7）。','逐度比较时，同一场址在不同朝向上的发电增量和避免的碰撞损害均随转角变化。')
for i,a,b in [
(29,'另有3场维持现状。','另有3场维持现状（图7）。'),
(30,'超过条件碰撞概率变化的贡献。','超过条件碰撞概率变化的贡献（图8）。'),
(36,'现值为€78.08亿。','现值为€78.08亿（图9）。'),
(37,'（图8）','（图10）'),(40,'（图9f）','（图11）'),
(41,'和2,175万欧元。','和2,175万欧元（图12）。'),
(42,'9.29%和13.92%。','9.29%和13.92%（图13）。')]:edit(i,a,b)
caps={i:ps[i].text for i in (11,13,22,24,26,32,34,39,44,46)}
for i in (9,10,11,12,13,20,21,22,23,24,25,26,31,32,33,34,38,39,43,44,45,46):ps[i]._p.getparent().remove(ps[i]._p)
for i in (14,27,35):ps[i].paragraph_format.page_break_before=False
def add_fig(doc,art,cap,width,anchor=None):
 p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(2)
 p.add_run().add_picture(str(art) if isinstance(art,Path) else art,width=Inches(width))
 c=doc.add_paragraph(cap,style='Caption');c.alignment=WD_ALIGN_PARAGRAPH.LEFT;c.paragraph_format.keep_together=True;c.paragraph_format.keep_with_next=False
 c.paragraph_format.space_before=Pt(2);c.paragraph_format.space_after=Pt(7);c.paragraph_format.first_line_indent=Pt(0)
 for rr in c.runs:
  rr.font.name='Times New Roman';rr.font.size=Pt(8.5);rr._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体')
 if anchor is not None:
  anchor.addnext(p._p);p._p.addnext(c._p)
 return c._p
last={}
for i,art,cap,width in rows:
 if i==19: width=2.58
 last[i]=add_fig(d,art,cap,width,last.get(i,ps[i]._p))
# Preserve the introduction citation for the externally sourced map.
c=next(p for p in d.paragraphs if p.text.startswith('图2｜'))
run=c.runs[0];run.text=run.text.removesuffix('。'); rr=c.add_run('19');rr.font.superscript=True;rr.font.size=Pt(8.5);c.add_run('。')
main=out/'风电场朝向选择_正文_2026-11-29.docx';d.save(main)
s=Document(src)
for node in list(s._body._body):
 if node.tag!=qn('w:sectPr'):s._body._body.remove(node)
s.add_paragraph('风电场朝向选择图件说明','Title')
s.add_paragraph('正文每个分论点保留一幅主要证据图。以下按上一版图号保留完整图组及原图注，便于逐场查询、对照季节及检查情景。下列“原图”编号仅用于这份说明。')
for j,idx in enumerate((13,22,24,26,32,34,39,44,46),2):
 if j>2:s.add_page_break()
 cap=caps[idx].replace(f'图{j}｜',f'原图{j}｜',1)
 p=s.add_paragraph(f'原图{j}',style='Heading 2')
 p.paragraph_format.page_break_before=False;p.paragraph_format.keep_with_next=True
 notes={2:'正文保留原d，完整图组用于春秋空间对照。',3:'用于核查文献参考风险率和估值的敏感性。',4:'正文保留原d，其他分布与分组结果集中保存在此。',5:'正文保留原d作为逐场示例，此处保留全部216个场址。',6:'保留角度响应矩阵及年发电量随转角变化的曲线。',7:'保留逐度和分季细节。图中每格比较相邻两个角度，如+10°表示+9°到+10°。',8:'正文保留原b作为整批费用比较，原a保留单场主轴角度与成本曲线。',9:'保留组合优化的完整费用前沿及死亡数分布。',10:'保留每增加转角时的平均单场费用与可行场数。'}
 p=s.add_paragraph(notes[j]);p.paragraph_format.keep_with_next=True
 # Only use space needed for image and its full caption.
 iw,ih=original[j-1].size;width=min(6.12,7.35*iw/ih)
 add_fig(s,blob(original[j-1]),cap,width)
guide=out/'风电场朝向选择_图件说明_2026-11-29.docx';s.save(guide)
check=Document(main)
assert len(check.inline_shapes)==13
for i in [15,18,19,28,29,30,36,37,40,41,42]:
 assert ps[i].text.split('。')[0]==Document(src).paragraphs[i].text.split('。')[0]
assert [int(re.match(r'图(\d+)｜',p.text)[1]) for p in check.paragraphs if re.match(r'图\d+｜',p.text)]==list(range(1,14))
print(main,guide)


