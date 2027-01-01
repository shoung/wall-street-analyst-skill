# v2 verification — 2027-01-01 (Asia/Taipei)

Baseline: d6b4de5d394fc36e5421e61647f0a907d908d8d9. Reviewed both original workflows and official SEC, TWSE, TPEx and Agent Skills documentation. Two independent directories were authored and checked as standalone copies.

## Automated (Python 3.12.16, standard library)

- RED: seven initial tests failed because the scripts were absent. Follow-up regressions exposed incorrect TPEx company code field and unflagged ledger conflicts; fixed, re-ran. The test suite includes explicit official endpoint selection, invalid identifiers, exact security matching, zero vs missing, ROC calendar dates, current-vs-historical snapshot gate, SEC point-in-time filing and conflicting same-day facts, DCF known formula and invalid rates/shares/inputs, three-statement checks and ledger conflict/future/missing detection.
- GREEN: python -m unittest discover -s tests -v: 9 tests pass. Package tests separately copy and run each Skill's two CLI help commands and seven functional tests outside the other Skill's directory, verify reference links and duplicate helper/data-guide consistency.
- The scripts are not claims that all transactions/valuation methods have standalone calculation functions. General guidance uses equivalent documented calculations with verifiable inputs.

## Official live read-only smoke checks

TWSE and TPEx Swagger JSON returned HTTP 200. With public sample identifiers 2330 (TWSE) and 6488 (TPEx), the actual bundled adapter returned a nonempty exact-code candidate snapshot for each of 12 datasets (company, monthly revenue, close quote, valuation, general-industry income and balance on both exchanges). Source response checks, hashes and retrieval dates recorded in temporary private scratch outputs, not committed. A first TPEx company attempt failed schema validation; official response confirmed SecuritiesCompanyCode instead of 公司代號, corrected and re-run. A direct preliminary TPEx income request timed out; bounded adapter request later succeeded. This is dated endpoint/schema evidence, not a promise of uptime or correctness of stock data; no source records quoted as an investment recommendation.

SEC API routes and filing data model checked against official docs; SEC time-cutoff, missing units and conflicting same-day filing selection tested on synthetic records. No live SEC request because use of an authorized real contact in SEC_USER_AGENT is required. MOPS filings, original-filing interpretation, US prices and rates, other exchange financial-industry/CF statements, provider credentials not live-tested. No actual portfolio or transaction, user account, paid data, or live orders accessed.

No end-to-end agent-runtime installation in a user environment at this original verification nor multi-model A/B/C investment accuracy test. Isolated package test verifies file/CLI portability, not agent behavior. Exact financial source and decision quality remain subject to verification as directed in each skill. A later benchmark should compare same historical cutoff and data packet, no Skill vs v1 vs v2 with matched budget and factual/math/provenance/abstention metrics; distinguish same-model roles from true isolated agents.
