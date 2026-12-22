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
| D-010 | 2026-12-22 | The agents are examined on 20 development tenders, 20 test tenders and about 200 automatic ones. The answer keys of the test tenders are written by three readers from different companies, and Juan settles the doubts | Every key reviewed by hand (20 to 30 hours). Two readers instead of three. Automatic checks only | Automatic checks cannot see requirements, which are the main thing. A full manual review takes too long. A third reader gives a second chance to catch what the first two missed |
| D-011 | 2026-12-22 | Two main metrics. Agents: recall of requirements, with minimums of precision (85 %), correct citations (95 %) and a maximum cost. Price model: mean absolute error of the winning discount | Agents only, leaving the price model without a metric. One weighted mark for everything | A missed requirement is the most expensive error, and a weighted mark can hide it. Reading a document and predicting a discount are different jobs |
| D-012 | 2026-12-22 | Reuse `credit-risk-mlops` piece by piece: only what is needed, reviewed and adapted, with its origin written down | Copying the whole setup and deleting what is not needed. Starting from zero | Keeps what already works without inheriting what does not fit. That setup has 12 security exceptions for programs this project does not use, a weekly scan that only reports, and a coverage figure that mixes lines and branches |
| D-013 | 2026-12-22 | The image is built on the official slim Python image (Debian) | The AWS image for Lambda. Alpine | 147 MB with everything inside, and it runs anywhere. The AWS image is 3.5 times larger and ties the system to one provider. Alpine has no ready-made scikit-learn or LightGBM |
| D-014 | 2026-12-22 | CI reads a real tender announcement of the official gazette (BOE), saved in the repository | Downloading a tender document in CI. Reading documents only on the development machine | It is real and it may be copied when the source is cited. Downloading would ask for the same document many times (D-008) and depend on a web page. Without a document in CI, a change that breaks the reading would go unnoticed |
| D-015 | 2026-12-22 | A known vulnerability in someone else's software stops a pull request only when it is serious and already has a fix | Stopping on every serious one. Only warning | On the day it was decided the image had 53 serious ones without a fix and none with one. Stopping on those would block all the work with nothing to do about it, and a warning that asks for nothing stops being read |
| D-016 | 2026-12-22 | Two minimums of coverage: 90 % of the lines that each pull request adds or changes, and 85 % of the branches of the whole code, over all the tests | One minimum for everything. 100 % | The first makes every change bring its tests and the second protects what exists. Asking for 100 % leads to tests that run lines without checking anything |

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

**D-010**
- Development tenders are the 20 already downloaded for the audit. Test tenders are new, and they are not used to adjust anything.
- Reader 1 is Claude and reader 2 is Gemini 4 Hydrogen. They work separately and do not see each other's list. Reader 3 is Mistral Large 4. It goes page by page looking for what is missing in the joint list, and must answer for every page. None of them is Qwen, which is the model under examination.
- A program checks that every quote is on the page it cites.
- What readers 1 and 2 agree on is accepted. Disagreements, and everything reader 3 adds, go to Juan with the sentence and the page.
- Juan reviews 3 of the test tenders in full. The share of requirements missing from their keys is published.
- When an agent finds a requirement that is not in the key, it is checked, and the key is corrected for every system.
- The keys of the 20 development tenders are written without Juan.
- The automatic tenders use the budget, the duration and the weights of the record, which are hidden from the agents.
- The work is done in phase F4. Expected cost: about 6 $, with a limit of 10 $. Models and prices are checked again before spending. Expected time for Juan: about 6 hours, measured with the first three.

**D-011**
- A new version is accepted only if its recall is higher, the whole 95 % interval of the difference is above zero, and it meets the three limits.
- A tie is won by the simpler and cheaper system. The single agent stays unless the team clearly beats it.
- The minimums were chosen without data. They are not lowered after seeing results without a new decision.
- The maximum cost per tender is fixed in step 1.5. The details of the price metric are decided in phase F3.

**D-012**
- Origin of each piece, all from [credit-risk-mlops](https://github.com/JuanGarridoGarcia/credit-risk-mlops) at commit `b3046ad`:

| Piece | What changed here |
|---|---|
| `pyproject.toml`: uv, ruff, mypy and pytest settings | Only the tools this project uses today. The analysis scripts of phase F0 are formatted, but they do not follow every style rule and have no types |
| `.pre-commit-config.yaml` | Without the notebook cleaner. The secret scanner has one more rule (E-006) |
| `.gitignore` | Also PDF and ZIP files (D-008) |
| `Makefile` | Basic commands only |

- Left out: Postgres, Grafana, Prefect, the migrations and the publication of images.
- Decided in their own phase: MLflow and Terraform.

**D-013**
- The three images were tried with a real document of 53 pages, and all gave the same text. With the reader and the connector for Lambda they took 156 MB (slim), 552 MB (AWS, a copy 23 months old) and 87 MB (Alpine).
- The PDF reader inside, `pypdfium2`, is provisional. On the 43 documents saved from the audit it finds 99.87 % of the words that `pdftotext` finds. Step 2.4 chooses the final one.
- LightGBM would need one more system library (`libgomp1`).
- The `Dockerfile` starts from the one of `credit-risk-mlops`, without its database tools and its second image.

**D-014**
- It is the only PDF of the repository, accepted by its exact fingerprint (T1.3). The source is cited in `tests/fixtures/README.md`.
- It has 3 pages and is simpler than a tender document. When the reader changes, it is also tried on the documents saved from the audit, which have tables and stamps.

**D-015**
- Serious means HIGH or CRITICAL in Trivy. It looks at the image and at every locked package, also the development ones.
- main is scanned every Monday. That run fails when a serious one has a fix, and its report also shows those without one.
- An exception needs its reason and an expiry date in `.trivyignore.yaml`. There are none today.
- `pip` was removed from the image: nothing uses it, and it had the only six vulnerabilities with a fix.

**D-016**
- Branches are counted alone, in `ci/branches.py`. The percentage of coverage.py mixes lines and branches, and `credit-risk-mlops` used that one.
- The analysis of phase F0 (`audit/` and `evaluation/`) is not part of the system and does not count.
