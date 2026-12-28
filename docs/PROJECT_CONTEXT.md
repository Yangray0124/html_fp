# Project context — read this first in a new chat

> [競賽日台指期夜盤總表](../results/competition/tx_night.csv)　截至 12/1，12 個已到競賽日皆有期交所行情，6 日留有 09:00 前快照，6 日只有事後取得的行情。按期交所交易歸屬日取最近月 TX，表內列開高低收、量、開盤至收盤報酬、相對同合約前日盤收盤報酬、最早保存時間及來源雜湊。其餘 17 日待更新。

> **12/1 盤前預測**　08:52 完成 E7.7 D 與 C，兩份提交 CSV 完全一致。中華電、統一填 1，其餘 48 股填 0。使用 1201.zip 訓練至 11/30，共 83,824 筆股票日，美股兩欄已對到 11/30 美國收盤，D 納入完整近月台指期夜盤。12/1 實際結果仍未見。[產檔紀錄](../results/E7.7/forecast_2026-12-01_metadata.json)。

> **11/30 收盤暫算**　50 股共 26 漲、22 跌、2 平。08:54 盤前 D 命中 25/50、AR −0.453251%；C 命中 24/50、AR −0.472208%。緯創上漲，遠傳下跌，後者使 D 領先 C 約 0.0190 個百分點。MIS 一般收盤核對 50 股，48 股另與上市日報相符。教師調整價待確認，11/30 已檢視。[評分紀錄](../results/E7.7/2026-11-30_public/summary.json)。

> **11/30 盤前預測**　E7.7 D 於 08:54 產生 1 漲、49 個 0，C 為 2 漲、48 個 0。依 1130.zip 訓練至 11/27（83,774 筆股票日），美股兩欄對到美國 11/27 收盤，D 使用完整夜盤。11/30 開收盤結果仍未見，待平台提交。[產檔紀錄](../results/E7.7/forecast_2026-11-30_metadata.json)。

> **11/26 D 回放與 11/27 C 盤前備用檔**　1126.zip 教師答案為 37 漲、10 跌、3 平；固定 E7.7 D 訓練至 11/25，猜 24 漲，23/50、AR −0.552233%。11/26 已開封，本機無當日盤前預測。11/27 C 已於 11/26 23:58 生成，3 漲、47 個 0，11/27 結果仍未見；完整 D 等歸屬當日夜盤結束。[產檔紀錄](../results/E7.7/nov26_replay_nov27_evening.json)。

> **11/25 收盤核對**　課程 50 股共 14 漲、33 跌、3 平盤。使用者提交的盤前 D 以公開價格暫算 38/50、76%、AR +1.729675%，C 36/50、72%、AR +1.311405%。D 猜漲的統一、大立光、統一超上漲，中華電平盤。11/25 已檢視，待教師調整價確認。[來源與評分](../results/E7.7/2026-11-25_public/summary.json)。

> **11/25 盤前預測（台灣時間 08:35）**　E7.7 D 預測 4 漲、46 跌或平盤，上漲為中華電、統一、大立光、統一超。C 預測全部 0。以 1125.zip 為本次盤前快照，訓練至 11/24 共 83,624 筆股票日，美股兩欄核對美國 11/24 收盤，D 使用完整近月台指期夜盤。11/25 結果仍未見。兩份 CSV 存在本機 data/live/E7.7_forecast_2026-11-25/，平台提交待使用者操作。[產檔紀錄](../results/E7.7/forecast_2026-11-25_metadata.json)。

> **2026-11-24：C／D 方法簡報已完成。** 七頁說明 E7.7 的預測公式、符號、20／43／7 特徵分組、分組 Ridge、時間權重及每日流程；提供 PPTX 與 PDF，詳細求解與來源放講者備註。教學資料，未新增實驗或預測。[簡報檔案](../presentations/CD_method/README.md)。

> **11/23教師確認與固定C／D事後回放完成（E7.7延伸）。** 1123.zip實際30漲／17跌／3平盤，與公開價報酬一致。沿用截至11/20的83,524股票日、lambda=1、昨日rho=.1、夜盤rho=1及90日平方衰減；新版美股兩欄對齊C **34UP、32/50、64%、AR+2.745422%**，D **49UP、31/50、62%、+2.525167%**。舊晨間口徑C8UP、56%、+0.894087%；D39UP、62%、+2.611063%；全猜漲60%、+2.525167%。新版D只猜中信金跌（實際平），AR等於全猜漲；新版C比D多+0.220255 pp。11/23 US2核對美國11/20收盤，完整歸屬夜盤202612合約−5.631138%。11/18既存新版C／D重現、當日與未來資料擾動、獨立解與CSV評分通過。**已看答案後回溯，非盤前提交、未調參；11/20、11/23皆已開封，非未見test。**[完整版本比較與時序](E7_7_NOV23_REPLAY.md)。

> **11/23公開收盤行情已檢視。** 加權指數36,811.89、較昨收+778.60點（+2.16%）；課程50股按當日開收為**30漲／17跌／3平盤**，等權盤中報酬+2.525167%。AlwaysUp基準60%、AR+2.525167%；AlwaysDown40%、−2.525167%。平盤為中信金／元太／鈊象。48股TWSE＋2股TPEx同日日報，後者及盤中漲幅最大的四股另與MIS一般交易13:30核對一致。**本機未找到1123.zip或11/23預測檔，未評分C／D；公開價待教師調整價確認。** 11/23現已開封，未重訓或調參。[完整50股與來源](NOV23_MARKET_RESULT.md)。

> **11/19公開收盤行情已檢視（2026-11-19 16:55）。** 加權指數38,426.89、較昨收−1,768.02點（−4.40%）；課程50股按當日開收比較為**3漲／46跌／1平盤**，等權盤中報酬−4.145997%。上漲為華南金／和泰車／中華電；平盤兆豐金。AlwaysDown基準94%、AR+4.145997%。48股TWSE日報＋2股TPEx日報，後者另核對MIS一般交易13:30；日期、50股與價格檢查通過。**本機未找到1119.zip及11/19預測檔，未計算C／D本日成績；公開未調整價待教師確認。** 未重訓、未改舊預測。11/19現已開封，非未見資料。[完整結果與來源](NOV19_MARKET_RESULT.md)。

> **11/18收盤公開價暫算完成（約13:53～14:00）。** 使用者選擇新版E7.7 D（22UP），原CSV雜湊一致、未更動。官方MIS50股日期11/18、一般交易13:30收盤核對：**16漲／31跌／3平盤**。新版D **28/50、56%、AR+0.339094%**；昨晚C21UP **54%、+0.116732%**；新版C25UP **54%、+0.037094%**；舊原D12UP **60%、+0.601096%**；AlwaysDown **68%、+1.376779%**。新版D對昨晚C多+0.222362 pp，主要來自國巨改DOWN（實際−6.133333%）；統一改UP正確、中鋼改UP錯誤。新版D猜對8/16上漲股，但南亞／玉山金／大立光猜UP而大跌，拉低AR。**1118.zip仍全50股價格／y占位；TWSE股票日報空、TPEx仍11/17，拒用；以MIS一般收盤暫算，待教師調整價與平台核對。** 兩支上櫃與四支影響大的上市股另核對Yahoo同日開收價一致（容許顯示浮點精度）。11/18現已開封，未重訓或選參數。[完整對照與來源](NOV18_PUBLIC_SCORE.md)。

> **11/18 09:00前更新版C／D已重算（E7.7，美股兩欄對齊修正）。** 使用者新增1118.zip，最新NASDAQ／S&P500位於**11/18列**，分別24328.382812／7340.529785，與美國11/17公開收盤一致；今天50股開收／y全−1，未取得答案。原D的所有global日期<t規則誤排除這兩個已可用欄位。本輪只將NASDAQ／S&P500改為來源日期<=target，**歷史訓練與預測一致重建並重訓**；VIX、台韓股及其他特徵維持舊規則。固定參數／時間權重、train截至11/17共83,374股票日。**08:39新版C25UP／25DOWN；08:38新版D22UP／28DOWN**，相差華碩／合庫金／國巨（C為UP、D為DOWN）。原昨晚C21UP及06:30 D12UP檔案保留。這是新對齊版本，尚未完成整段歷史回測，不能宣稱勝過舊版。50股格式／時序／獨立解與原D重現通過；未提交平台。[最新兩份CSV與完整修正](E7_7_US2_ALIGNMENT_NOV18.md)。

> **11/18原D排程成功與美股核對完成（2026-11-18盤前）。** D於06:30:28生成 **12UP／38DOWN**，昨晚C為21UP／29DOWN；9支由C的UP變D的DOWN，其餘一致。固定模型／來源與CSV雜湊核對通過，無重訓改版、無提交確認。完整夜盤開收−0.644195%、相對前日盤收−0.701220%，缺值旗標0。另查最新美國11/17收盤：NASDAQ24,328.38（−0.7400%）、S&P5007,340.53（−1.0255%）、VIX25.46（+11.1305%，Yahoo）。**原D實際使用老師11/17欄位，NASDAQ／S&P500匹配美國11/16收盤；VIX20.00恰等於Cboe11/16開盤，非22.91收盤，不能宣稱D已採用最新美股收盤。** 這是本次日期的對照，未完成全歷史欄位口徑稽核；保留原訓練資料口徑，不直接替換不同定義數值。排程成功後已停用timer並恢復Linger=no。11/18仍未見結果。[預測與資料對齊核對](NOV18_D_AND_US_CHECK.md)。

> **11/18原D盤前預測已產生（2026-11-18T06:30:28.624592+08:00）。** 完整夜盤已取得，12 UP／38 DOWN；train截至11/17，83,374股票日。原D固定設定，未提交平台；細節見results/E7.2/forecast_2026-11-18_metadata.json。

> **11/18 C晚間預測已產生，D明早排程已啟用（2026-11-17）。** 新1117.zip 50股調整價與標籤完整，與歷史共同列無改寫；11/17教師成績確認C56%、AR−0.217851%，D60%、−0.159309%，與公開價暫算一致。延續使用者提交過的C晚間政策：63特徵、lambda=1、昨日rho=.1、90日平方衰減，train截至11/17共83,374股票日，美股來源日期保守截止11/16。**11/18預測21UP／29DOWN，生成於11/17 22:16；這是明天的檔案，與11/17的4UP提交候選不同。** 原D70特徵將於台灣時間**11/18 06:30**由systemd user timer執行，完整夜盤最晚05:00結束；失敗每10分鐘重試、08:50停止新嘗試、08:55產檔截止。Timer已enabled/active，實際probe執行成功；暫時開啟user lingering供登出後執行，成功／到期恢復原設定。主機須開機連網。**D尚未生成；不自動提交平台。** 原C與D11/17重現、獨立解、目標占位不變性、資料雜湊與排程時間限制核對通過。11/17已開封、11/18尚未檢視。[檔案、來源與排程操作](NOV18_FORECAST_AND_SCHEDULE.md)。

> **11/17原版C固定設定收盤後重跑完成（2026-11-17）。** 使用截至11/16的83,324股票日、63特徵、lambda=1、昨日rho=.1、90日平方衰減，沿用老師11/16 global欄位，與原D晨間資料一致；不同於昨晚C額外將美股截止11/13。**2UP／48DOWN**，UP為台灣大、健策；與早上診斷C晨間連續分數完全重現。公開價暫算 **28/50、56%、AR−0.221085%**；使用者表示提交的4UP晚間C為56%、−0.217851%，D全0為60%、−0.159309%。沒有改善。此為已開封11/17的固定設定回溯，未使用當日答案訓練或調參、未覆寫原提交候選。教師1117資料仍未取得。[重跑紀錄](E7_1_NOV17_REPLAY.md)。

> **11/17收盤公開價核對完成（2026-11-17約16:15，台灣時間）。** 使用者表示最後提交C，本次以昨晚21:52保存的4UP晚間C檔核對；未獨立取得平台回執或下載提交檔。48支上市TWSE日報＋2支上櫃TPEx日報（MIS13:30及Yahoo另核對）：實際**20漲／24跌／6平盤**。C **28/50、56%、AR−0.217851%**；原D全0 **30/50、60%、−0.159309%**，C相對D低0.058542 pp。C四個UP：中華電−1.201201%、台灣大−1.544402%、健策0%、鈊象+1.282051%，僅鈊象猜對；漏19支實際UP，含南亞／大立光／聯發科／台光電／聯詠的較大盤中上漲。兩模型AR皆負，準確率>50%不代表AR正。**未找到1117.zip，仍屬公開未調整價暫算，待教師價格及平台成績核對。** 11/17已開封，未重訓或更改留存預測。[完整對照](NOV17_PUBLIC_SCORE.md)。

> **11/17原D已於08:35產生：0 UP／50 DOWN；全0原因拆解完成。** 固定截至11/16的83,324股票日訓練，完整夜盤已下載，原預測未改、未提交確認。相同資料時點控制：C晚間美股4UP、C晨間美股2UP；D沿用晚間美股仍0UP、D晨間0UP。D平均預測−0.801592%＝截距−0.099676 pp＋昨日組−0.611309 pp＋其他+0.023886 pp＋夜盤−0.114494 pp。昨晚C→今早D平均差−0.448050 pp，可精確拆為美股來源截止改變−0.098666 pp、加入夜盤後基礎係數重估−0.234890 pp、夜盤直接項−0.114494 pp。主要負向項為前日市場／產業報酬；夜盤小漲仍可因其他夜盤特徵與標準化而負貢獻。**保留D係數只移除夜盤直接項仍全0；不等於重新訓練C。** 沒有讀11/17實際結果或調整模型。這是模型加法分解，不是市場因果結論。[完整診斷](E7_2_NOV17_DIAGNOSIS.md)。

> **11/17無夜盤晚間備用預測已產生（2026-11-16 21:52，台灣時間）。** 使用E7.1 C固定63特徵、lambda=1、昨日rho=.1、90日平方衰減，train截至11/16共83,324股票日。**4 UP／46 DOWN**：中華電2412、台灣大3045、健策3653、鈊象3293。美股11/16正常盤尚未開始，教師11/16美股欄位的實際交易時段對齊未確認，因此本份排除來源日期>11/13的NASDAQ／S&P500／VIX欄位；台股與韓股仍用11/16。這是**C晚間保守美股截止版**，不是完整原D，也不是原C晨間資訊時點的完全相同版本；原D明早流程保留。未讀取11/17答案、未提交平台、未安裝排程。原C11/13重現、獨立Ridge解、目標占位與排除美股欄位擾動不變性通過。[方法與檔案](E7_1_NOV17_EVENING.md)。

> **新版1116.zip教師答案核對與11/17準備完成（2026-11-16 21:43，台灣時間）。** 50股調整開收盤與標籤皆有效，實際2漲／47跌／1平盤。原D **42/50、84%、AR+4.149203%**；使用者提供隊友檔 **19/50、38%、AR−0.517631%**；AlwaysDown96%、+4.577154%。與下午公開價報酬最大差僅2.31e−14 pp，教師資料已確認先前暫算；此為本機評分，非平台提交／榜單確認。歷史共同列未變，凍結1112歷史、追加1113與1116新日期，忽略四個舊日期回填。**11/17固定原D訓練資料已準備至11/16，共83,324股票日；當晚目標夜盤尚未結束，尚無11/17預測CSV。** 產檔腳本限11/17 05:00～08:55執行，取得完整夜盤後才擬合輸出；原D11/16重現及占位不變性通過。沒有安裝排程、沒有平台提交。[教師核對與明早流程](E7_2_NOV17_PREPARATION.md)。

