# Wall Street Analyst & Investment Committee

兩個平行、完全獨立的 Agent Skills（繁體中文），支援美股與台股研究。每個 Skill 資料來源規範、分析流程、驗證工具均在自己的目錄內，**可單獨安裝、執行，無須呼叫另一套 Skill**。兩者皆只作研究，不下單。

| Skill | 何時使用 |
|---|---|
| [wall-street-analyst](skills/wall-street-analyst/SKILL.md) | 個股基本面、公司比較、財務建模、估值、交易分析或單分析師投資備忘錄。保留 DCF、三表、M&A、LBO、可比公司、先例交易、IPO、信用、SOTP、單位經濟、敏感度/情境、投資備忘錄十二框架，加上企業品質與反向 DCF。 |
| [investment-committee](skills/investment-committee/SKILL.md) | 明確要求委員會、多視角辯論、投資論點檢驗及 PM 決議。預設五核心角色、TA/SA 依問題加入，完整七角色可指定。共用證據包、盲態獨立初評、反證、重算、保留分歧，不以投票當投資依據。無獨立子代理時如實標單模型多視角。 |

## Installation

OpenClaw 現行 [Skills CLI](https://docs.openclaw.ai/cli/skills) 支援本機資料夾安裝，各 Skill 只要安裝所需目錄：

    git clone https://github.com/shoung/wall-street-analyst-skill.git
    cd wall-street-analyst-skill
    openclaw skills install ./skills/wall-street-analyst
    openclaw skills install ./skills/investment-committee
    openclaw skills list

只執行所需的那個 install。若已有同名 skill，確認要替換舊版後才依 CLI 說明覆蓋。不要同時保留舊根目錄 skill 與新版同名 skill。本 repo v2 不再將根目錄當單一 Skill。第一次更新 v1 請依新版安裝各套目錄；舊版內容可於 Git 歷史取得，不自動移除使用者的既有安裝與資料。

其他支援 [Agent Skills](https://agentskills.io/specification) 的 Agent 可複製指定整個目錄到它支援的 skills 路徑。Codex 專案範圍直接從 clone 目錄執行（將 PROJECT 換成自己的專案路徑）：

    mkdir -p PROJECT/.agents/skills
    cp -r skills/wall-street-analyst PROJECT/.agents/skills/
    cp -r skills/investment-committee PROJECT/.agents/skills/

未指定時不要安裝到全域。純說明及既有文件研究可不使用程式；官方 API 擷取、可重算模型或驗證建議使用具網路與 Python 3.10+ 的執行器。

## Usage

- 「用華爾街分析師分析 2330，估值以最新已公告財報為基準。」
- 「建立某公司三表模型、DCF 與反向 DCF，附公式和來源。」
- 「使用投資委員會針對這家公司做七角色審查，保留反方意見。」
- 「用投資委員會以 2025-12-31 為截止日，做歷史時點分析，不使用未來資料。」

各 Skill 可選擇 HTML 復古金融報紙風；完整模型亦可產出可編輯工作簿。預設繁體中文。缺乏必要資料時應縮小範圍或拒絕確定估值與裁決，不補造數據。

## Reliable data and verification

每個 Skill 自帶共通 data-sources.md、market_data.py（官方 SEC EDGAR companyfacts、TWSE、TPEx 公開 API 擷取）、finance_checks.py（資料 ledger、期末 FCFF DCF、三表算術勾稽）。原始官方來源、明確截止日期、實際公布時間、單位、幣別、來源、必要假設、缺值與衝突狀態均須追溯。候選資料不可自動變成已核實。SEC 需要使用者/組織授權的真實聯絡 UA；台灣當日 API 不冒充歷史資料；美股行情、原始財報附註及特殊欄位依來源實際可用性另行取得。若工具缺少，採官方資料或標明不能查證。

參考各自的資料規範： [華爾街資料來源](skills/wall-street-analyst/references/data-sources.md) / [投委會資料來源](skills/investment-committee/references/data-sources.md)。二者的共同工具文件在 repo 內有兩份相同副本以維持獨立性；改版時一起核對。

## Tests

    python -m unittest discover -s tests -v
    SKILL_DIR="$PWD/skills/investment-committee" python -m unittest discover -s tests -v

以虛構測試資料驗證代號、點時過濾、衝突、缺值、DCF 與現金/BS 勾稽，並以實際台灣交易所公開端點檢查欄位相容性。詳 [驗證紀錄](docs/verification.md)。測試不代表所有市場、模型、報價、投資結論或任一 Agent runtime 都已驗證。

Built by Shoung / TT. MIT.
