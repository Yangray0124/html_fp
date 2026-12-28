"""Build the seven-slide C/D methods deck. Equations are images; body text editable.
Dependencies: python-pptx, matplotlib, Pillow. Set CD_FONT to a Noto Sans TC TTF.
"""
import os,sys,io
from pathlib import Path
sys.path.insert(0,'/tmp/cd_slides_deps')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
from PIL import Image
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement
OUT=Path(__file__).resolve().parent
FONT=Path(os.environ.get('CD_FONT','/tmp/cd_slides_assets/NotoSansTC-Regular.ttf'))
FP=FontProperties(fname=str(FONT));FAMILY=FP.get_name()
plt.rcParams.update({'pdf.fonttype':42,'mathtext.fontset':'dejavusans','axes.unicode_minus':False})
W,H=13.333333,7.5
INK='#182E45';ACC='#B8492A';GREY='#536575';LIGHT='#E6EBEC'
PAPER='#FAF7F0'; WHITE='#FFFFFF'; BLUE='#537A91'; PALE='#F4DFD2'
prs=Presentation();prs.slide_width=Inches(W);prs.slide_height=Inches(H)
prs.core_properties.title='C / D 股票預測方法';prs.core_properties.subject='E7.7：公式、符號與訓練方式';prs.core_properties.author='NTU ML Final Project'
figs=[];texts=[]
def rgb(c):return RGBColor.from_string(c.lstrip('#'))
def page(section, title, dark=False):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fig = plt.figure(figsize=(W,H))
    ax = fig.add_axes([0,0,1,1])
    ax.set(xlim=(0,W),ylim=(H,0))
    ax.axis('off')
    figs.append((fig,ax,slide))
    texts.append([])
    rect(0,0,W,H,INK if dark else PAPER)
    fg = WHITE if dark else INK
    muted = '#C7D6DC' if dark else GREY
    text(.68,.37,'NTU ML    /    台股盤前預測',12,color=muted)
    text(10.15,.37,'E7.7     /     '+section,12,color=muted)
    rect(.68,.83,11.96,.014,muted)
    text(.67,1.03,title,32,color=fg,bold=True)
    text(11.77,7.00,f'{len(figs):02d}  /  07',11,color=muted)

def rect(x,y,w,h,c):
 fig,ax,slide=figs[-1];ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor='none',zorder=-1))
 sh=slide.shapes.add_shape(1,Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=rgb(c);sh.line.fill.background()

def text(x,y,s,size=18,color=INK,bold=False,w=12,h=None):
 fig,ax,slide=figs[-1]
 n=s.count('\n')+1;h=h or n*size/72*1.5+.08
 ax.text(x,y,s,fontproperties=FP,fontsize=size,color=color,va='top',linespacing=1.5,fontweight='bold' if bold else 'normal')
 shape=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(min(w,W-x-.4)),Inches(h));tf=shape.text_frame;tf.clear();tf.word_wrap=False
 tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
 for idx,line in enumerate(s.split('\n')):
  p=tf.paragraphs[0] if idx==0 else tf.add_paragraph();p.text=line;p.space_after=Pt(size*.32)
  for run in p.runs:
   run.font.name=FAMILY;run.font.size=Pt(size);run.font.bold=bold;run.font.color.rgb=rgb(color)
   rp=run._r.get_or_add_rPr();ea=OxmlElement('a:ea');ea.set('typeface',FAMILY);rp.append(ea)
 texts[-1].append(s)

def eq(x,y,s,width=7,size=30,max_h=1.1,color=INK):
 fig,ax,slide=figs[-1];ef=plt.figure(figsize=(width,1));ef.patch.set_alpha(0);t=ef.text(0,0.5,'$'+s+'$',fontsize=size,va='center',color=color)
 ef.canvas.draw();bb=t.get_window_extent().transformed(ef.dpi_scale_trans.inverted());buf=io.BytesIO();ef.savefig(buf,format='png',dpi=240,bbox_inches=bb.expanded(1.025,1.22),transparent=True);plt.close(ef);buf.seek(0)
 im=Image.open(buf);actualw=min(width,im.width/240);h=actualw*im.height/im.width
 if h>max_h:actualw*=max_h/h;h=max_h
 ax.imshow(im,extent=(x,x+actualw,y+h,y),aspect='auto');buf.seek(0);slide.shapes.add_picture(buf,Inches(x),Inches(y),width=Inches(actualw),height=Inches(h))