> **E7.6 星期／星期一實驗與舊方法11/16回放完成（2026-11-16收盤後）。** 固定原D設定，比較70欄原D、76欄星期＋觀測間隔、80欄再加星期一×夜盤／昨日市場交互項；150次逐日CPU擬合。初始train截至8/31，9～10月39日validation平均AR依序 **+0.219301／+0.238775／+0.240956%**，選定交互版；11/2～13已開封10日test依序 **+0.316515／+0.472866／+0.192503%**，選定版未勝原D。簡單日曆版列候選，不能由test重選冒充獨立成功。Validation僅6個星期一，兩種擴充在週一子集皆低於原D；此前11月僅2個星期一且市場皆漲，不能從今日下跌推論週一偏空。**11/16暫算原D84%、AR+4.149203%；日曆版76%、+3.706781%；交互版78%、+3.782731%。** 先前市場＋個股Ridge44%、+0.868487%，Huber46%、+1.302828%，加重夜盤rho=.1為78%、+3.782731%，也都未改善原D。分層Ridge雖抓到統一／萬海，但猜30股漲、誤報多。**保留原D；所有新模型今日結果均為已看答案後固定設定回放、公開未調整價暫算，非教師正式成績或盤前提交。** 當日答案未輸入模型，原02:00預測未變；歷史D全部日期連續分數重現、時序與獨立評分核對通過。[日曆完整實驗](E7_6_CALENDAR.md) · [舊方法今日比較](E7_5_NOV16_REPLAY.md)。

> **11/16收盤公開行情暫算完成（2026-11-16約14:39）。** 一般交易13:30收盤，1116.zip教師50股開收與y仍全−1；改以48支上市官方日報＋2支上櫃官方MIS一般交易13:30成交（另核對Yahoo）暫算。實際**2漲／47跌／1平盤**；02:00留存的原D預測6UP／44DOWN未變，**42/50正確、84%、AR+4.149203%**。AlwaysDown **48/50、96%、+4.577154%**，D低0.427952 pp；六個UP均錯，TP/FP/FN/TN=0/6/2/42。**公開未調整價暫算，非教師正式調整價成績；待ZIP更新另核對。** 原預測雜湊一致，未重訓、未改預測、未提交。11/16公開結果現已檢視。[來源與完整紀錄](E7_2_NOV16_PUBLIC_SCORE.md)。

> **目前使用原版D；11/16盤前預測已產生（2026-11-16 02:00，台灣時間）。** 使用者選擇原E7.2 D：70特徵分組Ridge，lambda=1、昨日rho=.1、夜盤rho=1、90日平方衰減；訓練截至11/13共83,274股票日。**6 UP／44 DOWN**，尚未讀取11/16結果、沒有當日AR或平台提交。已取得11/16歸屬夜盤，官方頁確認實際時段11/13 15:00～11/14 05:00；下載及預測皆在盤前。凍結1112歷史只追加11/13，保留原D有效列規則；未使用E7.4加重夜盤或E7.5分層。原D重現、獨立解、當日占位不變性及50股格式核對通過。[方法、快照與產檔紀錄](E7_2_NOV16_FORECAST.md)。

> **E7.5 已完成實測（2026-11-16）：9～10月validation、11月已開封test。** 初始train截至8/31，每日預測後才將答案加入次日訓練；最新1113.zip故V=39日、T=11/2～11/13共10日。市場21欄日級Ridge＋個股54欄置中殘差Ridge／Huber、匹配直接Huber及原D對照，294次主要CPU擬合。V選出**市場＋個股Ridge：平均AR+0.312166%、55.8462%、28/39正AR**；T卻**−0.190559%、總和−1.905590%、46.2%、5/10正AR**。T分層Huber−0.097960%、直接Huber−0.356271%、純市場−0.174447%；純個股Ridge+0.212225%、匹配原D+0.333103%、匹配夜盤rho=.1+0.447257%。市場方向僅4/10，11/11猜1UP、11/12猜49UP；11/13雖60%、+0.657548%，整段test仍失敗。**不取代D，不依test重新選模；11月早已被檢視，非真正未見。** 排除26個歷史49股訓練日期，各模型同樣本；1113補四個舊日期的200筆無效股票占位及有效global，本輪固定1112歷史只追加11/13，避免悄悄回填。修正後validation21,450筆策略預測完全重現。程式已通過時序／當日擾動、線性等價、置中、來源雜湊及獨立評分檢查。[完整實測與逐日結果](E7_5_MARKET_STOCK_RESULTS.md)。

> **E7.5 市場＋個股分解已完成設計（2026-11-14），尚未訓練／回測。** 延續舊E5.1未執行構想：市場目標為課程50股等權盤中報酬m，個股目標為r−m；日級市場Ridge＋共享個股Ridge／Huber，預測殘差跨50股置中後加回市場預測，>0判UP。市場代理不等於TAIEX；盤前不能使用當日真實m。48日已開封資料描述性分解：市場日期間變異占股票日總變異22.900475%，不是可預測R²。設計含純市場／純個股、匹配直接Huber、既有D控制；線性加法等價情況須驗證，避免把重新參數化宣稱新訊號。沿用90日平方衰減、逐日訓練和已開封11/13回溯標記；無新AR。[設計稿](E7_5_MARKET_STOCK_DESIGN.md)。

> **E7.4 夜盤組倍率比較與11/13回溯完成（2026-11-14）。** 固定70特徵、lambda=1、昨日rhoY=.1、90日平方衰減，只測夜盤rhoN={1,.3,.1,.03,.01}；5組×48日=240次CPU擬合。9/1～11/12平均AR依序 **+0.243882/+0.256215/+0.263459/+0.226915/+0.241378%**，開發選定 **rhoN=.1**（日AR總和+12.646018%、準確率54.0417%、28/48正AR）。對原D平均改善+0.019577 pp，探索性95%[-0.089390,+0.148045]；11/6單日增益+3.558812 pp大於全期淨增益+0.939675 pp。凍結選擇後再做5次11/13擬合：**所有rhoN<1皆0 UP／50 DOWN、21/50正確、42%、AR−0.121699%**，原D仍46%、+0.011543%。選定組把中租與遠傳從正確UP改為錯誤DOWN。較低懲罰允許較大係數，不保證偏多；11/13夜盤上漲約1.15%，選定模型夜盤項仍負，昨日組負向貢獻更大。合併49日選定組平均AR+0.255598%、總和+12.524319%、53.7959%、28/49正AR。**結果不支持夜盤越重越好；保留開發候選，不宣稱穩定取代。11/13早已開封，非未見測試，沒有依11/13重新選倍率。** 原D48日及11/13逐股重現、獨立sklearn與評分核對通過；沒有新聞或平台提交。[全部倍率與回溯報告](E7_4_NIGHT_PENALTY.md)。

> **E7.3 免費新聞收集已完成首批（2026-11-14）；尚未訓練新聞模型。** 中央社產經／科技／國際 RSS 各20筆、證券列表20筆、台積電主題48筆，去重 **123個網址、125個觀測版本**；31篇直接提及指定股票，覆蓋 **4/50股**（台積電29、聯發科2、大立光1、中華電1，同篇可多股）。台積電採樣偏重；公司提及不等於利多／利空。修正東南亞、元太外匯等名稱歧義；保存刊登時間、首次取得時間、原始快照與雜湊，初步輸出24/72小時新聞數及事件類別。GDELT歷史查詢HTTP429，未取得完整9月至今資料。**11/13 08:55嚴格可用新聞為0**，因首次收集在11/14，不能回填冒充當時快照；11/13仍為已開封期間。未安裝自動排程、未改D、無新AR。[收集結果與時間規則](E7_3_FREE_NEWS_COLLECTION.md)。

> **E7.2 D 的 11/13 回溯驗證完成（2026-11-14）。** 固定 lambda=1、rho=.1、70 特徵，訓練截至 11/12，僅新增盤前結束的官方夜盤。D 猜 2 UP／48 DOWN，**23/50 正確、46%、AR +0.011543%**；C **−0.358821%**，公開資訊落後一日 **+0.190519%**，跟昨天 **+0.595377%**。相對 C 改 5 股（全由 UP→DOWN）：3 對2錯，淨改善 **+0.370364 pp**，約95%來自健策改判。TP/FP/FN/TN=2/0/27/21，漏判上漲仍嚴重。D 合併至49日平均AR **+0.239141%**、日AR總和 **+11.717887%**、準確率53.8367%、31/49正AR。11/13已在D設計前開封，此次只能稱固定設定事後回溯，不能稱未見測試；未依本日結果改模型或提交平台。原C預測與程式雜湊核對通過。[完整對照](E7_2_NOV13_SCORE.md)。

> **E7.2 D（2026-11-14）：固定 C 加入免費公開台指期夜盤已完成。** 本次 D 依使用者新定義代表公開資訊版，不是早先未執行的 Elastic Net。固定 lambda=1、rho=.1、90 日平方衰減；C 63 特徵，D 新增 6 個夜盤價量特徵＋缺值旗標，共 70 特徵。免費官方期交所下載 84 月、45,539 筆 TX 日夜盤紀錄，訓練 1,617 日期及驗證 48 日期的公開特徵皆完整。9/1～11/12 三策略 ×48=144 次擬合：**D 平均 AR +0.243882%、總和 +11.706344%、準確率 54%、30/48 正 AR**；C 原設定重現 **+0.198971%**；公開資訊再落後一交易日期 **+0.183816%**。D 分月 9/10/11 月 **+0.126482/+0.317005/+0.350401%**。D−C +0.044911 pp，探索性 95% [-0.081289,+0.209797]；**11/6 單日改善 +3.897298 pp 超過全期淨改善 +2.155724 pp**，48 日勝21/負23/平4，不能宣稱穩定顯著改善或取代原 E6 候選。只取歸屬日期 t、最晚 t 05:00 前結束的夜盤 OHLC/量，前次日盤價限定來源日期 < t；同日日盤、結算、未平倉量都未用。市場行情發生／揭露在盤前有官方制度依據，但歷史下載修訂與當時快照仍有稽核限制。新聞 RSS／重大訊息 API 免費連線成功，僅最新快照，未回填歷史、未加入模型。**本次未載入 1113.zip，沒有新 11/13 預測或評分；11/13 先前已開封的事實保留。** [完整方法、免費來源與結果](E7_2_FREE_PUBLIC_FUTURES.md)。

> **11/13 對答案已完成（2026-11-14）。** E7.1 C(lambda=1,rho=.1) 沿用既存 SHA-256 一致的預測，未重訓：實際 **29 漲／21 跌**，預測 7 UP／43 DOWN；**22/50 正確、44%、AR −0.358821%**。AlwaysDown −0.121699%、AlwaysUp +0.121699%、跟昨天 +0.595377%。TP/FP/FN/TN=4/3/25/18；健策錯猜 UP、實際 −8.788396%。同設定追加至 49 日平均 AR +0.187588%、總和 +9.191799%、準確率 52.6939%、28/49 正 AR。1113.zip 舊日期無修訂。11/13 現已開封；原預測於 11/14 回溯生成，非盤前實盤紀錄；不可把開發期加一天稱為獨立測試。[評分紀錄](E7_1_NOV13_SCORE.md)。

> **11/13 回溯預測已產生（2026-11-14）。** 依使用者指定使用 E7.1 A/B/C 網格最佳 C（lambda=1、rho=.1，63 特徵），訓練截至 11/12 共 83,224 股票日，預測 **7 UP／43 DOWN**。這是 11/13 之後生成、未使用 11/13 結果的回溯預測，不是開盤前留存或平台已提交紀錄；目前沒有 11/13 真實值，未計算 AR／準確率。產檔腳本 `scripts/predict_e7_1.py` 通過合成日期邊界不變性、獨立 sklearn 解與 11/12 既有預測重現。50 股 CSV／詳細預測保存在 gitignored `data/live/E7.1_forecast_2026-11-13/`；彙總來源紀錄 `results/E7.1/forecast_2026-11-13_metadata.json`。未取得 11/13 官方範本，輸出依 Top50 與既有 11/11 檔的 ID 順序、id/日期欄格式。

> **E7.1（2026-11-14）：A／B／C 分組 Ridge 與 rho 網格已完成。** 9/1～11/12 共 48 日已開封開發驗證、28 設定 × 48 日 = **1,344 次逐日重訓**。A 僅昨日組 20 特徵；B 全部 63 特徵、rho=1；C 相同 63 特徵改變昨日組懲罰。lambda={0.001,0.01,0.1,1}、rho={0.1,0.25,0.5,1,2,4}，樣本時間權重仍為 90 日平方衰減。各組開發最佳：A lambda=.001 平均 AR **+0.109493%**；B lambda=1 **+0.148747%**；C lambda=1/rho=.1 **+0.198971%**（日 AR 總和 +9.550620%、準確率 52.875%、28/48 正 AR）。C 最佳 9/10/11 月平均 **+0.125560/+0.322753/+0.100791%**；與同 lambda 的 B 差額 +0.050224 pp，探索性 95% 區間 [-0.060847,+0.170876]，未校正網格選模。rho 越小不是越好；原 E6 Ridge mixed / BCE28 / 等權 Huber 仍較高。新實驗六個 global 欄位都只取來源日期 < t，較 E6 同日期 US 更保守，因此舊模型差額不能單歸因於特徵或懲罰。通過前綴／當日擾動、獨立 sklearn 解、rho 係數懲罰效果與獨立分數重算。沒有加入外部資料、沒有 Elastic Net、沒有新未見測試或未來提交。[完整網格與方法](E7_1_GROUPED_RIDGE.md)。

> **E7.0（2026-11-14）：昨日方向＋保留／翻轉修正已完成。** 沿用 9/1～11/12 的 48 日已開封開發驗證，完成 144 次模型擬合；每日只訓練日期 < t，原 E6 三候選重用既有預測。Yesterday 平均 AR **−0.156265%**；反著昨天 **+0.156265%**；產業條件延續／反轉規則 **+0.214060%**（準確率 53.625%、27/48 正 AR、翻轉 45.5%），為新修正方法第一，但低於 Ridge mixed **+0.269964%**、BCE28 **+0.265417%**、等權 Huber **+0.264906%**。個股規則 **+0.112483%**、14 欄保留分類 **+0.105941%**、28 欄 **+0.081217%**、28 欄保守翻轉 **−0.107204%**（翻轉僅 5.458%）。產業規則 9/10/11 月平均 AR **+0.237203/+0.169810/+0.256046%**；對 Yesterday 差額 +0.370324 pp，探索性 5 日區塊 bootstrap 95% [+0.163095,+0.586194]，對舊模型差額區間含零，未校正策略搜尋。新策略全部使用前日或更早個股／市場／產業資料，沒有當日 US 輸入；不能把看過的開發期稱為未見測試，也不能將 keep/flip 表示本身視為新資訊。未產生未來提交、未取代原候選。[完整方法與結果](E7_0_YESTERDAY_CORRECTION.md)。

> **最新更新：11/12 固定策略追加評估。** 當天 14 漲、36 跌；BCE28 AR **+0.1123%**，為 16 個模型最低，低於 AlwaysDown **+2.4345%**。9/1–11/12 共 48 日累計平均 AR：Ridge mixed **+0.269964%** 第一、BCE28 **+0.265417%** 第二、等權 Huber **+0.264906%** 第三。原參數未調整；以截至 11/11 的資料訓練，這是事後追加評估，並非開盤前留存的實盤預測。11/12 已開封；下方原 47 日結果保留作歷史紀錄。詳見 [完整追加結果](E6_0_NOV12_EXTENSION.md)。

