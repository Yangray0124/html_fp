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
INK='#222B31';ACC='#156F70';GREY='#5D6870';LIGHT='#EEF4F3'
prs=Presentation();prs.slide_width=Inches(W);prs.slide_height=Inches(H)
prs.core_properties.title='C / D 股票預測方法';prs.core_properties.subject='E7.7：公式、符號與訓練方式';prs.core_properties.author='NTU ML Final Project'
figs=[];texts=[]
def rgb(c):return RGBColor.from_string(c.lstrip('#'))
def page(title,sub):
 slide=prs.slides.add_slide(prs.slide_layouts[6]);fig=plt.figure(figsize=(W,H),facecolor='white');ax=fig.add_axes([0,0,1,1]);ax.set_xlim(0,W);ax.set_ylim(H,0);ax.axis('off');figs.append((fig,ax,slide));texts.append([])
 text(.65,.45,title,29,bold=True);text(.67,1.12,sub,13,color=GREY)
 rect(.65,1.57,12.03,.025,ACC)
 text(.67,7.08,'NTU ML Final Project  /  C、D 方法（E7.7）',9,color=GREY)
 text(12.1,7.05,f'{len(figs):02d}',11,color=GREY,w=.5)
 return slide

def rect(x,y,w,h,c):
 fig,ax,slide=figs[-1];ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor='none'))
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

def eq(x,y,s,width=7,size=30,max_h=1.1):
 fig,ax,slide=figs[-1];ef=plt.figure(figsize=(width,1));ef.patch.set_alpha(0);t=ef.text(0,0.5,'$'+s+'$',fontsize=size,va='center',color=INK)
 ef.canvas.draw();bb=t.get_window_extent().transformed(ef.dpi_scale_trans.inverted());buf=io.BytesIO();ef.savefig(buf,format='png',dpi=240,bbox_inches=bb.expanded(1.025,1.22),transparent=True);plt.close(ef);buf.seek(0)
 im=Image.open(buf);actualw=min(width,im.width/240);h=actualw*im.height/im.width
 if h>max_h:actualw*=max_h/h;h=max_h
 ax.imshow(im,extent=(x,x+actualw,y+h,y),aspect='auto');buf.seek(0);slide.shapes.add_picture(buf,Inches(x),Inches(y),width=Inches(actualw),height=Inches(h))

def note(s):text(.78,6.58,s,13,color=GREY)
def notes(s):figs[-1][2].notes_slide.notes_text_frame.text=s

page('先預測報酬，再決定漲跌','目標是今天開盤到收盤，不是今天收盤相對昨天收盤。')
eq(.85,1.95,r'r_{i,t}=\frac{P^{\mathrm{close}}_{i,t}}{P^{\mathrm{open}}_{i,t}}-1',8,34)
text(.85,3.13,'i：股票　　t：預測日\nP(open)、P(close)：當日調整後開盤價、收盤價\nr：實際盤中報酬；例如 0.01 代表 +1%',20)
eq(.85,4.9,r'\hat y_{i,t}=\mathbf{1}\!\left(\hat r_{i,t}>0\right)',8,32)
text(.85,5.75,'預測標籤：1＝漲；0＝跌或平盤。帽子代表「預測值」。',19)
note('今天的開收盤價只用於事後評分；盤前輸入不包含這兩個價格。')
notes('實際標籤 y 也使用相同的 >0 定義。先以回歸估計報酬，再依正負轉成分類；不是直接估計上漲機率。')

