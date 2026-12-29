"""Figures and score table for the E7.7 competition grid."""
from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from matplotlib.ticker import PercentFormatter


def configure_fonts() -> None:
    # Bundled fallback for systems without a CJK font.
    for path in (Path(__file__).resolve().parents[1] / "report/fonts").glob("NotoSansTC-*.ttf"):
        font_manager.fontManager.addfont(path)
    names = {f.name for f in font_manager.fontManager.ttflist}
    families = [f for f in ("Microsoft JhengHei", "Noto Sans TC", "Noto Sans CJK TC") if f in names]
    mpl.rcParams.update({"font.family": families + ["DejaVu Sans"], "axes.unicode_minus": False})


def plot_grid(s: pd.DataFrame, out: Path) -> None:
    col='#152f44'
    fig = Figure(figsize=(14,6.7), facecolor='#ffffff')
    axes = fig.subplots(1,2)
    fig.subplots_adjust(left=.06,right=.98,top=.742,bottom=.153,wspace=.145)
    fig.text(.025,.914,'29 天累計分數   /   180 組參數',fontsize=21,weight='bold',color=col)
    fig.text(.976,.918,'E7.7     2026.11.16 — 12.24',fontsize=12,color='#526980',ha='right')
    fig.text(.027,.838,'縱軸 λ 控制整體正則化，橫軸 ρ 控制近期漲跌組的相對懲罰。每格為累計分數（%），金框標出各版本最高分。',fontsize=11.8,color='#455d71')
    down=s.total_pct.iloc[0]-s.vs_down_pp.iloc[0]
    cmap=LinearSegmentedColormap.from_list("ar",['#a4482f','#ecc3a1','#f3f5f3','#9bd9c5','#006451'])
    norm=TwoSlopeNorm(vmin=s.total_pct.min(),vcenter=down,vmax=s.total_pct.max())
    for ax,(m,name) in zip(axes,[("C","C   /   無夜盤　63 項特徵"),("D","D   /   含夜盤　70 項特徵")]):
        g=s[s.model==m].pivot(index='lambda',columns='rho',values='total_pct')
        v=g.to_numpy()
        ax.imshow(v,cmap=cmap,norm=norm,aspect='auto',interpolation='nearest')
        ax.set_title(name,fontsize=13.5,color=col,weight='bold',pad=9)
        ax.set_xticks(range(9),[f'{x:g}' for x in g.columns])
        ax.set_yticks(range(10),[f'{y:g}' for y in g.index])
        ax.tick_params(colors=col,length=0,pad=6,labelsize=10)
        ax.spines[:].set_visible(False)
        for (i,j),z in np.ndenumerate(v):
            ax.text(j,i,f"{z:.2f}",ha='center',va='center',fontsize=10.6,weight='bold' if z==v.max() else 'normal',
                    color='white' if norm(z)>.875 or norm(z)<.08 else col)
            if z==v.max():
                ax.add_patch(Rectangle((j-.48,i-.46),.96,.92,fill=False,ec='#ffc248',lw=2.6))
    fig.text(.027,.039,'綠色高於全填 0 的 +18.7366%，棕色低於此基準。每日以更早的資料重訓，29 天分數直接相加。',fontsize=11,color='#455d71')
    fig.savefig(out / 'grid.png',dpi=125)