Updated: **2026-11-12 (Asia/Taipei)**. Repository: `Yangray0124/html_fp` (private).

## LATEST E6.0 — daily online development validation completed (2026-11-12)

**User-authorized new protocol:** initial Train is all available valid dates through 2026/08/31, including earlier opened June–August data; validation begins 2026/09/01 and continues through latest archive date **2026/11/11**. For EVERY strategy/date: fit only dates strictly before target date, predict all 50, score, then include that date for the next fit. Full retrain each date, no within-day label leakage. User clarified weighting means newer data receive greater weights: `w=(1+calendar_age_days/90)^(-2)`, normalized to mean 1 each fit. Scale 90 days fixed before full run. This supersedes old split restrictions ONLY for this explicitly requested experiment; old E0–E5 records are retained.

**Actually completed 16 model/feature strategies × 47 valid dates = 752 fits on CPU**, plus AlwaysDown, AlwaysUp, Yesterday baselines. Removed 50 invalid-price rows on 2026/10/23 BEFORE stock lag/rolling features; initial 80,874 training stock-days, last fit 83,174, validation 2,350. Snapshot SHA-256 and versions in `results/E6.0/config.json`. Latest archive has no 11/12 observations. September–November is deliberately inspected and used for strategy selection; no pristine test remains in this evaluation.

Models: Huber-LightGBM (E4-like fixed trees), Ridge, Logistic and P99 return-weighted BCE-LightGBM. Feature bases: original14, no-US12, market/sector context28. Basis transforms: raw, abs, full degree2 (119), sin/cos (42), signed square (28), mixed (75). Train-only median imputer and time-weighted standardization; transformed z clipped [-10,10]. One H14 uniform-weight control isolates time weighting. Broad 7-sector mapping frozen from repo taxonomy; no clusters fitted to validation outcomes. Classification scores use >=.5, regression predicted return >0.

**Results (mean Signed AR / sum of daily 50-stock means / accuracy / positive-AR dates):**
- BCE28_return_cap99 **+0.268675% / +12.627733% / 53.7447% / 30 of 47** (1263/2350 correct).
- R14_mixed **+0.263486% / +12.383838% / 54.0% / 26 of 47** (1269 correct).
- H14_uniform_control **+0.215461% / +10.126676% / 54.8511% / 24 of 47** (1289 correct).
- H14_raw with time weights **+0.038526% / +1.810728% / 51.4468% / 22 of 47**.
- H28_context **−0.039205% / −1.842638% / 50.6383% / 24 of 47**.
- AlwaysDown **−0.039436% / −1.853509% / 51.7872% / 20 of 47**.
- AlwaysUp **+0.039436% / +1.853509% / 48.2128% / 27 of 47**.
- Yesterday **−0.128111% / −6.021223% / 48.9787% / 16 of 47**.

**Interpretation:** top two are development candidates, retain unweighted Huber as control. Time weighting degraded Huber; adding context to Huber also degraded it. Ridge mixed helped versus raw Ridge in this period. BCE28 changes both model/objective and features; need matched BCE14 to isolate context value in a NEW experiment, not claim context alone caused gain. Top three each have positive mean AR in Sep, Oct, and first eight valid Nov dates. Top two paired 5-day circular date-block bootstrap mean gains vs unweighted Huber are +0.053214 pp CI [-0.273784,+0.351528] and +0.048025 pp CI [-0.189062,+0.286787]; both include zero; 3000 resamples, no correction for 16-strategy selection. Daily AR sums are NOT compound returns or official mean AR; separate illustrative compounded returns are in summary.

**11/11 remains unsuccessful:** BCE28 AR −0.8670%, 9 UP calls; Ridge mixed −1.1261%, 2 UP; unweighted Huber −1.2443%, 4 UP; time-weighted Huber −1.3116%, 2 UP; H28 context −1.4492%, zero UP. These are newly replayed daily retrained models, NOT the user's unknown-generation 12-feature submission. Do not tune on this single date's outcomes or claim this task solved the broad-up-day failure.

Verified prefix invariance and current-day outcome perturbation, strict train-date cutoffs, +50 training rows/day, 50 unique predictions/date/strategy, independent metric recalculation and opposite Always Up/Down AR. **US publication timestamps, holiday alignment and revised-snapshot availability remain unaudited**, so do not claim fully point-in-time-safe real 09:00 replay.

Artifacts: `experiments/e6_0_daily_online.py`, `scripts/report_e6_0.py`, `docs/E6_0_DAILY_ONLINE.md`, `results/E6.0/{summary.csv,monthly_summary.csv,paired_bootstrap_exploratory.csv,config.json,verification.json,comparison.svg}`. Gitignored `data/live/E6.0/{stockday_predictions.csv,daily_metrics.csv,fit_log.csv}` stores 44,650 per-stock strategy rows (19 including baselines). The task only compares strategies; no future daily submission generated. Repro environment `.venv` (Python 3.11), installed existing requirements. E5.1 market/residual decomposition remains unexecuted; E6.0 is the new evaluation-framework experiment, not that decomposition.

## Recent breadth inspection through 2026-11-11

At user request, inspected the latest 20 valid 50-stock dates in `data/1111.zip`, spanning **2026-10-13 through 2026-11-11**. This entire displayed range is now opened descriptive data. Prior to 11/11, the last 3 valid dates (11/06, 11/09, 11/10) had mean stock-day UP fraction **71.3333%** and mean intraday return **+2.197782%**; preceding 5-date and 10-date UP fractions were **49.2%** and **44.8%**. Recent rebound is visible, but does not establish that a momentum rule forecasts the next day or explains the submitted model's internals. No retraining or threshold tuning performed. Local date-level table: `data/live/diagnostics_2026-11-11/recent20_market_breadth.csv` (gitignored).

**New data quality finding:** all 50 target stocks have invalid adjusted prices on **2026-10-23**; inspected stock 2330 has adjusted open=-1, adjusted close=-1, y=-1. Excluded invalid-price rows from breadth calculation, never count as DOWN or FLAT. Earlier non-empty-field checks did not detect these sentinels. Need audit actual live generation code for sentinel handling before computing rolling features; no evidence yet that this defect caused the 11/11 prediction errors. These are file-valid observation dates, not an externally verified exchange-calendar audit.

## 2026-11-11 actual submitted prediction audit

User supplied local `data/live/phase2_2026-11-11_E4_HuberLightGBM_12features_NO_US_CLOSE.csv` (SHA-256 `ebd48a14acaaaf7177b811ccf6f70e21f21acba9b13a65229230731f103877e0`). Matched all 50 unique Top50@Y IDs to `data/1111.zip` actual 2026-11-11 adjusted open/close; all actual labels agree with the price definition. Submitted predictions: **6 UP, 44 DOWN**; actual: **40 UP, 9 DOWN, 1 FLAT**. Confusion: TP=6, FN=34, FP=0, TN=10 (flat counts as binary 0). Accuracy **32%**, Signed AR **-1.056281%**; same-day Always Down **-1.449220%**, Always Up **+1.449220%**. All six UP calls were correct, but UP recall was only **15%**; this one day does not establish future precision. Aggregate loss reflects widespread missed intraday rises across multiple sectors.

**Provenance limitation:** filename explicitly says `12features_NO_US_CLOSE`; historical E4.0 champion uses 14 features. No generating script, model artifact, exact feature list, training cutoff or prediction-time input snapshot for this submission was found in this checkout. Do not call this a confirmed evaluation of the documented 14-feature E4, and do not assert the removed features caused the loss. The two documented E4 global inputs are Nasdaq return and VIX change, but their omission in the submitted variant is only a hypothesis until code is recovered. No model was refitted and no new model experiment was completed. Next diagnostic should recover submission provenance and compare matched 12/14-feature controls on historical development folds before testing market/group features. 11/11 remains opened descriptive data, not a tuning target.

Local-only per-stock comparison and metadata: `data/live/diagnostics_2026-11-11/stock_comparison.csv`, `summary.json` (gitignored). Only aggregate outcomes are recorded in tracked docs.

## 2026-11-11 outcome inspection — opened descriptive date

At the user's explicit request, inspected the 2026-11-11 outcomes from local `data/1111.zip` (SHA-256 `75d6258fe9e23dbe45261d0b86c9f0e2d533a047a6acf6b7b713d108cb6e5171`). Used the original teacher archive's `Top50@Y` list. All 50 stocks have exactly one row on this date, finite positive adjusted open/close, and supplied `y` agrees with `adjusted_close > adjusted_open` for all 50. There are **40 UP, 9 DOWN, 1 FLAT** (official binary labels: 40 ones, 10 zeros); equal-weight mean open-to-close return is **+1.449220%**. These are observed outcomes, not predictions or a model evaluation. **2026-11-11 is now explicitly opened and must not be described as an untouched test date.** No model was fitted or selected. Raw archive and per-stock outcomes remain outside Git.

## NEW LATEST E5.0 — Return-weighted binary classification actually tested (2026-11-11)

User requested ONLY #1 from earlier six recommendations: `Return-Weighted Classification`, not Market+Stock, cross sectional, overnight, regime, or rolling. **We actually trained 6 x 7 = 42 LightGBM models** from the user-supplied teacher `fin_pred_data.zip`, same **14 E4.0 lagged features**, same E4.0 tree design: 120 trees, max_depth 3, 7 leaves, min_child_samples 250, lr=.04, L2=100, seed=42. Seven expanding historical dev folds 2023H1, 2023H2, 2024H1, 2024H2, 2025H1, 2025H2, 2026JanMay (819 dates, 40,939 stock-days); training uses only prior dates and only through **2026/05/29 (77,674 stock-days)**. The previous E4 Huber was re-fit as a control and EXACTLY reproduces original +0.078486568% seven-fold mean AR. Test labels NEVER used for training or sample weighting. **Weights normalized to mean 1 WITHIN each train fold** to keep absolute L2 scale comparable. Variants: unweighted BCE, abs return, clipped at TRAIN abs-return P95 and P99, sqrt(abs return), E4 Huber regression. Raw abs-return weighted BCE score is NOT ordinary P(UP); ideal threshold at .5 approximates E[r|x]>0. Capped/sqrt weight break exact equivalence.

**Seven-fold equal-fold mean Signed AR / wins against Always Down / mean UP rate**:
- Always Down **+0.042505%,** no model.
- Unweighted BCE LightGBM **+0.039238%**, 3/7, UP 5.60%, Acc 55.38%.
- abs-return weighted BCE **+0.061230%**, 5/7, UP 47.50%, Acc 51.57%.
- cap Train P95 weighted BCE **+0.063031%**, 5/7, UP 46.40%.
- cap Train P99 weighted BCE **+0.067410%**, 5/7, UP 47.73%, Acc 51.65%.
- sqrt(abs-return) weighted BCE **+0.065403%**, 5/7, UP 43.59%.
- **E4.0 Huber-LightGBM +0.078487%**, 6/7, UP 32.98%, Acc 53.18%.

**Opened June–September 2026 full 84-day 4,200-stock-day retrospective check**: created by combining original teacher ZIP with the user's September-onward `data.zip`, training FIXED as-of through 2026/05 and only scoring after 2026/06. Note we had already inspected these 84 days before, so **NOT pristine, cannot select weights based on it**. Always Down **−0.020392%**; unweighted BCE **+0.033313%**; |r|-weighted BCE **−0.034207%**; clipped P95 **+0.001676%**; P99 **−0.025611%**; sqrt |r| **+0.030447%**; **E4 Huber +0.075071%**. Main result: weighted classification improved vs unweighted on historical seven-fold dev average but does NOT replicate on 2026 84-day opened period; **do NOT replace E4 Huber baseline**.

Exploratory 5-consecutive-trading-day within-fold circular moving-block bootstrap B=3000, paired by DATE (50 stocks/day correlated): P99 weighted vs unweighted +0.02816 pp, 95% **[-0.01528,+0.07749]** pp; P99 vs E4 Huber -0.01109 pp, interval **[-0.04090,+0.01742]** pp; intervals include zero, no multiple testing correction. Posthoc 2024-08-07, 2025-04-08,11,15 omitted from EVALUATION ONLY: P99 +0.0640% vs Down +0.0561%, 4/7 wins; Huber +0.0770%, 5/7. Do not cherry-pick events.

**Artifacts**:
- GitHub `docs/E5_0_RETURN_WEIGHTED_CLASSIFICATION.md` (full methodology, results, caution);
- `experiments/e5_0_return_weighted_classification.py` (repo reproducible run, imports existing `experiments/e4_0_return_regression.py`);
- `results/E5.0/summary.csv`, `results/E5.0/period_AR_percent.csv`, `results/E5.0/opened_84day_descriptive_NOT_for_tuning.csv`, `results/E5.0/bootstrap_selected.csv`; README `#e50`.
- Local fully executed original script `/mnt/data/E5_0_run/e5_0_return_weighted_classification.py` and original E4 imported source; detailed `/mnt/data/E5_0_return_weighted_classification/`: fold_metrics.csv (42 rows), feature_split_importance.csv, event_sensitivity.csv, block_bootstrap_exploratory.csv, local_daily_validation.csv, config.json, opened 84 descriptive.csv, README_E5_0.md, E5_0_comparison.png. User download `/mnt/data/E5_0_return_weighted_classification_2026-11-11.zip`. Exact sandbox file path needs verification in new sessions.

**NEXT** user hasn't yet asked E5.1; current best is E4 Huber, E5 weighted BCE as secondary. Persistent issue: full 09:00 availability audit for source global course alignment not yet done. Do not submit E5 2026-11-11 CSV based on 84-day historical results.

## NEW LATEST E4.1 — 3 previous trading-day intraday pattern & E4 ablation (2026-11-11)

The user asked whether top stocks UP/DOWN on Taiwan **2026-11-10** were rising during previous 3 trading days (2026-11-05, 06, 09) and whether one can use last three days to predict. The original course ZIP `fin_pred_data.zip` + the new user incremental `data.zip` were actually loaded. **11/10 had 24 of 50 stocks up, 26 down or flat**. The top rising stocks included 1303 +3.96% (previous intraday 11/05 −6.74%, 11/06 +6.68%, 11/09 +6.05%), 3017 +3.33% (−6.39%, 0.00%, +9.25%), 2059 +3.32% (−4.02%, +5.07%, +4.71%), 2603 +3.02% (−3.90%, +2.71%, +0.41%). But falling 2207 −4.33% previously was UP +0.75%, +0.19%, +2.11%; 3653 −4.30% previously −4.05%, 0%, +12.48%; 2327 −3.48% previously −7.01%, +2.61%, +4.71%. This demonstrates prior intraday rebound NOT enough to select next day's sign.

For 11/10 50 targets, **18/24 actual UP (75%) vs 18/26 actual DOWN/FLAT (69%)** had >=2 UP among previous three intraday trading sessions. Prior market-wide intraday UP counts: 11/05 **3/50**, 11/06 **44/50**, 11/09 **39/50**, 11/10 **24/50**. Yet previous 3-day close-close momentum, `close_Nov9/close_Nov4−1`, was negative for **45/50**, positive 4/50, 0 for 1/50, showing difference between overnight gap and prior intraday pattern.