page('C、D 都用同一種預測公式','把各項特徵乘上係數，再加上截距。')
eq(.85,1.94,r'100\hat r_{i,t}=b+\sum_{j=1}^{p}\beta_j z_{i,t,j}',10,36)
text(.85,3.15,'符號',17,color=ACC,bold=True)
text(.85,3.65,'b\nβ_j\nz(i,t,j)\nj、p',20,w=2)
text(3.1,3.65,'截距：所有特徵的基準為 0 時，模型預測的報酬\n第 j 個特徵的係數，由歷史資料訓練得到\n第 i 支股票、第 t 天、第 j 個特徵處理後的數值\n特徵編號、特徵總數；C 的 p＝63，D 的 p＝70',19,w=9.4)
text(.85,5.78,'同一天 50 支股票共用一組 b、β；每天重新訓練。',17,color=ACC)
note('乘 100 是換成百分比數值：公式算出 0.6，代表預測報酬 +0.6%。')
notes('同一天 50 支股票共用一組 b、β，不是各股各自一組。每天重新訓練，所以 b、β 實際隨預測日 t 改變，為簡化記號省略下標。z 的精確處理：以訓練集各欄中位數補值（全缺則 0）；用訓練樣本時間權重計算均值 μ 與標準差 s；(x−μ)/s，s 太小改為 1；截斷至 [-10,10]，再減去截斷後的訓練加權平均。所有統計量只用訓練資料。')

page('C 有 63 個特徵，D 多 7 個夜盤特徵','模型形式相同；D 加入夜盤後，全部係數會重新訓練。')
rect(.8,1.95,11.7,.5,LIGHT)
for xx,ss in [(.95,'特徵分組'),(6.7,'C'),(8.1,'D'),(9.7,'懲罰係數 ρ_j')]:text(xx,2.02,ss,17,bold=True)
rows=[('昨日表現：個股、市場、產業','20','20','0.1'),('其他：價量、法人、技術指標、海外市場','43','43','1'),('台指期夜盤','—','7','1')]
for k,row in enumerate(rows):
 yy=2.82+k*.8
 for xx,ss in zip([.95,6.7,8.1,9.7],row):text(xx,yy,ss,17)
text(.95,5.48,'C：63 個 β ＋ 1 個 b ＝ 64 個訓練參數\nD：70 個 β ＋ 1 個 b ＝ 71 個訓練參數',20)
note('ρ 是事先選定的懲罰強度。ρ 越小，對該組係數的壓縮越弱。')
notes('昨日組的 ρ=.1 並非直接將昨日特徵乘 10，也不保證係數或貢獻大 10 倍。其餘 43 欄中也有前日或歷史資訊；分組名稱不是指只有前 20 欄使用過去資料。兩版都使用 E7.7 的 NASDAQ/S&P500 日期對齊。')

page('β 怎麼訓練？把誤差與係數懲罰一起最小化','使用加權、分組的 Ridge 回歸。C、D 都固定 λ＝1。')
eq(.8,1.98,r'\min_{b,\,\beta}\quad \frac{1}{W}\sum_{n=1}^{N}w_n\left(100r_n-b-\sum_{j=1}^{p}\beta_j z_{n,j}\right)^2',11.8,27,max_h=1.25)
eq(2.05,3.17,r'+\;\lambda\sum_{j=1}^{p}\rho_j\beta_j^2',9,29,max_h=.8)
text(.85,4.25,'前半：預測與實際報酬的平方誤差。\n後半：限制係數過大；截距 b 不受懲罰。',20)
text(.85,5.35,'n：一筆歷史「股票 × 日期」樣本；N：樣本總數\nw_n：該筆資料的時間權重；W＝所有 w_n 的總和\nλ：整體懲罰強度；ρ_j：第 j 個特徵的分組懲罰',16)
note('r_n 是已知的歷史實際報酬，z(n,j) 是該歷史樣本的特徵；訓練只用日期 < t。')
notes('b 和 β 是優化求出的參數；λ=1、昨日組 ρ=.1、其餘 ρ=1 是沿用既定設定的超參數。程式用線性方程求解，不需要逐步梯度下降。令 Z 為處理後的特徵矩陣、Ω=diag(w)、R=diag(ρ)、W=sum(w)，則 β=(ZᵀΩZ/W+λR)⁻¹ ZᵀΩ(100r−b1)/W。程式實作使用 solve，不直接求逆。因 Z 已加權置中，b 等於 100r 的加權平均。')