def note(s):text(.78,6.58,s,13,color=GREY)
def notes(s):figs[-1][2].notes_slide.notes_text_frame.text=s

def caption(x,y,label):
    text(x,y,label,14,color=ACC,bold=True)

def entry(x,y,label,body,w=5.8):
    text(x,y,label,19,bold=True,w=w)
    text(x,y+.46,body,15,color=GREY,w=w)

page('預測目標','從開盤到收盤，這支股票會漲嗎？',dark=True)
text(.73,2.00,'每天 09:00 前，為 50 支台股各填一個方向。',20,color='#D4E1E5')
rect(.73,2.8,7.05,3.38,PAPER)
caption(1.07,3.07,'當日實際盤中報酬')
eq(1.08,3.61,r'r_{i,t}=\frac{P^{\mathrm{close}}_{i,t}}{P^{\mathrm{open}}_{i,t}}-1',6.3,40,1.25)
text(1.08,5.30,'i 是股票，t 是交易日。兩個價格都用調整價。',15)
text(8.28,2.96,'模型預測的報酬',19,color=WHITE)
text(8.3,3.74,'> 0',33,color='#F4B292')
text(9.94,3.91,'填 1　漲',21,color=WHITE)
rect(8.3,4.67,4.12,.012,'#8096A2')
text(8.3,4.92,'≤ 0',33,color='#C4D8E2')
text(9.94,5.09,'填 0　跌或平盤',18,color=WHITE)
text(.73,6.85,'開盤與收盤價都在事後用來核對答案。',14,color='#D4E1E5')

page('線性回歸','每個特徵貢獻多少報酬？')
rect(.7,2,11.93,1.67,LIGHT)
eq(1.03,2.17,r'100\hat r_{i,t}=b+\sum_{j=1}^{p}\beta_j z_{i,t,j}',7.5,38,1.33)
text(8.14,2.52,'算出 0.6，就代表\n預測盤中報酬為 +0.6%。',17)
entry(.85,4.05,'b　截距','特徵都取 0 時的預測值。')
entry(6.8,4.05,'β　特徵係數','每個特徵配一個係數，由歷史報酬估計。')
entry(.85,5.35,'z　處理後的特徵值','例如前一交易日的個股報酬，經標準化後帶入。')
entry(6.8,5.35,'j　特徵編號','從 1 加到 p。C 的 p 為 63，D 為 70。')
text(.85,6.87,'帽子表示預測值。同一天的 50 支股票共用一組截距與係數。',14,color=GREY)

page('特徵比較','D 在 C 的 63 個特徵上，多看台指期夜盤')
colors=[BLUE,INK,ACC]
for y,label,counts in [(2.30,'C',[20,43]),(3.56,'D',[20,43,7])]:
    text(.83,y+.04,label,31,bold=True)
    left=1.62
    for count,c in zip(counts,colors):
        width=count*.138
        rect(left,y,width-.035,.75,c)
        text(left+.19,y+.14,str(count),23,color=WHITE)
        left+=width
    text(left+.18,y+.18,str(sum(counts))+' 欄',18)
for xx,title,body,c in [
    (.81,'昨日表現','個股方向、近期報酬、\n大盤與同產業的漲跌。',BLUE),
    (4.92,'其他資訊','價量、法人、技術指標，\n以及盤前已公布的海外行情。',INK),
    (9.04,'夜盤','D 專用，取已結束的\n台指期夜盤行情。',ACC)]:
    rect(xx,4.94,.39,.07,c)
    entry(xx,5.18,title,body,3.85)
text(.81,6.87,'含截距，C 共訓練 64 個參數，D 共 71 個。加入夜盤後，D 會重估全部係數。',14,color=GREY)