**Seven historical expanding WF dev folds through 2026 May (the 2026 Jun-Aug already opened dates NOT used to tune):** always Down AR +0.042505%, last 3 intraday majority-up -> UP AR **+0.0032%**, last 3 intraday sum > 0 -> UP AR **−0.0173%**, last 3 close-close cumulative drop -> predict UP contrarian AR **+0.0332%**. Simple three-day rules do not exceed baseline historically, even if a three-day reversal yielded 11/10 single-day AR +0.2098%.

**Actually ran 14 LightGBM fits with identical settings** comparing original E4.0 `EXT` 14 features vs the same 14 plus 5 added date-safe features: `prev_intraday_lag2`, `prev_intraday_lag3`, `prev3_intraday_up_count`, `prev3_cc_momentum`, `prev3_intraday_sum`; all are based on t−1 or earlier, all runs use 2023 H1–2026 Jan-May folds and fixed 120-tree 7 leaf depth3 Huber LightGBM hyperparameters. Original **mean AR +0.078486568%, 6/7 folds win vs Always Down**, mean Acc 53.177965%; Extended19 **mean AR +0.071087413%, 3/7 wins**, mean Acc 53.027156%; improvement is **NEGATIVE −0.007399 pp**. 19 input lag ablation did not help. No data science claim about significance or generalization; exploratory dev set observed many times. 11/10 is descriptive only, not a legitimate model-selection source.

Full private user data and per-stock Oct–Nov 10 returns are **not on GitHub**. Local diagnostics in current runtime `/mnt/data/E4_0_20261110_replay/recent3_diagnostic/`: `nov10_50stocks_recent3_full.csv`, `top12_up_nov10.csv`, `top12_down_nov10.csv`, `nov10_strategies.csv`, `three_day_strategies_by_period.csv`, `three_day_strategies_summary.csv`, `E4_recent3_lags_fold_ablation.csv`, `E4_recent3_lags_ablation_summary.csv`. They must be verified in any future session before links.

GitHub artifacts: `docs/E4_1_RECENT3.md`, `experiments/e4_1_previous_3day_ablation.py`, `results/E4.1/summary.csv`, README `#e41`. **Conservative recommendation:** keep current original E4.0 14 features for now, do not fit 3-day arbitrary patterns based on the opened Nov10 outcome; next consider new market gap vs intraday decomposition, separate actual before-09:00 availability, test on truly unseen dates.

## NEW LATEST 2026-11-11: E4.0 Expected Intraday RETURN instead of P(UP) — ACTUALLY RUN

User asked to "先做成預測值；看看哪些先值得改，直接動手改". Motivation: contest Signed AR `mean(sign_pred * true_return)` depends on magnitudes, so simply classifying `P(UP)>.5` is not in general Bayes optimal for expected AR. We built E4.0 from scratch, **ran 13 variants for 7 expanding chronological validation folds, 91 trained models** on the teacher's private `fin_pred_data.zip`, 50 Top50@Y stocks. **77,674 rows prior to 2026-06-01**, all 2026 Jun-Aug 64 already-opened dates excluded BEFORE scoring/training/tuning; official full Phase1 is 84 days/4200 rows, not scored. Old E1.4–E3.0 results preserved. All folds only train on prior dates. Classifier pipeline and numerical comparisons reproduce original E1.4/E3.0 results exactly.

**Target:** `r=adjusted_close/adjusted_open-1` (decimal), train regression on `100*r` percentage points for numerical stability, predict `r_hat` (divide output by 100), official binary UP if `r_hat>0`, DOWN otherwise. Huber-LightGBM uses objective='huber', alpha=.9; this **does not strictly optimize mean AR**, but may be empirically effective. Classification baselines use `P(UP)>=.5`. All transformations fit train only. Time-zone/date availability of US overnight ^IXIC, ^VIX aligned with TW dates only sample-verified, global full history publishing times/holidays not yet audited. TX_OI from course is **open interest**, NOT exchange night price, and NO external TAIFEX night or FinMind margin datasets were used.

**Features & ablation**:
- `global2`: Nasdaq previous-night return, prior-night ΔVIX.
- `core9`: global2 + stock previous intraday/overnight returns + lagged foreign/investment-trust/dealer net buying divided by yesterday volume + lagged foreign ownership level/change.
- `extended14`: core9 + lagged TX_OI percent change, previous 5-day average intraday return, trailing 20-day close-close volatility, 20-day trailing relative stock volume, trailing 5-day close-close momentum, ALL lagged >= one stock trading day.
- fixed model configs: Ridge(alpha=100), HuberRegressor(epsilon=1.35,alpha=100), Ridge with cubic SplineTransformer(n_knots=4) on 2 global indicators, LightGBM(objective='regression' or 'huber', 120 trees, 7 leaves, maxdepth3, min_leaf250, learning rate .04, reg_lambda100), HGBR(depth3 maxleaves7, 100 iters, learningrate .04). No tuning on opened test. LightGBM installed in current session; repo requirements updated lightgbm>=4.0.

**Actual seven-fold equal-weight mean AR and # folds above Always Down**:
| Method | Mean AR | Wins versus Always Down |
|---|---:|---:|
| Always Down | **+0.042505%** | — |
| E1.4 original 2-Global logistic classifier | +0.046285% | 2/7 |
| E3.0 original Spline + flows logistic classifier | +0.062481% | 4/7 |
| Ridge on Global2 | +0.022329% | 2/7 |
| Ridge on Global2 + flows with Spline | +0.060950% | 4/7 |
| Huber-LightGBM with Global2 ONLY | +0.039047% | 2/7 |
| Huber-LightGBM core9 | +0.066026% | 5/7 |
| Ordinary regression LightGBM extended14 | +0.058633% | 4/7 |
| **Huber-LightGBM extended14** | **+0.078487%** | **6/7** |
| HistGradientBoostingRegressor extended14 | +0.068338% | 5/7 |

**Important contrast:** E4.0 best Huber-LightGBM extended14 accuracy only **53.18%**, versus original E3.0 Spline+flows Logistic **55.83%**, yet AR higher. Mean predicted UP **32.98%** vs Spline's **1.69%**. Expected-return magnitude RMSE still high **1.8307 percentage points**, compared with constant-zero prediction **1.8325 pp** on the same all-fold pooled validation rows; predictive signal weak even though directional AR may improve. Previous E0.1 yesterday-follow on these SAME seven folds has mean AR approximately **−0.01405%**, NOT the +0.1411% from a DIFFERENT 2026 Jun-Aug opened period.

**Best fold actual AR**:
2023H1 +0.05542% vs Down −0.04484%; 2023H2 +0.08325% vs Down +0.03162%; 2024H1 +0.05698% vs Down +0.05345%; 2024H2 +0.01579% vs Down +0.01540%; 2025H1 +0.11779% vs Down +0.01537%; 2025H2 +0.05387% vs Down +0.07155% (ONLY loss versus Down); 2026JanMay +0.16631% vs Down +0.15498%.

**Exploratory uncertainty: 5000 within-fold, circular moving 5-trading-day block bootstrap**, paired by DATE (50 stock returns on one date treated together), equal-weight 7-fold AR uplift. Extended Huber-LightGBM vs Always Down **+0.035981 pp**, 95% **[−0.002269,+0.079205] pp**; vs E3.0 Spline Logistic **+0.016005 pp**, interval **[−0.015172,+0.047528] pp**. Both include 0, **DO NOT claim statistically reliable new edge**, also not corrected for repeated experimental model search on the development period. Event sensitivity: models TRAIN unchanged, evaluation only omits *previously discussed* 2024-08-07, 2025-04-08/11/15. Best Huber 7-fold AR becomes ~**+0.0770%**, Down ~**+0.0561%**, wins 5/7. One event 2025-04-11 contributes +9.75 percentage points *within that single date* to uplift vs Down. Still needs genuine future never-opened test.

**Artifacts confirmed GitHub:**
- [Repo E4.0 standalone script](../experiments/e4_0_return_regression.py) — reads teacher ZIP, 13 model setups, self-contained loader, history fold outputs; requires new `lightgbm` dependency added in `requirements.txt`.
- [docs/E4_0_RETURN_REGRESSION.md](E4_0_RETURN_REGRESSION.md) — full comparison/definition/limits.
- [results/E4.0/summary.csv](../results/E4.0/summary.csv) 13 models; [paired_block_bootstrap.csv](../results/E4.0/paired_block_bootstrap.csv); [event_sensitivity.csv](../results/E4.0/event_sensitivity.csv); [comparison.svg](../results/E4.0/comparison.svg).
- README #e40 lists headline. Large detailed local artifacts under `/mnt/data/E4_0_return_regression/`: `walk_forward_folds.csv` all 91 fold records, `local_daily_validation.csv` daily per model, `local_stockday_predictions.csv` derived 32MB, `return_calibration_deciles.csv`, result chart PNG/SVG, `config.json`, and `paired_block_bootstrap.csv`. To download local outputs with code, `/mnt/data/E4_0_expected_return_models_2026-11-11.zip` (8.4 MiB). These file paths must be reverified in any future session before linking; private raw ZIP NOT included.

**NEXT most meaningful direction**: hold E4.0 fixed; audit published US Global timestamps, use truly unseen data for holdout. Could test an explicit market-common-factor + stock idiosyncratic residual return model. Need not blindly add fourth/fifth polynomial degree. For any future 09:00 live submission, source data as-of accuracy critical and output final 0/1 not raw return.

## LATEST NEW BASELINE E0.4 — 100,000 random predictions (2026-11-11)

The user requested "試一下隨機預測". We ACTUALLY simulated **100,000 independent Monte Carlo runs per scheme** on the SAME OPENED `2026-06-01..2026-08-31` 64 Taiwan trading days × 50 course stocks = 3,200 stock-days. Source: user's `/mnt/data/fin_pred_data.zip` course data; sorted `date,stock_id`; `return=adj_close/adj_open - 1`; binary `UP` label verified exactly matches `return > 0`. NO model fitting, no model tuning, no held-out claims, not official full Phase 1 84-day/4200 predictions. Reproducible [script](../experiments/e0_4_random_prediction.py), [MC summary](../results/E0.4/random_summary.csv), [full methodology](E0_4_RANDOM_BASELINES.md), README `#e04`.

**Two distinct random nulls:**
1. `stockday_iid`: for each of 3200 stock-day instances, independent Bernoulli(.5) predicted UP. Seed **20261111**. AR mean **−0.000035%**, standard deviation **0.051644 percentage points**, MC 95% central interval **[−0.101408%,+0.100614%]**, mean accuracy **49.99935%** (MC 95% accuracy interval **48.25–51.75%**). Probability across 100K draws of achieving or exceeding E0.1 Yesterday Signed AR +0.141109%: **0.00309 = 0.309%**; probability of beating Always Down -0.054793%: **85.405%**.
2. `day_shared`: for each of 64 trading dates draw one random Bernoulli(.5) direction and use it for **all 50 stocks** that date, independently across dates. Seed **20261112**. AR mean **−0.000408%**, std **0.153051 percentage points**, MC central 95% **[−0.297896%,+0.299204%]**, mean accuracy **49.99078%** (MC 95% acc **45.59375–54.40625%**). Probability reaching E0.1 **17.971%**, beating Always Down **63.697%**. The 50 stocks share huge day-level market moves; random whole-day direction has ~2.96x AR SD and ~8.8x AR variance vs per-stockday random prediction, despite mean near zero for both.

Fixed observed historical baselines on these same returns: **E0.1 Previous stock day's sign** AR **+0.141109%**, Accuracy **52.375%**. **Always Down** AR **−0.054793%**, Accuracy **52.65625%**. Difference in Accuracy vs AR confirms **correctly predicting large return magnitudes matters**.

**Interpretation:** This is the distribution conditional on 64 observed returns and null random guesses, **NOT future-performance uncertainty**. The ~0.309% / ~17.971% are explicitly conditional null exceedance rates under DIFFERENT randomization schemes, NOT rigorous p-values proving E0.1 generalizes or a truly independent success (64 test days already opened and the research workflow developed models/selection repeatedly). 3,200 correlated stock-day observations do NOT imply 3,200 independent market dates. Better future evaluation: precommitted rule + unobserved future dates, compare yearly or daily block improvements. Do not misuse this as an 84-day Phase 1 score.

Local current session files: `/mnt/data/E0_4_random_baseline/` contains `random_summary.csv`, `fixed_baselines.csv`, `random_ar_distributions.png` and SVG, `config.json`; runnable `/mnt/data/e0_4_random_baseline.py`. Chart uploaded to repo is a Gaussian-approx visual for the two Monte Carlo distributions, with exact quantiles kept in CSV.

## NEW LATEST (2026-11-11): E3.2 — all E1.4–E3.0 models on the SAME opened 2026 June–August 64-day dates

The user clarified the screenshot showing official Phase 1 "**50 stocks × 84 trading days**" was a classmate's existing submission, NOT the user's. User then specifically requested: evaluate E1.4 through E3.0 on the **64 days where teacher ZIP actually includes answers**, instead of comparing the separate 7-fold Validation figures to E0.1's 64-day results. **We did this actual calculation in the current container**, with the user-provided `/mnt/data/fin_pred_data.zip`. Evaluation window **2026-06-01 to 2026-08-31 inclusive (64 days × 50 = 3,200 stock-days)**, training **all 77,674 previous stock-days before 2026-06-01**. Official full Phase1 has 84 days/4200 predictions, so these are **NOT full contest scores**. The 64-day period was **already opened** in previous E0/E2 analyses; these are retrospective illustrations and are NOT pristine Test outcomes. Old E1.4–E3.0 original development results and config are unchanged.

**Exact feature parity** was independently checked: newly prepared training features for all 77,674 pre-June rows MATCH their original local E1.4 and E3.0 loaders (dates, stock ID, y, realized returns, every feature array with NaN preserved). All refitted model hyperparameters, prior fixed C=.1, polynomial degree, spline definitions and 0.5 cutoff were frozen from prior tests. Local runnable all-in-one script `/mnt/data/e3_2_opened_64day_eval.py`; downloadable ZIP `/mnt/data/E3_2_64day_2026JunAug_results.zip` contains script, 28 variant aggregate results, 20 E1.6 selective-trading cases, daily local derived aggregates, monthly returns, nonparametric day-bootstrap and PNG/SVG graphs. Original source data never committed to GitHub.

**Selected same-64-day mean Signed AR / Accuracy (percentage):**

| Variant | AR | Accuracy | Predicted UP |
|---|---:|---:|---:|
| E0.1 Yesterday direction (fixed no-fit rule) | **+0.141109%** | 52.375% | 47.094% |
| E1.5 four features degree4 logistic | **+0.031845%** | 53.344% | 112/3200 |
| E1.5 four features degree3 logistic | +0.031469% | 53.250% | 103/3200 |
| **E3.0 global2_flow_spline** | **+0.028560%** | 53.594% | 60/3200 |
| E3.0 all targeted nonlinear + flow | +0.026544% | 53.750% | 139/3200 |
| E1.5 two global degree4 / degree5 | +0.023560% | 53.469% | 50/3200 |
| E3.0 global2_spline without flow | +0.023560% | 53.469% | 50/3200 |
| E3.0 shallow HistGradientBoosting | +0.008172% | 53.375% | 87/3200 |
| E1.4 four-feature linear | −0.04638% | 52.594% | 46/3200 |
| E2.0 RF from earlier opened-test run | −0.053546% | 52.594% | 8/3200 |
| E1.4 Global2 linear | −0.054793% | 52.656% | 0/3200 |
| E2.1 Global3 RF from earlier opened test | −0.054793% | 52.656% | 0/3200 |
| Always Down | **−0.054793%** | 52.656% | 0 |

