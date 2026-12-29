# E7.7 個人報告

[閱讀 PDF](E7.7_Phase1.pdf) · [Overleaf 專案](B13901175_Overleaf.zip) · [正文](b13901175_section.tex) · [排版主檔](main.tex)

第 4.2 節說明如何用 [Phase 1 的 84 天](../results/E7.7/validation/README.md) 選參數，再查 [Phase 2 的 29 天回放](../results/E7.7/grid29/README.md)。第 4.1 節保留原參賽設定作對照。這份是個人方法稿，供全組整合。

在 Overleaf 匯入 ZIP，選 XeLaTeX 編譯 `main.tex`。ZIP 使用系統的 Noto CJK TC，本機可使用 [fonts](fonts/) 的備用字型與 [授權](OFL.txt)。在專案根目錄執行以下指令即可重建 PDF。

```powershell
cd report
xelatex -interaction=nonstopmode -halt-on-error -jobname=E7.7_Phase1 main.tex
xelatex -interaction=nonstopmode -halt-on-error -jobname=E7.7_Phase1 main.tex
```