page('參數估計','訓練 β 時，同時考慮預測誤差與係數大小')
rect(.71,2.05,11.91,1.76,LIGHT)
eq(1.0,2.2,r'\min_{b,\,\beta}\;\frac{1}{W}\sum_{n=1}^{N} w_n\left(100r_n-b-\sum_{j=1}^{p}\beta_jz_{n,j}\right)^2+\lambda\sum_{j=1}^{p}\rho_j\beta_j^2',11.25,34,1.47)
caption(.85,4.17,'左項　｜　加權平方誤差')
text(.85,4.74,'每筆 n 代表一支股票的一個交易日。\nr 是實際報酬，w 是這筆資料的時間權重。\nN 是訓練筆數，W 是所有 w 的總和。',17)
caption(7.03,4.17,'右項　｜　分組 Ridge 懲罰')
text(7.03,4.74,'λ = 1，控制整體懲罰強度。\n昨日組 ρ = 0.1，其餘各組 ρ = 1。\n昨日組的係數受到較小的懲罰。',17)
text(.86,6.86,'每天用歷史資料求出 b 和 β。截距 b 不受懲罰。',14,color=GREY)

page('樣本權重','越近期的樣本，在訓練中占比越高')
caption(.83,2.06,'按日曆天數計算')
eq(.84,2.64,r'\widetilde w_n=\frac{1}{(1+d_n/90)^2}',5.1,37,1.16)
text(.86,4.11,'d 是樣本距預測日的天數。\n90 天是固定的衰減尺度。',18)
text(.86,5.42,'最後除以全體原始權重的平均值，\n使訓練權重 w 的平均值為 1。',16,color=GREY)
rect(6.28,2.02,6.31,4.37,LIGHT)
text(6.6,2.34,'距預測日',14,color=GREY)
text(10.97,2.34,'原始權重',14,color=GREY)
for k,d in enumerate([30,90,180]):
    yy=3.14+k*.9;weight=(1+d/90)**-2
    text(6.6,yy,f'{d} 天',18)
    rect(7.8,yy+.08,3*weight/.5625,.28,BLUE if k else ACC)
    text(11.08,yy,f'{weight:.4f}',17)
text(.85,6.86,'同一天的 50 支股票使用相同的時間權重。',14,color=GREY)

page('夜盤特徵','D 怎麼讀前一晚的台指期？')
caption(.84,2.01,'最近月合約　／　已結束的夜盤')
for x,y,title,body in [
    (.86,2.67,'價格方向','① 夜盤開盤到收盤的報酬\n② 夜盤收盤相對前日日盤收盤的報酬'),
    (7.05,2.67,'價格區間','③ 夜盤高低價振幅\n④ 收盤在高低價區間的位置'),
    (.86,4.63,'量與波動','⑤ 成交量除以前 20 次夜盤平均量\n⑥ 夜盤開收報酬的絕對值'),
    (7.05,4.63,'資料完整度','⑦ 任一夜盤數值缺漏填 1\n　 六項皆完整填 0')]:
    entry(x,y,title,body)
rect(.86,4.30,11.51,.014,BLUE)
text(.86,6.85,'七個特徵和個股資料一起帶入回歸式，由完整分數決定方向。',14,color=GREY)

page('每日流程','從一個預測分數，到一格提交答案',dark=True)
for i,(title,body) in enumerate([
    ('備妥資料','訓練答案取到前一交易日。'),
    ('處理特徵','補值、加權標準化、截斷，再置中。'),
    ('每天重訓','用當次歷史樣本估計截距與係數。'),
    ('逐股填答','盤前可用的特徵代入公式，依正負填 1 或 0。')]):
    yy=2.18+i*.98
    text(.82,yy,f'0{i+1}',16,color='#F4B292')
    text(1.48,yy-.04,title,20,color=WHITE)
    text(1.49,yy+.41,body,14,color='#D4E1E5')
rect(7.19,2.09,5.40,3.98,PAPER)
caption(7.5,2.38,'帶一次數字　／　示意')
text(7.5,3.12,'截距 −0.2，特徵貢獻合計 +0.8',16)
eq(7.49,3.82,r'-0.2+0.8=+0.6',4.6,27,.74)
text(7.51,5.01,'預測 +0.6%　→　填 1（漲）',19,color=ACC)
text(.8,6.83,'E7.7 的 C、D 都讀取盤前已公布的 NASDAQ 與 S&P 500。',14,color='#D4E1E5')

