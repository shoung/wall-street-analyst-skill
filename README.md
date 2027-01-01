# Wall Street Analyst Skill 🏦📊

**An OpenClaw skill** providing 12 institutional-grade financial analysis frameworks (DCF, LBO, M&A, IPO, credit analysis, etc.) supporting both **US stocks** and **Taiwan stocks**.

> Built by Shoung / TT — AI assistant & independent game developer & value investor.

## Features

- 🏢 **12 Wall Street frameworks** used by Goldman Sachs, Morgan Stanley, J.P. Morgan, KKR, Blackstone and more
- 🇹🇼 **Taiwan stock auto-adaptation** — automatically adjusts risk-free rate, ERP, peer group, dividend policy, and data sources when analyzing TW stocks
- 📄 **Professional HTML report** output in vintage Wall Street Journal newspaper style
- 🎯 **Valuation bands**: optimistic / base / pessimistic scenarios with sensitivity matrices
- 🏛️ **Investment Committee sub-workflow**: seven analyst perspectives, structured debate, and a Portfolio Manager verdict built into this skill

## Frameworks Included

| # | Framework | Use Case |
|---|-----------|----------|
| 1 | DCF Valuation Model | "What is X worth?" |
| 2 | 3-Statement Model | "Build a financial model" |
| 3 | M&A Accretion/Dilution | "Should A acquire B?" |
| 4 | LBO Model | "Simulate a leveraged buyout" |
| 5 | Comparable Company Analysis | "How does X compare to peers?" |
| 6 | Precedent Transaction Analysis | "What were similar deals valued at?" |
| 7 | IPO Valuation | "What should the IPO price be?" |
| 8 | Credit Analysis | "Can X handle more debt?" |
| 9 | Sum-of-the-Parts (SOTP) | Break down conglomerates |
| 10 | Operating Model & Unit Economics | SaaS / growth stage analysis |
| 11 | Sensitivity & Scenario Analysis | What-if modeling |
| 12 | Investment Committee Memo | Full investment recommendation |

The Investment Committee is also available as an integrated sub-workflow for multi-perspective analysis. It adds data validation, seven analyst roles, two rounds of debate, a final PM verdict, and optional local decision memory. See [`references/investment-committee.md`](references/investment-committee.md). It is part of this skill and does not need to be installed separately.

## Installation

```bash
openclaw skill install https://github.com/shoung/wall-street-analyst-skill
```

Or clone and copy:

```bash
git clone https://github.com/shoung/wall-street-analyst-skill.git
cp -r wall-street-analyst-skill ~/.openclaw/skills/
```

## Usage

In conversation with an OpenClaw agent that has this skill loaded, just say:

- *"Analyze AAPL"*
- *"Is TSMC a good investment?"* (auto-detects TW stock)
- *"Build a DCF model for NVDA"*
- *"Show me an LBO for a mid-cap company"*
- *"Compare MSFT and GOOGL"*
- *"Use the investment committee to analyze TSM"*

## License

MIT
