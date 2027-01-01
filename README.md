# Wall Street Analyst, Investment Committee & US Stock Brief

三個平行、完全獨立的 Agent Skills（繁體中文），支援美股與台股研究。每個 Skill 資料來源規範、分析流程、驗證工具均在自己的目錄內，**可單獨安裝、執行，無須呼叫另一套 Skill**。三者皆只作研究，不下單。

| Skill | 何時使用 |
|---|---|
| [wall-street-analyst](skills/wall-street-analyst/SKILL.md) | 個股基本面、公司比較、財務建模、估值、交易分析或單分析師投資備忘錄。保留 DCF、三表、M&A、LBO、可比公司、先例交易、IPO、信用、SOTP、單位經濟、敏感度/情境、投資備忘錄十二框架，加上企業品質與反向 DCF。 |
| [investment-committee](skills/investment-committee/SKILL.md) | 明確要求委員會、多視角辯論、投資論點檢驗及 PM 決議。預設五核心角色、TA/SA 依問題加入，完整七角色可指定。共用證據包、盲態獨立初評、反證、重算、保留分歧，不以投票當投資依據。無獨立子代理時如實標單模型多視角。 |
| [us-stock-brief](skills/us-stock-brief/SKILL.md) | 美股快報：下週財報日曆、本週財報／新聞及單日絕對漲跌 >20%、單週 >30% 且近 12 個月已公布稀釋 EPS >0 且有效正值 TTM 本益比的名單。正式交易日收盤、拆併股及涵蓋率查核；可獨立每週執行。 |

## Installation

三個目錄符合 [Agent Skills](https://agentskills.io/specification) 格式。先取得倉庫，再把所需的完整 Skill 目錄（含 SKILL.md、references、scripts）匯入支援 Agent Skills 的工具。可任選其中一套。

    git clone https://github.com/shoung/wall-street-analyst-skill.git
    cd wall-street-analyst-skill

若已有同名 Skill，確認要替換舊版後才更新。v2 不再把 repo 根目錄當作單一 Skill。舊版內容可於 Git 歷史取得，不自動移除既有安裝與資料。

Codex 專案範圍安裝範例（將 PROJECT 換成自己的專案路徑）：

    mkdir -p PROJECT/.agents/skills
    cp -r skills/wall-street-analyst PROJECT/.agents/skills/
    cp -r skills/investment-committee PROJECT/.agents/skills/
    cp -r skills/us-stock-brief PROJECT/.agents/skills/

未指定時不要安裝到全域。純說明及既有文件研究可不使用程式；官方 API 擷取、可重算模型或驗證建議使用具網路與 Python 3.10+ 的執行器。

## Usage

- 「用華爾街分析師分析 2330，估值以最新已公告財報為基準。」
- 「建立某公司三表模型、DCF 與反向 DCF，附公式和來源。」
- 「使用投資委員會針對這家公司做七角色審查，保留反方意見。」
- 「用投資委員會以 2025-12-31 為截止日，做歷史時點分析，不使用未來資料。」
- 「用美股快報整理本週財報與單日/單週超漲跌，以及下週財報名單。」

各 Skill 可選擇 HTML 復古金融報紙風；完整模型亦可產出可編輯工作簿。預設繁體中文。缺乏必要資料時應縮小範圍或拒絕確定估值與裁決，不補造數據。

## Reliable data and verification

華爾街與投資委員會各自帶有共通 data-sources.md、market_data.py（官方 SEC EDGAR companyfacts、TWSE、TPEx 公開 API 擷取）、finance_checks.py（資料 ledger、期末 FCFF DCF、三表算術勾稽）。原始官方來源、明確截止日期、實際公布時間、單位、幣別、來源、必要假設、缺值與衝突狀態均須追溯。候選資料不可自動變成已核實。SEC 需要使用者/組織授權的真實聯絡 UA；台灣當日 API 不冒充歷史資料；美股行情、原始財報附註及特殊欄位依來源實際可用性另行取得。若工具缺少，採官方資料或標明不能查證。

參考各自的資料規範： [華爾街資料來源](skills/wall-street-analyst/references/data-sources.md) / [投委會資料來源](skills/investment-committee/references/data-sources.md)。前兩者的共同工具文件在 repo 內有兩份相同副本以維持獨立性；改版時一起核對。

美股快報獨立提供 [來源與涵蓋率規格](skills/us-stock-brief/references/sources.md)、[報告模板](skills/us-stock-brief/references/report-template.md)、weekly_movers.py（嚴格門檻、實際交易日與缺資料驗證）、fetch_grouped.py（僅在已有授權 Massive API 金鑰時選配全市場候選擷取）。無授權行情時採公開來源核實候選並揭露涵蓋限制，而非宣稱全市場查遍。詳 [美股快報驗證](docs/us-stock-brief-verification.md)。

## Tests

    python -m unittest discover -s tests -v
    SKILL_DIR="$PWD/skills/investment-committee" python -m unittest discover -s tests -v

以虛構測試資料驗證代號、點時過濾、衝突、缺值、DCF 與現金/BS 勾稽，並以實際台灣交易所公開端點檢查欄位相容性。詳 [驗證紀錄](docs/verification.md)。測試不代表所有市場、模型、報價、投資結論或任一 Agent runtime 都已驗證。

Built by Shoung / TT. MIT.