for (_, _, slide), speaker_notes in zip(figs, ['實際標籤 y 也使用相同的 >0 定義。先以回歸估計報酬，再依正負轉成分類；不是直接估計上漲機率。', '同一天 50 支股票共用一組 b、β，不是各股各自一組。每天重新訓練，所以 b、β 實際隨預測日 t 改變，為簡化記號省略下標。z 的精確處理：以訓練集各欄中位數補值（全缺則 0）；用訓練樣本時間權重計算均值 μ 與標準差 s；(x−μ)/s，s 太小改為 1；截斷至 [-10,10]，再減去截斷後的訓練加權平均。所有統計量只用訓練資料。', '昨日組的 ρ=.1 並非直接將昨日特徵乘 10，也不保證係數或貢獻大 10 倍。其餘 43 欄中也有前日或歷史資訊；分組名稱不是指只有前 20 欄使用過去資料。兩版都使用 E7.7 的 NASDAQ/S&P500 日期對齊。', 'b 和 β 是優化求出的參數；λ=1、昨日組 ρ=.1、其餘 ρ=1 是沿用既定設定的超參數。程式用線性方程求解，不需要逐步梯度下降。令 Z 為處理後的特徵矩陣、Ω=diag(w)、R=diag(ρ)、W=sum(w)，則 β=(ZᵀΩZ/W+λR)⁻¹ ZᵀΩ(100r−b1)/W。程式實作使用 solve，不直接求逆。因 Z 已加權置中，b 等於 100r 的加權平均。', 'm 是求平均時使用的樣本編號，與 n 代表的樣本集合相同。時間權重 w 控制資料對訓練誤差的影響；β 是特徵係數，ρ 是係數懲罰，三者作用不同。', '精確定義：夜盤開高低收 Oᴺ,Hᴺ,Lᴺ,Cᴺ，量 Vᴺ，前日日盤同合約收盤 Cᴰprev。依序為 Cᴺ/Oᴺ−1；Cᴺ/Cᴰprev−1；(Hᴺ−Lᴺ)/Oᴺ；(Cᴺ−Lᴺ)/(Hᴺ−Lᴺ)；Vᴺ/過去20次夜盤量平均（早期最少5次）；第一項絕對值；前6項任一缺值旗標。相同日夜盤特徵對50支股票相同。', '例子是教學示意，非某日真實係數。預處理只從訓練資料估計，截斷範圍 [-10,10]，之後重新以訓練權重置中。E7.7 只讓 NASDAQ/S&P500 來源教師日期 <= 目標日，並核對對應已完成的美國交易日；其他 global 維持嚴格早於目標日。來源：scripts/predict_e7_1.py（forecast_frame、fit_predict）、experiments/e7_1_grouped_ridge.py（prepare、YESTERDAY）、experiments/e7_2_public_futures.py（public_features、predict）、experiments/e6_0_daily_online.py（time_weights）、scripts/predict_nov18_D_us2_aligned.py（align）。本簡報不包含新模型、回測或盤前預測。']):
    slide.notes_slide.notes_text_frame.text = speaker_notes

prs.save(OUT/'C_D方法說明.pptx')
with PdfPages(OUT/'C_D方法說明.pdf') as pdf:
 for i,(fig,ax,slide) in enumerate(figs):
  pdf.savefig(fig);fig.savefig(OUT/f'preview_{i+1:02d}.png',dpi=105)
(OUT/'slide_text.txt').write_text('\n\n'.join('\n'.join(a) for a in texts))
imgs=[Image.open(OUT/f'preview_{i+1:02d}.png').convert('RGB') for i in range(len(figs))]
thumbs=[]
for im in imgs:im.thumbnail((640,360));thumbs.append(im)
contact=Image.new('RGB',(1280,4*360),'#d8dcdf')
for i,im in enumerate(thumbs):contact.paste(im,((i%2)*640,(i//2)*360))
contact.save(OUT/'overview.png')
for fig,_,_ in figs:plt.close(fig)
print('Created 7 slides:',OUT)