**Most consequential finding**: `2026-06-08` dominates the apparent model improvements! E1.5 Global2 polynomial degree4 only predicts UP on this one day, all 50 stocks, and DOWN on all the other **63** dates. The single day explains **100%** of its mean AR uplift over Always Down. E3.0 Spline+flow only predicted UP on 60/3200 stock-days, 50 of them on June 8; **94.43%** of its AR uplift vs Always Down comes from June 8. Post-hoc omit June 8 from evaluation only (models unchanged): Global2 d4 AR **−0.015864%** equals Always Down on the remaining 63 days; E1.5 four d4 **+0.001852%**; Spline+flow **−0.011152%**; E0.1 Yesterday strategy **+0.151132%**; baseline Always Down **−0.015864%**. These are after-the-fact sensitivity measurements, NOT proposed training filters.

**E1.6 three-way long/short/flat also calculated** from the refit E1.5 Global2 degree1/degree4 probabilities with the previously explored delta grid. For degree4 and **δ=.04**, 2026 64-day mean simulated gross return across all stock-days **+0.0649%**, position coverage **90.625% (2900/3200)**, hypothetical assumed **10-basis-point transaction cost PER TRADE** net approx **−0.0257%**. Not valid to submit as teacher contest AR (which requires binary long/short); delta .04 was earlier selected after seeing many development thresholds and was not reselected from 64-day Test. Comparing this to E0.1 signed AR is NOT apples-to-apples because of abstentions.

**Exploratory day-block bootstrap on the 64 per-date mean uplifts vs Always Down:** four-feature d4 uplift +0.08664 percentage points, 95% interval approx [−0.0164,+0.2524] pp; Spline+flow uplift +0.08335 pp interval approx [−0.0023,+0.2469] pp; **includes zero** (64 independent-date resamples, ignores possible serial dependence). No statistical evidence of stable predictive edge in this already-opened period.

New GitHub [full explanations](E3_2_OPENED_64D_COMPARISON.md), [all 28 variants aggregate CSV](../results/E3.2/model_metrics_64d.csv), README `#e32`. Do NOT conflate E3.2's results with originally reported seven-fold Walk-Forward averages or official 84-day Phase1, and do not use these revealed 64 days for more tuning. For reproducibility, the runnable local script & CSV bundles are linked in the conversation's generated artifact ZIP, not committed to GitHub (repo retains the aggregate model scores and protocol). Future next step should be genuinely unseen dates and full source timestamp availability audit.

## LATEST E3.0 — Original-course institutional flow + spline logistic; event-day sensitivity (2026-11-11)

User requested adding public information (TX night session / institutional ownership / margin financing) and asked "Should we still use degree 4 or a better alternative?" We inspected course ZIP and found **previous day institutional net buying and foreign shareholding already present in each stock file**, plus `TX_OI` in Global (open interest, **NOT night TX price**). So E3.0 was **actually executed using the existing teacher ZIP only**. Real historical TAIFEX night prices and FinMind margin financing/short selling were **not obtained or evaluated**; a future E3.1 should be distinct and need licensed source data. The model uses previous stock trading day’s institutional buying normalized by volume and previous foreign holding level/change, plus earlier Global2 (Nasdaq and VIX delta), and optionally yesterday stock intraday/overnight and lagged TX_OI. Compare fixed C=.1 linear Logistic, degree4 Global-only, handcrafted signed quadratics, low-complexity cubic **SplineTransformer** on Global2 with flow features linear, and shallow HistGradientBoostingClassifier. Same 7 expanding development folds through 2026/05, no already-opened 2026/06–08 Test.

Headline mean CE/AR from 7 folds: `global2_linear` 0.686829/+0.0463% (2/7 above Always Down); `global2_plus_flow` 0.686904/+0.0497% (4/7); `global2_spline` **0.686565/+0.0612% (1/7)**; `global2_flow_spline` **0.686654/+0.0625% (4/7)**; `global2_flow_signquad` 0.686924/+0.0495% (5/7); `global2_deg4` 0.687050/+0.0739% (2/7); shallow boosted trees 0.687615/+0.0407% (2/7). **Spline+flow adds only +0.00127 percentage points of mean AR over spline-only**, not robust proof that institutional inputs help.