page('越近的資料，訓練時權重越大','以每次預測日 t 到樣本日期 s_n 的日曆天數計算。')
eq(.85,1.98,r'd_n=t-s_n,\qquad \widetilde w_n=\frac{1}{(1+d_n/90)^2}',11.5,32)
eq(.85,3.1,r'w_n=\frac{\widetilde w_n}{\frac{1}{N}\sum_{m=1}^{N}\widetilde w_m}',11.5,29,max_h=.95)
text(.85,4.25,'d_n：距離幾天；90：固定衰減尺度，單位是天。\n先算原始權重，再讓所有訓練權重的平均值等於 1。',19)
rect(.85,5.36,11.6,.65,LIGHT)
text(1.05,5.5,'距離 30 天：0.5625　　90 天：0.2500　　180 天：0.1111',19)
note('上列為正規化前權重。同一交易日的 50 支股票使用相同時間權重。')
notes('m 是求平均時使用的樣本編號，與 n 代表的樣本集合相同。時間權重 w 控制資料對訓練誤差的影響；β 是特徵係數，ρ 是係數懲罰，三者作用不同。')

page('D 多看的，是完整台指期夜盤','使用最近月合約，且夜盤必須在當天 09:00 前結束。')
text(.9,2.03,'1　夜盤開盤 → 收盤報酬\n2　夜盤收盤相對前日日盤收盤的報酬\n3　夜盤高低價振幅\n4　收盤在夜盤高低價區間的位置',20)
text(.9,4.55,'5　夜盤成交量／前 20 次夜盤平均量\n6　夜盤報酬的絕對值\n7　資料缺漏旗標（缺漏＝1，完整＝0）',20)
note('不使用今天日盤資料；夜盤下跌也不會直接規定模型必須猜跌。')
notes('精確定義：夜盤開高低收 Oᴺ,Hᴺ,Lᴺ,Cᴺ，量 Vᴺ，前日日盤同合約收盤 Cᴰprev。依序為 Cᴺ/Oᴺ−1；Cᴺ/Cᴰprev−1；(Hᴺ−Lᴺ)/Oᴺ；(Cᴺ−Lᴺ)/(Hᴺ−Lᴺ)；Vᴺ/過去20次夜盤量平均（早期最少5次）；第一項絕對值；前6項任一缺值旗標。相同日夜盤特徵對50支股票相同。')

page('每天重訓一次，再預測 50 支股票','使用截至前一交易日的答案；今天的答案等收盤後才加入。')
text(.9,2.02,'① 準備歷史資料：只保留日期早於今天的訓練樣本。\n② 處理特徵：訓練中位數補值 → 加權標準化 → 截斷 → 置中。\n③ 重訓 b、β：C 用 63 欄，D 用 70 欄。\n④ 帶入盤前特徵：預測報酬 > 0 填 1，否則填 0。',20)
rect(.85,4.8,11.65,1.18,LIGHT)
text(1.05,4.99,'假設 b＝−0.2，所有 β_j × z_j 加總＝+0.8\n預測報酬＝+0.6% → 填 1（漲）',21)
note('新版 C、D 都採用盤前已公布的 NASDAQ／S&P500；D 另外加入完整夜盤。')
notes('例子是教學示意，非某日真實係數。預處理只從訓練資料估計，截斷範圍 [-10,10]，之後重新以訓練權重置中。E7.7 只讓 NASDAQ/S&P500 來源教師日期 <= 目標日，並核對對應已完成的美國交易日；其他 global 維持嚴格早於目標日。來源：scripts/predict_e7_1.py（forecast_frame、fit_predict）、experiments/e7_1_grouped_ridge.py（prepare、YESTERDAY）、experiments/e7_2_public_futures.py（public_features、predict）、experiments/e6_0_daily_online.py（time_weights）、scripts/predict_nov18_D_us2_aligned.py（align）。本簡報不包含新模型、回測或盤前預測。')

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
