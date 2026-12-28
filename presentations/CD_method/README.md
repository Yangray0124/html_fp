# C／D 方法簡報

七頁中文簡報，以目前 E7.7 的 C／D 為準：預測目標、線性公式、特徵分組、Ridge 訓練、時間權重、夜盤特徵、每日流程。

- [PowerPoint](C_D方法說明.pptx)：文字可編輯，公式為高解析圖片；含講者備註。
- [PDF](C_D方法說明.pdf)：中文字型已嵌入，可直接閱讀或投影。
- [總覽](overview.png)

係數、目標、懲罰與時間權重依現有程式核對。教學例子為示意數字，未新增實驗或預測。

來源：`scripts/predict_e7_1.py`、`experiments/e7_1_grouped_ridge.py`、`experiments/e7_2_public_futures.py`、`experiments/e6_0_daily_online.py`、`scripts/predict_nov18_D_us2_aligned.py`。

重建：安裝 python-pptx、matplotlib、Pillow，將 `CD_FONT` 指向 Noto Sans TC Regular TTF，再執行 `build_slides.py`。本次輸出使用 400 字重的靜態字型；PowerPoint 若未安裝 Noto Sans TC，可能使用系統替代字型，PDF 不受影響。

**LaTeX 版**　目前的 [PDF](C_D方法說明.pdf) 由 [Beamer 原始碼](C_D方法說明.tex) 編譯。使用 Overleaf 時，上傳 [完整專案](CD_Beamer.zip)，選 XeLaTeX 並編譯 main.tex。專案附 Noto Sans TC 字型與 OFL 授權。本機可在解壓縮後執行 `latexmk -xelatex main.tex`。上方的 Python 腳本用於舊版 PPTX，也會輸出同名 PDF。
