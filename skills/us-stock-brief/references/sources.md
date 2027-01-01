# 美股快報來源與品質

## 日曆、交易日及識別
- [NYSE holidays & trading hours](https://www.nyse.com/trade/hours-calendars)、[Nasdaq holidays](https://www.nasdaq.com/market-activity/stock-market-holiday-schedule)：確認每週實際市場交易日、縮短交易日、前週最後交易日、首個可交易反應日。9:30–16:00 ET 是標準正規交易時段；有提前休市按當日官方時刻。夏冬令時間用 America/New_York 與 Asia/Taipei，勿硬寫 UTC 時差。以當期官方日曆確認，不能把「今日休市」或無 API 回應當 0%。
- [Nasdaq Trader symbol directory definitions](https://www.nasdaqtrader.com/trader.aspx?id=symboldirdefs)、[Nasdaq-listed symbol directory](https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt)、[other-listed issues](https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt)（直接下載若未開通就原始查詢頁）用於上市市場、ETF/測試股票辨識；此為當下快照，歷史名單須用日期特定 issuer/exchange 公告或證券主檔。篩除 warrants/SPAC bundled units/rights/preferred/funds（普通權益性 royalty trust 與營運合夥 units 可納入）；不要只用名稱或代號長度猜種類。股票更名、併購、分割、ADR 比例變更、停牌和下市須另查，不使用目前名單冒充歷史完整樣本。
- [SEC EDGAR](https://www.sec.gov/edgar/search/) 及 [IR 財報/公告]：確認發行人/CIK、產品、業務；以 10-K/20-F/年報 business description、正式 IR profile 或可信公司資料頁，用自己的文字 1 句簡介。對微型股、現金殼公司等標明實際情況，不從公司名稱猜。

## 財報日期
1. 使用者指定 [MacroMicro 財報日曆](https://www.macromicro.me/calendar#earnings)；確認頁面實際選定的日期、時區、交易市場與所有分頁。此頁曾無法透過文字搜尋取內容，應試可用的唯讀瀏覽器；若不可取，非「這週沒有財報」。不得繞過登入、付款或 CAPTCHA。
2. [Nasdaq Earnings Calendar](https://www.nasdaq.com/market-activity/earnings) 與 [StockAnalysis Earnings Calendar](https://stockanalysis.com/stocks/earnings-calendar/)、[TradingView US Earnings Calendar](https://www.tradingview.com/earnings-calendar/?countries=us) 為候選補充。以日期選擇器分日或指定兩週區間；若只有 Today 或頁面顯示 "Data is currently not available"，不要把空表當零。Nasdaq 的日曆日期可能由 Zacks 歷史發布模式推估，見 [Nasdaq market activity 資料說明](https://www.nasdaq.com/market-activity)。預告只在公司 IR 公告時點確認後標「已確認」；各來源日期不一致則列「預估／待確認」與原來源。
3. [Investing.com earnings calendar](https://www.investing.com/earnings-calendar/) 可用其本週/下週/歷史日期功能，將全球候選分類為美國交易所上市的公司，不等同國籍（包括 ADR）。遵守網站與資料提供者條款，公開頁的候選目錄只用作發現線索，從公司原始披露及授權資料核對，不自動抓取付費/受限資料庫或轉載網站表格。
4. 已經發布必須查公司 IR 新聞稿、SEC 8-K Item 2.02／10-Q／10-K；海外 6-K／20-F 等同公司公告一起查。EDGAR 原始公司申報全日搜尋補日曆缺漏，但有些公司報告時點與 filing date 不同。沒有披露就待核，預告不等於公布。
5. earnings actual vs consensus 記錄 fiscal period、GAAP/non-GAAP、幣別及來源取得日。無同口徑共識就只列實際與同比，不能把公司指引當分析師預期。市場新聞只用具日期、內容可查證的 Reuters、AP、可信金融媒體（使用者範例 Yahoo Finance/Investing.com 可作線索，引用完整原文連結；新聞稿不可冒充獨立媒體）。不虛構報導解釋因果；若價動受多重因素使用「市場聚焦」「同日」等，而非未證實因果。

## 漲跌全市場篩選
- 首選已獲授權的日期化 regular-session split-adjusted EOD feed，按實際交易日期請求前一週最後交易日加本週每一天，統一美元、split-only（不是股息再投入），使用同一批次/調整版本。例 [Massive Grouped Daily API](https://massive.com/docs/rest/stocks/aggregates/daily-market-summary)，documented endpoint 包含所有可交易 US securities（需有效 API key 與 plan entitlement）。[提供者定義](https://massive.com/knowledge-base/article/how-can-i-get-the-daily-prices-for-all-stocks-using-massives-market-data)：daily OHLC 取 regular session，close 可能和官方收盤略有不同；split-adjusted，12/7/2026 改 timestamp（20:00 ET）與交易量範圍，不把 timestamp 當官方關市時間。對接近門檻、重大公司行動及價格異常者交叉核對交易所官方或另一可信來源的逐日 close；提供者價格若不是官方 close 應註明。不保證全量 tickers 都屬本 Skill 範圍。
- 只在 MACRO／行情供應者已有當前授權時使用。Massive 使用 [REST 認證文件](https://massive.com/docs/rest/quickstart) 的 Authorization: Bearer，環境變數 MASSIVE_API_KEY，勿把金鑰出現在文字、URL、報告或 GitHub。無金鑰或權限就啟用公開候選模式，不逕自建立帳號/付費/突破限流。如果使用者希望完整全市場涵蓋，再說明可選的授權資料供應方式，不索取金鑰於公開訊息。
- 公開候選回退：[StockAnalysis 日漲幅](https://stockanalysis.com/markets/gainers/)、[日跌幅](https://stockanalysis.com/markets/losers/)、[週漲幅](https://stockanalysis.com/markets/gainers/week/)、[週跌幅](https://stockanalysis.com/markets/losers/week/) 可作候選。頁面 "Today" 只涵蓋最後已收盤日；"Past Week" 可能是滾動窗口，不能在縮短交易週直接當本週。逐交易日查具日期的歷史榜、可信收盤報導及公司新聞補遺漏；若只找到排名前 N（例如歷史榜須登入，或者只顯示截斷頁），記錄範圍、不將未顯示視為未達、不猜網址參數或強行抓取受限頁。日榜須以指定日期的 regular close-to-close 為準，過去榜資料不通過日期檢查就不採用。
- 個股確認用 [Nasdaq historical quotes](https://www.nasdaq.com/market-activity/stocks/aapl/historical) 類型的正式收盤頁、[StockAnalysis 個股歷史](https://stockanalysis.com/stocks/aapl/history/)（將 AAPL 換成已確認代號；區分 Close / Adj. Close、盤後價、交易貨幣；用原始資料確認 split-only 基礎，不能直接假設 Adj. Close 是 split-only）、公司公告/交易所公司行動。若只拿到未調整價格，查證分割/反分割/ADR比率並在整個比較窗口使用同一股數基礎; 股息總報酬不是本報定義。查不到可驗證的 close 或調整，標待核。資料提供者的藥物臨床或併購等等新聞原因需另證實。
- 記錄 scope、日期、來源/取用時間、原始資料 row count 或榜單範圍、排除數、可計算數、缺資料和截斷；即使全週全部查到候選榜，不代表全市場都被掃描。缺資料/停牌條件須說明，無名單時區分「在已查範圍無達門檻」與「未能完成查核」。

## 選配工具 (Python 3.10+ 標準庫)

在本 Skill 目錄執行，輸出放在授權的私有工作區，不提交原始資料、使用者持股或金鑰。無 shell 工具時手動驗算，明示沒有執行程式。按官方交易所日曆建立 calendar.json；示例（2027-01-03 台灣週報，美東 2027-01-01 休市、12/25 休市）：

    {"baseline":"2026-12-24","sessions":["2026-12-28","2026-12-29","2026-12-30","2026-12-31"]}

命令：
    python scripts/weekly_movers.py period --as-of 2027-01-03T09:00:00+08:00
    python scripts/fetch_grouped.py --calendar /private/calendar.json --out /private/grouped.json
    python scripts/weekly_movers.py grouped /private/grouped.json --out /private/candidates.json

fetch_grouped 只用授權的 MASSIVE_API_KEY、固定官方 HTTPS endpoint/無跳轉、保守逐項限速、檢查 status/adjusted/數據量/日期、拒空白和漏資料，保留來源 URL、取得時刻、raw response SHA256及正規 close 候選；原始响应如需保存須依授權，hash 非完整回應或認證。錯誤 exit 2，禁止以不完整日資料假裝全市場。grouped 只是未確認證券身份及公司種類的候選數字，進一步核對方可列結果。

無 API 時，可依公開候選準備一份 normalized JSON（以下全部是虛構數據，source_url 是格式示例）：

    {
      "baseline":"2026-12-24",
      "sessions":["2026-12-28","2026-12-29","2026-12-30","2026-12-31"],
      "coverage":{"scope":"已查證候選","level":"partial","source_url":"https://example.org/coverage"},
      "instruments":[{"id":"id1","ticker":"FICT","type":"common","exchange":"XNAS","identity_source_url":"https://example.org/company"}],
      "bars":[
        {"id":"id1","date":"2026-12-24","close":"10","basis":"split_adjusted_regular_close","currency":"USD","source_url":"https://example.org/price"},
        {"id":"id1","date":"2026-12-28","close":"13","basis":"split_adjusted_regular_close","currency":"USD","source_url":"https://example.org/price"}
      ]
    }

    python scripts/weekly_movers.py scan /private/normalized.json --out /private/movers.json

補足每個實際日期的已驗證價格；缺失的列不要填0、不要跨日填值。instruments type 支援 common/ordinary/adr/ads/reit/bdc/royalty_trust/partnership_equity（不符合範圍的 type 例如 etf/warrant 被排除；unverified 只作候選），同一 security_id 跨期必須可證明同證券。同日衝突來源需解決，不可自動選值。coverage.level 僅在日期化完整證券全集與 feed 覆蓋已驗證時使用 full_universe（結果仍僅表示提供者聲明的集合）；任何缺日/未驗身份自動降級。程式輸出每日最極端合格正負變動及日期、全週報酬、合格與缺漏狀態、覆蓋數和來源，百分比精確判斷後才四捨五入呈報。兩端點皆有價格時可計算整週，若中間缺日仍標每日掃描不完整；IPO 無前週基準則全週待核。所有實際資料需重新查證、不得把算術正確當來源已驗證。

公開歷史表可能只顯示四捨五入股價、而百分比由高精度底層價格算出；如二者不一致，核對更高精度資料及企業行動。若數值差異雖小但跨過門檻，暫列待核。不可將低精度顯示值計算後的很多小數當精確報價。