**User specifically asked which trading DAYS dominated:** computed from authentic `/mnt/data/E3_0_features/local_daily_validation.csv` per-date 50-stock mean positions×realized-return, 819 days across seven folds; saved GitHub [results/E3.0/important_dates.csv](../results/E3.0/important_dates.csv). Leading daily **uplift vs Always Down** (percentage points of that date's stock-average intraday strategy return): `2025-04-11 +10.2197` (model +5.1099% vs Down −5.1099%), `2025-04-15 +2.7022`, `2025-04-08 +2.4865`, `2025-03-11 +1.9645`, `2024-12-19 +1.8889`; worst `2024-07-29 −3.1549`, `2024-08-06 −1.2147`. April 2025 tariff market turbulence validated by CNA source [2025-04-11](https://www.cna.com.tw/news/afe/202504110229.aspx). **2024-08-07** major rebound [CNA](https://www.cna.com.tw/news/afe/202408070148.aspx): degree4 Global-only went long (+3.2534% intraday across 50), but **Spline+flow stayed short** and earned −3.2534%, exactly same as Always Down. Distinct nonlinear models do NOT consistently capture extreme events.

**Sensitivity computed by re-aggregating posthoc evaluation only, DO NOT delete from fitting:** 7-fold equal-weight AR (percentage): full Spline+flow **+0.06250**, Down **+0.04252** (uplift +0.01998 percentage points). Omit 2025-04-11 from EVALUATION: Spline+flow **+0.05636**, Down **+0.04889** (uplift +0.00747 pp). Omit 2025-04-08/11/15: Spline+flow **+0.05343**, Down **+0.05236** (uplift **+0.00107 pp**). This means almost all apparent historical uplift over always short was associated with three tariff-week rebounds, not a representative stable everyday effect. Original no-flow Global2 Spline had exactly the same **+5.1099%** return on 2025-04-11, so that big day does NOT demonstrate added institutional feature value. Date-level Spline+flow minus Spline-only AR difference is ~0.00127 pp on average over seven folds, with notable positive day `2023-07-21 +0.5835` and negative day `2024-04-01 −0.5511`, suggesting weak/inconsistent incremental effect.

**Available files:** [E3.0 code](../experiments/e3_0_chip_spline_ablation.py), [candidate summary](../results/E3.0/candidate_summary.csv), [event-day summary](../results/E3.0/important_dates.csv), [event sensitivity](../results/E3.0/event_sensitivity.csv), [config](../results/E3.0/config.json), README #e30. Locally also `/mnt/data/E3_0_event_daily_validation_819_days.csv`, `/mnt/data/E3_0_top_12_event_days.csv`, `/mnt/data/E3_0_top_event_days.png`; these last three are currently downloadable verified artifacts but **not committed to GitHub**. Date-level raw derived series is kept local/private. Source 09:00 time / holiday alignment remains partially unaudited.

**Next:** get actual public 2020–2025 TAIFEX night and FinMind margin historical data before claiming they improve anything; include source licensing, correct as-of cutoffs, develop truly unseen out-of-time evaluation. Do not select event dates for exclusion based on later outcomes; train-only predictable regime features instead.

## NEW RESEARCH (2026-11-11): Public outside data sources (not yet downloaded or evaluated)

User now opts to research **public external information** after E1.6. We researched and added [docs/PUBLIC_DATA_SOURCES.md](PUBLIC_DATA_SOURCES.md), linked on README. Candidate priorities: (1) **TAIFEX Taiwan index futures TX NIGHT session** (previous TW 15:00→target day 05:00, date assigned to target trading day); TAIFEX provides daily/yearly downloadable quote data via [official site](https://www.taifex.com.tw/cht/3/futDailyMarketView), but older TICK data >30 days are paid and quote data licensing/reproduction should be respected. Suggested features: overnight TX return/range/relative volume with correct near-month contract roll. (2) **TaiwanStockInstitutionalInvestorsBuySell** (previous stock trading day's foreign/investment trust/dealer net buying, normalize by previous volume, recent flows); (3) **TaiwanStockMarginPurchaseShortSale** (previous day's margin/short balance changes), both historical daily accessible via TWSE CSV and FinMind FREE per-stock APIs. FinMind Free currently 300 req/h no token / 600 req/h with token, noncommercial license, per-stock daily institution data ~20:00 and margin ~21:00; original date t−1 may later be revised, so point-in-time data caveat applies. Source references and as-of time constraints included in the linked document.

**Important status:** this was ONLY source discovery and experimental planning. No new TX/FinMind historical dataset was downloaded, no public-data correlation was calculated and E1.0–E1.6 results were NOT changed. No new empirical AR or 50-company TX correlation exists yet. Before attempting new model: check whether official TAIFEX yearly ZIP includes complete 2020–2025 night-specific quotes; check licenses, contract roll, exact before-09:00 publication and full history availability, then rerun full 7-fold expanding WF against previous same-time-cutoff baselines. Do not tune on previously opened 2026 June–August test.

## LATEST: E1.6 Long / Short / Flat and major event sensitivity (2026-11-11)

User asked whether to exclude major events, whether such events are reflected in features, and whether to test **a third trading action: do nothing / neither buy nor short**. We **completed E1.6** from the original course ZIP with E1.5's 2 market inputs only (Taiwan-date-aligned prior-night Nasdaq returns, VIX level DELTA) and logistic degrees **1 and 4**, fixed C=0.1. **Seven chronological expanding folds 2023 H1 through 2026 Jan-May**; absolutely no model/tuning/evaluation of previously inspected 2026 June-Aug holdout. The 0/1 course contest DOES NOT support abstention; this is a separate hypothetical 3-way historical trading simulation.

Positions `+1` = open-to-close LONG, `-1` = open-to-close SHORT, `0` = FLAT/no trade. With (p=P(UP)): long if `p>0.5+δ`; short if `p<0.5-δ`; otherwise flat. Compare δ in {0,.01,.02,.03,.04,.05,.06,.08,.10}; plus long-or-flat, and event-only trades with `|Nasdaq return|` above a percentile cutoff computed on **distinct training dates only**. Gross mean per stock-day is `mean(position * (adjclose/adjopen - 1))`, including flat opportunities as **zero**; it is NOT the official binary contest signed AR. Hypothetical 10bp/20bp roundtrip per executed opportunity is only a cost scenario, NOT verified actual stock fees/short sale feasibility.

Results, seven-fold equally weighted averages:

| Variant | Trade coverage | Gross mean stock-day simulated return | Beats Always Down across 7 folds |
|---|---:|---:|---:|
| Always Down (always short) | 100% | +0.0425% | baseline |
| Degree 1, δ=0 | 100% | +0.0463% | 2/7 |
| Degree 1, δ=.04 | 77.8% | +0.0362% | 3/7 |
| Degree 4, δ=0 | 100% | **+0.0739%** | 2/7 |
| Degree 4, δ=.04 | **84.5%** | +0.0586% | **6/7 (post-hoc selected!)** |
| Degree 4, only long else flat | 1.18% | +0.0157% | 3/7 |
| Always flat | 0% | 0% | — |

**CAUTION: δ=.04 was seen after comparing MANY threshold choices, so its apparent 6/7 historical win rate is subject to multiple testing.** To examine this, each later validation fold independently selects δ using ONLY earlier finished validation folds' average gross return; first fold δ=0. Degree4 sequential threshold-selection yields gross mean **+0.05683%**, trade coverage 69.95%, and only **2/7** wins versus Always Down. Degree1 dynamic selection gives mean +0.03108%, wins 0/7. Even this nested-in-time design is exploratory because strategy idea and threshold grid were motivated by earlier development inspection. No new pristine independent test yet.

**Major event analysis:** 2024-08-07 aligned preceding-night Nasdaq **+1.03%**, VIX delta **−10.86**, 50-stock average actual intraday **+3.25%**; 2025-04-11 Nasdaq **−4.31%**, VIX delta **+7.10**, mean actual intraday **+5.11%**. Both known overnight shocks were *partly* visible from input indicators; a shock arising after Taiwan 09:00 would not be. These dates were **NOT removed from training**. Post-hoc excluding only their realized-day PnL to diagnose fragility: degree4 δ=.04 gross mean **+0.0487%**, Always Down on matched remaining dates **+0.0527%**; improvement DISAPPEARS (earlier +0.0587% vs +0.0425% before date removal). Wins drop from 6/7 to 4/7. This is outcome sensitivity, NOT permission to delete observations from model training or pick exclusions using known future realized returns.

**Cost sensitivity:** at hypothetical 10 basis points (=0.10%) per executed stock-day roundtrip, degree4 δ=.04's mean net becomes **−0.0258%**; full-coverage degree4 d4 δ=0 mean net **−0.0261%**. This ignores actual trading feasibility, sell tax, borrow costs, slippage, margin etc. Raw classifier p is NOT a calibrated estimator of expected *signed intraday return*, so gating by |p−0.5| is a crude heuristic; for later research, a train-only expected-return / expected-edge model with no-trade zone centered on transaction costs is better motivated.

**Artifacts:** Reproducible [experiments/e1_6_selective_trading.py](../experiments/e1_6_selective_trading.py), [results/E1.6/key_metrics.csv](../results/E1.6/key_metrics.csv), [results/E1.6/abstention_comparison.svg](../results/E1.6/abstention_comparison.svg), [results/E1.6/sequential_threshold_selection.csv](../results/E1.6/sequential_threshold_selection.csv), [results/E1.6/shock_day_sensitivity.csv](../results/E1.6/shock_day_sensitivity.csv), [results/E1.6/config.json](../results/E1.6/config.json). Also generated locally in current container `/mnt/data/E1_6_selective/` full fold metrics (private derived date-level curves not committed), chart PNG/SVG, posterior inspection and full experiment code. Older E0.0–E2.1 not overwritten. **When opening new chat, read this section first.**

**Next if user wants:** test train-only signed `predicted_intraday_return` and trade only if `|predicted_return| > estimated total roundtrip cost`, check per-year conditional behavior, volatility regime, and truly future unseen days. First ensure course Global U.S. date-alignment is valid at 09:00 on all holidays; never tune on opened 2026 June-Aug. Keep the course raw dataset controlled and private.

## LATEST E1.5 — Degree 1 to 5 polynomial Logistic (2026-11-11)

User asked: with E1.4's reduced features, does increasing to higher polynomial degrees (third, fourth, fifth) help? **We executed the experiment on the user's original course ZIP**, same 50-stock pooled data; E1.5 uses identical E1.4 input extraction, train-only median imputer, input StandardScaler, complete polynomial degree expansion, train-only post-expansion StandardScaler, fixed L2 logistic **C=0.1** and cutoff 0.5. Tested BOTH:
- `global2 = [us_nasdaq, us_vix_delta]`, terms degree 1→5: **2, 5, 9, 14, 20**.
- `four = [us_nasdaq, us_vix_delta, prev_intraday, prev_overnight]`, terms degree 1→5: **4, 14, 34, 69, 125**.
- Seven expanding historical development folds, 2023 H1/H2, 2024 H1/H2, 2025 H1/H2, 2026 Jan-May. NO evaluations or degree selection on 2026 Jun-Aug *already-opened* Test. U.S. source date alignment is sample-verified only; full before-09:00 timestamp audit still pending.

### Results (equally weighted folds)

| Inputs | Degree | Terms | Mean training CE | Mean validation CE | Mean validation signed AR | Beats Always Down |
|---|---:|---:|---:|---:|---:|---:|
| global2 | **1** | 2 | 0.688160 | **0.686829** | +0.0463% | 2/7 |
| global2 | 2 | 5 | 0.688013 | 0.686989 | +0.0420% | 1/7 |
| global2 | 3 | 9 | 0.687593 | 0.686854 | +0.0490% | 1/7 |
| global2 | **4** | 14 | 0.686234 | 0.687050 | **+0.0739%** | **2/7** |
| global2 | 5 | 20 | 0.685984 | 0.687218 | +0.0615% | 2/7 |
| four | **1** | 4 | 0.687795 | **0.687047** | +0.0414% | 3/7 |
| four | 2 | 14 | 0.686953 | 0.690677 | +0.0347% | 3/7 |
| four | 3 | 34 | 0.685863 | 0.692062 | +0.0375% | 4/7 |
| four | 4 | 69 | 0.683947 | 0.689925 | +0.0456% | 4/7 |
| four | **5** | 125 | **0.683143** | **0.702159** | +0.0361% | 2/7 |

All-fold Always Down signed AR **+0.0425%**. If selecting models by PREDECLARED mean validation CE (as in E1.4), **global2 degree 1 stays best**. A fourth-degree Global2 model has mean signed AR +0.0739%, but this is NOT stable: only 2/7 folds outperform Always Down. It predicts UP on just 5 dates in 2024 H2 and 4 dates in 2025 H1. In 2024 H2 a single date, **2024-08-07**, produced **74.1%** of that fold's AR uplift over Always Down. In 2025 H1, **2025-04-11** produced **58.3%** of uplift. 50 stocks on one date are strongly correlated, not 50 independent market events.

**Clear overfitting:** With four original variables, as degree goes from 1 to 5, mean training CE improves 0.687795 → 0.683143, but mean validation CE worsens 0.687047 → 0.702159 (higher degree also magnifies tail observations). This does not prove that a small prespecified meaningful nonlinear term cannot help; only blindly increasing complete polynomial degree is ineffective on these folds.

**Artifacts in GitHub:** `experiments/e1_5_high_degree_logistic.py` (self-contained re-run based on E1.4 loader), `results/E1.5/candidate_summary.csv`, `results/E1.5/config.json`, `results/E1.5/event_concentration.csv`, `results/E1.5/degree_comparison.svg`. Local current-session folder `/mnt/data/E1_5_high_degree/` contains **all 70 fold-level metric rows**, detailed Matplotlib figures and source code. A downloadable ZIP can transfer these; do not invent permanent GitHub source file refs or claim the CSV ZIP is in GitHub unless uploaded.

**Next**: Check if a signed expectation-gap proxy, rather than unconstrained powers, is stable across years and per-day resampling; validate full US source timestamps before 09:00 and keep future genuinely unseen test. No improvement to generalization has been established by going to degree 5.

## NEWEST RESEARCH: E1.4 reduced quadratic Logistic (2026-11-11)

User hypothesized an **inverted-U** between expectations and intraday returns: both excessively bullish/bearish expectation cause intraday declines, moderate expectation raises returns. This is testable by `sigmoid(b0+b1*x+b2*x²)`; inverted-U logit requires **b2<0** and a vertex within the relevant observed range. Important distinction: **signed** fair-value minus opening-price discrepancy predicts opposite directional moves depending on sign, while squaring alone `(expected-actual)^2` destroys sign and implies symmetric outcomes. **Actual opening price cannot be used as a Phase2 input because submission is before Taiwan 09:00.** Historical opening price can be used for descriptive mechanism testing, NEVER as an input for same-day predictions.

We ran a **new E1.4** using just 4 past/overnight predictors: (i) same Taiwan-date course `^IXIC` previous-US-session return (`us_nasdaq`, *without the earlier extra stock-row shift*), (ii) aligned `Δ^VIX` from preceding US session, (iii) previous STOCK trading day's intraday return, (iv) previous STOCK trading day's overnight return. Source data/time before 09:00 has only been **sample-verified**, needs full holidays/release timestamp audit. Fixed L2 Logistic `C=0.1`, hard threshold 0.5, median imputation and two standardizations fitted on each TRAIN only; no manual Test tuning. Seven expanding historical validation folds 2023 H1/H2, 2024 H1/H2, 2025 H1/H2, 2026 Jan-May. **2026 Jun–Aug previously opened Test is filtered OUT before modeling, not scored or used.** Original E1.2's 77-term models used an extra lag in Global values and therefore are not clean direct feature-complexity controls.

| E1.4 fixed variant | Terms | 7-fold mean CE | 7-fold mean AR | Beats Always Down across folds |
|---|---:|---:|---:|---:|
| Global2 NASDAQ + ΔVIX linear | 2 | **0.686829** | +0.0463% | 2/7 |
| Global2 polynomial degree2 | 5 | 0.686989 | +0.0420% | 1/7 |
| 4-input linear | 4 | 0.687047 | +0.0414% | 3/7 |
| 4-input + only global squares | 6 | 0.687347 | **+0.0525%** | 3/7 |
| 4-input + NASDAQ/previous overnight squares/cross | 7 | 0.688578 | +0.0340% | 4/7 |
| 4-input complete degree2 | 14 | **0.690677** | +0.0347% | 3/7 |
| Always Down | — | — | +0.0425% | — |

A legacy-extra-lag 4-input linear diagnostic mean CE 0.687414, AR +0.0537% is **not apples-to-apples with corrected inputs**; included only to show extra lag changes results, not tune timing based on opened Test.

**Actual 2020–2025 exploratory decile analysis:** 1,354 distinct Taiwan trading days with available Nasdaq nightly change binned into 10 similarly populated DATE bins; calculate 50-stock per-day mean intraday return then average those days. Lowest 10% NASDAQ prior-night returns (≤ approx −1.81%): Taiwan intraday mean **+0.0807%**. Highest 10% (≥ approx +1.76%): Taiwan intraday mean **−0.0874%**. The middle deciles are NOT clearly best, so the symmetric inverted-U is **NOT supported by this descriptive pattern**. Instead extremes suggest possible *asymmetric intraday reversal*: terrible U.S. night → Taiwan intraday partial recovery; very positive U.S. night → Taiwan intraday partial fade. It is only historical co-movement, not a proven stable tradable edge; market regimes/outlier days may dominate. The prior paper about overnight-vs-intraday returns motivated hypothesis exploration but does not itself establish our estimated decile pattern.

**Saved:** `experiments/e1_4_reduced_quadratic.py` (re-run; outputs detailed fold CSV), `results/E1.4/candidate_summary.csv`, `results/E1.4/nasdaq_decile_intraday_2020_2025.csv`, `results/E1.4/nasdaq_deciles.svg`, README section `#e14`. Local analysis includes seven-fold full CSV, charts and full reference script in a downloadable ZIP. **Never claim E1.4 has an independent new test score**; all results are development/retrospective.

**Next recommended research:** test *signed* expected-move proxy and its square using strictly before-09:00 features; evaluate by year and apply date-block uncertainty analysis. Correct Global as-of availability first. Avoid accidentally using current day's *actual* Open/High/Low/Close as predictors.

## IMPORTANT CORRECTION — course Top50 vs NASDAQ/S&P500/VIX (2026-11-11)

The user clarified: they meant **how each of the 50 Taiwanese companies relates to NASDAQ, S&P 500, VIX, etc., not only TAIEX**. We computed genuine 2020–2025 historical per-stock Pearson correlations on matched Taiwan dates, separately for (i) Taiwan adjusted close-to-close, (ii) previous close to today's open (OVERNIGHT), (iii) today's open to close (INTRADAY, actual competition target). Full **50-row** table with Nasdaq Composite `^IXIC`, S&P500 `^GSPC`, VIX daily **change** `Δ^VIX`, plus KOSPI/TAIEX comparison is at [TOP50_GLOBAL_INDICES.md](TOP50_GLOBAL_INDICES.md) and [CSV](../results/Top50/top50_us_global_correlations_2020_2025.csv). View chart [heatmap](../results/Top50/top50_us_global_heatmap.svg); reproducible script [analyze_top50_global_indices.py](../scripts/analyze_top50_global_indices.py). No raw row-level class data committed.

**Key Pearson r medians across these 50 stocks (each ~1340–1354 paired dates):**
- With **NASDAQ already-aligned prior US close-to-close return**: TW stock OVERNIGHT **+0.414**, TW stock CLOSE-TO-CLOSE **+0.216**, TW stock INTRADAY **−0.040**.
- With **S&P500**: TW overnight **+0.411**, TW close-close **+0.203**, TW intraday **−0.044**.
- With **ΔVIX**: TW intraday median **+0.046**.
- Same-day TW close-close correlation with KOSPI median **+0.402**, with TAIEX median **+0.512** (DESCRIPTIVE ONLY, these same-day Asia closes are not available at Taiwan 09:00).
- Nasdaq and S&P500 RETURNS within supplied Global CSV correlate **+0.949** with each other. These are HIGHLY STATISTICALLY DEPENDENT indicators, not independent features.
- Example TSMC `2330`: NASDAQ vs overnight **+0.505**; vs TSMC close-close **+0.369**; vs TSMC INTRADAY **−0.101**; vs S&P500 INTRADAY **−0.114**. The stronger overnight response vs weak/reversed intraday relationship is important for this contest.

**CRITICAL DATE/FEATURE ALIGNMENT FINDING (new):** The course `data/global/global_data.csv` appears to label **US indices by the NEXT TAIWAN trading date when US previous-night close is visible**, at least on verified samples: Global `2020-01-03` `^IXIC=9092.19`, `^GSPC=3257.85` are **actual US 2020-01-02 closing prices**, and Global `2020-01-06` `^IXIC=9020.77`, `^GSPC=3234.85` are **actual US 2020-01-03 closes**. External sources: Nasdaq historical [^IXIC](https://finance.yahoo.com/quote/%5EIXIC/history/), [FRED S&P500 historical](https://fred.stlouisfed.org/data/SP500); official [Nasdaq regular 16:00 ET close](https://www.nasdaq.com/market-activity/stock-market-holiday-schedule), usually Taiwan 04:00 or 05:00 next morning. **Prior E1.x/E2.x loader joins Global on stock Taiwan date THEN shifts these columns by another stock trading row (`.shift(1)`)**, so it likely uses **one further stale Taiwan-trading-day lag** beyond the latest U.S. session available before the 09:00 cutoff. We MUST not silently edit the old results or incorrectly describe them as using the latest US closing information. The E2.1 Global-only no-predictive-edge finding is therefore **specific to the original extra-lag features**, not evidence that the correctly aligned US overnight signal is useless.

CAVEATS: We have verified the alignment on sample early 2020 dates but **NOT every holiday/US close timestamp and publication latency**. Global CSV has missing rows on some Taiwan trading dates; Taiwan `^TWII` and Korea `^KS11` same-date closes are not known at Taiwan's 09:00 morning deadline. For proper live-aligned features, make a verified timestamp-aware as-of join to the last US market session **published before local 09:00**; do not use current-day TWII/KOSPI closes and do not blindly shift extra. In correlations, compute successive AVAILABLE Global CSV observation returns and match on same Taiwan `date`; since Global skips some dates, an observed change can aggregate over multiple underlying US sessions.

**Next research recommendation (not yet executed):** audit the full-market-date alignment and construct a new explicitly named E2.2 correction experiment. Compare corrected current-Taiwan-date global inputs against original extra-shifted versions using HISTORICAL chronological walk-forward folds. **Do not use previously opened 2026 Jun–Aug period to choose parameters, features, thresholds or models.** Keep existing E1/E2 experiment code/results immutable for reproducibility.

## CURRENT LATEST RESULTS (2026-11-10): E0.3 and E2.1, stock-to-index map

**User's latest requests fulfilled:** (1) E0.3 follow direction from 3 calendar months ago, (2) E2.1 use only the ORIGINAL 3 Global predictors vs all 11, (3) list all 50 course companies and estimate their relation to `^TWII`, (4) redesign README clickable table-of-contents and correct ambiguous "cash mean" translation. Tree E2.0 already completed in previous turn.

**E0.3 (no fitting):** for target stock/trading date `t`, find same month/day **three calendar months earlier**, or the last available earlier trading day of that same stock if that date was closed. Compare to original E0.1 yesterday on identical rows. In the **already-opened** 2026 Jun–Aug 64-day, 3,200-stock-day period: three-month Signed AR **−0.0020%**, directional accuracy **49.625%**, buy-if-UP else no-trade mean across *all stock-days* (nontrades count as 0) **+0.0264%**. E0.1 same 3,200 rows Signed AR **+0.1411%**, buy/no-trade mean **+0.0980%**; Always Down Signed AR **−0.0548%**. 2020-Apr through 2025-Dec has 70,074 valid rows: 3-month Signed AR **+0.01156%**, E0.1 **−0.01673%**, Always Down **+0.02728%**. No reliable three-month seasonality. Program `experiments/e0_3_follow_three_months.py`, metrics `results/E0.3/period_metrics.csv`, chart `results/E0.3/equity_opened_test_2026_06_08.svg`.

**E2.1 (three Global predictors only):** `prev_nasdaq_return`, `prev_sp500_return`, `prev_vix` are the ONLY three Global predictors previously included among the E1.x/E2.0 eleven features. E2.1 uses the fixed original E2.0 RF-small configuration (80 trees, max_depth=4, min_samples_leaf=200, max_features=sqrt, seed 42) and fixed Logistic Regression C=1, comparing 3 vs 11 features. NO model/threshold selection using 2026 Test. Seven expanding historical folds same as E2.0. Outcomes:

| Variant | Mean fold CE | Mean fold AR | Already-opened 2026 Jun-Aug Test CE | Test AR | Test UP rate |
|---|---:|---:|---:|---:|---:|
| RF 11 | 0.687360 | +0.0409% | 0.695717 | −0.0535% | 0.25% |
| **RF Global3** | 0.687760 | +0.0426% | 0.694963 | **−0.0548%** | **0%** |
| Logistic 11 | 0.687586 | +0.0443% | 0.696809 | −0.0589% | 1.34% |
| **Logistic Global3** | **0.687061** | +0.0551% | **0.693579** | **−0.0548%** | **0%** |

Global3 Logistic improves cross entropy while all hard classifications are DOWN; better probabilistic forecast does NOT necessarily imply higher AR. Scripts `experiments/e2_1_global_only_ablation.py`, aggregate `results/E2.1/`, chart `results/E2.1/walk_forward_comparison.svg`. The scripts explicitly sort by date/stock before RF training because bootstrap random sampling with fixed seed is row-order-sensitive.

**GLOBAL timestamp interpretation — critical:** E1.x shared loader `experiments/e1_1_logistic_early_stopping.py:load_features` computes Nasdaq and S&P500 percent changes using GLOBAL rows (date labels), joins Global onto each stock by **same nominal date**, THEN shifts the three Global columns **one stock trading row**. Therefore for stock date `t` the feature is the matched Global record for the previous STOCK trading date, **not necessarily the immediately previous U.S. market session**. `prev_vix` is a VIX LEVEL, not a return; `^TWII`, `^KS11` and `TX_OI` do exist in supplied Global CSV but are currently **NOT features**. On ordinary days prior-day U.S. markets close around 04:00/05:00 Taipei on current TW morning, typically before 09:00; U.S./TW holidays, missing Global records, data-provider stamps and source publishing times still need verification. No claim this pipeline is proven safe for live submissions.

**50 names + relation to index:** The 50 *stock IDs and order* come directly from provided `data/info.json/Top50@Y`. Names/market/sector mapped using external official TWSE listing and OTC/company metadata; 48 TWSE-listed, 2 OTC (`8069` 元太 and `3293` 鈊象). [Full 50 company names / industries / historic Pearson correlations and beta vs `^TWII`](TOP50_COMPANIES_TAIEX.md), dataset CSV `results/Top50/top50_taiex_daily_correlation_2020_2025.csv`, 50-stock correlation SVG `results/Top50/top50_taiex_correlation.svg`; local source script `scripts/analyze_top50_taiex.py`. Descriptive `2020–2025` same-date **adjusted stock close-to-close** vs **TAIEX index close-to-close** returns: median correlation 0.512, highest TSMC 0.869, lowest Far EasTone 0.225; this does not imply forecast usefulness, index weight or causal influence. `^TWII` is a cap-weighted **price** index. The course Top50 list is NOT the FTSE TWSE Taiwan50 or Yuanta 0050 constituent list. Two OTC stocks are not direct TAIEX members.

**Terminology corrected in README:** `只買不放空：平均每筆股票交易日報酬（未買記 0）` is the buy/no-trade strategy's mean across ALL stock-day rows, including nontrades as 0; not interest earned on cash. It is not the official signed AR (which requires 0/1 for every stock).

**README:** now has a clean three-column clickable quick-navigation table, concise experiment index E0.0–E2.1, direct sections E0.3, E2.1 and Top50, with full chronological diary at end. NEXT step if interested: test other genuinely predeclared features or rolling rule stability, *without further tuning on opened 2026 Jun–Aug test*. Use a future truly unseen period for next independent evaluation.

## LATEST COMPLETED — E2.0 Random Forest (2026-11-10, supersedes older E2.0 deferred plans below)

User explicitly asked to try **Random Forest now** after E0.1/E0.2; **E2.0 is COMPLETED**, not deferred. It is **RandomForestClassifier**, NOT Gradient Boosted Trees. Retained the same 11 prior-trading-day predictor features and the same pooled model over 50 designated stocks. Code: [experiments/e2_0_random_forest.py](../experiments/e2_0_random_forest.py); results and three SVG charts: [results/E2.0](../results/E2.0/).

**Validation model selection:** 7 expanding-window chronological folds: 2023 H1/H2, 2024 H1/H2, 2025 H1/H2, 2026 Jan–May; for every fold train on all earlier rows only, validation on that block. Three **fixed** candidate RF configurations, 80 trees each, `max_features=sqrt`, bootstrap=True, random_state=42, train-fold-only median imputer:
- RF-small max_depth=4, min_samples_leaf=200; mean Validation CE **0.687360**, mean Validation AR **+0.04089%**.
- RF-medium max_depth=8, leaf=100; mean CE **0.687775**, mean AR **+0.04795%**.
- RF-deeper max_depth=12, leaf=40; mean CE **0.688630**, mean AR **+0.05672%**.
- **Selected RF-small** because PREDECLARED selection criterion was **mean Validation CE**, not AR. Selected RF beat Always Down on only **3/7** Validation folds.

**Retraining/evaluation:** after selection, refit RF-small on **all 77,674 stock-days before 2026-06-01**, then REPORT 2026-06-01 through 2026-08-31 (**64 days × 50 stocks=3,200 rows**) alongside a newly refitted Logistic Regression on the *same* 77,674 rows, and Always Down. IMPORTANT: **this 2026 June–August period had ALREADY been opened for E0.1/E0.2; it is NOT an untouched new Test and was NOT used for selection or tuning**.

| Model | Test CE | Test Accuracy | Test mean signed AR | Test predicted UP |
|---|---:|---:|---:|---:|
| **E2.0 RF-small** | **0.695717** | **52.594%** | **−0.053546%** | **0.250% = 8 of 3200** |
| LogisticRegression refit | 0.696809 | 52.438% | −0.058943% | 1.344% = 43 of 3200 |
| Always Down | N/A | 52.656% | −0.054793% | 0 |
| Previously fixed E0.1 yesterday rule | N/A | 52.375% | **+0.141109%** | 47.094% |

The RF only marginally beats Always Down (~**+0.00125 percentage points of AR**) and remains much worse than E0.1 in this historical period. **Random Forest did not demonstrate stable predictive edge**. Predicted up mean probability was ~**44.51%** on 2026 Test, under 0.5 decision threshold; only **8** hard predictions are UP. Increasing depth raises predicted-up frequency but decreases validation CE quality on average; do NOT switch based on already-opened June–August outcomes. The most-used RF impurity-based features are `prev_nasdaq_return` **23.1%**, `prev_sp500_return` **19.2%**, `prev_vix` **15.3%**; this does not mean causality or that cross-timezone publication was valid before 09:00 Taipei. The current global-market date join is simplified and needs source timestamp verification.

Artifacts:
- `results/E2.0/walk_forward_folds.csv` — all 21 RF fold measurements.
- `results/E2.0/candidate_summary.csv` — hyperparameter selection; fold AR/CE mean and number beating baseline.
- `results/E2.0/split_metrics.csv` — refit and opened-test aggregate outcomes.
- `results/E2.0/feature_importance.csv` — split-impurity importances; not causal.
- `results/E2.0/config.json` — training cutoff, candidates, selection rule and data warnings.
- `results/E2.0/walk_forward_metrics.svg`, `feature_importance.svg`, `opened_test_equity.svg` — figures.
- Local-only original run artifacts: `/mnt/data/rf_E2_0_work/results/E2.0/`, including per-date `local_daily_test_ar.csv` (intentionally excluded from Git).
- This is an **offline historical research experiment**, not a live submission; official Phase 1 includes 2026 Sep absent from ZIP.

**Next steps:** First understand why both RF and logistic models nearly always predict DOWN (class imbalance, decision threshold, probability calibration), analyze stability in the original walk-forward folds. Any threshold/weight adjustment must be selected only on development fold data, **never 2026 June–August**. Possible future E2.1 if user requests. A proper future unseen testing period must be genuinely later; 2026 Jun-Aug is already opened.

## What this project is
NTU 2026 Fall Machine Learning final project. Predict for the **same fixed 50 Taiwanese stocks** whether **adjusted close > adjusted open** on each future trading date; binary 1 for up, 0 for down. This is **intraday** direction, NOT whether today's close exceeds yesterday's close.

Scoring formula for prediction `p ∈ {0,1}` and actual same-day return `r = (close-open)/open`:
`AR = mean((2*p - 1) * r)`. Thus large correctly predicted moves matter more than raw accuracy; no abstain class, and simulated AR omits trading costs. **Always Down** is a mandatory control.

### Official course requirements (from `final.pdf`)
- Training ZIP `fin_pred_data.zip`: 100 individual-stock CSVs, 1 global-market CSV, an info JSON; target 50 IDs from `data/info.json` key `Top50@Y`.
- Phase 1 / Static: 50 stocks × **84 trading dates 2026-06-01–09-30** = 4,200 binary outputs. May submit multiple times; best accepted leaderboard score is retained. Phase 1 due **2026-12-24 23:59** Taiwan. Phase 1 is mostly a backtesting familiarization stage and has a TA baseline for full credit.
- Phase 2 / Dynamic: daily CSV with 50 outputs; each session deadline **09:00 Taiwan on its trading date**. Ordinary phase before **2026-11-15** does NOT affect grade. Official competition days are **Nov 16–20, Nov 23–27, Nov 30–Dec 4, Dec 7–11, Dec 14–18, Dec 21–24** (2026). On competition days, missing valid submission triggers an **automatic all-zero** prediction; not a zero score by default. Latest valid submission before cutoff counts.
- Team final report: at least **4 meaningfully different ML approaches**, comparing accuracy, stability, efficiency, interpretability, etc., and select a recommended approach; maximum 7 A4 pages; due **2026-12-30 13:00 Taiwan**. Grade weights: Phase 1 **120**, Phase 2 **360**, report **1440** out of **1920**.
- Final project source code need not be submitted with the report, but must be retained until **2027-01-31** for possible inspection. Publicly available features are allowed if reproducible; private/paid features require class-wide sharing. Do not share the supplied course dataset with non-enrolled people.
- This repo is **offline research only** so far. It does NOT automate Phase 2 live daily submissions.

## Data and past experiments
Never commit the teacher's ZIP, true per-row labels/returns, row-level prediction CSV, credentials, or tokens. Git stores **code, aggregate metrics and model coefficients only**.

Features per row: 11 lagged predictors from last stock trading day:
`prev_intraday_return`, `prev_close_return`, `prev_volume_ratio`, `prev_rsi`, `prev_atr_ratio`, `prev_sma_gap`, `prev_macd_ratio`, `prev_foreign_volume_ratio`, `prev_nasdaq_return`, `prev_sp500_return`, `prev_vix`.
Source: `experiments/e1_1_logistic_early_stopping.py:load_features`. Individual-stock features use `.shift(1)`. Global series join on date then shift one stock trading row (illustrative conservative baseline, NOT verified against actual US-market publication timestamps at 09:00 Taipei).

Dates and row counts for fixed historical comparison:
- Train **2020–2024**, **60,784 stock-date samples**.
- Validation **2025 Jan–Jun**, **5,800 samples**.
- Test **2025 Jul–Dec**, **6,340 samples**. Earlier experiments already inspected this period repeatedly, so it is **no longer pristine for new modeling decisions**.
- Separate newer holdout **2026 Jan–May**, **4,750 samples / 95 trading dates**. Used to REPORT E1.2 and earlier-model outcomes; it has now also been inspected, so do NOT tune against it in later experiments. Excludes the Phase 1 2026 Jun–Sep period.

Training fits median imputation and scaling on Train only. All splits are chronological by date, NOT random rows.

| ID | Approach | Selection | Val AR | 2025 H2 Test AR | 2026 Jan–May AR |
|---|---|---|---:|---:|---:|
| E0.0 | Always Down, no ML | none | +0.0154% | **+0.0715%** | **+0.1550%** |
| E1.0 | 11-feature sklearn logistic, LBFGS | converge, no validation tuning | **+0.1026%** | +0.0647% | +0.1444% |
| E1.1 | Mini-batch GD logistic, early stopping | min Val cross entropy, epoch **13** of 25 | +0.1016% | +0.0680% | +0.1477% |
| E1.2 | Degree-2 polynomial logistic, 77 terms | min Val cross entropy among C={0.001,0.01,0.1,1}, selected **0.001** | +0.0181% | +0.0630% | +0.1547% |
| E1.3-A | Linear-only logistic, 11 terms (control) | min Val CE; C=0.1 | +0.1026% | +0.0647% | +0.1460% |
| E1.3-B | Sin/cos-only logistic, 22 terms | min Val CE; C=1 | +0.0201% | +0.0687% | +0.1469% |
| E1.3-C | Linear + sin/cos logistic, 33 terms | min Val CE; C=1 | **+0.1082%** | +0.0603% | +0.1547% |

E1.3 design and findings: input `z` is the train-only standardized version of each of the same 11 lagged predictors. Fixed trigonometric features are `sin(z)` and `cos(z)` (one radian per one train standard deviation), with **no squared terms and no feature interactions**. Compare linear only (11), sin/cos only (22), linear+sin/cos (33). For each, choose L2 Logistic Regression C from {0.001, 0.01, 0.1, 1} using **2025 H1 Validation Cross Entropy**, then report the later periods. Selected Cs A=0.1, B=1, C=1. E1.3-C Train CE **0.687261**, Val CE **0.684361**, but 2025 H2 Test AR **+0.0603%**, below Always Down **+0.0715%**. Val AR was **+0.1082%**. The actual mean same-day return *conditional on a model prediction of UP* changed from **+1.5208%** in Val (3.05% predicted UP) to **−0.2501%** in 2025 H2 (2.24% predicted UP). Exact identity: `AR_model - AR_always_down = 2 * predicted_UP_fraction * mean_actual_return_on_predicted_UP`. Label UP rate also changed Train **45.35%** → 2025 H2 **42.57%**. Because RSI/price returns are not intrinsically periodic, sin/cos is only a basis-function ablation and periodicity is **not** an established causal market signal. For small z, sin(z) ≈ z; cos(z) ≈ 1 − z²/2, so these components overlap locally with the original linear/polynomial basis. **No model family has beat Always Down consistently**.

**CRITICAL E1.3 POST-HOC DIAGNOSTIC**: Almost all of E1.3-C's Validation AR advantage came from **one trading day: 2025-04-11**. That day all 50 target stocks were predicted UP and their mean intraday return was **+5.1099%**. This one day contributes **94.9%** of C's excess Validation AR versus Always Down; for linear-only it accounts for more than 100% (other days net negative excess). A leave-one-day-out *sensitivity check, not a new model-selection protocol*: With all 116 Val trading days, Always Down / linear-only / linear+sin-cos AR = **+0.0154% / +0.1026% / +0.1082%**. Excluding 2025-04-11 (115 days), they become **+0.0599% / +0.0591% / +0.0647%**. Do not silently drop real market-event days; use multiple chronological validation windows and daily-block uncertainty analysis to evaluate stability. Source: `results/E1.3/validation_outlier_sensitivity.csv`. E1.3 code: `experiments/e1_3_trigonometric_logistic.py`; data: `results/E1.3/`; plotted diagnostics: `validation_by_c.svg`, `split_ar.svg`.

E1.2 details: train CE **0.684907** but Val CE **0.695458**; 2025 H2 Test Accuracy **56.86%**, up-prediction rate **3.56%**; 2026 holdout AR +0.1547388% vs Always Down +0.1549845%. **Nonlinear features did NOT outperform simple baselines**. E1.0/E1.1/E1.2 all mostly predict down. Do not claim market edge.

E1.2 is still a logistic classifier: polynomial expansion is NONLINEAR in raw x, but linear in transformed `phi(x)`. With 11 inputs, degree 2 yields 11 originals + 11 squares + 55 pairwise interactions = **77 terms**. `sin`/`cos` were discussed but were NOT used in E1.2; add only when there is a motivated periodic variable and validate. Linear independence of basis functions is not statistical independence of resulting random features.

## Repo layout and commands
- `experiments/e1_0_logistic_baseline.py`: E1.0.
- `experiments/e1_1_logistic_early_stopping.py`: E1.1 and shared `load_features`, `FEATURES`, `metrics`.
- `experiments/e1_2_poly2_logistic.py`: E1.2 with C grid.
- `experiments/e1_3_trigonometric_logistic.py`: E1.3 linear / sincos / combined, with train-only standardization and C grid.
- `experiments/e2_0_random_forest.py`: E2.0 Random Forest, seven expanding-window folds, compare same-data Logistic refit, report already-opened test.
- `results/E1.0`, `results/E1.1`, `results/E1.2`, `results/E1.3`: aggregate CSV, selected weights, settings, SVG charts. E1.3 has `predicted_up_diagnostics.csv` explaining AR differences.
- `docs/methodology.md`: evaluation and leakage details.
- `docs/FEATURES_AND_RSI.md`: feature definitions and RSI explanation.
- README starts with latest results, and ends with the **chronological experiment diary**. IDs: `Emajor.minor`; new model family = new major ID, small modifications = minor ID.

```bash
python -m pip install -r requirements.txt
python experiments/e1_0_logistic_baseline.py --zip fin_pred_data.zip
python experiments/e1_1_logistic_early_stopping.py --zip fin_pred_data.zip
python experiments/e1_2_poly2_logistic.py --zip fin_pred_data.zip
python experiments/e1_3_trigonometric_logistic.py --zip fin_pred_data.zip
```

## Academic/reporting distinction

Despite IDs E1.0/E1.1/E1.2/E1.3, these are **variations of ONE model family: Logistic Regression** (different optimization or basis functions). The course report requires **at least FOUR different ML approaches**, so **do not claim the four IDs already satisfy that requirement**. E2.0 Gradient Boosted Decision Trees would introduce a second family; plan additional materially different approaches later.

## Latest completed simple-rule experiment E0.1 (2026-11-10)

The user previously asked to **test following yesterday's direction with the simplest possible rule**, and had temporarily requested postponing Tree E2.0 before later explicitly asking to run RF E2.0. Implemented **E0.1** with `experiments/e0_1_follow_yesterday.py`; results `results/E0.1/period_metrics.csv`, configuration `config.json`, year plot `yearly_ar_2020_2025.svg`. Only **2020–2025**, fixed 50 designated stocks (`Top50@Y`), 72,874 valid stock-days and 1,458 distinct trading days. **Historical note:** E0.1's original 2020–2025 study did not use 2026/06–08; the newer E0.2 comparison now **did open** that period, as documented above.

Two interpretations, previous available **stock** trading-day `y_{t-1}` only, enter today at open and close at close:
- **E0.1-A direction-following:** yesterday UP → today's LONG; yesterday DOWN → today's SHORT. Competition AR mean **−0.0220217%** per stock-day, direction accuracy **50.2950%**. If simulated as a daily-rebalanced equal-weight portfolio (ignoring costs and short-sale restrictions), starting equity 1 ends at **0.712939** after 2025.
- **E0.1-B buy/cash:** yesterday UP → today's LONG; yesterday DOWN → **cash**. Mean return across all stock-days **−0.0250750%**; mean realized return on selected buys **−0.0556667%**; fraction of days/stock pairs bought **45.0449%**. Simulated equity ends **0.686178**. This is an **investment illustration, NOT a valid alternate competition AR**: the contest requires an up/down prediction for every stock.
- Baselines: Always Down (SHORT all) stock-day AR **+0.0281283%**, simulated equity **1.442299**; Always Up (LONG all) AR **−0.0281283%**, equity **0.635151**. These are unrealistic without costs, capital/margin, short-sale feasibility, taxes, financing and executable prices. Simulated daily compounded wealth **IS NOT the contest's AR**.
- Conditional same-day return: if yesterday UP, today `r` mean **−0.0556667%**; if yesterday DOWN, today mean **−0.00555594%**. Thus naive sign persistence does not offer a strong signal. On the same 72,874 lag-valid stock-days, mean *overnight* previous-close to today's adjusted open was **+0.1337%**, mean *intraday* today's adjusted open to close was **−0.0281%**, and mean adjusted close-to-close change was **+0.1043%**. Hence adjusted stock close levels can trend up even while an open-to-close buying strategy loses; these are arithmetic sample averages, not additive compounded returns. Annual direction-following signed AR: **2020 −0.0822%; 2021 −0.0477%; 2022 +0.0087%; 2023 +0.0174%; 2024 −0.0008%; 2025 −0.0268%**. One moderate positive year does not generalize.
- Plots: daily simulated equity PNG/SVG are local artifacts for this conversation; **the GitHub repo has the yearly comparison SVG and code to regenerate daily curves**. No row-level raw course stock data was committed.

**Historical roadmap before E2.0:** E0.1 and E0.2 tested first. E2.0 has **since been completed** as Random Forest; do not use the opened 2026 Jun–Aug test for future tuning. Tree is marked deferred; it was NOT run. That deferral was superseded by the later request to run Random Forest E2.0.

## Latest experiment E0.2 and 2026 Jun–Aug TEST OPENING (2026-11-10)

**Critical status update superseding older planned-holdout notes below: the historical 2026-06-01～2026-08-31 Test was formally OPENED at the user's explicit request.** We evaluated 64 trading days × 50 designated stocks = 3,200 rows. E0.1 and E0.2 are fixed *no-training* rules defined BEFORE checking 2026 Test outcomes, so the first check provides useful historical performance evidence. It is **NOT pristine anymore** for any later E0.x / E1.x / E2.x tuning or model selection. Do not describe old plans below as still pending test. No 2026 September rows are available in the current ZIP, so 2026 Phase 1 (84 days) is still incomplete.

**E0.1 (yesterday):** each stock's previous AVAILABLE trading-day `y` predicts today's y. Long if previous UP, short if previous DOWN; alternative buy-if-UP/else-cash (the latter does not comply with contest 0/1 Signed AR formula).

**E0.2 (year ago):** look up that stock's y on the same month/day **one calendar year earlier**; if this date was a holiday/weekend, use the last available STOCK trading session **on or before that prior-year date** (never forward). This is one fixed seasonality heuristic, not a fitted annual cycle model. Script: `experiments/e0_2_follow_last_year.py`; results `results/E0.2/period_metrics.csv` and `results/E0.2/config.json`. Aggregate monthly-snapshot SVG `results/E0.2/test_equity_monthly_2026_06_08.svg`. E0.1 Test aggregate also at `results/E0.1/test_2026_06_08.csv`.

### Signed-AR and buy/cash historical outcomes

| Date period | Strategy | Accuracy | Signed AR (mean per stock-day) | Buy/cash mean across all stock-days | Buy/cash simulated ending equity (initial 1) |
|---|---|---:|---:|---:|---:|
| **2026 Jun–Aug** | **E0.1 yesterday** | **52.375%** | **+0.141109%** | **+0.097951%** | **1.063185** |
| **2026 Jun–Aug** | **E0.2 year ago** | 48.719% | −0.028199% | +0.013297% | 1.007416 |
| **2026 Jun–Aug** | Always Down | 52.656% | −0.054793% | N/A | N/A |
| **2026 Jun–Aug** | Always Up | 47.344% | +0.054793% | N/A | N/A |
| 2021–2025 | E0.1 yesterday | 50.480% | −0.009930% | −0.018400% | 0.793205 |
| 2021–2025 | E0.2 year ago | 51.230% | +0.024775% | −0.001047% | 0.978810 |
| 2021–2025 | Always Down | 54.822% | +0.026870% | N/A | N/A |

E0.1's **2026 Jun–Aug Signed AR +0.1411%** is stronger than E0.2 and Always Down, but the relative ranking **flipped** from 2021–2025. E0.2 is positive Signed AR in several older years but fails in the 2026 June–August test. On 2026 Jun–Aug, the E0.2 year-ago rule has negative average Signed AR despite only-buy/cash mean being +0.0133%. Distinct metrics, not contradictory.

2026 monthly signed AR (%, average stock-day): June E0.1 +0.0942 / E0.2 −0.2903 / Always Down −0.1544; July E0.1 +0.2979 / E0.2 +0.3335 / Always Down +0.2812; August E0.1 +0.0237 / E0.2 −0.1450 / Always Down −0.3072. Monthly regime variability is large. Post-hoc day-resampling confidence interval for **difference of E0.1 minus Always Down** based on 64 trading days includes 0 (approx −0.12 to +0.52 **percentage points per stock-day**). This is indicative only, not proof of significance given serial correlations and course-data biases.

**Latest status:** E2.0 Random Forest was subsequently completed at the user's request; next priorities include fold-level robustness and downward-biased threshold analysis. Do not tune any future strategy using the opened June–August historical Test; obtain genuinely later unseen predictions / documented out-of-time evaluation.

## Planned experiment registry

| ID | Status | Plan |
|---|---|---|
| **E0.2** | **COMPLETED — TEST OPENED** | Same-calendar-date previous-year stock direction; 2026 Jun–Aug Test AR −0.0282%. |
| **E0.3** | OPTIONAL LATER, NOT RUN | Future short-run reversal / predeclared rule ablations; exclude opened June–August Test from tuning. |
| **Validation protocol** | PRIORITY | Use chronological walk-forward blocks and correct 09:00 feature availability before more complex models. |
| **E2.0** | **COMPLETED** | Random Forest, 80 trees, 7 chronological expanding-window folds, selected RF-small by mean Validation CE. Opened 2026 June–Aug test AR −0.0535%. |

## Next research decisions
1. **Do not keep choosing models from either already-inspected 2025 H2 or 2026 Jan–May test values.** Prefer chronological walk-forward cross-validation on training/validation periods. The previously reserved 2026 Jun–Aug historical test has now been opened; reserve future genuinely unseen periods for an honest check.
2. Diagnose why models predict down almost all the time (class distribution, calibration, predicted probabilities, input drift, outliers, per-day vs per-stock evaluation).
3. **E2.0 has now been completed by user request**; initially deferred after E0.1/E0.2 but then explicitly requested. Continue diagnosing E2.0 rather than declaring an untested tree plan. When resumed, gradient boosted trees learn data-dependent thresholds and conditional interactions. The split rules are interpretable in contrast to globally fixed sin/cos; guard against overfitting with regularization, small depth, and walk-forward validation. Feature ablation and corrected global market timestamps are also priorities.
4. The competition score uses AR, but choosing by Validation AR is noisy; predeclare selection metric and evaluate stability across walk-forward folds.
5. No assumption that existing data CSV is current enough for upcoming Phase 2: get latest **Live Training Data**, check availability and 09:00 cutoffs, then generate exactly 50 outputs in the official daily template.

**When continuing in another chat:** ask the assistant to inspect this file, README, `docs/methodology.md`, and the most recent `results/E*.*/config.json` + `split_metrics.csv`. Make a new numbered experiment rather than altering previous records without disclosure.

## Updated phase-1 holdout plan (2026-11-10)

The course ZIP is confirmed to **end on 2026-08-31**, with true `y` labels for the 50 target stocks on all **64 trading days 2026-06-01 through 2026-08-31**: June 21 days, July 22, August 21, **3,200 labeled stock-date pairs**. Official Phase 1 spans **84 dates through 2026-09-30**, so the remaining **20 September sessions × 50 = 1,000 predictions have NO labels/rows in this ZIP**. Do **not** claim we have evaluated September by looking at this ZIP.

**Proposed NEXT workflow, not yet executed:** develop models using multiple chronological walk-forward splits of 2020–2025, preselect hyperparameters and evaluation protocol; after freezing settings, refit on historical data up to **2026-05-31** (including 2026 Jan–May). **Do not call 2026 Jun–Aug a pristine final test for that future model**, since E0.1/E0.2 already opened it. Any analysis there must disclose prior inspection, and no same-day label or other future feature may enter a same-day prediction. Its known labels make it a valuable recent historical holdout, but not an untouched competition/live set if reused for design. September needs verifiable external price/feature data, if permitted, or the official result; when constructing retrospective Sep features, each must be timestamp-available before the prediction date's deadline. Retain separate analysis of the actual phase-2 competition starting 2026-11-16. 

**Trend visualization (chat artifact, not committed because it consists of derived course price series):** all **100** stock CSVs 2020-01-02 to 2025-12-31, normalized each stock's adjusted close to 100 at the first available 2020 date. The median of indexed stock prices ended at **262.7**, the corresponding median for the fixed 50 targets **294.4**, and normalized TAIEX around **237.0** at end-2025. These are indices of historical adjusted prices, **not** an investable portfolio return; the y-axis uses log scale to fit outliers. A full local PNG/HTML/CSV chart was produced in the conversation, but the per-stock derived series was deliberately not pushed to GitHub.

## Latest user concern (2026-11-10): Does the data have predictable regularities?

**No reliable predictive advantage has been demonstrated yet.** Stock price direction may have conditional patterns, but we must distinguish weak statistical signal, regime drift, accidental event concentration and look-ahead leakage. A direct check restricted to 2020–2025 Top50@Y stocks: 72,924 stock-date rows, 72,874 with a valid previous-stock-day label, up rate 45.05% among lag-valid rows, naively predict yesterday's direction → accuracy 50.30%, mean simulated AR −0.0220%; Always Down on the same rows → AR +0.0281%, accuracy ≈54.95%. Do not mistake the huge number of stock-date rows for independent days. See [PREDICTABILITY_RESEARCH.md](PREDICTABILITY_RESEARCH.md).

**Revised data-split intention (not yet implemented):** do many date-based Walk-Forward development folds using data up through 2026-05. After selecting a model only from earlier folds, retrain on legally available history to 2026-05-31 and recognize that 2026-06-01 through 2026-08-31 has now been opened for simple-rule testing, and use new genuinely unseen days for a pristine final assessment. Official Phase 1 is 2026-06-01 through 2026-09-30, but the current ZIP stops 2026-08-31. The 2026 Jun–Aug labels are physically present in ZIP: **never inspect or feed those labels when developing the model or features**. September must be obtained separately. All existing E0.0–E1.3 comparisons used earlier dates and should not be retroactively described as Phase 1 scores.

**Files and private repo:** The user supplied `final.pdf` (4 pages), `Financial_Prediction_with_SDAI_Motivation.pdf` (26 slides), `fin_pred_data.zip` (100 stock CSVs, global CSV, info JSON; runs 2020-01-02 to 2026-08-31), and `sample_submission.csv` (phase-specific). New repo guides:
- [COURSE_SOURCE_GUIDE.md](COURSE_SOURCE_GUIDE.md) — authoritative rules versus teaching slides, 0/1 target, deadlines, report.
- [DATA_MANIFEST.md](DATA_MANIFEST.md) — exact SHA-256, filenames, schema, 102 ZIP entries, restoring local originals.
- [PREDICTABILITY_RESEARCH.md](PREDICTABILITY_RESEARCH.md) — actual baseline calculation and planned Walk-Forward test.
- [Full plain-text extraction of final.pdf](course_references/final_extracted.txt) and [full plain-text extraction of SDAI slides](course_references/SDAI_motivation_extracted.txt). These text files cannot replace the original PDFs for charts/figures.

**Data-sharing rule from SDAI slides:** Do not share the supplied dataset with non-enrolled individuals, and do not use it for other tasks. The private GitHub repo is safer than public but not a guarantee of zero exposure; inspect collaborators, app access and tokens. The GitHub connector in this chat can write UTF-8 documents, **not the original large binary ZIP/PDFs from local file paths**, so the originals have NOT been uploaded. They remain accessible from the original chat and a separate local handoff ZIP provided to the user, if needed; the user must choose an authorized place to store their originals.

**When starting another chat (latest guidance):** “請讀取我的 GitHub 私人 Repo `Yangray0124/html_fp` 裡 `docs/PROJECT_CONTEXT.md`、`README.md`、`docs/COURSE_SOURCE_GUIDE.md`、`docs/DATA_MANIFEST.md`、`docs/PREDICTABILITY_RESEARCH.md`。之後先看 E0.1／E0.2 在 2026/06～08 已開封測試集的結果，再繼續簡單規則與 Walk-Forward；不能再把 2026/06～08 稱為 pristine Test；Tree E2.0 已完成 Random Forest，先檢查七段 Walk-Forward 與偏向下跌的原因。需要實際訓練時，我會提供原始 `fin_pred_data.zip`。”
