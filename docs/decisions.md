# Decisions

One entry per decision: date, decision, alternatives and reasons. Newest last.

| ID | Date | Decision | Alternatives | Why |
|---|---|---|---|---|
| D-001 | 2026-12-22 | Topic: Spanish public tenders | US flood insurance, customs classification, invented insurance claims | A complete business process with real documents and a known outcome |
| D-002 | 2026-12-22 | The agents run on Qwen4-35B-A3B, paid per use | A subscription account, Claude Haiku through its API, Kaggle, Groq | The cheapest option that is always available. It is an open model |
| D-003 | 2026-12-22 | The finished system lives on AWS without servers | GitHub Actions, Google Cloud Run | No server fee when idle, and it is a common setup in industry |
| D-004 | 2026-12-22 | Repository name: `public-tender-agents` | `tender-desk`, `bid-or-not` | Says what it is at first sight |
| D-005 | 2026-12-22 | User: the person in charge of tenders at a small or medium company. Output: a full report with requirements, eligibility, competition, price range, risks and recommendation | Document analysis only, without a company. Full report plus a draft of the bid | Covers the whole decision. Without a company the decision is lost. A draft bid has no correct answer to compare with, needs company data that is not public, and comes close to legal advice |
| D-006 | 2026-12-22 | The price model learns from all sectors. The agents read IT tenders only | IT only for both. All sectors for both | Uses all the free data and limits what has to be labelled by hand |
| D-007 | 2026-12-22 | The price model learns from tenders since 2021. The years 2018 to 2020 are used only as history of companies and buyers. Documents are used from December 2024 | Only since December 2024. Everything since 2018 for learning | The record as it was published exists only since the second half of 2020. A model trained on older years could learn from information added later. Older documents cannot be opened (E-001) |
| D-008 | 2026-12-22 | At most 300 tenders with documents, and a letter to the Ministry at the same time | Fewer than 100. Waiting for an answer before downloading | Enough to label and test, small enough not to be a burden for the platform |
| D-009 | 2026-12-22 | The dataset of the regions with their own platform is used only for the history of companies and buyers | Not using it. Using it also to train the price model | Without it, more than 90 % of the tenders of Catalonia and the Basque Country are missing and histories are incomplete. It has no award criteria or solvency, so in the price model it would only be a test |

## Conditions attached to decisions

**D-005**
- Each block of the report is evaluated separately.
- The recommendation always shows its reasons and is marked as not directly measurable.

**D-006**
- The general price model is compared with an IT-only model on the same IT tenders, and the better one is kept.
- A tender is IT when its first CPV code starts with 72 or 48.
- Minor contracts are out. Tenders with lots are handled separately.

**D-008**
- One PDF at a time, with a pause of 10 seconds, and at most 100 per day.
- Each document is saved and never requested again.
- After three refusals in a row the download stops. The program never pretends to be a person.
- The PDF files are not published in this repository, only their link and fingerprint.
- Going over 300 needs a new decision. If the Ministry says no, the downloads stop.

**D-009**
- A tender that is in both datasets counts once.
- Phase F3 tests whether adding it to the price model helps. It stays out unless it does.
- The agents read documents from the state platform only.