def plot_three(d: pd.DataFrame, root: Path) -> None:
    m=['D0','C','D']
    titles=['D 原參賽版','C 無夜盤','D 驗證版']
    params=['λ = 1   ρ = 0.1','λ = 1   ρ = 0.01','λ = 2   ρ = 0.01']
    colors=['#b45318','#195fc1','#00816a']
    dark='#163045'
    gray='#52697c'

    dates=d.date.str[5:].str.replace('-','/')
    tbl=pd.DataFrame({'交易日':d.date})
    for k,t in zip(m,titles):
        tbl[t+' 當日 (%)']=d[k+'_ar_pct']
        tbl[t+' 累計 (%)']=d[k+'_cum_pct']
    for a,b,i,j in [('D0','C',0,1),('D0','D',0,2),('C','D',1,2)]:
        for key,lab in [('ar','當日'),('cum','累計')]:
            tbl[f'{titles[i]} 減 {titles[j]} {lab}差 (百分點)']=d[f'{a}_{key}_pct']-d[f'{b}_{key}_pct']
    tbl.to_csv(root/'comparison.csv',index=False,float_format='%.8f',encoding='utf-8-sig')
    fig=Figure(figsize=(12,5.25),facecolor='white')
    fig.text(.05,.906,'三個版本的累計分數',fontsize=21,weight='bold',color=dark)
    fig.text(.958,.908,'E7.7    /    2026.11.16 – 12.24    /    29 個交易日回放',ha='right',fontsize=11,color=gray)
    ax=fig.add_axes([.074,.16,.75,.62])
    for i,(k,t,c) in enumerate(zip(m,titles,colors)):
        fig.text(.055+i*.307,.813,t+'    '+params[i],color=c,fontsize=12,weight='bold')
        v=d[k+'_cum_pct']
        ax.plot(np.arange(len(v)),v,lw=2.4,marker='o',markersize=4.6,color=c,markeredgecolor='white',markeredgewidth=.65)
        ax.annotate(f'{t}  +{v.iloc[-1]:.2f}%',(28,v.iloc[-1]),xytext=(9,[-8,-3,10][i]),textcoords='offset points',color=c,weight='bold',fontsize=10.6,va='center',annotation_clip=False)
    ax.set_xlim(-.4,28.3);ax.set_ylim(0,25)
    ax.set_xticks(range(0,29,2),dates.iloc[::2]);ax.set_yticks(range(0,21,4));ax.yaxis.set_major_formatter(PercentFormatter(100,decimals=0))
    ax.grid(axis='y',color='#dde6ec',lw=.8);ax.set_axisbelow(True);ax.spines[:].set_visible(False);ax.tick_params(length=0,pad=7,labelsize=10,colors=gray)
    ax.axvline(10.5,color='#aaBBC8',lw=1,ls='--')
    ax.text(10.15,20.55,'11 月',color=gray,ha='right',fontsize=9)
    ax.text(10.85,20.55,'12 月',color=gray,ha='left',fontsize=9)
    fig.text(.05,.035,'三版每日各預測 50 支股票，以未四捨五入的每日得分加總。這是事後回放，隊伍正式提交另計。',color=gray,fontsize=10.5)
    fig.savefig(root/'cumulative.png',dpi=145)
    fig=Figure(figsize=(12,13.5),facecolor='white')
    ax=fig.add_axes([0,0,1,1]);ax.set_xlim(0,12);ax.set_ylim(0,34.8);ax.axis('off')
    def txt(x:float,y:float,label:str,sz:float=11,col:str=dark,align:str='center',bold:bool=False)->None:
        ax.text(x,y,label,fontsize=sz,color=col,ha=align,va='center',weight='bold' if bold else 'normal')
    txt(.42,33.9,'每日分數與累計差距',20,dark,'left',True)
    txt(11.55,33.88,'E7.7    /    2026.11.16 – 12.24    /    固定參數回放',11,gray,'right')
    txt(.42,32.98,'分數單位為 %，右側為原參賽版 D 的累計分數減去各驗證版，單位為百分點。綠底標示當日最高分。',11,gray,'left')
    xs=[2.55,3.77,5.1,6.32,7.65,8.87,10.24,11.51]
    txt(.85,31.28,'日期',10,gray)
    for i in range(4):
        x0=xs[i*2]-1.12
        clr=(colors+[dark])[i]
        ax.add_patch(Rectangle((x0,31.7),2.44,.78,facecolor=clr))
        txt(x0+1.22,32.09,(titles+['原版 D 累計差額'])[i],11,'white',bold=True)
    for x,label in zip(xs,['當日','累計']*3+['減 C','減驗證 D']):txt(x,31.28,label,10,gray,'right')
    for i,row in d.iterrows():
        y=30.4-i*1.00
        if i%2==0:ax.add_patch(Rectangle((.32,y-.50),11.32,1,facecolor='#f2f6f8'))
        if i==11:ax.plot([.32,11.64],[y+.5,y+.5],color='#94aaba',lw=1)
        txt(.85,y,dates[i],11,dark,bold=True)
        ar=[row[k+'_ar_pct'] for k in m]
        for j,x in enumerate(xs):
            val=tbl.iloc[i,j+1] if j<6 else tbl.iloc[i,8 if j==6 else 10]
            high=j<6 and j%2==0 and abs(val-max(ar))<1e-10
            if high:ax.add_patch(Rectangle((x-1.12,y-.395),1.2,.79,facecolor='#d5efe7'))
            txt(x,y,f'{val:+.4f}',10.9,('#9c4136' if val<0 else '#056357' if high else dark),'right',high or i==28)
    txt(.4,.92,'每天以先前資料重訓。完整精度計算後再顯示至四位小數，差額可能有尾數差異。',10,gray,'left')
    fig.savefig(root/'scores.png',dpi=140)
