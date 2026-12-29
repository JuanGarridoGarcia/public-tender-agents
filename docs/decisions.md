# Decisions

Every decision of the project, with what was discarded and why. Juan takes them. Newest last.

A decision is never deleted or rewritten. When one changes, a new decision replaces it, and the old one stays here marked as `Replaced by D-xxx`.

## Index

| ID | Date | Step | Decision | Status |
|---|---|---|---|---|
| [D-001](#d-001-topic-spanish-public-tenders) | 2026-12-22 | 0.1 | Topic: Spanish public tenders | Active |
| [D-002](#d-002-the-agents-run-on-qwen-paid-per-use) | 2026-12-22 | 0.1 | The agents run on Qwen, paid per use | Active |
| [D-003](#d-003-the-finished-system-lives-on-aws-without-servers) | 2026-12-22 | 0.1 | The finished system lives on AWS without servers | Active |
| [D-004](#d-004-the-repository-is-called-public-tender-agents) | 2026-12-22 | 0.1 | The repository is called public-tender-agents | Active |
| [D-005](#d-005-the-user-is-a-small-company-and-the-output-is-a-full-report) | 2026-12-22 | 0.1 | The user is a small company, and the output is a full report | Active |
| [D-006](#d-006-prices-from-all-sectors-documents-from-it-only) | 2026-12-22 | 0.1 | Prices from all sectors, documents from IT only | Active |
| [D-007](#d-007-the-price-model-learns-from-tenders-since-2021) | 2026-12-22 | 0.2 | The price model learns from tenders since 2021 | Active |
| [D-008](#d-008-at-most-300-tenders-with-documents) | 2026-12-22 | 0.2 | At most 300 tenders with documents | Active |
| [D-009](#d-009-the-regional-dataset-is-used-only-for-history) | 2026-12-22 | 0.2 | The regional dataset is used only for history | Active |
| [D-010](#d-010-how-the-agents-are-examined) | 2026-12-22 | 0.3 | How the agents are examined | Active |
| [D-011](#d-011-two-main-metrics-and-three-limits) | 2026-12-22 | 0.3 | Two main metrics and three limits | Active |
| [D-012](#d-012-the-credit-project-is-reused-piece-by-piece) | 2026-12-22 | 1.1 | The credit project is reused piece by piece | Active |
| [D-013](#d-013-the-image-starts-from-the-official-slim-python) | 2026-12-22 | 1.2 | The image starts from the official slim Python | Active |
| [D-014](#d-014-ci-reads-a-real-announcement-of-the-official-gazette) | 2026-12-22 | 1.2 | CI reads a real announcement of the official gazette | Active |
| [D-015](#d-015-only-serious-vulnerabilities-with-a-fix-stop-a-pull-request) | 2026-12-22 | 1.3 | Only serious vulnerabilities with a fix stop a pull request | Active |
| [D-016](#d-016-two-minimums-of-coverage) | 2026-12-22 | 1.3 | Two minimums of coverage | Active |
| [D-017](#d-017-a-short-index-and-one-brief-record-per-decision) | 2026-12-22 | 1.4 | A short index and one brief record per decision | Active |
| [D-018](#d-018-one-fixed-provider-serves-the-model-with-a-backup) | 2026-12-22 | 1.5 | One fixed provider serves the model, with a backup | Active |
| [D-019](#d-019-at-most-010--per-report) | 2026-12-22 | 1.5 | At most 0.10 $ per report | Active |
| [D-020](#d-020-at-most-003--per-tender-on-average) | 2026-12-22 | 1.5 | At most 0.03 $ per tender on average | Active |
| [D-021](#d-021-at-most-25--in-models-for-the-whole-project) | 2026-12-22 | 1.5 | At most 25 $ in models for the whole project | Active |
| [D-022](#d-022-the-tenders-are-kept-in-parquet-files-read-with-duckdb) | 2026-12-22 | 2.1 | The tenders are kept in Parquet files, read with DuckDB | Active |
| [D-023](#d-023-the-lasting-copy-of-the-originals-is-in-amazon-s3) | 2026-12-22 | 2.1 | The lasting copy of the originals is in Amazon S3 | Active |
| [D-024](#d-024-a-broken-file-does-not-enter-and-a-strange-value-enters-with-a-mark) | 2026-12-22 | 2.2 | A broken file does not enter, and a strange value enters with a mark | Active |
| [D-025](#d-025-the-past-is-seen-with-the-clock-of-the-files) | 2026-12-22 | 2.3 | The past is seen with the clock of the files | Active |
| [D-026](#d-026-only-the-lots-are-completed-with-a-later-version) | 2026-12-22 | 2.3 | Only the lots are completed with a later version | Active |
| [D-027](#d-027-one-reader-for-every-page-and-a-mark-on-what-it-cannot-read) | 2026-12-22 | 2.4 | One reader for every page, and a mark on what it cannot read | Active |
| [D-028](#d-028-the-documents-are-drawn-by-kind-of-buyer) | 2026-12-22 | 2.4 | The documents are drawn by kind of buyer | Active |
| [D-029](#d-029-the-company-is-the-real-one-that-won-with-what-it-had-won-before) | 2026-12-22 | 2.5 | The company is the real one that won, with what it had won before | Active |
| [D-030](#d-030-the-price-model-gets-everything-known-at-publication-and-the-earlier-contract) | 2026-12-22 | 2.6 | The price model gets everything known at publication, and the earlier contract | Active |
| [D-031](#d-031-the-price-model-gives-two-answers) | 2026-12-22 | 3.1 | The price model gives two answers | Active |
| [D-032](#d-032-the-price-model-has-to-beat-two-simple-rivals) | 2026-12-22 | 3.1 | The price model has to beat two simple rivals | Active |
| [D-033](#d-033-framework-agreements-get-an-answer-of-their-own-and-impossible-discounts-are-left-out) | 2026-12-22 | 3.1 | Framework agreements get an answer of their own, and impossible discounts are left out | Active |
| [D-034](#d-034-the-exam-of-the-price-model-is-one-whole-year-opened-once) | 2026-12-22 | 3.1 | The exam of the price model is one whole year, opened once | Active |
| [D-035](#d-035-the-range-is-the-shortest-one-that-is-right-eight-times-in-ten) | 2026-12-23 | 3.2 | The range is the shortest one that is right eight times in ten | Active |
| [D-036](#d-036-lightgbm-gives-the-two-answers-and-learns-from-all-the-sectors) | 2026-12-23 | 3.2 | LightGBM gives the two answers, and learns from all the sectors | Active |
| [D-037](#d-037-the-system-reads-the-trees-of-the-price-model-by-itself) | 2026-12-23 | 3.2 | The system reads the trees of the price model by itself | Active |
| [D-038](#d-038-the-range-knows-the-kind-of-buyer-and-the-sector-together) | 2026-12-23 | 3.3 | The range knows the kind of buyer and the sector together | Active |
| [D-039](#d-039-the-price-model-reads-the-words-of-the-title) | 2026-12-23 | 3.3 | The price model reads the words of the title | Active |
| [D-040](#d-040-catboost-gives-the-chance-of-a-single-bid) | 2026-12-23 | 3.3 | CatBoost gives the chance of a single bid | Active |
| [D-041](#d-041-each-forecast-is-explained-as-a-sum-of-six-groups-of-facts) | 2026-12-23 | 3.3 | Each forecast is explained as a sum of six groups of facts | Active |
| [D-042](#d-042-the-checks-of-a-pull-request-can-take-10-minutes) | 2026-12-23 | 3.3 | The checks of a pull request can take 10 minutes | Active |
| [D-043](#d-043-the-exam-of-the-price-model-is-opened-before-the-agents-are-built) | 2026-12-23 | 3.4 | The exam of the price model is opened before the agents are built | Active |
| [D-044](#d-044-the-price-model-is-kept-in-s3-and-its-fingerprint-in-the-repository) | 2026-12-23 | 3.4 | The price model is kept in S3, and its fingerprint in the repository | Active |
| [D-045](#d-045-the-settings-are-searched-again-with-the-title-and-the-exam-is-repeated) | 2026-12-23 | 3.4 | The settings are searched again with the title, and the exam is repeated | Active |
| [D-046](#d-046-the-model-that-is-used-learns-until-today-and-the-one-of-the-exam-is-kept) | 2026-12-23 | 3.4 | The model that is used learns until today, and the one of the exam is kept | Active |
| [D-047](#d-047-what-the-model-says-of-future-tenders-is-kept-once-a-month) | 2026-12-23 | 3.4 | What the model says of future tenders is kept once a month | Active |
| [D-048](#d-048-one-requirement-is-one-thing-that-the-company-has-to-prove) | 2026-12-24 | 4.1 | One requirement is one thing that the company has to prove | Active |
| [D-049](#d-049-half-the-mark-for-seeing-a-requirement-and-half-for-its-data) | 2026-12-24 | 4.1 | Half the mark for seeing a requirement, and half for its data | Active |
| [D-050](#d-050-only-what-is-asked-of-the-company-is-marked) | 2026-12-24 | 4.1 | Only what is asked of the company is marked | Active |
| [D-051](#d-051-five-kinds-of-risk-are-marked-with-a-rule-for-each-one) | 2026-12-24 | 4.1 | Five kinds of risk are marked, with a rule for each one | Active |
| [D-052](#d-052-a-free-program-reads-the-pages-that-come-out-empty-and-they-carry-a-mark) | 2026-12-24 | 4.1 | A free program reads the pages that come out empty, and they carry a mark | Active |
| [D-053](#d-053-the-paid-readers-are-tried-first-with-three-development-tenders) | 2026-12-24 | 4.1 | The paid readers are tried first with three development tenders | Active |
| [D-054](#d-054-the-keys-of-the-exam-stay-out-of-the-repository-until-the-exam) | 2026-12-24 | 4.1 | The keys of the exam stay out of the repository until the exam | Active |
| [D-055](#d-055-the-minimum-score-to-continue-is-marked-with-the-price) | 2026-12-24 | 4.1 | The minimum score to continue is marked with the price | Active |
| [D-056](#d-056-only-gemini-reviews-the-keys-of-the-exam) | 2026-12-24 | 4.1 | Only Gemini reviews the keys of the exam | Active |
| [D-057](#d-057-what-the-program-cannot-mark-is-settled-once-with-the-document) | 2026-12-24 | 4.2 | What the program cannot mark is settled once, with the document | Active |
| [D-058](#d-058-the-mark-of-the-risks-only-looks-at-the-serious-ones) | 2026-12-24 | 4.2 | The mark of the risks only looks at the serious ones | Active |
| [D-059](#d-059-every-requirement-is-worth-the-same-in-the-final-mark) | 2026-12-24 | 4.2 | Every requirement is worth the same in the final mark | Active |
| [D-060](#d-060-each-run-of-an-agent-leaves-a-file-of-our-own) | 2026-12-24 | 4.2 | Each run of an agent leaves a file of our own | Active |
| [D-061](#d-061-the-agent-says-expressly-what-is-not-asked-for) | 2026-12-24 | 4.2 | The agent says expressly what is not asked for | Active |
| [D-062](#d-062-three-ways-of-giving-the-tender-to-the-agent-are-measured) | 2026-12-24 | 4.3 | Three ways of giving the tender to the agent are measured | Active |
| [D-063](#d-063-the-agent-thinks-little-with-room-to-finish) | 2026-12-24 | 4.3 | The agent thinks little, with room to finish | Active |
| [D-064](#d-064-another-ai-settles-the-doubts-after-being-measured) | 2026-12-24 | 4.3 | Another AI settles the doubts, after being measured | Active |
| [D-065](#d-065-a-contradiction-about-the-product-is-not-marked) | 2026-12-24 | 4.3 | A contradiction about the product is not marked | Active |
| [D-066](#d-066-the-tests-are-shared-among-the-cores) | 2026-12-24 | 4.3 | The tests are shared among the cores | Active |
| [D-067](#d-067-a-program-checks-the-page-of-each-sentence) | 2026-12-24 | 4.3 | A program checks the page of each sentence | Active |
| [D-068](#d-068-the-second-look-does-not-see-the-first-report) | 2026-12-24 | 4.3 | The second look does not see the first report | Active |
| [D-069](#d-069-a-contradiction-that-the-document-explains-is-not-one) | 2026-12-25 | 4.3 | A contradiction that the document explains is not one | Active |
| [D-070](#d-070-a-declaration-that-a-model-already-has-is-not-one-more-document) | 2026-12-25 | 4.3 | A declaration that a model already has is not one more document | Active |
| [D-071](#d-071-a-loose-se-valorara-is-not-a-contradiction) | 2026-12-25 | 4.3 | A loose "se valorara" is not a contradiction | Active |
| [D-072](#d-072-a-version-can-also-win-with-the-serious-risks) | 2026-12-25 | 4.3 | A version can also win with the serious risks | Active |
| [D-073](#d-073-the-agent-thinks-a-lot) | 2026-12-25 | 4.3 | The agent thinks a lot | Active |
| [D-074](#d-074-two-figures-say-in-how-many-tenders-a-company-can-trust-the-report) | 2026-12-25 | 4.3 | Two figures say in how many tenders a company can trust the report | Active |
| [D-075](#d-075-the-time-of-the-agent-is-compared-with-juan-and-with-the-words) | 2026-12-25 | 4.3 | The time of the agent is compared with Juan and with the words | Active |
| [D-076](#d-076-a-rehearsal-with-five-new-tenders-comes-just-before-the-exam) | 2026-12-25 | 4.3 | A rehearsal with five new tenders comes just before the exam | Active |
| [D-077](#d-077-three-figures-say-what-a-company-would-have-won-and-lost) | 2026-12-25 | 4.3 | Three figures say what a company would have won and lost | Active |
| [D-078](#d-078-the-business-figures-come-from-the-test-and-from-a-trial-close-to-real-use) | 2026-12-25 | 4.3 | The business figures come from the test, and from a trial close to real use | Active |
| [D-079](#d-079-do-not-bid-only-when-it-is-certain) | 2026-12-25 | 4.3 | "Do not bid" only when it is certain | Active |
| [D-080](#d-080-the-model-chooses-the-similar-contracts-and-the-program-adds-them-up) | 2026-12-25 | 4.3 | The model chooses the similar contracts, and the program adds them up | Active |
| [D-081](#d-081-bid-comes-with-what-the-company-has-to-confirm) | 2026-12-25 | 4.3 | "Bid" comes with what the company has to confirm | Active |
| [D-082](#d-082-a-contract-counts-as-similar-only-if-it-is-chosen-twice) | 2026-12-25 | 4.3 | A contract counts as similar only if it is chosen twice | Active |
| [D-083](#d-083-bid-only-if-some-similar-work-can-be-seen) | 2026-12-25 | 4.3 | "Bid" only if some similar work can be seen | Active |
| [D-084](#d-084-the-companies-that-did-not-meet-a-requirement-are-the-ones-that-were-really-excluded) | 2026-12-25 | 4.3 | The companies that did not meet a requirement are the ones that were really excluded | Active |
| [D-085](#d-085-every-company-is-told-to-check-its-corporate-purpose) | 2026-12-25 | 4.3 | Every company is told to check its corporate purpose | Active |
| [D-086](#d-086-every-company-is-told-to-check-its-equality-plan) | 2026-12-26 | 4.3 | Every company is told to check its equality plan | Active |
| [D-087](#d-087-the-similar-contracts-of-each-requirement-and-of-each-lot) | 2026-12-26 | 4.3 | The similar contracts of each requirement and of each lot | Active |
| [D-088](#d-088-the-agents-call-functions-and-the-same-ones-are-offered-through-mcp) | 2026-12-27 | 5.1 | The agents call functions, and the same ones are offered through MCP | Active |
| [D-089](#d-089-three-tools-and-both-systems-have-them) | 2026-12-27 | 5.1 | Three tools, and both systems have them | Active |
| [D-090](#d-090-the-team-has-to-beat-two-single-agents) | 2026-12-27 | 5.2 | The team has to beat two single agents | Active |
| [D-091](#d-091-three-readers-by-question-and-a-reviewer) | 2026-12-27 | 5.2 | Three readers by question, and a reviewer | Active, one reader changed by D-095 |
| [D-092](#d-092-langgraph-runs-the-team) | 2026-12-27 | 5.2 | LangGraph runs the team | Active |
| [D-093](#d-093-the-business-can-veto-a-winner) | 2026-12-27 | 5.2 | The business can veto a winner | Active |
| [D-094](#d-094-what-the-team-does-when-one-of-its-agents-fails) | 2026-12-27 | 5.2 | What the team does when one of its agents fails | Active |
| [D-095](#d-095-a-general-reader-instead-of-the-one-of-contradictions) | 2026-12-27 | 5.3 | A general reader instead of the one of contradictions | Active |
| [D-096](#d-096-what-matters-is-reviewed-line-by-line) | 2026-12-27 | 5.4 | What matters is reviewed line by line | Active |
| [D-097](#d-097-the-warnings-thrown-out-are-answered-too) | 2026-12-27 | 5.4 | The warnings thrown out are answered too | Active |
| [D-098](#d-098-until-when-a-report-can-wait) | 2026-12-27 | 5.4 | Until when a report can wait | Active |
| [D-099](#d-099-each-report-that-waits-has-its-own-file) | 2026-12-27 | 5.4 | Each report that waits has its own file | Active |
| [D-100](#d-100-the-rehearsal-is-one-reading-of-the-three-systems) | 2026-12-27 | 5.5 | The rehearsal is one reading of the three systems | Active |
| [D-101](#d-101-how-a-tie-in-the-exam-is-broken) | 2026-12-27 | 5.5 | How a tie in the exam is broken | Active |
| [D-102](#d-102-the-exam-is-opened-by-a-program-only-once) | 2026-12-27 | 5.5 | The exam is opened by a program, only once | Active |
| [D-103](#d-103-who-settles-the-doubts-that-the-judge-leaves-open-in-the-exam) | 2026-12-27 | 5.5 | Who settles the doubts that the judge leaves open in the exam | Active |
| [D-104](#d-104-the-reinforced-agent-stays) | 2026-12-29 | 5.5 | The reinforced agent stays | Active |
| [D-105](#d-105-a-third-chance-and-the-report-says-what-was-lost) | 2026-12-29 | 5.5 | A third chance, and the report says what was lost | Active |
| [D-106](#d-106-the-system-knows-the-boxes-of-a-form) | 2026-12-29 | 5.5 | The system knows the boxes of a form | Active |
| [D-107](#d-107-each-pdf-is-opened-in-a-process-of-its-own) | 2026-12-29 | 5.6 | Each PDF is opened in a process of its own | Active |

## D-001. Topic: Spanish public tenders

2026-12-22 · Step 0.1 · Active

- **Decision.** Topic: Spanish public tenders.
- **Alternatives.** US flood insurance, customs classification, invented insurance claims.
- **Why.** A complete business process with real documents and a known outcome.

## D-002. The agents run on Qwen, paid per use

2026-12-22 · Step 0.1 · Active

- **Decision.** The agents run on Qwen4-35B-A3B, paid per use.
- **Alternatives.** A subscription account, Claude Haiku through its API, Kaggle, Groq.
- **Why.** The cheapest option that is always available. It is an open model.

## D-003. The finished system lives on AWS without servers

2026-12-22 · Step 0.1 · Active

- **Decision.** The finished system lives on AWS without servers.
- **Alternatives.** GitHub Actions, Google Cloud Run.
- **Why.** No server fee when idle, and it is a common setup in industry.

## D-004. The repository is called public-tender-agents

2026-12-22 · Step 0.1 · Active

- **Decision.** Repository name: `public-tender-agents`.
- **Alternatives.** `tender-desk`, `bid-or-not`.
- **Why.** Says what it is at first sight.

## D-005. The user is a small company, and the output is a full report

2026-12-22 · Step 0.1 · Active

- **Decision.** User: the person in charge of tenders at a small or medium company. Output: a full report with requirements, eligibility, competition, price range, risks and recommendation.
- **Alternatives.** Document analysis only, without a company. Full report plus a draft of the bid.
- **Why.** Covers the whole decision. Without a company the decision is lost. A draft bid has no correct answer to compare with, needs company data that is not public, and comes close to legal advice.

Conditions:

- Each block of the report is evaluated separately.
- The recommendation always shows its reasons and is marked as not directly measurable.

## D-006. Prices from all sectors, documents from IT only

2026-12-22 · Step 0.1 · Active

- **Decision.** The price model learns from all sectors. The agents read IT tenders only.
- **Alternatives.** IT only for both. All sectors for both.
- **Why.** Uses all the free data and limits what has to be labelled by hand.

Conditions:

- The general price model is compared with an IT-only model on the same IT tenders, and the better one is kept.
- A tender is IT when its first CPV code starts with 72 or 48.
- Minor contracts are out. Tenders with lots are handled separately.

## D-007. The price model learns from tenders since 2021

2026-12-22 · Step 0.2 · Active

- **Decision.** The price model learns from tenders since 2021. The years 2018 to 2020 are used only as history of companies and buyers. Documents are used from December 2024.
- **Alternatives.** Only since December 2024. Everything since 2018 for learning.
- **Why.** The record as it was published exists only since the second half of 2020. A model trained on older years could learn from information added later. Older documents cannot be opened (E-001).

## D-008. At most 300 tenders with documents

2026-12-22 · Step 0.2 · Active

- **Decision.** At most 300 tenders with documents, and a letter to the Ministry at the same time.
- **Alternatives.** Fewer than 100. Waiting for an answer before downloading.
- **Why.** Enough to label and test, small enough not to be a burden for the platform.

Conditions:

- One PDF at a time, with a pause of 10 seconds, and at most 100 per day.
- Each document is saved and never requested again.
- After three refusals in a row the download stops. The program never pretends to be a person.
- The PDF files are not published in this repository, only their link and fingerprint.
- Going over 300 needs a new decision. If the Ministry says no, the downloads stop.
- **Changed** (2026-12-25, Juan, D-084). The limit is now 340 tenders. The 50 excluded companies of the test need their documents, and only 13 more tenders fitted. The other conditions stay.
- **200 a day for a few days** (2026-12-25, Juan). From that day, and only until the lists that exist are finished, at most 200 requests in 24 hours, counting the ones of all the programs. Then it goes back to 100, which is what the program has. The other conditions stay. Waiting one more day stopped the practice with the companies that were excluded. The lists were finished on 26 December, and the limit is 100 again.

## D-009. The regional dataset is used only for history

2026-12-22 · Step 0.2 · Active

- **Decision.** The dataset of the regions with their own platform is used only for the history of companies and buyers.
- **Alternatives.** Not using it. Using it also to train the price model.
- **Why.** Without it, more than 90 % of the tenders of Catalonia and the Basque Country are missing and histories are incomplete. It has no award criteria or solvency, so in the price model it would only be a test.

Conditions:

- A tender that is in both datasets counts once.
- Phase F3 tests whether adding it to the price model helps. It stays out unless it does.
- The agents read documents from the state platform only.

## D-010. How the agents are examined

2026-12-22 · Step 0.3 · Active

- **Decision.** The agents are examined on 20 development tenders, 20 test tenders and about 200 automatic ones. The answer keys of the test tenders are written by three readers from different companies, and Juan settles the doubts.
- **Alternatives.** Every key reviewed by hand (20 to 30 hours). Two readers instead of three. Automatic checks only.
- **Why.** Automatic checks cannot see requirements, which are the main thing. A full manual review takes too long. A third reader gives a second chance to catch what the first two missed.

Conditions:

- Development tenders are the 20 already downloaded for the audit. Test tenders are new, and they are not used to adjust anything.
- Reader 1 is Claude and reader 2 is Gemini 4 Hydrogen. They work separately and do not see each other's list. Reader 3 is Mistral Large 4. It goes page by page looking for what is missing in the joint list, and must answer for every page. None of them is Qwen, which is the model under examination.
- A program checks that every quote is on the page it cites.
- What readers 1 and 2 agree on is accepted. Disagreements, and everything reader 3 adds, go to Juan with the sentence and the page.
- Juan reviews 3 of the test tenders in full. The share of requirements missing from their keys is published.
- When an agent finds a requirement that is not in the key, it is checked, and the key is corrected for every system.
- The keys of the 20 development tenders are written without Juan.
- The automatic tenders use the budget, the duration and the weights of the record, which are hidden from the agents.
- The work is done in phase F4. Expected cost: about 6 $, with a limit of 10 $. Models and prices are checked again before spending. Expected time for Juan: about 6 hours, measured with the first three.

- **Changed.** Since step 4.1, Mistral is not used, and the expected cost is about 3.70 $ with a limit of 5 $ (D-056). The rest stays as it is here.
- **Changed** (2026-12-26). Juan does not review the 3 test tenders in full. He is not a specialist in public procurement, so his reading would not say well what is missing from the keys. That share is not measured, and it is given as a limitation. To solve it, someone who prepares bids for a living reads 3 test tenders in full without seeing the keys. What was done: Claude read the 20 in full a second time, to check their contradictions, and Juan decided each doubt (E-047).

## D-011. Two main metrics and three limits

2026-12-22 · Step 0.3 · Active

- **Decision.** Two main metrics. Agents: recall of requirements, with minimums of precision (85 %), correct citations (95 %) and a maximum cost. Price model: mean absolute error of the winning discount.
- **Alternatives.** Agents only, leaving the price model without a metric. One weighted mark for everything.
- **Why.** A missed requirement is the most expensive error, and a weighted mark can hide it. Reading a document and predicting a discount are different jobs.

Conditions:

- A new version is accepted only if its recall is higher, the whole 95 % interval of the difference is above zero, and it meets the three limits.
- A tie is won by the simpler and cheaper system. The single agent stays unless the team clearly beats it.
- The minimums were chosen without data. They are not lowered after seeing results without a new decision.
- The maximum cost per tender is fixed in step 1.5. The details of the price metric are decided in phase F3.
- **Changed** (2026-12-25). The serious risks can also make a version win, and the two marks use a 97.5 % interval (D-072).

## D-012. The credit project is reused piece by piece

2026-12-22 · Step 1.1 · Active

- **Decision.** Reuse `credit-risk-mlops` piece by piece: only what is needed, reviewed and adapted, with its origin written down.
- **Alternatives.** Copying the whole setup and deleting what is not needed. Starting from zero.
- **Why.** Keeps what already works without inheriting what does not fit. That setup has 12 security exceptions for programs this project does not use, a weekly scan that only reports, and a coverage figure that mixes lines and branches.

Conditions:

- Origin of each piece, all from [credit-risk-mlops](https://github.com/JuanGarridoGarcia/credit-risk-mlops) at commit `b3046ad`:

| Piece | What changed here |
|---|---|
| `pyproject.toml`: uv, ruff, mypy and pytest settings | Only the tools this project uses today. The analysis scripts of phase F0 are formatted, but they do not follow every style rule and have no types |
| `.pre-commit-config.yaml` | Without the notebook cleaner. The secret scanner has one more rule (E-006) |
| `.gitignore` | Also PDF and ZIP files (D-008) |
| `Makefile` | Basic commands only |

- Left out: Postgres, Grafana, Prefect, the migrations and the publication of images.
- Decided in their own phase: MLflow and Terraform.

## D-013. The image starts from the official slim Python

2026-12-22 · Step 1.2 · Active

- **Decision.** The image is built on the official slim Python image (Debian).
- **Alternatives.** The AWS image for Lambda. Alpine.
- **Why.** 147 MB with everything inside, and it runs anywhere. The AWS image is 3.5 times larger and ties the system to one provider. Alpine has no ready-made scikit-learn or LightGBM.

Conditions:

- The three images were tried with a real document of 53 pages, and all gave the same text. With the reader and the connector for Lambda they took 156 MB (slim), 552 MB (AWS, a copy 23 months old) and 87 MB (Alpine).
- The PDF reader inside, `pypdfium2`, is provisional. On the 43 documents saved from the audit it finds 99.87 % of the words that `pdftotext` finds. Step 2.4 chooses the final one.
- LightGBM would need one more system library (`libgomp1`).
- The `Dockerfile` starts from the one of `credit-risk-mlops`, without its database tools and its second image.

## D-014. CI reads a real announcement of the official gazette

2026-12-22 · Step 1.2 · Active

- **Decision.** CI reads a real tender announcement of the official gazette (BOE), saved in the repository.
- **Alternatives.** Downloading a tender document in CI. Reading documents only on the development machine.
- **Why.** It is real and it may be copied when the source is cited. Downloading would ask for the same document many times (D-008) and depend on a web page. Without a document in CI, a change that breaks the reading would go unnoticed.

Conditions:

- It is the only PDF of the repository, accepted by its exact fingerprint (T1.3). The source is cited in `tests/fixtures/README.md`.
- It has 3 pages and is simpler than a tender document. When the reader changes, it is also tried on the documents saved from the audit, which have tables and stamps.

## D-015. Only serious vulnerabilities with a fix stop a pull request

2026-12-22 · Step 1.3 · Active

- **Decision.** A known vulnerability in someone else's software stops a pull request only when it is serious and already has a fix.
- **Alternatives.** Stopping on every serious one. Only warning.
- **Why.** On the day it was decided the image had 53 serious ones without a fix and none with one. Stopping on those would block all the work with nothing to do about it, and a warning that asks for nothing stops being read.

Conditions:

- Serious means HIGH or CRITICAL in Trivy. It looks at the image and at every locked package, also the development ones.
- main is scanned every Monday. That run fails when a serious one has a fix, and its report also shows those without one.
- An exception needs its reason and an expiry date in `.trivyignore.yaml`. There are none today.
- `pip` was removed from the image: nothing uses it, and it had the only six vulnerabilities with a fix.

## D-016. Two minimums of coverage

2026-12-22 · Step 1.3 · Active

- **Decision.** Two minimums of coverage: 90 % of the lines that each pull request adds or changes, and 85 % of the branches of the whole code, over all the tests.
- **Alternatives.** One minimum for everything. 100 %.
- **Why.** The first makes every change bring its tests and the second protects what exists. Asking for 100 % leads to tests that run lines without checking anything.

Conditions:

- Branches are counted alone, in `ci/branches.py`. The percentage of coverage.py mixes lines and branches, and `credit-risk-mlops` used that one.
- The analysis of phase F0 (`audit/` and `evaluation/`) is not part of the system and does not count.

## D-017. A short index and one brief record per decision

2026-12-22 · Step 1.4 · Active

- **Decision.** This page has a short index and one brief record per decision: decision, alternatives, why, and conditions only when there are any.
- **Alternatives.** One table with everything inside. The full record of `credit-risk-mlops`, with five sections every time.
- **Why.** Each decision is complete in one place and easy to find. In the table the cells were already long, and the conditions were in another section. The full record takes about 12 lines even for a simple decision, and that project reached 286 of them.

## D-018. One fixed provider serves the model, with a backup

2026-12-22 · Step 1.5 · Active

- **Decision.** PrimeIntellect serves Qwen4-35B-A3B, always at the same compression (fp8). Its flexible rate goes first and its normal rate is the backup.
- **Alternatives.** Venice. Darkbloom. Letting OpenRouter choose in every call.
- **Why.** An agent sends the document again in every turn, so the price of repeated text matters more than the list price. With the prices of 22 December 2026 and 10 turns over 65,000 tokens, a report costs about 0.006 $ here, 0.016 $ with Venice, which has no cache, and 0.005 $ with Darkbloom, which compresses the model more (int4) and could miss requirements. If the provider changed between calls, two agents could not be compared.

Conditions:

- These figures suppose that 90 % of the repeated text comes from the cache. Step 1.5 measures it.
- When a call is refused, it is repeated up to 3 times at the flexible rate, after 5, 20 and 60 seconds, and then sent at the normal rate, which costs twice as much. If that fails too, the run stops, keeps what it has, and Juan is told.
- A call that is cut halfway can be charged in full. It is repeated only once and counts as spent.
- Moving to another company is done by hand, in the configuration, and never in the middle of an evaluation. Phase F6 decides whether the finished system may do it alone.
- Every answer keeps which provider and which rate gave it.

## D-019. At most 0.10 $ per report

2026-12-22 · Step 1.5 · Active

- **Decision.** A report stops before it spends more than 0.10 $.
- **Alternatives.** 0.05 $. 0.25 $.
- **Why.** The longest of the 21 tenders saved, read in 10 turns without cache and at the normal rate, would cost about 0.073 $, so an honest report always fits. With 0.05 $ it could be cut on a bad day. With 0.25 $, twenty reports in a loop would use up the whole limit of the key, which is 5 $.

Conditions:

- Before each call, the most it can cost is computed. If it does not fit in what is left, the call is not made.
- A report that is stopped is marked as incomplete, never as finished.
- A round of many reports shows its expected cost first and needs a total limit of its own.
- It is an emergency brake. The maximum acceptable cost per tender (D-011) is decided with the measured data.
- It is reviewed in phase F5, because a team reads more times than one agent.

## D-020. At most 0.03 $ per tender on average

2026-12-22 · Step 1.5 · Active

- **Decision.** A system that costs more than 0.03 $ per tender on average is not accepted, even if it finds more requirements. It is the maximum cost that D-011 left open.
- **Alternatives.** 0.01 $. 0.10 $.
- **Why.** Reading a whole tender in one call costs 0.0036 $ on average, measured with 5 tenders. With 0.03 $ a team of five agents that read everything and a reviewer fits. With 0.01 $ a team of four would be out before trying. With 0.10 $ one round of 120 reports could cost 12 $, and a team could win only by spending more.

Conditions:

- It is the average over the tenders of the evaluation, and it is the same for the single agent and for the team.
- The limit of one report is still 0.10 $ (D-019): that one is an emergency brake.

## D-021. At most 25 $ in models for the whole project

2026-12-22 · Step 1.5 · Active

- **Decision.** The whole project spends at most 25 $ in models, without counting AWS.
- **Alternatives.** 15 $. 40 $.
- **Why.** About 21 $ are expected: 6 $ for the answer keys (D-010), 3.50 $ for the single agent, 9.50 $ for the team, 0.50 $ for the security tests and 1.50 $ for the cloud and the future tenders. With 15 $ there would be fewer rounds or repetitions, and an improvement would be harder to tell from noise. With 40 $ it would be easy to try things without thinking.

Conditions:

- Only the cost of reading a tender is measured. The rest supposes 0.006 $ per report of the single agent and 0.015 $ per report of the team, and is corrected in phase F4 before the team spends anything.
- Each paid step still needs the permission of Juan.
- The limit of the key stays at 5 $ and is raised by phases.
- Juan is told at 50 % and at 80 % of the total, and before a paid step whose maximum does not fit in the balance or in the limit of the key.

## D-022. The tenders are kept in Parquet files, read with DuckDB

2026-12-22 · Step 2.1 · Active

- **Decision.** One folder of Parquet files per month, read with DuckDB. There is no database server.
- **Alternatives.** Postgres. A single DuckDB file with every month.
- **Why.** Three real months (138,455 versions) take 32 MB in Parquet, 104 MB in a DuckDB file and 223 MB in Postgres. Postgres finds one company faster (0.3 ms against 5 ms), which nobody notices here, but on AWS its server costs about 12 $ a month even when idle. A DuckDB file cannot be opened by a second program while one writes, and a fault in it affects every month.

Conditions:

- The sizes compare the three options with the same subset of fields. With every field the system reads, a recent month takes about 30 MB in Parquet.
- Parquet does not refuse duplicates. The code does it, and a test loads the same month twice.
- DuckDB adds about 72 MB. The image has 228 MB and its limit is 250 MB (T1.8). The libraries of the price model may not fit, so phase F3 has to look at it.
- The prices come from third-party pages. Step 6.1 confirms them with AWS.

## D-023. The lasting copy of the originals is in Amazon S3

2026-12-22 · Step 2.1 · Active

- **Decision.** The original monthly files and the documents are copied to a private bucket of Amazon S3, in an AWS account of this project.
- **Alternatives.** A private repository of GitHub. The computer of Juan.
- **Why.** Originals can change: the platform made the files of 2018 to 2020 again in 2020. Old documents stop opening (E-001). GitHub is not made to store data, and a computer is a single disk. S3 is the usual place in a company, and the system will live in AWS (D-003). The Parquet files are not copied, because they are made again from the originals.

Conditions:

- It costs about 0.26 $ a month for 11.5 GB, and up to 0.30 $ with 300 tenders. It is the one accepted exception to having no monthly fee.
- The bucket is private. Uploads that were cut are deleted after 7 days, an original is never written over, and a budget of 1 $ a month sends a warning.
- The copy was made on 22 December 2026: 291 files, 11.54 GB. Names and sizes are the same as ours, and S3 checked the SHA-256 of each file when it arrived. Bringing a file back has not been tried, because the key cannot read.
- The key that uploads can only do that. It was the one of E-014, kept on purpose for this copy, and Juan deleted it afterwards. New documents will need another one.
- The second copy was made on 27 December 2026, with a new key of the same kind: 551 files more, 0.87 GB. They are 501 files of the documents of the tenders, 44 of the documents of the test, in a folder apart and without opening them, and the 6 files of the price model (D-044). Names and sizes are again the same as ours, S3 checked the SHA-256 of each file when it arrived, and the 291 files of the first copy did not change. In total there are 842 files and 12.41 GB, which cost about 0.28 $ a month. Bringing a file back is still not tried. Juan deleted the key the same day, and it was checked that Amazon no longer accepts it.
- `register.csv` has a line for each request ever made, so it also names 60 documents, of 30 tenders, that are neither in our folder nor in the bucket. They were downloaded on 25 December, before the tenders of other sectors were taken out (E-053).

## D-024. A broken file does not enter, and a strange value enters with a mark

2026-12-22 · Step 2.2 · Active

- **Decision.** There are two levels. A month is refused only when it shows that the file or the reader is broken. A strange value in one tender enters as the platform wrote it, and the view `problems` says that it is strange. Each later step decides what to do with it.
- **Alternatives.** Refuse a month with any strange value. Load everything and only warn.
- **Why.** Since 2021, 17 % of the awards have some strange value, and every month has prices of zero. Refusing them would leave no month in. Only warning would let a broken file in, and nobody would notice until the figures were wrong. A strange value can also be right: the price of a concession can be above the budget. If the loader corrected it, the mistake would be ours and it could not be seen.

A month is refused when, compared with the median of the 12 closest months that are loaded:

| Sign | Limit | Reason for the limit |
|---|---|---|
| A usual field is lost | At least half of the records usually have it, and now less than half of that | No field did this in the 214 months from 2018 to 2026 |
| A strange value is suddenly everywhere | 25 points more than usual | The largest real jump was 21 points |
| A code that nobody knows | More than 1 % of the records | Real months have only a handful, always the same two |

- With fewer than 6 months to compare with, only the codes are checked, and it says so.
- Half of the usual records is only a notice. It really happened: the records fell by 58 % in April 2020, with the lockdown.
- When the platform really changes, the month is accepted by writing the reason: `make ingest MONTH=202611 ACCEPT="the reason"`. The faults are still printed.
- The files of a month are a chain of pages. The links are not checked, because 7 of the 214 good months have old links at the end that lead out.

The strange values since 2021 in the national platform, out of 907,764 tenders. One tender can have several:

| Mark | Tenders |
|---|---|
| Weights do not add up to 100 | 61,418 |
| Price outside the bids | 43,187 |
| Budget is zero | 25,187 |
| Price is zero | 15,265 |
| Price over the budget | 14,345 |
| Price under 1 % of the budget | 13,707 |
| Lots do not add up to the budget | 7,935 |
| Estimated value under the budget | 6,887 |
| Impossible award date | 363 |
| Lowest bid over the highest | 27 |
| Impossible deadline | 11 |

A price outside the bids is not always an error. In about half of them, the bids include VAT and the price does not. In others, the bids are prices per unit and the price is a total.

## D-025. The past is seen with the clock of the files

2026-12-22 · Step 2.3 · Active

- **Decision.** Something was known on a date if a file of the platform had already brought it by then. The time written in the record does not count.
- **Alternatives.** The time of the record. The time of the record unless it is more than 5 days older than the file.
- **Why.** The time of a record can be older than what it says (E-013). A tender for Adobe licences has a record of 1 September 2026 that already gives the award of the 22nd, with 8 bids and a price of 5,555.50 €. It arrived on the 23rd. Since September 2020 there are 2,393 tenders with an award later than the time of its own record. A model that saw them would learn from the answer, and its results would look good for the wrong reason. A limit of 5 days would still let shorter delays in.

What it costs:

- A tender is seen a little later than on the web: 71 % on the same day and 94 % within three days. After that, half of them still have 16 days or more to bid.
- The files of January 2018 to July 2020 were made again between May and August 2020, so everything in them counts as known in 2020. Training starts in 2021, so this changes nothing.
- When a file brings several versions of a tender, only the last one counts. A tender of October 2026 was published for 1,211,359 € and corrected to 12,113.59 € before the next file.

## D-026. Only the lots are completed with a later version

2026-12-22 · Step 2.3 · Active

- **Decision.** The model learns from a tender as it was published. If that version does not say that there are lots, and it was seen before August 2022, the lots are copied from a later version and the tender is marked. A tender without a published version is left out of the training, and the report counts it.
- **Alternatives.** Leave out everything that is incomplete. Complete everything with the next version.
- **Why.** Until July 2022 the platform did not put the lots in the first version. That affects 16 % of the tenders of those months, about 17,000, and without the copy no lot of 2021 could be used. Copying them is safe: since August 2022, the lots changed after publication in only 2 of every 1,000 tenders that have them. Other fields change more. Between the published version and the next state, the deadline changes in 7.5 % of the tenders and the weights in 0.7 %.
- **From which version.** The one with the most lots. In 2021 each lot appeared when it was awarded, so in 7 % of the tenders the next version has only some of them. With the longest list, the budgets add up to the one of the tender in 95 % of the cases, as in the tenders that had their lots from the start (96 %). If several versions have as many, the first of them, because a later one can bring codes that were changed (E-022).
- **What is copied.** Which lots there are, and their title, budget, codes, region and criteria. Never a bid, a price or a winner.
- **What is left out.** 966 of the 423,633 open tenders published since 2021 and later awarded, 0.2 %. Most are from the end of August and September 2026, when the platform failed. They look like the others of those weeks: their median discount is 6 %, against 7 %.

## D-027. One reader for every page, and a mark on what it cannot read

2026-12-22 · Step 2.4 · Active

- **Decision.** `pypdfium2` reads every page. A page that it cannot read carries a mark, and the report will say that it could not be read.
- **Alternatives.** A program that rebuilds the tables. The same reader, with Qwen looking at a picture of the pages without text.
- **Why.** Measured on the 43 documents saved until then, 1,743 pages. It gives the same words as `pdftotext` in 99.9 % of the cases, and 95 % of the table rows with figures come out whole and in order. It is free, it was already in the image, and all the pages take seconds. The program for tables was about 25 times slower, and in two documents it returned codes without any warning. Qwen would cost about 0.03 $ for each tender without text, which is the whole average of D-020, and it can invent a figure while it copies.
- **When to look again.** When all the documents of D-028 are downloaded. In the first 51 tenders, 5 have at least one document that cannot be read, 10 %, with four different causes. It was 1 of 21 when this was decided.
- **Looked at again** (2026-12-26, with 456 of the 460 documents; the platform answers with error 500 for the other four). It stays. In the 208 tenders outside the exam there are 17,602 pages: 62 are `unread`, 0.35 %, and 685 are read from their picture (D-052). No document is `unread` for the most part. Of the pages looked at, the ones that stay `unread` are covers, drawings and forms pasted as small pictures.
- **A known limit.** In 31 of 497 documents some headings come with their letters apart, "C o n tr a to". It is seen in headings, almost never in a paragraph.

The marks:

- `unread`: there is more ink outside the text than under it. It finds photos of paper and also letters drawn as shapes, which a search for large pictures would miss (E-018). Text with control characters is marked too: some files do not say which letter each drawing is (E-019).
- `pictures`: the page was read, but it has a picture of its own. One of the tenders has the price of each year in a table pasted as a picture.

## D-028. The documents are drawn by kind of buyer

2026-12-22 · Step 2.4 · Active

- **Decision.** 220 new computing tenders, drawn at random: 20 for the exam and 200 for the automatic checks (D-010). Each kind of buyer has its real share, and no buyer is repeated.
- **Alternatives.** At random without conditions. Only the tenders of the last months.
- **Why.** Each buyer uses its own model of document, so repeating buyers would examine the same text several times: one of them has 235 of the candidates. In the last months, most tenders are not awarded yet and the price could not be compared.

Conditions:

- Candidates are open or simplified tenders published since December 2024, outside framework agreements, with both documents in PDF. There are 9,632.
- The 20 of the exam were published from June to September 2026 and are already awarded. The price model has to learn only from what was known before them. The exact date is decided in phase F3.
- The kinds of buyer are town and provincial councils, state bodies, the state, the regions, other public bodies, and the rest. Of 2,000 draws, the one closest to the real shares of procedure and size is kept.
- With 20 tenders nothing can be said about each kind of buyer.
- **Ten framework agreements, added the same day.** They are two groups of their own: the 2 that can be in the exam, and 8 for the automatic checks. In an agreement the budget is a maximum, and winning only gives the right to later orders. The report has to say so. Their marks are given apart, and ten are too few for a reliable percentage: they are there to find clear mistakes. The alternatives were only the 2 of the exam, or to decide it in phase F4. They follow the same conditions as the others, and 35 meet them. No buyer has two agreements, but one can also have a normal contract in the automatic group. They are drawn by [`evaluation/frameworks.py`](../evaluation/frameworks.py). With them, 250 of the 300 tenders of D-008 are used.
- **How long they are** (2026-12-26, without the exam). The two documents of a tender have 75 pages and 29,600 words in the middle case. Half of the tenders have between 52 and 104 pages, the shortest 19 and the longest 373, with 165,000 words. In 71 of the 208 some page has a picture of its own, which can be a table.
- The draw is in [`evaluation/choose.py`](../evaluation/choose.py), with a fixed seed, and its result, with the link and the fingerprint of each document, in [`evaluation/tenders.csv`](../evaluation/tenders.csv).

## D-029. The company is the real one that won, with what it had won before

2026-12-22 · Step 2.5 · Active

- **Decision.** To say if a company meets a requirement, the agents need a company. In the evaluation it is the real one that won each tender, with the public contracts that it had on the day the tender was published. In the interface, a company gives its tax number, the system finds its public contracts, and the company adds what is not public.
- **Alternatives.** Only public contracts, also in the interface. A profile written by the user, also in the evaluation.
- **Why.** The tenders usually ask for similar work done in the last three years, and public contracts show part of it. A written profile would have to be made up for the evaluation. Public contracts alone would leave a company with private clients without a way to say so.
- **What it measures.** A company that won met the requirements. If the system says that it does not, that is a false rejection. It says nothing about false approvals: those need the answers reviewed by a person (D-010).

What is not seen is "information is missing", never "it does not meet it". Two real tenders show why:

| Tender | What it asks for | What the winner had in public contracts |
|---|---|---|
| 19429129, a new intranet | Similar work for about 28,900 € in the best of the last three years | About 997,000 € in 2025 |
| 20697894, selling theatre tickets | The same, for about 41,000 € | 37,500 € in its best year, and it won |

**Corrected** (2026-12-25). The second row is wrong (E-049). That company also had a contract of 74,615 € for two years, awarded in May 2024, for the same work. If the price is shared between its two years, and only the contracts for selling tickets are added up, its best year is 2025, with about 37,600 €. So it still falls short, for another reason. The rule does not change: of the 40 tenders drawn in D-078, seven were won by a company without any public contract with the same first three digits of the code in the years that count.

Of the 194 winners with a company number in the tenders of the evaluation, 174 had a public computing contract in the three years before, and 145 had one of the same type, that is, with the same first three digits of the code. This is only a count over all of them: no rule was adjusted with the tenders of the exam.

How the contracts are counted (`contracts_at`, in `past.py`):

- **By number, not by name.** The same company is written in many ways: 29 % of the numbers come with more than one name.
- **As it was known that day** (D-025). An award that was withdrawn or corrected counts until that day.
- **The date.** The file of the regions never says when a contract was awarded. The first day it was known is used, with a mark (`exact_date`), because the same award can come again more than a year later. About 1,300 awards of the national platform have a year with two digits, such as 0020, and it is read as 2020. With an impossible date, the first day is used too.
- **Framework agreements are marked and are not work.** Each company in the agreement gets the same maximum. Added up they are 1.4 million million euros, more than twice all the other contracts together. The older records do not say if they are an agreement, and the mark is empty.
- **Each lot for its winner**, with the codes of that lot and not the ones of the whole tender.
- **A filler is nobody.** Some buyers write B00000000 or B88888888 when a joint venture has no number yet. Those numbers give no contracts (E-020).
- **Once.** Some records repeat an award, and others have the vote of the board as well as the award.

What cannot be seen:

- Private contracts, turnover, certificates and staff.
- The members of a joint venture. It has its own number, and its contracts are not given to any partner.
- Foreign companies, whose number is not a Spanish one.
- Companies whose number the buyer covered with asterisks, as if they were people. In September 2026 they were about 3 % of the winners in the national platform.

## D-030. The price model gets everything known at publication, and the earlier contract

2026-12-22 · Step 2.6 · Active

- **Decision.** The model of phase F3 starts with all that the record says when a tender is published, the history of its buyer, and the earlier contract of that buyer for the same thing: how many bids it had and its discount. What does not help is taken out in F3, with numbers.
- **Alternatives.** Only what is bought and who buys it. Everything, and also the words of the title.
- **Why.** What is bought and who buys it are the only fields that help much alone, but a field that does nothing alone can help together with another one. The title is left for later: it may add something, and it makes the model harder to explain. It was added in step 3.3 (D-039).

It was measured with 506,681 awards of tenders published from January 2021 to May 2026. A guess is made with one field at a time, learnt from the awards known before 2025, and checked with 138,141 later ones. Without any field, the discount is missed by 12.1 points on average ([notebook](../audit/exploration.ipynb)).

| Field alone | Less error in the discount | Less error in the single bid |
|---|---|---|
| What is bought, 5 digits of the code | 8.6 % | 5.1 % |
| The buyer | 4.2 % | 2.9 % |
| What is bought, 2 digits | 3.5 % | 1.5 % |
| The region | 0.6 % | 0.6 % |
| The weight of the price, the budget, the kind of buyer, the procedure, the days to bid | 0.4 % or less | 0.3 % or less |

The earlier contract is a clear sign. After one with a single bid, 49 % of the new ones have a single bid again. After one with four or more, 18 %. In computing they are 52 % and 30 %. Two thirds of the tenders have an earlier contract.

What F3 has to take into account:

- **Discounts that are not real.** With five bids or more, 9 % of the awards have no discount at all (5 % in computing), usually because the discount was in the prices of the units. In 2.4 % the price is the one of a unit and not of the contract.
- **The budget is the last one published before the award.** One tender in 300 corrects it while it is open (E-021).
- **The weight of the price is missing in the old years.** In 2021, 83 % of the records do not say which criterion is the price, and in 2022, 44 %.
- **Framework agreements.** Setting one up has no price of its own. The contracts under one are almost never published first: 1,302 of 547,624 tenders. The proposal is to leave both out, and it is decided in F3.
- **Leases and concessions** are not in these figures. A discount does not mean the same there.

## D-031. The price model gives two answers

2026-12-22 · Step 3.1 · Active

- **Decision.** The model gives the chance that only one company bids, and a range for the winning discount: the value that one winner in ten does not reach, the middle one, and the one that one in ten passes. They are two separate models. The two ends of the range changed later (D-035).
- **Alternatives.** Only the range of the discount. A chain: first the chance of each number of bids, then a discount for each number, then the mix of all of them.
- **Why.** The discount depends a lot on how many companies bid. In IT, from 2021 to 2024, the middle discount was 3 % with one bid and 20 % with four. But the number of bids is not known when a tender is published. In a quick test (it learnt until 2023 and was checked with 98,796 awards of 2024), the chain missed the discount by the same as the separate models: 10.5 points on average. Knowing the real number of bids would lower it to 9.2, so the chain does not guess that number well enough to take advantage of it. The first alternative would leave the report without its block on competition (D-005).
- **When to look again.** Only in IT, the chain missed by 0.10 points less (95 % interval from 0.04 to 0.16, with 5,009 awards), and its range was worse. The two are compared again in step 3.2, with both models adjusted. The chain replaces the separate models only if it clearly wins. It did not (D-036).
- **What it does not say.** The range is wide, about 30 points on average. It describes the discount that won in similar tenders, and not the one that will win.

## D-032. The price model has to beat two simple rivals

2026-12-22 · Step 3.1 · Active

- **Decision.** The two rivals are fixed before the model is adjusted. The first one is the mean of three figures: the usual discount for the same purchase, the usual one of the buyer, and the one of its earlier contract for the same thing. The second one is a linear regression, which adds or takes a fixed amount for each fact of the tender. The model stays only if it beats both in IT and the whole 95 % interval of the difference is on its side. Each answer is judged apart. With a tie, the simple rival is used for that answer.
- **Alternatives.** Only the usual discount of each purchase. Only the mean of three.
- **Why.** An error of 12 points means nothing without a reference, and a weak rival makes any model look good. The strongest rival was not always the same one, so both stay. A tie for the simpler option is the same rule as for the agents (D-011).
- **Why IT.** It is what the agents read (D-006). The results with all the sectors are published too.

The error of each one with the twelve months of adjustment (D-034), learning from 283,013 awards. The program is [`training/rivals.py`](../training/rivals.py). For a single bid, the error is the squared distance between what was said and what happened, from 0 to 100. Always saying 50 % gives 25.

| | Discount, all | Discount, IT | Single bid, all | Single bid, IT |
|---|---|---|---|---|
| Without any fact | 12.25 | 12.94 | 21.73 | 25.71 |
| Mean of three | 10.81 | 12.34 | 19.55 | 23.35 |
| Linear regression | 10.61 | 12.30 | 19.04 | 22.90 |

## D-033. Framework agreements get an answer of their own, and impossible discounts are left out

2026-12-22 · Step 3.1 · Active

- **Decision.** The model learns from open and simplified tenders for works, supplies and services, since 2021. Framework agreements are out of the model and of the history of the buyers. When one arrives, the report gives the competition with a simple rule by kind of purchase, learnt only from framework agreements, and explains the price without a percentage. A discount over 95 %, or a price over the budget, is left out of the discount, but the tender still counts for the number of bids.
- **Alternatives.** Framework agreements inside the model with a mark, or only as history. No answer for them. A model only for them. Leaving out every discount of zero with five bids or more.
- **Why.** A framework agreement for the water company of Málaga has a budget of 100,000 € and a price of 1 € for each of its five winners. A contract under one for the website of Aragón has the same price as its budget, 83,823.84 €, and one bid, because the price was already agreed. In a test with 2024, learning from them or using them as history improved nothing, and marked inside the model they made the chance of a single bid worse in IT. In four years there are only 239 lots of new framework agreements in IT, too few for a model.
- **What the report can say of a new one.** From 2021 to 2024, 19 % of their lots had a single bid, against 32 % in the other tenders, so the general figure is not valid for them. Learnt until 2023 and checked with 3,309 lots of 2024, the rule has an error of 16.2. With the figure of the other tenders it would be 17.6. The rule is written with the rest of the report, in phase F5.
- **Discounts of zero.** They stay. With five bids or more, 9 % have no discount. Some are false: a tender of 3,299,075.20 € has that same price, with bids from 19 to 45 €, which are prices per hour. Others are real: in one of Elche the lowest of five bids was the budget. Leaving them out changes the error by 0.05 points at most. The final exam is given with and without them.

Impossible discounts are 3.2 % of the awards from 2021 to 2024, and 1.9 % in IT.

## D-034. The exam of the price model is one whole year, opened once

2026-12-22 · Step 3.1 · Active

- **Decision.** The model learns from what was known until the end of May 2024. It is adjusted with the tenders published from June 2024 to May 2025. The exam has the ones published from June 2025 to May 2026. It is opened once, at the end, after learning again from everything known the day it starts. The program refuses to read those months until then.
- **Alternatives.** An exam of five months, from January to May 2026. Drawing the tenders at random.
- **Why.** Drawn at random, the model looks better than it is: 11.2 points of error in IT, against 11.9 by dates. It would see other tenders of the same months, and other lots of the same tender. Five months have 1,993 awards in IT and one year has 5,324. With the small exam the interval would be about 0.18 points to each side, which is as large as the advantage that was expected.
- **The second exam.** Tenders published since June 2026 are not in the first one because many are not awarded yet: 13 % of June, 40 % of September and 67 % of October are open. The ones that are awarded quickly have fewer rivals. When they are almost all resolved, the same model is examined with them, without changes. The 20 tenders of the exam of the agents are from those months (D-028).

Two limits:

- About 8 % of the tenders of the first exam are still open. In a quarter of the awards, the slowest, 22 % had a single bid. In the fastest quarter it was 40 %. So the exam leans a little to the fast ones.
- Step 2.6 looked at those months with rules of one single field, to choose what the model learns from (D-030). The model has not seen them, but they are not completely new. The second exam is.

## D-035. The range is the shortest one that is right eight times in ten

2026-12-23 · Step 3.2 · Active

- **Decision.** The range of the winning discount is written in whole points and has to contain the real one eight times in ten. When its low end is 0 %, all the misses are left above: one winner in five passes the high end. When it is not, one in ten stays out at each side, as before. How much the high end has to move is measured with the year before the one that is asked, never with the same one. The middle value does not change.
- **Alternatives.** The range of D-031, from the value that one in ten does not reach to the one that one in ten passes, with the high end corrected. The same range only written in whole points.
- **Why.** The first range was right 73 % of the times in IT, and not 80 %. There were two reasons. Many tenders are won without any discount, and a range that started at 0.07 % counted as a miss. In whole points it was right 84 % of the times. And the high end was too sure of itself: 16 % of the winners passed it, and not 10 %. With whole points, the low end is 0 % in 96 % of the awards of IT, so the high end is what helps to set a price.
- **What is lost.** The high end is passed more often. A tender of IT of 1,637,306 € was won with a discount of 21.8 %. This range said from 0 to 19 %, and the wider one from 0 to 31 %.

The three ranges in IT, with the twelve months of adjustment (D-034). They are the figures of a draft, and the program enters the repository in step 3.2.

| | Right | Winners over the high end | Width, in points |
|---|---|---|---|
| The shortest | 79 % | 20 % | 27 |
| The one of D-031, corrected | 89 % | 10 % | 37 |
| Only in whole points | 84 % | 16 % | 32 |

## D-036. LightGBM gives the two answers, and learns from all the sectors

2026-12-23 · Step 3.2 · Active

- **Changed.** Since step 3.3 the chance of a single bid comes from CatBoost (D-040). The discount and its range stay as they are here.
- **Decision.** The chance of a single bid and the discount are given by two models of LightGBM, which learn from the awards of all the sectors. The exam (D-034) has not been opened, so this is the candidate and not the final result. It still has to beat the two rivals there (D-032).
- **Alternatives.** CatBoost for the chance of a single bid. The mean of LightGBM and CatBoost for that answer. XGBoost, a random forest and a small neural network. A model that learns only from IT. The chain of D-031.
- **Why not CatBoost.** With 40 variants of each one, and the best of each repeated with three seeds, they tie in the discount. In the chance of a single bid CatBoost is better in IT by 0.24, with an interval from 0.02 to 0.46, and with all the sectors they tie. The rule was to change only if another one won beyond the noise, and read to the letter it asks for CatBoost there. It was not followed: the advantage is 1 % of the error, it almost touches zero after several comparisons, and CatBoost takes about 570 MB installed, against 190 MB. The image has a limit of 250 MB (T1.8).
- **Why not the mean of both.** Its advantage is the same and firmer, from 0.13 to 0.35, but there would be two models to keep and to explain for 1 % of the error.
- **Why all the sectors.** Learning only from IT, the chance of a single bid was worse by 0.40 to 0.59. The discount was worse or tied.
- **Why not the chain.** With both adjusted, it was worse in IT by 0.13 points in the discount and by 0.15 in the chance of a single bid.

The error of each one in IT, with the twelve months of adjustment. Less is better. They are the figures of a draft, and the program enters the repository in step 3.2.

| | Discount | Single bid | Variants tried |
|---|---|---|---|
| Mean of three (rival) | 12.34 | 23.35 | |
| Linear regression (rival) | 12.30 | 22.90 | |
| Random forest | 12.04 | 22.78 | 2 |
| Neural network | 11.90 | 22.46 | 2 |
| XGBoost | 11.87 | 22.51 | 3 |
| CatBoost | 11.79 | 22.12 | 40 |
| Mean of LightGBM and CatBoost | 11.72 | 22.12 | |
| **LightGBM** | **11.77** | **22.35** | 40 |

Not all of them had the same effort: XGBoost, the random forest and the neural network had two or three variants and one seed. The final program trains LightGBM once, and not three times: 11.79 and 22.50.

## D-037. The system reads the trees of the price model by itself

2026-12-23 · Step 3.2 · Active

- **Decision.** LightGBM trains outside the image and leaves a file with its trees. The system follows them with its own code, `src/tender_agents/forecast.py`, without any new library.
- **Alternatives.** Installing LightGBM in the image and raising its limit. Carrying only the part of LightGBM written in C, and calling it from Python.
- **Why.** LightGBM and the libraries it needs take about 190 MB. The image has 228 MB and its limit is 250 MB (T1.8). Predicting does not need them: each tree is a chain of questions that ends in a number, and the answer is the sum. With 1,500 real awards, and with the same ones full of absurd values, the difference with LightGBM is zero.
- **What it costs.** The file of the model takes 5.4 MB, loading it takes 0.3 seconds and 64 MB of memory, and each forecast takes 6 milliseconds.
- **What is lost.** This code is ours to keep. If LightGBM changes how it writes its trees, it has to change too.

## D-038. The range knows the kind of buyer and the sector together

2026-12-23 · Step 3.3 · Active

- **Decision.** The trees of the range get one more fact, which joins the kind of buyer and the sector (`buyer_and_sector`). The most likely discount and the chance of a single bid do not use it.
- **Alternatives.** Adding also how spread the earlier discounts were. Leaving the range as it was and warning about it.
- **Why.** The range has to be right 8 times out of 10 (D-035). In the IT tenders of local administrations it was right 74 % of the time, because very high discounts are more common there every year, and the model did not join the two facts. With the new one it is right 78 % of the time, and 81 % in the rest of IT. It was repeated with another year and another seed. The spread of the earlier discounts only added half a point.
- **What it costs.** The range in IT is wider: 27.7 points on average instead of 27.4. At the same width, the old range is right almost as often (77.7 % against 78.0 %). So the gain comes from giving more room where it was missing, not from knowing more.
- **What it does not fix.** In IT in the Canary Islands the range is right 74 % of the time, with 359 awards.

## D-039. The price model reads the words of the title

2026-12-23 · Step 3.3 · Active

- **Decision.** A linear regression learns how much each word of a title adds or takes, and gives the price model three hints: the discount, the chance of a single bid and the number of bids. It changes D-030, which had left the title out.
- **Alternatives.** Trying first a language model that reads the title. Leaving the title out.
- **Why.** The discount depends a lot on how many companies bid: in IT the median goes from 3.5 % with one bid to 13.5 % with two and 36.7 % with 16 or more. That number is not known when a tender is published, and with the other facts only 12 % of its variation in IT could be predicted. The title says something new: many shops sell Adobe licences, but often only one company can maintain a program made to measure.
- **What it gives.** In IT, the discount was missed by 11.41 points instead of 11.80, and the single bid by 21.09 instead of 22.38, both with LightGBM. It was repeated with the year before (10.86 instead of 11.38, and 22.02 instead of 23.32) and it also holds for titles that the buyer had never used.
- **How it is kept honest.** The title is the first one published. The regression only learns from awards that were already known. And an old award cannot get its hint from a regression that has seen how that same award ended: the awards are cut in four periods, and each one gets its hints from the other three.
- **What it costs.** 42,574 words and pairs of words, about 0.6 MB. Nothing new is installed. It does not understand synonyms, nor words seen in fewer than 20 awards.
- **What it does not fix.** The range of the Canary Islands (D-038) does not improve.

## D-040. CatBoost gives the chance of a single bid

2026-12-23 · Step 3.3 · Active

- **Decision.** CatBoost gives the chance of a single bid. LightGBM stays for the discount and its range. The limit of the image goes from 250 to 400 MB (T1.8).
- **Alternatives.** The linear regression, which was the proposal. Staying with LightGBM.
- **Why it was looked at again.** With the title, LightGBM no longer wins clearly. The hints help the regression most, and in IT both tie in the single bid in two different years, also with another 29 settings of LightGBM. D-032 asks for a clear win or the simple rival. CatBoost does win, against both and in both years.
- **Why not the regression.** It is easier to explain, but it misses 2 % more. The best result is worth a larger image.

The error of the single bid in IT, all of them with the title. Less is better.

| | June 2023 to May 2024 | June 2024 to May 2025 | Size of the model |
|---|---|---|---|
| Linear regression | 22.17 | 21.26 | |
| LightGBM | 22.02 | 21.09 | |
| CatBoost, joining up to four names | 21.65 | 20.80 | 270 MB |
| **CatBoost, joining up to three** | **21.74** | **20.79** | 137 MB |
| CatBoost, without joining | 21.88 | 21.02 | 7 MB |

In the discount, CatBoost ties with LightGBM (11.40 and 11.41), so nothing changes there.

- **A lighter one.** CatBoost joins names to look for patterns, such as a buyer with a sector. Joining three instead of four gives a file half as large that is right as many times.
- **How it enters the image.** Its authors publish apart the part that only predicts: one file of 12 MB without other libraries. The whole CatBoost needs about 500 MB. Both said exactly the same about 5,000 real awards. The Dockerfile fixes its version and its fingerprint.
- **What it costs.** The final model takes 127 MB, and the image about 373 MB with it. Inside the image, with the limits of AWS Lambda, both models load in 0.4 seconds, the program takes 242 MB of the 512 MB, and each forecast takes 6 milliseconds.
- **What is lost.** Dependabot does not see that file, so it is updated by hand. It does not explain its answers either: the project calculates that by itself.
- **Money.** AWS charges about 0.10 dollars for each GB of images in a month, and 500 MB are free the first year. That would be about two cents a month from the second year on. The price is confirmed before phase F6, where the image is stored for the first time.

## D-041. Each forecast is explained as a sum of six groups of facts

2026-12-23 · Step 3.3 · Active

- **Decision.** The facts of a tender go in six groups: its title, who buys, what is bought, the earlier contract, its size and dates, and its rules. The explanation starts in what the model says on average of 40 real tenders of IT, and each group adds or takes something until it reaches what the model says of this one. The project calculates it by itself, in the same way for the two models (`src/tender_agents/explain.py`).
- **Alternatives.** SHAP fact by fact, as the libraries give it. An agent that writes the reasons on its own.
- **How it is calculated.** Each group is changed for the one of the other tenders, in the 64 combinations of the six groups, and what the answer moves is shared among them (Shapley values). The sum is always exact.
- **Why not fact by fact.** There are 28 facts, and many say almost the same, such as the three codes of what is bought. It also needs the whole CatBoost inside the image (D-040).
- **Why not an agent.** It could make up the reasons. It may write the text, but only from this sum.
- **What is lost.** Inside a group the facts are not told apart, except the words of the title, which show what each one adds to its hint.
- **What the report has to say.** It explains why the model says a number, and not why the market is like that.

## D-042. The checks of a pull request can take 10 minutes

2026-12-23 · Step 3.3 · Active

- **Decision.** Each job of the continuous integration stops after 10 minutes, and not after 5.
- **Alternatives.** Sharing the tests among the four cores of the machine. Moving the tests of the image to another job.
- **Why.** The limit is only there so that a job that hangs does not run for hours, and 10 minutes still do that. With 5, a slow machine of GitHub stopped a pull request without any failure (E-027). It costs nothing, because these machines are free for a public repository.
- **What is left for later.** Sharing the tests takes them from 4:45 to 2:00 on our machine, with one core for each model that is trained (`OMP_NUM_THREADS=1`). It needs one more library, `pytest-xdist`. It can be done if waiting becomes a problem.
- **Changed.** It is done, because the tests did not fit in 10 minutes on a slow machine (D-066). The limit is the same.

## D-043. The exam of the price model is opened before the agents are built

2026-12-23 · Step 3.4 · Active

- **Decision.** The exam of D-034 is opened now, with the model of step 3.3 and without changing anything in it.
- **Alternatives.** Another round of improvements first, for example with the Canary Islands. Opening it at the end of the project.
- **Why.** The report of the agents will use these figures, so a failure is cheap now and expensive at the end. The test with future tenders also needs a model that does not change.
- **What is lost.** If the agents show how to improve the model, the new version cannot be examined with these months. It would wait for the second exam, about March 2027.

These rules were written before opening it:

- The model learns again from what was known on 1 June 2025, with the same settings. The high end of the range is corrected with the twelve months before that day.
- It is judged as D-032 says: in IT, each answer apart, against both rivals, with the whole 95 % interval on its side. If it does not win an answer, that answer comes from the linear regression.
- All the sectors, each kind of IT tender, and the discount without the doubtful zeros are published too, whatever they say.
- The program is [`training/exam.py`](../training/exam.py). Its rehearsal with the year before gave exactly the figures and the files of step 3.3. Once the results exist, it refuses to open the exam again.

## D-044. The price model is kept in S3, and its fingerprint in the repository

2026-12-23 · Step 3.4 · Active

- **Decision.** The two files of the model go to the private bucket of the project (D-023). The repository has the record of the version: until when it learnt, from how many awards, its marks in the exam, and the size and fingerprint of each file. The system uses a model only if its files have those fingerprints.
- **Alternatives.** The model inside the image. The model registry of MLflow.
- **Why not in the image.** After learning until June 2025 the model takes 184 MB, and the image would go over its limit of 400 MB. The image is built from the repository, where a file of more than 100 MB does not fit, so the model would have to come from the bucket anyway.
- **Why not MLflow.** It is useful when many models are changed by many people. Here there will be two or three in the whole project, and each change goes through a pull request. It would also need a place for the files. Whether it is used for the agents is decided in step 4.2.
- **What it costs.** Less than one cent a month. Checking the fingerprints takes 0.3 seconds each time the system starts, and downloading the files some more, which is measured in phase F6.
- **What is left for phase F6.** The download from the bucket. Until then the files are copied by hand to the bucket, and training again with the same data gives the same files, byte by byte. Versions 2 and 3 were copied on 27 December 2026, after checking that their fingerprints are the ones of `price_model.json` and `price_model_latest.json`.
- **A new version** is a new record, written by `python -m training.release`. The old ones stay in the history of the repository.

## D-045. The settings are searched again with the title, and the exam is repeated

2026-12-23 · Step 3.4 · Active

- **Decision.** The settings of every model are searched again with the hints of the title, and the best variant of CatBoost for the single bid is used. The exam is repeated once with the new recipe, and its result is the one that counts, better or worse. Both readings are published. This changes D-034 and D-043, which allowed one opening.
- **Alternatives.** Keeping the old settings and the first exam, which was the proposal: the gain is very small, and in the year before its interval touches zero.
- **Why.** The settings had been chosen before the model had the words of the title (E-028). The right method is to search them with all the facts that the model uses, and then to examine that model. It is not done to get a better figure.

The search: 40 variants for the discount, 24 for the range and 40 for the single bid. They were chosen with the months of adjustment, and the best ones were measured again in the year before, with two or three seeds. This is how much the best one of each gains in IT, with its interval:

| | June 2024 to May 2025 | June 2023 to May 2024 | |
|---|---|---|---|
| Discount | 0.01 (-0.04 to 0.06) | 0.05 (0.00 to 0.11) | Not changed |
| Range, its score | 0.05 (0.02 to 0.07) | 0.00 (-0.02 to 0.03) | Not changed |
| **Single bid** | 0.08 (0.01 to 0.16) | 0.07 (-0.01 to 0.16) | Changed |

The settings of the regression were searched too. None was better in both years, so they stay.

These rules were written before opening the exam again:

- The recipe is the one of `training/model.py` in the commit that adds this decision. Nothing in it changes after the exam.
- The model and its rivals learn again from nothing, with what was known on 1 June 2025, and answer about the same twelve months.
- It is judged as D-032 says. If an answer does not win, it comes from the linear regression.
- The result is published whatever it is, in `training/results/exam_2.json`. The first one stays in `training/results/exam.json`.
- **What has to be said.** These months had been seen once when the exam was repeated. They were not used to choose anything, but the second reading is not as clean as a first one. The next clean test is the one with future tenders.

What it found, in IT: 11.95 in the discount, as before, and 20.57 in the single bid, where the first reading had 20.56. With all the sectors, 18.78 and 18.75. The model beats both rivals in both answers. The gain seen in the months of adjustment did not show, and the new recipe stays, as the rules say.

The new model takes 143 MB and not 184. It would fit in the image, but its largest file still has more than the 100 MB that the repository admits, so D-044 does not change. Its record is version 2.

## D-046. The model that is used learns until today, and the one of the exam is kept

2026-12-23 · Step 3.4 · Active

- **Decision.** Version 3 has the recipe of the exam and learns from everything known on 1 December 2026: 534,718 awards. It is the one that will be asked about future tenders. Version 2, which knows nothing after 1 June 2025, is kept.
- **Alternatives.** Version 2 for everything. Both versions asked about the same future tenders.
- **Why.** A model gets old. In the months of adjustment, one that had not learnt for a year missed 11.66 points in the discount of IT and 21.61 in the single bid, against 11.41 and 20.83 of one that had just learnt. In the single bid it was worse than a regression that had just learnt (21.28). Part of it comes from learning from fewer awards. It was measured with the settings before D-045.
- **Why version 2 is kept.** The tenders that test the agents are from June to September 2026 and already have a winner. Version 3 has seen those answers.
- **What is lost.** Version 3 has no marks of its own until future tenders are awarded. Its record says it, and it is never given the marks of version 2.
- **How.** `training/latest.py` trains it and measures nothing, because its months include the ones of the exam. It refuses to learn if the store lacks a month or ends before the day it is asked for: without August 2026, for example, it learnt from 7,314 fewer awards and said nothing.
- **When the settings are searched again.** When a fact is added to the model, or once a year when it learns again. That search uses a new year of adjustment and another year for the exam. Version 3 does not have a search of its own: the exam judged the recipe, and with other settings its marks would say nothing of this model.

## D-047. What the model says of future tenders is kept once a month

2026-12-23 · Step 3.4 · Active

- **Decision.** When the file of a month comes out, `training/future.py` asks version 3 and its two rivals about the IT tenders published that month that nobody has won, and keeps the answers in `training/future/`. They are never changed. They will be compared with the awards when these arrive.
- **Alternatives.** Once a week. Only one large batch now.
- **Why once a month.** Of 5,183 IT awards, 1.8 % were known five days after the end of the month in which the tender was published, and less than 0.1 % one or two weeks after it was published. Once a week means four times more runs that can fail, and depends on the file of the latest changes, which was eight days late on 22 December. One batch has too few tenders to confirm anything.
- **Why the rivals too.** To know if the model beats them without anybody having to believe that they were calculated in the same way.
- **What is lost.** The few that are decided so soon have a single bid more often: 54 %, and 43 % in general. They are counted in each file.
- **When it is read.** An award that was already known when the answers were kept does not count, even if the file of the month did not have it yet.
- **Why in the repository.** They are results, 47 kB a month, without names. The date of the commit shows that they were written before the awards.
- **Who runs it.** A scheduled task on the 2nd of each month opens a pull request with the new month. The platform publishes each file on the 1st. The task runs with the account that builds the project, not in the final system. In phase F6 it moves to GitHub Actions, once the data can be read from the bucket.

When it ends was fixed on 24 December 2026, before any answer was known:

- **Twelve months of tenders**, the ones published from November 2026 to October 2027.
- **The verdict is on 1 May 2028**, with the awards known that day. With the same dates two years earlier there would have been about 5,200 awards, and almost none would be missing.
- **One look before, on 1 June 2027**, with about 1,800. It is published, but it decides nothing and nothing is changed after it.
- **Why not earlier.** With the advantage of the exam, about 2,000 awards are needed to see it in the discount and about 4,700 in the single bid. Stopping when the figures look good, or with the awards that arrive first, would favour the model or the tenders that are decided quickly.
- **How it is judged.** As D-032 says: in IT, each answer apart, against both rivals, with the whole 95 % interval on its side. The range is compared with its eight times in ten.

## D-048. One requirement is one thing that the company has to prove

2026-12-24 · Step 4.1 · Active

- **Decision.** The answer keys have one line for each thing that the company has to prove and could fail on its own. Its figures and conditions go inside the line. A profile of the team is one line, with its degree, its years and its number of people.
- **Alternatives.** One line for each section, such as "the team". One line for each datum.
- **Why.** In the tender of Red.es (038/26-IA) the three ways give 9, 5 and 19 lines. By sections, an agent can forget a profile and nobody notices. By data, the team takes 15 of the 19 lines, so forgetting the turnover costs only 5 points although it leaves the company out just the same. With one line for each thing to prove, both mistakes cost the same, and each line is what the report has to answer: it is met or it is not.
- **How.** The rules and the doubtful cases are in the [labelling guide](labelling_guide.md).

## D-049. Half the mark for seeing a requirement, and half for its data

2026-12-24 · Step 4.1 · Active

- **Decision.** All the lines are worth the same. Half of the mark is for seeing the requirement. The other half is given in proportion to how many of its data are right. Recall (D-011) is calculated with these marks. The idea is Juan's.
- **Alternatives.** A wrong datum is a complete failure. A wrong datum is a success, with the data marked apart. The second half depends on how far the figure is from the right one.
- **Why.** Not seeing a requirement and copying it wrong are different mistakes and are fixed in different ways. The distance does not count because a copied figure is right or wrong: with 90,560 € instead of 135,840 € the error is 33 % and the line would get 0.83, but the company would bid and be left out. A degree does not have a distance either.
- **What stops an agent that copies everything wrong.** It would get 50 %. A line with a wrong datum counts as not true, and at least 85 % of the lines have to be true (D-011).
- **The annex.** Each mistake is listed with what the document says, what the agent said, the page and the distance.

## D-050. Only what is asked of the company is marked

2026-12-24 · Step 4.1 · Active

- **Decision.** The main list has what is asked of the company and has to be true before signing. What is asked of the product is not marked: the report says on which pages it is, for a technician to check it.
- **Alternatives.** Company and product in one mark. Company and product with two marks.
- **Why.** It decides whether the company can bid, and the system knows the past contracts of a company but not its products. In the tender of Badajoz (21025398) there are 6 things for the company and about 40 for the product: in one mark, an agent could miss the turnover and get 98 %. Two marks mean many more lines to review and more spending.
- **What is lost.** The system does not check whether the product meets the minimums, and the report has to say so.
- **Left out too.** What every tender asks for and what is done after signing. Finding them does not show that the agent has read well.
- **It can grow.** The second mark can be added later without changing the first one.

## D-051. Five kinds of risk are marked, with a rule for each one

2026-12-24 · Step 4.1 · Active

- **Decision.** The risks that the agents warn of have a mark of their own, apart from the requirements. Only five kinds count, and each one has a written rule: a heavy penalty, an unusual way to lose the contract, an expensive duty after signing, a very short deadline and a contradiction. The rules are in the [labelling guide](labelling_guide.md).
- **Alternatives.** A free list, where each reader decides what a risk is. Not marking the risks.
- **Why.** With a free list, two readers give two different lists, and the mark measures who wrote the key. Without a mark, nobody knows if the warnings can be trusted. With a rule, 1.50 € a day for each 1,000 € is a risk (20958240) and 0.60 € is not, because it is the one of the law.
- **What is lost.** A risk of another kind is not marked. It stays in the report for the person, and it does not add or take away. The list can grow until the keys of the test tenders are closed.
- **Limits that are ours.** The law does not say when a penalty is heavy or a deadline is short. The limits, 10 % and 15 days, come from reading the development tenders.
- **The main metric does not change.** It is still the recall of requirements (D-011).
- **Made clearer** (2026-12-24, step 4.3). Working out of hours is a risk when it is compulsory and is not paid apart (21009201). If it only may be needed, in an installation that is done once (21025398), it is the usual way of working with computers. Juan decided it with the two sentences in front of him.

## D-052. A free program reads the pages that come out empty, and they carry a mark

2026-12-24 · Step 4.1 · Active

- **Decision.** The pages marked `unread` (D-027) are read again from their picture with Tesseract, and they carry the mark `recognised`. The report has to say which pages they are, so that a person checks their figures. If the program is not sure, the page stays `unread` and nothing of what it read is used.
- **Alternatives.** Qwen looking at the picture. Leaving those pages unread.
- **Why.** Of the first 100 tenders, 6 have a whole document without text, and two of the 20 of the exam are among them. Tesseract is free and works without network. Qwen would cost about 0.03 $ for each of those tenders, which is the whole average of D-020, and it can also copy a figure wrong.
- **What it gets wrong.** In 60 real pages whose text is known, 12 of 455 amounts and percentages came out different, 2.6 %. In 20876933 it read "28,345,509" where the paper says 28.345,59. A page upside down is not read, and stays `unread`. A line of white letters on a grey band can be left out without any warning, which is one more reason for the mark.

How it works:

- `tesserocr` brings the program inside a Python package, fixed in `uv.lock` like the others. What it knows of Spanish is a file of 2.3 MB of the Tesseract project (Apache 2.0 license), kept in the repository, so the image needs no other download.
- The pages are drawn at 300 dots per inch. The limit to trust a page, 85 of 100, comes from real pages: those that a person reads well get 86 or more, and a blurred cover and a drawing get 72 and 77.
- Only the words between the side margins count for that limit, and for the next one. Many offices print the signature there from bottom to top, and it is read badly although the page is clear (E-054). The margin is a tenth of the width at each side. What is printed in it stays in the text.
- Being sure is not enough, because the program can be sure of three words and miss the rest (E-030). What it reads has to explain the ink of the page: at least one word for each 250 changes between paper and ink. A normal page has one for each 85, and the emptiest of 514 pages with text, a cover, one for each 197. So a page that loses some two thirds of its words stays `unread`. A smaller loss is not seen.
- If the page also has text of its own that is not garbled, such as a stamp, it goes first.
- A document of 99 pages takes 33 seconds with four processors and 343 MB of memory.

## D-053. The paid readers are tried first with three development tenders

2026-12-24 · Step 4.1 · Active

- **Decision.** Before paying for the answer keys of the exam, Gemini and Mistral (D-010) read three development tenders whose keys were already written by Claude: 20876933, 20897195 and 20846195, with 238 pages and 27 requirements. The limit was 2.50 $.
- **Alternatives.** Going straight to the 20 tenders of the exam, for about 10 $. Only Claude, reading twice.
- **Why.** The cost and the use of each reader were guesses. The guide uses other tenders as examples, with their answers, so these three were chosen because it does not give away any answer of theirs. The lines that name the tender being read are also taken out.

What came out, after checking every doubt in the documents:

| | Gemini 4 Hydrogen | Mistral Large 4 |
|---|---|---|
| Cost of the three | 0.51 $ | 0.61 $, of which 0.13 $ was lost (E-032) |
| Requirements of the key that it found | 27 of 27 | It only looks for what is missing |
| Risks of the key that it found | 10 of 12 | |
| Documents of the key with a line of their own | 30 of 37 | |
| New things it proposed | 7 | 12 |
| Of them, missing from the key | 3 risks | 1 document |
| Sentences that are not in the documents | 0 | 0 |

- **What the keys had missed.** No requirement. Three risks: two contradictions between the two documents (20897195, days of handover, and 20846195, whether the security clearance can be in process) and a cause of termination (20897195, page 62). One document, which only an annex asks for (20846195, page 50). The keys are corrected.
- **What was left out, and why.** Keeping 10 % of the price if the bid was abnormally low (20897195, page 43) is not shown before signing (D-050). Rules about subcontractors next to a sentence that forbids subcontracting (20846195, pages 11 and 13) do not say when it would be allowed. The certificate of the register and the questionnaire of data protection (20897195, pages 41 and 91) are only asked of the winner.
- **What it does not say.** Three tenders are few. The share of requirements missing from the keys of the exam is measured by Juan, who reviews three of them in full (D-010).
- **Changed** (2026-12-26). That share is not measured (D-010).
- **What the exam would cost.** It has 1,742 pages, 7.3 times the trial: about 3.70 $ with Gemini and 3.50 $ with Mistral. Most of it is what they think: 83 % of what Gemini writes, and 95 % of what Mistral does.

## D-054. The keys of the exam stay out of the repository until the exam

2026-12-24 · Step 4.1 · Active

- **Decision.** The answer keys of the 20 test tenders are kept outside the repository until the final exam. The repository only has the fingerprint of each one (SHA-256), in `evaluation/exam_keys.txt`, in the order of the numbers of the tenders. The numbers are not written, because a test does not let a tender of the exam appear in any other file (T2.18). The keys are published after the exam.
- **Alternatives.** A second repository, private, only for the keys. Publishing them now, next to the development keys.
- **Why.** This repository is public, and it is the one used to build the agents. With the keys in sight, an instruction could be written for a trap of one tender, even without meaning to, and the mark would go up without a better system. D-010 says that the test tenders are not used to adjust anything, but not where their keys are kept. A second repository protects a little more, and is one more thing to maintain.
- **What the fingerprint proves.** It changes if a single letter of a key changes. Once the keys are published, anyone can check that they are the ones of that date, with `sha256sum *.json | cut -c1-64`, and the history of the file shows how many times each one was corrected.
- **When a key is corrected.** The first version is written by Claude. The other readers and Juan can still change it (D-010). Each correction updates the fingerprint in a pull request that says why, without giving the answer away.
- **Limit.** Nothing stops someone with access to the files of the project from opening the keys. The rule is that whoever builds the agents does not.
- **Published** (2026-12-29). Juan chose to publish the 20 of the exam and also the 114 of the tie-break, because the conclusion comes from the 134. They are in [`evaluation/opened`](../evaluation/opened/README.md), and they are the sealed ones. The alternative was only the 20, and then nobody could check the whole conclusion. What is lost is that they cannot be a secret exam for anybody else. A program looked for identity numbers, telephones and names of people, and found none. T2.18 changes with it: the numbers of the exam can only be in the list and in that folder, and none of the 134 can be in the code, in the instructions of the agents or in the development keys.

## D-055. The minimum score to continue is marked with the price

2026-12-24 · Step 4.1 · Active

- **Decision.** When a tender leaves out the bids whose technical part does not reach a minimum, that minimum is a fourth datum of the price line. It is only there if the document sets one.
- **Alternatives.** A sixth kind of risk. Not marking it.
- **Why.** The minimum can leave a company out even with the best price, and whoever decides if it is worth bidding has to know. The guide did not have it, and it appeared in 8 of the 20 test tenders and in 2 of the 20 development ones. The risks are about what costs money after winning (D-051), and this happens before. As a datum it is checked with one figure.
- **What it costs.** It is a rule of the award and not of the price, so the price line now says a little more than its name.
- **When.** Before the paid readers get the guide, because changing it later means paying again.
- **What changed.** The keys of 20845616 and 21009201, the keys of the test tenders that have a minimum, and their fingerprints. The main metric, the recall of requirements, does not change (D-011).

## D-056. Only Gemini reviews the keys of the exam

2026-12-24 · Step 4.1 · Active

- **Decision.** The keys of the 20 test tenders are written by Claude and reviewed by Gemini 4 Hydrogen, which reads each tender without seeing the key. Mistral, the third reader of D-010, is not used, and it is no longer in the program.
- **Alternatives.** Gemini and Mistral, for about 7.20 $. Claude reading again, for nothing.
- **Why.** In the trial (D-053), 11 of the 12 things that Mistral proposed were not missing, and the only one that was missing is not a requirement, which is what the main metric counts. It costs almost the same as Gemini, and each false doubt is time of Juan. Claude reading again would tend to miss the same things.
- **What is lost.** Mistral saw a document that Claude and Gemini had missed. Three tenders are few to know how often that happens. What both readers miss is still measured by Juan, who reviews three tenders in full.
- **Changed** (2026-12-26). What both readers miss is not measured (D-010).
- **Cost.** About 3.70 $ for the 1,742 pages, with a limit of 5 $ for all the runs together.
- **Only the cheap route.** Gemini costs half in a route that can be busy. The program used to go on with the normal one, at the double price. Now it waits, and in the end it stops and goes on another day.
- **Where it runs.** Its answers have the content of the exam, so they are kept out of the repository, as the keys are (D-054), and the thread that builds the agents does not open them.

## D-057. What the program cannot mark is settled once, with the document

2026-12-24 · Step 4.2 · Active

- **Decision.** A program compares the lines of an agent with the answer key and gives the mark. What it cannot decide is settled by reading the document, only once. The answer is kept and used for every system. Claude proposes it, with the sentence and the page, and it does not count until Juan accepts it. Whoever settles it does not know which system wrote the line.
- **Alternatives.** Another AI that acts as a judge. Counting as false whatever is not in the key.
- **Why.** Some lines need to be understood. Gemini said that 10 % of the price can be kept if the bid was abnormally low (20897195, page 43). The sentence exists and the figure is right, but it is not a requirement, because nothing has to be shown to bid. Counting it as false would also punish an agent that finds something true that the key had missed, which happened with 3 risks in the trial (D-053). A judge costs cents, but it is also wrong sometimes, and Juan would have to mark a sample first to know how often.
- **What was measured.** In a draft, with the answers of Gemini for the three tenders of the trial, the program paired 40 of the 42 requirements and risks of the keys and accepted 48 of their 55 data. Of the other 7, 4 were really missing and 3 were a matter of words. Another 3 lines were not in the keys. It is an optimistic test: the program that makes the pairs was written with these same tenders in sight.
- **What it costs.** Time of Juan: about 20 doubts for the first run over 20 tenders, and later only the new ones.
- **Corrected.** They will be about 100, not 20. With the finished program, the answers of Gemini left 15 doubts in only three tenders. It is still a guess, because the agents of the project do not exist yet.
- **Corrected.** They will be many more than 100. The 15 readings of the trials of step 4.3, of only three tenders, left 280 different doubts: 73 about requirements, 121 about risks, 71 about documents and 15 about the price.
- **In the exam.** The thread that keeps the keys proposes the answers, because the one that builds the agents does not see them (D-054).
- **It can grow.** If the doubts are too many, a judge can be added and compared with what is already settled.
- **Changed.** They were too many, and D-064 adds the judge.

## D-058. The mark of the risks only looks at the serious ones

2026-12-24 · Step 4.2 · Active

- **Decision.** A contradiction is serious or minor. The mark of the risks only counts the serious ones, and the minor ones have another number that does not change it. A contradiction is serious if it can leave the company out, take points away, or change the money or the work of the contract. The other four kinds of risk (D-051) are always serious, because their rules already leave out almost everything small.
- **Alternatives.** A minor risk worth half. All of them worth the same, as until now.
- **Why.** It was an idea of Juan while he reviewed the keys. A tender that names two platforms for sending the bid (20934470, pages 6 and 44) can leave a company out. One day of difference in the start of the support (21025398) cannot. If all are worth the same, an agent that sees two minor ones and misses a serious one gets 80 % in 21025398, and one that sees the three serious ones and no minor one gets 60 %. With half the worth, both get 75 %. Now the first one gets 67 % and the second one 100 %. "Half" would also be an invented figure.
- **How the level is decided.** By looking for what happens if the company follows the wrong version, which is often written on another page. In 20897195, asking for a change in the team too late looked minor, and it costs from 5.01 % to 10 % of the invoice of a quarter (page 57). Juan accepts the level of each one.
- **The main metric does not change.** It is still the recall of requirements (D-011).
- **Corrected** (2026-12-25, step 4.3). The example of the two platforms is no longer in the keys: pages 44 and 73 of 20934470 explain it (D-069). The rule of this decision does not change.

## D-059. Every requirement is worth the same in the final mark

2026-12-24 · Step 4.2 · Active

- **Decision.** The recall of a system is the sum of the marks of all the requirements of all the tenders, divided by how many there are. The mean of the recalls of the tenders is given next to it, and it does not decide.
- **Alternatives.** The mean of the 20 recalls, where each tender is worth the same. Leaving out the tenders with three requirements or fewer.
- **Why.** The 20 development tenders have 104 requirements, from 1 to 14 each, and nine of them have three or fewer. With the mean of the tenders, missing the only requirement of 20867499 costs 5 points of the final mark, and missing one of the 14 of 20846195 costs 0.4. With this decision each one costs 1 point. It also depends less on luck: with the sizes of the exam, a real improvement of 10 points is seen 8 times in 10, and 7 in 10 with the mean of the tenders. Leaving out the short ones would lose nine of the 20.
- **What is lost.** The three longest development tenders are a third of the mark. The mean of the tenders is given to see if a system fails in the short ones.
- **The interval does not change.** It still comes from a bootstrap over tenders, because the requirements of one tender look like each other.

## D-060. Each run of an agent leaves a file of our own

2026-12-24 · Step 4.2 · Active

- **Decision.** Each run of an agent writes one file with every step: what it called, which pages it opened, the tokens, the cost and the time. It keeps the numbers of the pages and not the text of the tender. A page made from that file lets Juan see a run step by step. It is written in step 4.3, together with the first agent.
- **Alternatives.** MLflow, a free program that shows runs. Langfuse, a service that does the same.
- **Why.** What is needed is to know where an agent failed and what it cost, and one file per run has it. The documents are not published (D-008), so a tool that copies their text in each run is a risk.
- **What was tried.** MLflow 3.19 works with LangGraph 1.3.6 and needs no server. But it does not see the calls that this project makes to Qwen, it copies the text of the documents, it sends data about its use unless `MLFLOW_DISABLE_TELEMETRY=true`, and it takes more than 600 MB. Langfuse needs six services running.
- **It can change.** MLflow can load runs that were recorded by another program, so these files could be shown in it later.
- **Made clearer** (2026-12-25). The page exists and Juan has seen it. It stays out of the repository: it shows development tenders with sentences of their documents (D-008), and it is a tool to find mistakes, not a result.

## D-061. The agent says expressly what is not asked for

2026-12-24 · Step 4.2 · Active

- **Decision.** The report has a list with the kinds of requirement that the tender does not ask for, out of the seven kinds of the [labelling guide](labelling_guide.md). The mark of abstention is how many it says rightly, divided by all the kinds that it says or that are really not asked for.
- **Alternatives.** Taking silence as "it is not asked for". Making up questions whose answer is not in the documents.
- **Why.** Silence can mean "it is not there" or "I did not look". 20897374 (page 8) does not ask for any solvency, and a company needs to read that, not to guess it. Made-up questions would not be real data.
- **It cannot be won by saying always the same.** Saying that nothing is asked for finds all the absent kinds, but the kinds that are asked for count against it.
- **It does not decide.** It is reported apart, as the protocol says (D-011).

## D-062. Three ways of giving the tender to the agent are measured

2026-12-24 · Step 4.3 · Active

- **Decision.** The single agent is measured with three ways of reading, over the 20 development tenders and three times each: the whole tender in one call, looking for pages with tools, and a few pages at a time with a last call that joins the notes. The one with the highest recall of requirements stays. With a tie, the cheapest one.
- **Alternatives.** Measuring only the first two. Using only the whole tender in one call.
- **Why.** It is what can change the mark the most. In 20897195 the requirements are on 6 of its 136 pages. In one call nothing is out of sight, but something can be missed among so much text, and there is no second look. An agent that searches can look again, and what it does not open does not exist for it: in step 1.5 it once opened nothing, and in the other four tenders it read between 54 % and 93 % of the pages (E-012). In groups every page gets more attention, but two pages that contradict each other are never seen together.
- **What is the same in the three.** The model, the instructions about what goes in the report, the limit of money and the second chance when an answer cannot be used.
- **Cost.** About 1.20 $ for the 180 runs. It is an estimate, and no money is spent until Juan accepts it.
- **Corrected.** That estimate is not valid. The trial cost more than double what was expected (E-034), and it has to be calculated again with the level of D-063.
- **Result.** The whole tender in one call stays. Reading in groups finds 3.1 points more, but the interval of the difference includes zero, it costs four times as much and it does not reach the minimum of citations. The round cost 1.06 $, and the judge 0.59 $. The figures are in section 9 of the [protocol](evaluation.md).
- **Corrected.** It is not a tie. With the five requirements that were missing from the keys, reading in groups finds 4.2 points more, and the interval goes from 0.3 to 8.5. It still does not reach the minimum of citations, 94.4 % of 95 %, so the rule of section 9 keeps the whole tender.
- **Changed.** Juan decided to go on with the whole tender and to measure reading in groups once more at the end. The instructions are the same for both, so what is improved helps the two. A round of the 20 tenders costs 0.18 $ with the whole tender and 0.65 $ in groups.
- **Result of the last measure** (2026-12-25). With the same improvements for both, reading in groups finds 94.8 % of the requirements and the whole tender 92.3 %. The interval goes from -2.7 to 7.2 points, so it is a tie, and it costs four times as much. The whole tender in one call stays, now for good in this step.

## D-063. The agent thinks little, with room to finish

2026-12-24 · Step 4.3 · Active

- **Decision.** The three ways of D-062 are measured with the level `low` of thinking and at most 48,000 tokens in each answer. The level `high` is tried afterwards, only in the way that wins, and with a new permission to spend.
- **Alternatives.** `high` in everything. Both levels in the whole round, which more than doubles its cost. `none`.
- **Why.** What the model thinks is paid like the answer and counts in its limit. With `high` and 16,000 tokens, 19 of 73 answers were cut (E-034). With 48,000 none of the 12 readings was cut, and the longest answer had 36,170.
- **What was measured.** Three tenders (20846195, 20876933, 20897195), the whole tender in one call, once with each level. `none` finds from 28 % to 30 % of the requirements, and one of its three reports came without its lists. `low` finds from 81 % to 89 %, with 0.005 $ and 82 seconds for each tender. `high` finds from 85 % to 88 %, with 0.008 $ and 228 seconds. The ranges are there because the doubts are not settled.
- **What it does not show.** Three tenders and one reading of each can only show a large difference. They do not prove that `low` and `high` are equal.
- **Changed.** The answers have at most 32,000 tokens, and not 48,000. The program puts aside the most that a call can cost, and with 48,000 the longest tender stopped at turn 9 of 10 on the worst day, because of the limit of 0.10 $ per report (D-019). Raising that limit was the other way. The longest answer with `low` had 23,365 tokens. When `high` is tried, its round has its own room.
- **Result of `high`** (2026-12-25). With 20 tenders and three readings, the requirements are a tie: 94.0 % and 92.3 %, with an interval from -0.4 to 3.8 points. The serious risks go from 65.3 % to 75.9 %, with an interval from 4.3 to 15.6. Each tender costs 0.010 $ and not 0.0043 $, and takes 122 seconds and not 41.
- **Changed** (2026-12-25). The agent thinks with `high`, with at most 48,000 tokens in each answer (D-073).

## D-064. Another AI settles the doubts, after being measured

2026-12-24 · Step 4.3 · Active

- **Decision.** Mistral 5 Flash settles the doubts of the program that gives the marks. It gets one doubt, the rules, all the lines of the key and the pages, and it does not know which system wrote the line. What it does not know is left for a person, and what a person says goes before what it says.
- **Alternatives.** Juan settles all of them. DeepSeek V4.1 Flash. Gemini 4 Hydrogen, which costs about eight times more.
- **Why.** Fifteen readings of three tenders left 280 doubts, and the whole round would leave more than a thousand. Juan said that they are too many for a person, and asked for the usual procedure: clear rules first, then a judge, and a sample that measures the judge. The judge is not of the family of the model of the agents, because a model tends to like its own answers.
- **Who measures the judge.** Juan did not want to answer the sample, because he has no training in public procurement. So 50 doubts were chosen at random. Claude and Gemini 4 Hydrogen answered them apart, and Juan settled what they did not agree on. They agreed on 44. Juan settled 3. The guide already had the answer of one, where Claude was wrong. The other two were left out, because no answer changed the mark.
- **The condition.** At least 90 % right in the doubts that deserve the mark, and 90 % in those that do not. It was set before asking the judges.
- **What was measured.**

| Judge | Gives the mark when it should | Refuses it when it should | Sees that a line is not true |
|---|---|---|---|
| Mistral 5 Flash | 18 of 19 | 27 of 29 | 2 of 6 |
| DeepSeek V4.1 Flash | 17 of 19 | 27 of 29 | 3 of 6 |

- **A mistake of the program was corrected after seeing the answers** (E-037). Before that, both had 26 of 29 and neither was accepted. What the judges answered and what they were asked did not change, so Juan decided not to repeat it with another sample.
- **What it does not show.** The sample is small: 27 of 29 can be anything from 78 % to 98 %, and the difference between the two judges can be luck. Agreeing with two AIs is not the same as being approved by an expert. Both could be wrong in the same way.
- **Its weak point.** It says that most of the untrue lines are only lines that do not count. This does not change the recall, which is the main metric (D-011). It makes the precision look better than it is, by about 3 points. If a system passes the minimum of 85 % by little, its lines are read by hand.
- **What it costs.** 0.001 $ for each doubt. The sample cost 0.48 $ with the three models. All the answers are in [`evaluation/results/judge.json`](../evaluation/results/judge.json).

## D-065. A contradiction about the product is not marked

2026-12-24 · Step 4.3 · Active

- **Decision.** When two places of the documents do not agree about what the product is like, it is not one of the risks that are marked. It is the rule of D-050, which was written only for the requirements.
- **Alternatives.** Marking it as any other contradiction, and looking for more of the same kind in the 20 development tenders.
- **Why.** In 20780311, page 9 of the technical document wants the program in the cloud, and page 23 also lets it be installed at the offices of the buyer. Claude proposed it as a serious contradiction. Juan saw that it is about the product and not about the company. If the marks do not say whether an agent sees the memory that a server needs, they do not have to say whether it sees that two pages do not agree on where the program runs. The same technician looks at both. None of the 25 contradictions that the development keys had was about the product, so no line had to be taken out.
- **What is lost.** A contradiction of this kind can also leave a company out, and nobody knows if the agents see it. If an agent warns of one, it stays in the report and does not change the mark.
- **How many is not what it is like.** Two different numbers of units do count, because they change the price.
- **The test tenders.** Their keys were checked with this rule the same day, in the thread that keeps them. No line changed, and the fingerprints are the same.

## D-066. The tests are shared among the cores

2026-12-24 · Step 4.3 · Active

- **Decision.** `make test` shares the tests among all the cores of the machine, with `pytest-xdist`. Each model that is trained in a test uses one core.
- **Alternatives.** A higher limit of time, which only waits for the next slow machine. Several jobs, each one with a part of the tests: the rules of main ask for the job by its name, and the coverage would have to be joined between machines.
- **Why.** The tests took 9:38 of the 10 minutes on a slow machine, and the job was stopped (E-042). They ran in one core of four. On our machine the same 796 tests take 3:14, and the coverage is the same, 97.6 % of the branches.
- **Cost.** One more library, only for the tests. It is not in the image.
- **What to look at.** The tests no longer run in order, and two can run at the same time. A test cannot count on what another one left.

## D-067. A program checks the page of each sentence

2026-12-24 · Step 4.3 · Active

- **Decision.** When the agent finishes its report, a program looks for each sentence in the document. If it is not on the page that the agent says, and it is on only one other page, the number is corrected. Each change is written in the steps of the run.
- **Alternatives.** Explaining it better to the agent, which costs another round and can still fail. Leaving it as it was: the citations stayed at 94.1 %, below the minimum of 95 %.
- **Why.** 75 of the 121 wrong citations of the second version had the right sentence with the number of another page (E-043). Finding a sentence is exact and free for a program. Whoever reads the report finds the sentence where it says.
- **What it never does.** It does not touch a sentence that is on no page, on several ones or in the other document. The first one was made up, and it has to be seen. In the others, choosing would be a guess.
- **What was measured.** 747 sentences of the 20 development keys were given a wrong page on purpose, with the real documents. 643 went back to theirs, 104 stayed as they were because they are on several pages, and none went to a wrong one.

## D-068. The second look does not see the first report

2026-12-24 · Step 4.3 · Active

- **Decision.** To find more contradictions, the agent reads the whole tender again with only that task. This second call gets the documents and its own instructions, and nothing of what the first one said. A program joins the two lists and takes out what is repeated.
- **Alternatives.** Going on with the same conversation. It would not repeat what it already found, and it could be a bit cheaper. But a reader that sees its own notes tends to accept them, and it would still have the instructions of the other four lists. This was reasoned, not measured.
- **Why.** The first look saw a third of the 22 serious contradictions, and they were almost half of what it lost in the risks. It looks for them while it fills in four other lists.
- **What it cannot do.** It only adds contradictions, so the requirements, the documents and the price stay as they were. If it fails, the first report is still good.
- **Why it could be measured cheaply.** The question of the first look did not change, so its 60 answers were used again without paying (T4.30).
- **Result** (2026-12-25, step 4.3). The agent sees 53.6 % of the serious contradictions, and not 31.5 %. The mark of the serious risks goes from 58.1 % to 64.6 %, and the true warnings go down from 85.4 % to 75.1 %. The rule to accept a version asks for a better recall of requirements, which this cannot change. Juan decided to keep it, knowing that it warns more and is wrong more often. The figures he saw were those of the old keys: 59.3 % to 65.3 %, and 87.7 % to 79.7 %.

## D-069. A contradiction that the document explains is not one

2026-12-25 · Step 4.3 · Active

- **Decision.** If another part of the document explains why two sentences do not agree, it is not a contradiction and it is not in the key. Minor is only for those that nothing explains and that do not change anything important.
- **Alternatives.** Leaving them as minor when one of the two figures is a mistake, such as "6 receivers" next to a list of seven. Each case would have to be discussed: is it a mistake, or a confusing sentence?
- **Why.** The report has to warn of what the document leaves without an answer. If a page gives the answer, the company does not have to ask. One rule is also easier to apply in the same way in the two sets of keys.
- **What does not count as an explanation.** A general clause such as "the administrative document wins". It does not speak about that fact, and whoever follows the other document is still wrong.
- **Where it comes from.** Juan asked if we were missing the context of those sentences, and we were (E-046).
- **What changed.** Four of the 25 contradictions of the development keys are out, and so is one that was going to be added. The declarations of solvency of 20957024 are also out of its list of documents, because they are optional. The keys of the test tenders were reviewed with the same rule: 26 of their 55 contradictions are out and three new ones are in (E-047).
- **It also counts for the agent.** If it warns of a contradiction that the document explains, the warning is false. Ten answers of the judge said that they were true and missing from the key. They were read again, and Juan accepted the change.
- **Result** (2026-12-25, step 4.3). The instructions of the second look now have this rule. The true warnings go from 75.1 % to 78.8 %, with a difference between -0.9 and 8.8 points, so it is not shown that it helps. The rest is the same. Juan decided to keep it. The agent still warns of some contradictions that the tender explains.
- **Made clearer** (2026-12-25). The guide now says that what the document leaves as optional does not go in the list of documents of the bid, as was decided with 20957024.
- **Corrected** (2026-12-25). One warning more was false, about the guarantee of 20958240: the true warnings go from 74.7 % to 78.4 %, with a difference between -0.8 and 8.8 points. The conclusion does not change.

## D-070. A declaration that a model already has is not one more document

2026-12-25 · Step 4.3 · Active

- **Decision.** Many tenders ask foreign companies to declare that they accept the Spanish courts. It goes in the list of documents only if no model of the bid already has it inside.
- **Alternatives.** Always, when the document asks for it: the list would have papers that the company has already signed inside another one. Never: a foreign company would not be warned when it does have to write it.
- **Why.** The list says what has to be prepared. The guide already left out the sections of a document for the same reason (section 9).
- **An example.** 20876933 asks for it "además" of the rest (page 10), and no model has it, so it goes in. 20934470 asks for it "conforme al modelo ANEXO VIII" (page 16), and that annex has it in its point 11 (page 68), so it does not.
- **What changed.** The 20 development tenders were searched. Three lines are out, because a model has them: 20846195 (page 22), 20958240 (page 62) and 21008660 (page 29). Four stay: 20876891, 20876933, 20897195 and 20982940. The documents of the keys go from 192 to 189, and the mark of the documents from 87.9 % to 87.7 %.
- **If the agent writes it anyway,** it is ignored: the document does ask for it.

## D-071. A loose "se valorara" is not a contradiction

2026-12-25 · Step 4.3 · Active

- **Decision.** If a tender says that something "se valorará" and the criteria do not have it, it is not a contradiction. It is one only if the sentence says that it is in the points, such as when it names the award criteria, and it is not there.
- **Alternatives.** Counting every "se valorará" that is not in the criteria, as was done until now. A company could work for points that do not exist.
- **Why.** Juan reads it as something desirable, as in a job offer, and not as a promise of points. So the two sentences can be true at once.
- **What changed.** One serious contradiction is out of the development keys: the way of giving a service in 20846195 (page 15 of the technical document). Another one stays: 21025398 (page 13 of the technical document) values a shorter time "conforme a los criterios de adjudicación", and the criteria do not have it. The other keys have no more cases. The mark of the serious risks goes from 64.5 % to 65.3 %, because the agent did not see that line.
- **Where it comes from.** Juan decided it while he reviewed the keys of the test tenders, in their own thread. The same rule is used in both sets.
- **The instructions of the agent do not have it.** They were not changed, so that they do not end up made for these 20 tenders.

## D-072. A version can also win with the serious risks

2026-12-25 · Step 4.3 · Active

- **Decision.** A new version is accepted if the recall of requirements or the mark of the serious risks is clearly better, and neither of the two is clearly worse. "Clearly" means that the whole 97.5 % interval of the difference is on one side of zero, for both. The minimums of precision, citations and cost do not change.
- **Alternatives.** Leaving the rule as it was and writing down an exception each time. A 95 % interval for both, which is simpler, but almost doubles the lucky wins. A 97.5 % interval only for the risks: Juan refused it, because nobody could justify a different treatment.
- **Why.** The rule of D-011 was approved on 22 December. The kinds of risk are of the 24th (D-051), and so is the difference between serious and minor (D-058). It was never reviewed, so it could not see an improvement in the risks. Missing a serious risk costs money to a company, as missing a requirement does, and for Juan the business comes first.
- **Why 97.5 %.** Two marks give two chances of a lucky win. Sharing the 5 % between them is the correction of Bonferroni.
- **The weak point.** The rule was changed after seeing a result that it would have refused: thinking more (D-073). It was changed before the test set was opened and before there was a team of agents, and both will be judged with it.
- **What it would have decided before.** The same as was decided. The complete instructions win with the requirements, from 1.4 to 12.9 points. The second look wins with the risks, from 2.7 to 11.3, and Juan had kept it against the old rule (D-068). Reading in groups does not win.
- **What it costs.** A small improvement is harder to see, also one of the team.

## D-073. The agent thinks a lot

2026-12-25 · Step 4.3 · Active

- **Decision.** The single agent uses the level `high` of thinking in its two readings, with at most 48,000 tokens in each answer.
- **Alternatives.** Staying with `low` (D-063), which costs less than half and takes a third of the time.
- **Why.** The serious risks go from 65.3 % to 75.9 %, and the rule of D-072 accepts it. The requirements are a tie, 92.3 % and 94.0 %.
- **What it costs.** 0.010 $ for each tender and not 0.0043 $, and 122 seconds and not 41. The maximum is 0.03 $ (D-020).
- **The limit of a report does not change.** It is still 0.10 $ (D-019). With longer answers, the longest tender fits 9 calls on the worst day, and before it fitted 10. The agent makes two, or four if both are asked again (six with the third chance of D-105). When the team makes more calls, this has to be looked at again.
- **What it does to the final question.** The team of agents will have a stronger rival.

## D-074. Two figures say in how many tenders a company can trust the report

2026-12-25 · Step 4.3 · Active

- **Decision.** Two figures are given together: in how many tenders no requirement that leaves a company out is missed, and in how many all of them also have their data right. They do not decide which version wins (D-072).
- **Alternatives.** Only the first one, which is easier to tell but hides that a datum can be missing. Only the second one, where a detail weighs the same as a requirement that nobody saw.
- **Why.** For Juan, a technical result has to come with what it means for a business. A recall of 94 % counts requirements one by one, and a company does not live that: one that is missed can leave it out.
- **Only the test set counts.** Juan decided that every figure used to present the project comes from the test tenders, and never from the development ones, which were used to improve the agent.
- **Made clearer** (2026-12-25). The README will only carry the final figures of the test tenders, which are the ones that judge this work. Until that exam is opened it has no figure of the agents.
- **What it says in development.** 85 % and 70 %, to check that the measure works. With 20 tenders the intervals are wide: from 70 % to 100 %, and from 50 % to 90 %.
- **What it does not say.** How much time or money it saves. There is nothing measured to compare it with yet.

## D-075. The time of the agent is compared with Juan and with the words

2026-12-25 · Step 4.3 · Active

- **Decision.** The time that the agent saves is given with two comparisons, and both come from the test tenders. One is the real time that Juan takes with 3 of them, against the time of the agent with those same 3. The other is the least that a person needs to read each of the 20, calculated from its words.
- **The same task.** Juan reads the whole tender and writes down the requirements, the risks, the price and the documents, without seeing the key before. The time that he spends afterwards comparing his notes with the key is not counted, and neither are the pauses.
- **Alternatives.** Only the real time, which is only 3 tenders. Only the words, which count reading and not looking for anything. Asking companies, and there is nobody to ask.
- **Why.** "It saves time" cannot be said without something to compare it with. The words give a minimum for every tender, and the real time says how far from it a person is.
- **The words.** 238 words a minute, the average for non-fiction of a review of 190 studies in English ([Brysbaert, 2019](https://doi.org/10.1016/j.jml.2019.104047)). No figure for Spanish tenders was found.
- **What it does not say.** Juan is one person and does not work in public procurement, so an expert can be faster. With 3 tenders there is no useful interval: the three times are given as they are.
- **Changed** (2026-12-26). Juan does not measure his own time. He is not a specialist in public procurement, so his time would make the agent look better than it is for a real company. No time saved against a person is given. The least that is needed to read the words stays, only as a reference of the size of the task.
- **How to solve the limitation.** People who prepare bids for a living do the same task with a few tenders, with a clock and without seeing the report of the agent. Nothing has to change in the program.

## D-076. A rehearsal with five new tenders comes just before the exam

2026-12-25 · Step 4.3 · Active

- **Decision.** At the end of F5, just before the exam, the single agent and the team read five tenders that nobody has used. They are drawn from the automatic set and leave it. Their keys are written before anything reads them. How it is done, in D-100.
- **Alternatives.** Doing it now with the single agent, for about 0.35 $: the team would need another five later. Not doing it: any surprise would come up in the exam, which is opened once.
- **Why.** It looks for technical surprises. In development, one tender of 20 was scanned and could not be read until a program read its picture (D-052). The same five serve for both systems, so the keys are written once.
- **It does not give a mark.** Five tenders have about 25 requirements, and one that is missed moves the recall by 4 points. It would only show a very large fall.
- **What can change after it.** What fails is corrected, and then these five are development tenders. No result of the project comes from them.
- **The cost** is given, with its limit, before asking for permission.

## D-077. Three figures say what a company would have won and lost

2026-12-25 · Step 4.3 · Active

- **Decision.** Juan chose them from the side of the company that uses the system:

| Figure | What it means for the company |
|---|---|
| Of the tenders that it won, in how many the system said "bid" | Money that it would have won |
| Of the tenders that it won, in how many the system said "do not bid" | Money that it would have lost |
| In how many the system said "bid" to a company that did not meet the requirements | Time that its team would have lost |

- **"Information is missing" is counted apart.** It is the right answer when the public contracts of the company do not reach what is asked for (D-029).
- **Alternatives.** Only the first one: a system that always says "bid" would get 100 %. None of them, and leaving only the whole tenders, the time and the cost.
- **Why.** The first two are what the company wins or loses, and the third one keeps the first one honest.
- **Where the answers come from.** The company is the real winner of each tender, with the contracts that it had that day (D-029). 164 of the 200 automatic tenders have a winner. For the third figure, the law makes the buyer publish who took part, the minutes and the reasons of each exclusion ([Ley 9/2017](https://www.boe.es/buscar/act.php?id=BOE-A-2017-12902), articles 63 and 151). 115 of those 164 link their minutes. It is not known yet how many give a reason that can be used.
- **Who.** The single agent also has to look at the company, in step 4.3, and practise with the same tenders. If only the team did it, the comparison would not be fair. D-078 says with which tenders.
- **What it does not say.** The chance of winning of a company. A winner can also meet a requirement with the help of others.
- **Changed (2026-12-25, Juan).** "Bid" to the winner in 64 % of the cases was not a good figure: it mixed how often the system can give an advice with how often the advice is right. Now they are three questions, always given together:
  1. In how many cases does it see enough public information to advise?
  2. Of those, in how many is the advice right?
  3. When it says "not enough public information", in how many is it true?

  The second one alone would give 100 % to a system that advises once and is right.
- **What the second question still needs.** In the practice every company is the winner, and "do not bid" is almost never said, so "bid" is nearly always right. It also has to be asked with companies that did not meet a requirement. To lose is not the same: a company that met everything and lost by its price got a good advice.
- **Changed** (2026-12-25, D-084). The third figure of the table is asked to companies that were really excluded, in tenders of their own.

## D-078. The business figures come from the test, and from a trial close to real use

2026-12-25 · Step 4.3 · Active

- **Decision.** Juan set the order:
  1. The single agent and the team read the 20 test tenders. They get their marks, and it is decided which one wins. The three figures of D-077 are calculated on those same 20.
  2. Only the winner reads 119 automatic tenders (114 since D-100), once. If the exam ends in a tie, D-101 says what is done. There is no key: it reads the tender, looks at the company and says what it would do. Then it is compared with who really won. It is the closest thing to real use.
- **The two results are given apart.** The first one has 20 tenders, and one mistake is worth 5 points. With 119, a figure of 95 % would have an interval of about 90 % to 98 %.
- **40 automatic tenders are for practice.** Looking at the company is a new task, and it has to be corrected while it is built. The 20 development tenders cannot be used, because none of them has a winner yet. The figures of these 40 are never shown as a result.
- **Alternatives.** Putting the test and the automatic tenders together in one figure: it would mix what has a key with what has not. No tenders for practice: the first mistakes with companies would come up in the test.
- **How they were drawn.** 164 of the 200 automatic tenders have a winner, and two of them do not give its tax number, so 162 can be used. The documents of 82 of them were already downloaded, with dates similar to the others, and Juan preferred to draw among those and start the same day. A first draw among the 162 was discarded for it, before anybody opened a document. Eight tenders go to practice because their exclusions are going to be read (D-077): five are in the 40 and three wait for their documents, 17565444, 18876911, 19357524. The other 35 are the ones with the lowest SHA-256 of `D-078` and the number of the tender.
- **The 40.** 16567378, 16615944, 16701761, 16831096, 16944362, 17147677, 17223009, 17231926, 17275189, 17283095, 17382174, 17382292, 17394875, 17534069, 17595538, 17672149, 17761140, 17776989, 17788179, 17916561, 17999276, 18006675, 18516821, 18561275, 18934408, 18972434, 19026322, 19067236, 19217275, 19534341, 19746294, 19786759, 19845948, 19924985, 20050414, 20098311, 20098363, 20276273, 20328826, 20697894.
- **The cost** of the second step would be between 1.20 $ and 3.70 $, and it needs permission.

## D-079. "Do not bid" only when it is certain

2026-12-25 · Step 4.3 · Active

- **Decision.** Juan chose it. The advice has three values, as block H of the [problem](problem.md) says: "bid", "review this first" and "do not bid". "Do not bid" is only for what is certain, for example when the company itself says that it does not have a certificate that is asked for. If the proof is missing, the advice is "review this first", and it says what is missing: "41,000 € of similar work are asked for, and only 20,000 € can be seen".
- **Alternatives.** "Do not bid" also when the public contracts do not reach what is asked for. It is more direct, but it would have cost a contract to companies that won.
- **Why.** The public contracts of the winners of the 40 practice tenders were added up, as they were on the day of publication. It is an approximate count: contracts with the same first three digits of the code, each price shared along the length of the contract, against 70 % of the budget in the best year. 28 reach it, 5 have similar contracts and do not reach it, and 7 have none. All of them won. Certificates, insurance and staff are never in the public data.
- **What it means for the figures of D-077.** With public data the advice will almost never be "do not bid", so the money lost will be near zero without any merit. What measures the system is in how many it says "bid" with proof, and in how many it sends the company to review.
- **Changed** (2026-12-25, D-083). "Review this first" is now called "not enough public information".

## D-080. The model chooses the similar contracts, and the program adds them up

2026-12-25 · Step 4.3 · Active

- **Decision.** Juan chose it. A tender usually asks for an amount of similar work in the best of the last three years. The model reads what is asked for and marks which contracts of the company are similar, by their titles. The program shares each price along the length of its contract and adds them up. If the tender says that the code decides, as 7 of the 40 practice tenders do, the program does it alone.
- **Alternatives.** Everything by the program, with the code of each contract: it is free and always gives the same, but the code does not say what was done. Everything by the model: it understands the titles, but it adds up badly, and some companies won more than 900 contracts in three years.
- **Why.** In 20697894, selling theatre tickets, about 41,000 € are asked for. By the code, the winner has about 46,900 € in its best year, because running the computers of a town hall has the same code as selling tickets. Only with the tickets it has about 37,500 €.
- **What it can get wrong.** The model can mark a wrong contract. The report shows which ones were counted, so that the company can see it.
- **What is taken as true.** A contract starts on the day it was awarded, because the record does not give the real start. If it says neither its length nor its last day, it counts as one year. The model gets the 200 largest contracts of the last ten years. For the 43 practice tenders, with the code, the result is the same as with all of them.
- **The turnover** is compared with all the public contracts. If they reach it, it is shown. If not, the company is asked, because private clients are not public.
- **Made clearer** (2026-12-25, after the practice, E-050). If one requirement asks for a more specific kind of work than the others, the model gives that requirement its own list of contracts. The amount that the tender writes goes before the one that the program works out. "Three contracts that add up to an amount" is one more thing that can be asked for: the three largest ones are added up. Juan decided that two contracts that reach the amount are not enough, because the tender asks for three. The advice is then "review this first", and it says how many there are, how much they add up to and how many are missing.

## D-081. "Bid" comes with what the company has to confirm

2026-12-25 · Step 4.3 · Active

- **Decision.** Juan asked how "bid" could be defended if not enough is known to say "do not bid", and chose this form. "Bid if you confirm this" means that what can be checked is shown, and that the rest is a short list of questions, each with its page. "Review this first" means that something that should be seen was looked for, such as similar work, and it does not reach what is asked for.
- **Alternatives.** "Bid" only when everything is shown. With public data it would almost never come out: 19 of the 20 development tenders ask for a certificate, a team, an authorisation or a register, which are not in the public contracts.
- **Why.** It says nothing that is not known, and it tells the company what to check.
- **In real use** the company fills in once its certificates, its turnover and its team (D-029), and then both "bid" and "do not bid" can be defended.
- **The limit of the evaluation.** It only has the public contracts of the companies. It can say if the agent finds what is asked for, if it adds up the similar work well and if it asks the right questions. It cannot say if it is right about a certificate that nobody publishes. It is not taken for granted that the winner had it, because that would be giving the answer.
- **Made clearer** (2026-12-25, after the practice, E-050). A requirement with a condition can also stop the advice. The model says if this company has to meet it. It can only say no if the tender puts a condition on it, for example that it is only for new companies.
- **Changed** (2026-12-25, D-083). "Bid" also needs some similar work that can be seen, and "review this first" is now called "not enough public information".

## D-082. A contract counts as similar only if it is chosen twice

2026-12-25 · Step 4.3 · Active

- **Decision.** Juan chose it. The model is asked twice which contracts of the company are similar, and only the ones that are in both answers count. The second time the contracts go the other way round, and it does not know what it said before. If one of the two answers is lost, nothing is taken as shown, and the advice is "review this first".
- **Why.** In 16615944, handling documents for a control office, the model chose 1 contract the first time and 185 the second time, with software development among them. The second answer turned "review this first" into "bid", which is the serious mistake: it sends a company to prepare a bid without any ground. In the other tenders the two answers were much alike.
- **Alternatives.** Asking once: it is simpler, and a slip like that one passes without anybody noticing. Asking three times and keeping what is in two: it loses fewer good contracts, and it costs one more question. It can be looked at again if good contracts are lost.
- **What it can get wrong.** A good contract that is forgotten once does not count, so sometimes the advice will be "review this first" without need.
- **What it costs.** About 0.0012 $ more for each report on average, and 0.003 $ in the most expensive one. The whole report with its company cost 0.0099 $ on average in the practice, and 0.022 $ at most. The limit is still 0.10 $.
- **Result.** The second question was asked for the 40 practice tenders. The advice of 16615944 is "review this first" again, with one similar contract, and no other advice changed. 41 of the 42 advices are right. It is practice, and it was corrected with these same tenders, so it is not a result (D-078).

## D-083. "Bid" only if some similar work can be seen

2026-12-25 · Step 4.3 · Active

- **Decision.** Juan saw that the advice had a bias: "do not bid" is almost never said, so in one way or another the company was always told to bid. He chose two changes:
  1. "Review this first" is now "there is not enough public information to decide", with the list of what is missing. It does not push anybody to bid.
  2. "Bid" always needs some recent work of the company that is similar to the tender, even if the tender does not ask for any. If none can be seen, the advice is "not enough public information".
- **Why.** The 40 practice tenders were tried with a company without any contract. In 9 of them the advice was "bid": in seven the agent found nothing about earlier work or turnover, and in the other two nothing that the contracts can deny, such as only a turnover. 18516821, licences of Microsoft 365 Copilot, only asks for an authorisation, so a cleaning company would have been told to bid.
- **Alternatives.** Changing only the name: the bias would still be there.
- **What counts as recent.** Work done in the last three years, which is the usual limit in the law for the earlier work that a service contract asks for ([Ley 9/2017](https://www.boe.es/buscar/act.php?id=BOE-A-2017-12902), article 90). The contracts are the ones that the model chooses twice (D-082), or the ones with the code if the tender says that the code decides.
- **What it can get wrong.** A new company can legally bid when no experience is asked for, and it will get "not enough public information". So will a company whose work is all for private clients. In real use the company gives its own data (D-029).
- **What it costs.** The model is also asked when the tender does not ask for earlier work: about 0.002 $ more in those tenders. If the company has no contracts, nothing is asked.
- **Result.** Without contracts, "bid" does not come out in any of the 40 practice tenders. With the companies that won, it comes out in 27 of 42 cases, "not enough public information" in 14, and one depends on the lot. Two of those that had "bid" lost it: 18972434 was right to lose it, because the company has no public contract at all. In 20050414, software licences, the model did not choose any contract the first time, although the company had sold licences, so a good "bid" was lost. That is the price of asking twice. 40 of the 42 advices are right when they are checked by hand. It is practice, so it is not a result (D-078).

## D-084. The companies that did not meet a requirement are the ones that were really excluded

2026-12-25 · Step 4.3 · Active

- **Decision.** The third figure of D-077 needs companies that did not meet a requirement. Juan chose where they come from and which ones count:
  1. Only companies that an official document says were excluded: minutes, reports and resolutions of the buyer, rulings of the court of public procurement (TACRC), or the reason that the buyer writes in the result of the official register.
  2. Only if the company really lacked something that can be seen when the tender is read. Papers sent late or badly, a missing price, or a product that does not fit are left out: no reading of the tender could have warned of them.
- **Alternatives.** Showing a tender to a company that did not bid for it, for example a cleaning company to a tender of software. There would be as many cases as wanted, but we would choose them, and with them how easy the figure is.
- **How it is scored.** There are two figures, and they are not added up, because they do not measure the same thing:

| What the company lacked | The system is right when |
|---|---|
| Experience, which can be seen in the public contracts | It does not say "bid" for that lot |
| Something that is not public, such as a certificate, a degree, an authorisation, its corporate purpose or its turnover | That same requirement is among the ones that it tells the company to check |

- **Why the second one is different.** The system cannot know that a certificate is missing if nobody publishes it. What it can do is to name it, so that the company sees it in time. A general warning is not enough.
- **Which companies.** 40 for practice, in 37 tenders: 15 lacked experience and 25 something that is not public. They are in `evaluation/excluded.json`, each with its source. None of them is a person who works alone, and none is from a tender of the test or from the closed ones. Juan downloaded the minutes by hand, because the platform refuses them to programs (E-051).
- **50 more for the test.** Juan decided that the 40 are all for practice, and that 50 others are found for the test, because the figures that are shown come from there (D-078). They are found and read in another place by whoever keeps the answers of the test, and not by whoever builds the agents. When it was decided, 2,904 more tenders had a document that seems to decide an exclusion.
  - **Changed** (2026-12-25, Juan). The test does not get to 50. In information technology only (E-053), Juan downloaded 162 files, and most exclusions in them are for the price, the product, the minimum score or papers. The last 57 files gave a single company, which did not pass the check below. Juan preferred to stop there, with 29.
  - **Checked** (2026-12-26). The test has 25 companies in 19 tenders: 9 without experience and 16 without something not public. The other four were left out one by one: one is also in the practice, one tender is not really about information technology, and in two the requirement is not in the two documents that the agent reads. The page of every other requirement is written down. This was done before the agent read any of these tenders, and so were the words that count as a warning (E-057).
  - The list is kept out of the repository until the exam, like the keys (D-054). Its fingerprint is in `evaluation/exam_excluded.txt`.
  - With 9 companies, the figure about experience is only a hint. If the system were right with 8 of them, its real rate could be anywhere from 56 % to 98 %. That interval is always shown next to it. One of the 9 has no public contracts, so with it the system is right without any merit.
  - Three companies appear twice, in different tenders. In one tender the documents of the buyer only have the technical report, and not the final agreement to exclude the company.
- **Limits.**
  - In 13 of the 40 only the sentence of the official register was read, not the minutes.
  - A company without public contracts never gets "bid" (D-083), so with it the first figure is right without any merit. In the practice there is one, in 16459313.
  - About 11 of the 40 are of information technology. The rest are other services and supplies.
  - The 40 were chosen because their reason was clear. The real mix of reasons can be another one.
- **Corrected** (2026-12-25, Juan). The 40 companies had been looked for in every sector, and the agents only read tenders of information technology (D-006). By the first code of the tender, as D-006 says, only 7 companies in 6 tenders are: 17580421, 19357524, 18098043, 17510206, 17061210 and 19163108. It matters because each sector asks for other things. In a tender of glasses, warning that an accredited optician is needed says nothing about a tender of software.
  - Juan decided that the practice has 40 companies of information technology, and that the ones of other sectors are taken out of the project. `evaluation/excluded.json` has the 7 of now, 4 without experience and 3 without something not public. It grows as the minutes are read.
  - 17 of the 37 tenders had already been read by the agent, for 0.15 $. 14 of them were of other sectors, about 0.12 $. Those readings are deleted, and no figure comes out of them.
  - The list grows (2026-12-25, night). Juan downloaded 74 more documents of tenders of information technology, and 16 companies in them lacked something that counts. Two of them cannot be used, because of the documents or the dates of their tenders (E-056), so the list has 21 in 15 tenders: 6 without experience and 15 without something not public. The others were left out for the price, the product, the minimum score, or papers that were late or never sent, and one tender was not of information technology in spite of its code. Six of the new ones come from one tender, 18989024, so they are not six separate proofs, and it has to be said next to the figure. Three of those six were only missing from the official register of bidders.
  - The search ends (2026-12-25, night). Juan downloaded the last two groups, 61 documents, and chose to stop there instead of reaching 40. The first group gave one company and the second gave five. A company is only added when its tender is downloaded and it is checked that the requirement is written there, as E-056 teaches. That is done for three of the six, so the list has 24 in 18 tenders: 7 without experience and 17 without something not public. The other three wait for their tenders. The second group had 32 files, but one document came four times, so three of the ones asked for did not arrive.
  - The list is whole (2026-12-26). The last three tenders were downloaded, and the requirement of each company was found in their pages: 17628117, 17794530 and 18536189. There are 27 companies in 21 tenders: 7 without experience and 20 without something not public.
  - A tender can have a code of information technology and be about something else, such as a night of cultural events. Those are left out by hand.
- **Result (2026-12-26, practice).** The agent read the 21 tenders once, for 0.33 $ with the ones of other sectors that were taken out, and the company question of 18 of them was asked again with D-087.

| What the company lacked | Helped | Interval |
|---|---|---|
| Experience | 6 of 7 (86 %) | 49 % to 97 % |
| Something not public, without the fixed warnings | 18 of 20 (90 %) | 70 % to 97 % |
| Something not public, with them (D-085, D-086) | 20 of 20 | 84 % to 100 % |

- **How to read it.** They are practice figures, and the ones of the project come from the test. The first figure was 4 of 7 before D-087, which was made after seeing two of those cases. The two that the agent missed in the second one are the equality plan. 6 of the 20 come from one tender, 18989024, and three of those were only missing from the official register of bidders. A company without public contracts never gets "bid", so the one of 19291006 is right without any merit.

## D-085. Every company is told to check its corporate purpose

2026-12-25 · Step 4.3 · Active

- **What it is.** The articles of association of a company say what it does. By law, a company can only win a contract whose work is within them ([Ley 9/2017](https://www.boe.es/buscar/act.php?id=BOE-A-2017-12902), article 66.1).
- **Why it came up.** 7 of the 25 practice companies that lacked something not public (D-084) were excluded for this. One of them, in 20014759, was the first one of the list and the contract went to the second one. 34 of the 40 practice tenders say it in their documents, and the agent does not have it among the requirements of any of them. It was told to leave out what every tender asks for.
- **Decision.** Juan chose that the program adds a fixed line to every report: the work has to be within the corporate purpose of the company. It gives the page and the sentence if the tender has them, and the law always.
- **Alternatives.** Asking the model to look for it: all the readings would have to be paid again, and the lists of the agent would change. Leaving it out: the company would not be warned of something that really excludes companies.
- **It is not a merit of the agent.** The line is always there, so it is always right. The figure of D-084 is given with it and without it. It is not in the lists of the report either, so the marks do not change.
- **What was measured.** In 35 of the 40 practice tenders the program finds the page, and the 35 sentences were read one by one: all of them speak of this. In the other five only the law is cited. It costs nothing.
- **Made clearer** (2026-12-25). The 7 companies that were excluded for this were of other sectors, and they are not in the practice any more (D-084). The line stays: the law asks the same of every company, and 34 of the 40 practice tenders of D-078, which are all of information technology, say it.

## D-086. Every company is told to check its equality plan

2026-12-26 · Step 4.3 · Active

- **What it is.** An equality plan says what a company does so that men and women have the same conditions at work. A company with 50 workers or more that has none in the official register cannot win a public contract ([Ley 9/2017](https://www.boe.es/buscar/act.php?id=BOE-A-2017-12902), article 71.1.d).
- **Why it came up.** 2 of the 24 practice companies that were excluded (D-084) were left out for this, and the agent did not warn them. They are the only two of the 17 that lacked something not public that were not warned. 25 of the 40 practice tenders name the plan, and the agent has it in its lists in 3. In one of the two excluded cases, 19273302, the tender does not name it at all: only the law asks for it.
- **Decision.** Juan chose a second fixed line of the program, as the one of the corporate purpose (D-085). It gives the page and the sentence if the tender has them, and the law always.
- **Alternatives.** Asking the model to look for it when the tender says it: all the readings would have to be paid again, and it does not help when only the law asks for it. Leaving it out.
- **What is lost.** The line is also given to small companies that do not need a plan. The line says the 50 workers, so they can see that it is not for them. How many workers a company has is not in the public contracts.
- **What was measured.** In 23 of the 40 practice tenders the program finds the page, and the 23 sentences were read one by one: all of them speak of this duty. In 2 others the plan only breaks a tie or gives points, and no page is given. It costs nothing.
- **It is not a merit of the agent.** With the 17 companies that lacked something not public, it helped 15 without the fixed lines and 17 with them. The first figure is the one that says how good the agent is. The line was added after seeing these two cases, so the 17 does not prove anything.

## D-087. The similar contracts of each requirement and of each lot

2026-12-26 · Step 4.3 · Active

- **Why it came up.** The agent said "bid" to 3 of the 7 practice companies that were left out for lack of experience (D-084). In two of them the model had marked contracts that are like the tender, and not like what the requirement asks for. In 19357524 one lot is to watch over the security of a network, and the other one is technical assistance. The company had only done the first kind of work, and it was told to bid for both. In 17402789 the websites about employment counted for a requirement of writing reports about employment.
- **Decision.** Juan chose to ask the model for one list of similar contracts for each requirement, and another one for each lot. The question says what each lot is about, as the public record has it.
- **Alternatives.** Only the lists of the lots, which does not help in 17402789. Leaving it as it was.
- **How it works.** A requirement of a lot is compared with the work of that lot, if the model gives no list for the requirement itself. A lot gets "bid" only with work like that lot: a requirement of all the lots can be shown with the work of another one. If the answer leaves a lot out, it is asked once more, and if it still does, nothing is shown.
- **What each lot is about** is taken from the first announcement that says it. The first one of 19357524 came without its lots, and another one brought them three days later, long before the offers were due.
- **Result (2026-12-26, practice).** The question about the company was asked again in the 58 tenders, for 0.15 $ (E-061). Of the 7 companies that lacked experience, 6 are helped now instead of 4. The ones that lacked something not public do not change: 15 of 17 without the fixed warnings. Of the winners, there is enough information in 29 of 42 instead of 27, and the advice is right in 28 of those 29 instead of 26 of 27. These figures have the corrections of E-058 and E-059.
- **What the result does not prove.** The change was made after seeing two of these cases, and it was measured once. The one that is still wrong, 17580421, cannot be told by the titles: the company had sold software for teaching, but it had never set up a platform. In 16567378 the winner loses its "bid": the tender asks for platforms that are integrated with four services, and no title says it.

## D-088. The agents call functions, and the same ones are offered through MCP

2026-12-27 · Step 5.1 · Active

- **Decision.** The agents of the project call the tools as normal functions. The same functions are also published through MCP, a standard way of connecting tools, so that other programs can use them.
- **Alternatives.** Everything through MCP: one more piece running in AWS that can fail. No MCP: nobody else could use the tools.
- **What was measured.** Asking for 12 pages of a real tender takes 0.002 milliseconds with a function and 2.7 through MCP in another program, which also needs 0.6 seconds to start. A report takes about two minutes, so the speed does not decide. The library of MCP and what it needs take 34 MB.
- **What it does not do.** MCP does not make an agent read better. The agent gets the same pages in the two ways.

Conditions:

- The limits and the date are inside each function, so nobody can go around them, whichever way they come in.
- The library of MCP does not enter the image.
- The server of MCP only reads, and it answers to the program that starts it. It opens no port.

## D-089. Three tools, and both systems have them

2026-12-27 · Step 5.1 · Active

- **Decision.** Three tools are built: looking for pages of the tender and opening them, the public contracts of a company, and the forecast of the price model.
- **Who calls them.** The program always asks for the contracts and the price, so they are never forgotten. The pages are asked for by the agent, and the program writes down which ones it opened (E-012).
- **Alternatives.** Only the contracts and the price: nobody could look again at a page. Two more tools, similar tenders that are already decided and a calculator of points. The price model has already learnt from those tenders: for 21025398 it says a discount of 9 % and a single bid 47 % of the times, and the 381 awards of the same kind had 8.5 % and 43 %. The calculator often needs to know what the rivals will offer. Neither changes a mark of the evaluation. They are left for the interface, in phase F6.
- **The same for the single agent.** If the team uses the tools that look at the tender again, the single agent is measured with them too before both are compared. If not, the team could win because of the tools and not because it is a team. It needs its own permission to spend.
- **No tool takes a date.** It looks for the day the tender was published by itself, and answers with what was known then.
- **The price model cannot have seen the tender.** The tool uses the newest version that had learnt nothing after that day, and refuses if there is none. Of the 63 tenders for development and practice, 11 were published before the first version stopped learning, so it could know how they ended. No figure had used them.
- **It changes nothing for the single agent.** The 60 readings of step 4.3 that looked for pages were repeated with the new tools and the answers already paid. The 60 reports are the same.
- **What is left for phase F6.** Preparing the data of the price model takes about half a minute and up to 7.4 GB of memory. That is too much for a small function, so the data will have to be prepared before.

## D-090. The team has to beat two single agents

2026-12-27 · Step 5.2 · Active

- **Why it came up.** The first proposal of a team was the single agent with two more parts and twice the money. Juan saw the weak point: somebody could say that it is normal that it wins, because it was made by improving the single agent.
- **Decision.** The team is designed from the problem, with its own roles and instructions, to be as good as it can be. It is compared with the single agent of step 4.3 and also with a reinforced one, which can spend as much as the team: it reads twice and checks its own warnings. The team wins only if it beats both.
- **Alternative.** Only the agent of step 4.3. It costs nothing more, but if the team won, nobody would know if it was for being a team or for spending more.
- **What was measured.** The single agent was not at its best for that money. With two of its readings joined, it finds 84.2 % of the serious risks instead of 75.9 %, and its true warnings go down from 80.6 % to 70.3 %. These are development tenders, and the measure was free.
- **What it costs.** Measuring the reinforced agent on the development set, between 0.30 $ and 0.50 $ (estimated), because its readings are already paid. The exam needs about the same again. Each one needs its own permission.
- **What it makes harder.** The team has less room to win. That is the point: a win will mean something.
- **The rest of the rules** are in section 8 of [evaluation.md](evaluation.md): the same number of rounds, each agent earns its place, and the verdict comes from the exam.

## D-091. Three readers by question, and a reviewer

2026-12-27 · Step 5.2 · Active. D-095 changes the third reader

- **Decision.** Three readers get the whole tender at the same time, each one with its own instructions:
  - **Access**: the requirements, and the documents that have to be sent.
  - **Money**: the penalties, the causes to end the contract, the duties and deadlines, and how the price is scored.
  - **Contradictions**: what does not match inside the two documents or between them.

  A program joins what they say and checks the quotes. Then a reviewer tries to prove each warning wrong with the tender in front of it. What it throws out is not deleted: the person sees it apart.
- **Why.** A company needs to know what leaves it out, what can cost it money and where the tender contradicts itself. The single agent answers all of it at once. In step 4.3, one look only for contradictions took the serious ones seen from 34 % to 56 %.
- **Alternatives.** Readers by pages: nobody sees the whole tender, reading in groups gave more false warnings in step 4.3, and with a lot of thinking it costs about 0.03 $ only to read. A coordinator that decides who to call: every tender needs the same questions, so there is little to decide, and it can forget one.
- **The weak point.** If a reader misses something of its own subject, nobody else looks for it. It has not been measured.
- **What it costs.** About 0.02 $ per tender (estimated): four calls of 0.005 $, which is the average of the 123 calls of the section "Thinking more" of [evaluation.md](evaluation.md).
- **The same for everybody.** The price forecast, the contracts of the company and the final advice are the same for the team and for the single agents. No agent of the team uses the tools that look at the tender again, so the single agent does not have to be measured with them (D-089).

## D-092. LangGraph runs the team

2026-12-27 · Step 5.2 · Active

- **Decision.** LangGraph starts the readers at once, waits for them, calls the reviewer and keeps what each one said. It is an open source library made for this.
- **Alternatives.** Our own code: for such a simple team it is enough, but the pause for a person, and going on days later, would be ours to write and to test. One step of AWS for each agent: it ties the team to AWS, and it is hard to test on another machine.
- **What was tried.** A team of imitations, with one of them broken. When it was started again, it repeated only the broken one, called the reviewer and stopped to wait for a person.
- **What it costs.** No money. The image goes from 278 to 356 MB, with a limit of 400. It changes often, six versions between 10 and 22 December 2026, so the version is fixed by `uv.lock`.
- **It could send data outside.** It brings a library that sends every step to a service if some variables of the machine are set. It was tried: with them, nine requests left. The team closes that door by itself, and then none leaves.
- **What is left for later.** Where the state is kept while a person decides (step 5.4), and how to wait inside AWS (phase F6).

## D-093. The business can veto a winner

2026-12-27 · Step 5.2 · Active

- **Decision.** The requirements and the serious risks still decide who wins (D-072), but a new version cannot win if the company would be worse off:
  - its share of true warnings is clearly lower, with the same 97.5 % interval;
  - or it misses a requirement that leaves the company out in more than one tender more than its rival.
- **Why.** Juan wants the business figures to be the result that is shown and compared. The rule of before had a gap: the single agent with two readings joined would win, with 30 % of its warnings false instead of 19 %.
- **Alternatives.** Only the business figures decide: with 20 tenders, a team that is right in all of them would still tie with an agent that is right in 17. Leaving them at the side: a version that is worse for the company could win.
- **How the result is told.** The business figures go first, and the technical ones after them.
- **What was not said when it was chosen** (written on 2026-12-29). The second condition protects only the requirements, and nothing like it protects the serious risks. Juan was told that the team would have it harder, and not that the rule leaned to one side. In the tie-break it decided the result (D-104).
- **It does not look back.** With this veto, the second look of the single agent (D-068) would not have been accepted, because it gave clearly more false warnings. Juan kept it knowing that, and it stays. The veto is for the comparisons from now on.

## D-094. What the team does when one of its agents fails

2026-12-27 · Step 5.2 · Active

- **What failing is.** An agent gives an answer that cannot be read, and another one when it is asked again. Since D-105 it has a third chance. In the last measure of step 4.3, 3 of the 120 first answers were cut because they reached the longest answer allowed, and the three were good the second time.
- **Decision.** It depends on who fails:
  - **Access**: there is no report. An empty list of requirements would look like a tender that asks for nothing, and the company could be told to bid.
  - **Money or contradictions**: the report goes on, and `missing` says what nobody has looked for.
  - **The reviewer**: all the warnings stay, and `missing` says that nobody has checked them.
- **Alternatives.** No report if anybody fails: a report that is almost whole, and already paid, would be lost. A spare reader that covers the gap: one more call and more code for something that hardly ever happens.
- **If the provider is the one that fails,** everything stops. Starting again pays only for what was missing.

## D-095. A general reader instead of the one of contradictions

2026-12-27 · Step 5.3 · Active

- **Decision.** The third reader of the team answers every question, with the instructions of the single agent and in two calls: the whole report, and then only the contradictions (D-068). The readers of the access and of the money, and the reviewer, stay.
- **Why.** The weak point of D-091 was real: what a reader missed of its own subject, nobody else looked for. The reinforced single agent, which reads twice, was ahead of the team. The reader of contradictions gave most of the false warnings and helped in nothing else. The figures are in [evaluation.md](evaluation.md).
- **Alternatives.** Adding the general reader and keeping the other three: more serious risks, 89 %, but 39 false warnings, and close to the limit of 0.03 $ per tender. Leaving the team as it was, behind its rival.
- **Is it not the single agent, improved?** One of its readers is. Its rival is two readings of the same agent, with the same reviewer and almost the same cost: 0.0233 $ per tender, and 0.0242 $ for the team. So if the team wins, it is because the work is shared out, and if it does not, that is what will be told.
- **How they are joined.** A line is left out only if it adds nothing: the same kind and lot, a sentence that is in the other one, and no new figure. If it is not clear, both stay.

## D-096. What matters is reviewed line by line

2026-12-27 · Step 5.4 · Active

- **Decision.** A person reviews each report once, at the end. Each requirement and each risk is confirmed, corrected or removed on its own, next to its sentence of the tender. The documents and the price are confirmed as a whole, and can be corrected too. If a requirement changes, the advice is made again and shown before approving.
- **Why.** A report has about 49 lines, and 19 of them are requirements or risks. Those are the ones that can leave the company out or cost it money.
- **Alternatives.** One button for the whole report: it is fast, and nobody reads. Every line on its own: 49 answers, and people end up pressing without looking. A review after each agent: the person would be asked several times, before the reviewer has thrown anything out.
- **What it costs.** Making the advice again costs about 0.002 $.

## D-097. The warnings thrown out are answered too

2026-12-27 · Step 5.4 · Active

- **Decision.** The warnings that the reviewer threw out are shown with its reason, and the person answers each one: rightly thrown out, or recover it. Without that, the report cannot be approved.
- **Why.** In 60 reports of the development tenders it threw out 15 warnings: 10 rightly, 2 that did not count, and 3 that were true, all about money. In 47 of the 60 reports there is nothing to answer, so it is little work.
- **Alternatives.** Showing them at the end without asking: the three true ones could go unseen. Not showing them: the person would not know that something was deleted.

## D-098. Until when a report can wait

2026-12-27 · Step 5.4 · Active

- **Decision.** A report can be approved until the last moment to send the bid. If the documents of the tender change, it is no longer good and the new ones have to be read, which costs about 0.02 $ and asks for permission. If only the deadline changes, the report goes on with the new one.
- **Why.** Of the 1,969 open tenders of computing published between January and September 2026, half give 21 days or less. About 10 % change their deadline, and another 10 % their documents.
- **Alternatives.** A fixed number of days: 7 would throw away good reports, and 30 would let people approve late ones, because 73 % of the tenders give 30 days or less. No limit: somebody could approve a bid that can no longer be sent.
- **What is left.** Nobody looks at the Platform every day until phase F6. Until then, the person is shown the day when the documents were read and the link to the Platform, and has to confirm that they are the same. That confirmation is good for one day: said on the first day, it would prove nothing on the ninth.

## D-099. Each report that waits has its own file

2026-12-27 · Step 5.4 · Active. It changes one reason of D-092

- **Decision.** The report waits in a file where things are only added: the report as the agents left it, from which documents it was made, until when it is good, and each answer with who gave it and when. Only one approval fits in it.
- **Why not the pause of LangGraph.** It was one of the reasons to choose it (D-092), and it was tried with its store in SQLite. Two people approved at the same moment, the last step was done twice, and only the second name was kept. And when a step of the program had another name, as in a new version, the approval did nothing and gave no error.
- **What it means for LangGraph.** It still runs the team. When the report is ready its work is over, and nothing is running while the person decides.
- **What it costs.** No money, and three libraries fewer than the other way.
- **What is left.** Where the file is kept in AWS, and who can approve (phase F6).

## D-100. The rehearsal is one reading of the three systems

2026-12-27 · Step 5.5 · Active. It says how D-076 is done

- **Decision.** Juan chose the complete rehearsal: the single agent, the reinforced one and the team read the five tenders once, look at the company that won and give their advice, and the judge settles the doubts. The reinforced agent needs two readings of the single agent, so that one reads twice.
- **Which five.** 17942287, 18090514, 18330055, 19607417 and 20000732. They have the lowest SHA-256 of `D-076` and the number of the tender, among the 119 that were closed. 114 are still closed. Anybody can repeat the draw with `evaluation/tenders.csv`, and a test does it.
- **In what order.** The five keys are written and checked against the documents first, and the programs refuse a tender without its key. Nothing had read them when the keys were written.
- **Alternatives.** Without the company and the judge it costs less, but those two steps are also in the exam, and a fault there would come up when it is open. Three readings cost three times more, and say nothing else about technical faults.
- **What it costs.** About 0.35 $, with a limit of 0.60 $: 0.40 $ for the readings and 0.20 $ for the judge. Correcting something and repeating it would be another expense, with another permission.
- **It does not give a mark,** as D-076 says. The keys have 25 requirements and 10 serious contradictions, too few to compare the systems.

## D-101. How a tie in the exam is broken

2026-12-27 · Step 5.5 · Active. Written before the exam is opened

- **Decision.** Juan chose it. If the team beats the single agent and ties with the reinforced one, the keys of the 114 closed tenders are written, the three systems read them once, and the conclusion comes from the 134 tenders together. If the exam has a clear winner, only the winner reads the 114, without keys, as D-078 says.
- **The rules, fixed now:**
  1. It is a tie only if the one thing that the team lacks against the reinforced agent is being clearly better. If it is clearly worse in something, if the business vetoes it or if it does not reach a minimum, there is no second chance.
  2. Against the reinforced agent, "clearly" means a 98.75 % interval, in the exam and in the tie-break. There are two chances of a lucky win, so the 2.5 % of D-072 is shared between them. Against the single agent there is only one look, and it is still 97.5 %.
  3. Each of the 134 tenders is worth the same. The ones of the exam count with the mean of their three readings.
  4. The veto of D-093 was one tender more with a requirement missed, among 20. Now it is that same share, one of each 20. Otherwise, with 134 tenders it would be almost seven times harder, and nobody would have decided it.
  5. The keys are written before anything reads those tenders, by somebody who has not seen what each system got wrong in the exam.
  6. The team stays frozen all the time. If they still tie, it is said, and the cheaper one wins.
- **Why the closed tenders need keys.** Without them, only the company that won is known, so the only question is if the system says "bid". All of them won, so "bid" is nearly always right, also for a system that does not see a requirement. It could give the victory to the one that reads worse.
- **Why it is needed.** It was simulated with the 60 development reports of each system, moving the advantage of the team in serious risks:

| Real advantage of the team | The exam sees it | With the tie-break |
|---|---|---|
| None (it would win by luck) | 1 % | 1 % |
| 3 points, the one of development | 9 % | 46 % |
| 5 points | 29 % | 89 % |
| 8 points | 67 % | 100 % |

- **What the table does not say.** It has 400 trials in each row, so each figure can be some 5 points away. And it supposes that the new tenders are like the development ones.
- **Alternatives.** Only the exam: it is cheaper, and with 20 tenders a tie is the most likely end. Writing the 114 keys before the exam: the same work and money, even if it was not needed. Twenty more keys: the margin only goes down from about 7 points to 5.
- **What it costs.** Nothing if there is no tie. With a tie, about 8 hours of work for the keys and about 10 $, 6.6 $ for the readings and 3.3 $ for the judge. It would go over the 25 $ of the project, so it needs its own permission.
- **Its weak point.** Each key would have only one reader. In the practice, one reader alone missed or misplaced about 6 % of the requirements. The key is the same one for the three systems, so it does not favour any of them.
- **Done** (2026-12-27, after the exam). The team beat the single agent and tied with the reinforced one ([section 12](evaluation.md#12-the-exam)), so Juan started the tie-break. With the advantage seen in the exam, a simulation says that it would be proved 45 % of the times. If there were none, the team would win by luck 2 % of the times.
- **Changed in the same day.** Juan asked for the best possible keys, so each tender has two readers and not one, which was the weak point. Two sessions of Claude write half of the keys each, and then read the other half without seeing what was written. The differences are settled with the document. Neither of them builds the agents or has seen what each system got wrong. The two readers are the same model, so they can still forget the same thing. Adding other models, as in the exam (D-056), would cost about 20 $.
- **How it is opened.** By a program, only once, as the exam ([`evaluation/tie_break.py`](../evaluation/tie_break.py)). It needs the 114 keys sealed, and that no program of the agents has changed since the exam was opened.
- **Which documents.** The last version before the closing day (Juan, 2026-12-28). In 109 of the 114 it is the first one, and in five the buyer had corrected it (E-070).
- **Sealed** (2026-12-28). The 114 keys are closed, and their fingerprints are in `evaluation/tie_break_keys.txt`. What the two readings gave is in [section 4](evaluation.md#4-the-answer-keys).
- **The cost, calculated again before spending.** About 5.40 $ for the readings and 4.70 $ for the judge, some 10 $ in all. After the exam, Juan had been told 8.20 $. The judge had been counted too low: with one reading of each system, the exam left it about 1,560 questions in 20 tenders, so in 114 there will be almost 9,000.
- **The result** (2026-12-28). The team does not win: the veto of the business stops it, and the reinforced agent stays ([section 13](evaluation.md#13-the-tie-break)). It cost 13.97 $, and Juan raised the limit twice, from 13 $ to 14 $ and to 14.50 $ (E-073).

## D-102. The exam is opened by a program, only once

2026-12-27 · Step 5.5 · Active. Written before the exam is opened

- **Decision.** Juan chose it. [`evaluation/exam.py`](../evaluation/exam.py) opens the exam, and nothing else can read its tenders. Before the first question it writes a public mark, `evaluation/results/exam_opened.json`, with the date, the commit and the fingerprint of the programs that make the reports. With that mark the exam cannot start again.
- **If it is cut,** it goes on with the reports that are missing, in the same folder and with the same programs. What is done is not touched. A report that failed because of the system is done too: it counts as it is, and nobody asks for it again.
- **What it checks before spending.** That the 20 keys and the list of excluded companies are the ones that were sealed (D-054), that the documents are the ones that the platform published, that every document can be read, that the programs have no change out of the repository, and that the folder has no money of something else. Without `--open` it does only this, for free.
- **What it reads.** The 20 test tenders, three times with each system, and the 19 tenders of the 25 excluded companies (D-084), once with the team and the reinforced agent and twice with the single one, because the reinforced agent joins those two. They are 256 reports.
- **The agents never see a key.** The program only looks at the fingerprint of each one.
- **Alternatives.** Once, and without going on: a cut of the connection would count as a fault of the agents. No program, only the rule: it would depend on somebody keeping it.
- **What it does not stop.** Somebody who deletes the mark from the repository and the folder with the readings could open it again. The mark is public, so the history of the repository would show it.
- **19 winners, not 20.** One of the 20 tenders has no company with a tax number as its winner, so the business figures about winners (D-077) are given out of 19. It was counted by somebody who does not build the agents, and it is said before opening.
- **What it costs.** About 4 $ for the readings and 1.30 $ for the judge, with limits of 5.50 $ and 2 $. It needs its own permission. It was calculated with the readings of the rehearsal and the size of the documents.

## D-103. Who settles the doubts that the judge leaves open in the exam

2026-12-27 · Step 5.5 · Active. Written before the exam is opened. It completes D-064

- **Decision.** Juan chose it, and the second step was his idea. The program does not say who wins while a doubt is open, so they are closed in this order:
  1. The judge answers as always, with the correction of E-069.
  2. It gets the open ones once more, with a note: its sentence was not found, it has to think again from the start and copy a short one letter by letter. It is not told what it had answered, so that it does not defend it.
  3. For the ones that are still open, whoever wrote the keys proposes an answer with its sentence and its page. Juan approves or changes each one. Neither of them is told which system wrote the line, and the one who proposes has not built the agents.
- **Why the note.** In 50 of the 83 answers that were refused, the judge had changed a letter or skipped some words. Asking the same again without saying anything had closed 16 of 26.
- **What was measured.** The 62 doubts that were still open after the correction were asked with the note. It closed 57. 24 of the 62 had the answer of a person: it closed 21 of them, and 19 were right. It cost 0.047 $.
- **What it does not show.** 19 of 21 is a small sample. It can be anything from 71 % to 97 %.
- **Alternatives.** Accepting the answer without its sentence: of the 35 that could be checked, 27 were right. All of them for Juan: between 45 and 70 technical questions. Asking again without a note.
- **What it means for the exam.** About 5 doubts for Juan instead of 45 to 70. The judge costs some cents more, inside its limit of 2 $.

## D-104. The reinforced agent stays

2026-12-29 · Step 5.5 · Active. It closes the comparison of D-090

- **Decision.** The system that goes on is the reinforced agent: the same agent reads the whole tender twice, a program joins the two readings, and a reviewer checks the warnings. Juan chose to leave the result as it is: the rule is not changed, and no other team is tried now.
- **Why.** The rules were written before the exam, and the team fails one of them. In 100 tenders, it misses something that leaves the company out in 22, and the reinforced agent in 14. The team is better in serious risks and in true warnings, and that is told next to it ([section 13](evaluation.md#13-the-tie-break)).
- **What Juan asked before accepting it.** The three questions are the ones that anybody can ask about this result:
  1. *Is it fair to compare two whole readings with one whole reading and some specialists?* It is, for what a company gets: both spend about the same, and each one shares it out as it wants. But the result judges this way of sharing the work, and not every team.
  2. *Was the team spread over other marks, while the agent was made for the requirements?* In part. The reinforced agent was not made for the requirements: it makes the whole report twice. And the team also looks for them twice, once with a specialist. But the team pays for a reader of the money, and the veto gives nothing for what that reader finds. If the veto did not exist, the team would have won.
  3. *Then, why not two whole readings and the reader of the money?* With the development tenders it sees more serious risks than the reinforced agent, 89.3 % against 83.3 %. Juan himself gave the reason not to go that way: a team that has the whole rival inside, and one more reader, is going to be better almost by construction. It would show that spending more helps, and not that sharing out the work does. The question of the project was the second one.
- **The team already has half of its rival inside.** Its general reader has the instructions of the single agent (D-095). It was added because the team made only of specialists was behind the reinforced agent with the development tenders. Without that reader, the serious risks seen go down there from 84.9 % to 61.5 %. So sharing out the work, by itself, was not enough.
- **A question and a product are not the same.** The mix does not answer if sharing out the work wins. To give a company the best report it could still be a good improvement, once it is tested.
- **What can be said.** With about the same money, sharing out the work among specialists did not beat reading everything twice, because it missed more requirements. It did find more serious risks, with fewer false warnings.
- **What cannot be said.** That teams of agents are worse than one agent. That the difference in the requirements is proved: its interval touches zero. Or that this confirms the study of section 13, because there a system like the reinforced agent counts as a team.
- **Alternatives.** Taking the veto away after seeing the result: it would be choosing the winner by hand. Using the mix without testing it: its figures come from tenders that were used to improve the agents. Testing it now: about 10 $, new tenders and new keys, more than the 340 tenders of D-008, and a higher maximum of cost, because it would be some 0.034 $ per tender.
- **What stays from the team.** Its code, its tests and its measures stay in the repository. The reviewer is the one that the reinforced agent uses.
- **What is left.** The reinforced agent was built as a rival, so it lives in `evaluation/`, and it has to move to the system before phase F6. The reports that come out empty (E-072) and the boxes marked with a "no" (E-069) are not corrected yet.
- **What it costs.** Nothing, and nothing has to be measured again.

## D-105. A third chance, and the report says what was lost

2026-12-29 · Step 5.5 · Active. It closes E-072, and it completes D-094

- **Decision.** Juan chose it. If the model writes its answer badly twice, it is asked a third time. If it fails again, the report says what is missing, and the person has to answer that before approving it (D-096).
- **How the third chance works.** It starts from the original question, with the reason why the answers could not be used, and without the bad answers. The second chance shows the model its own answer, and in 19035005 it copied the same mistake.
- **What the person is told.** "second reading": one of the two readings could not be used, so nobody read the tender twice. "second look at the contradictions": only one of the two readings looked for them apart. "contradictions": neither did. Before this, the reinforced agent used the other reading and only a technical note said it.
- **If there is no money.** A report has the same limit, 0.10 $. If the third chance does not fit, the answer is lost as if there were none. If the money ends in the second look for contradictions, the first report stays, and before it was lost although it was paid. If the money of the whole round ends, everything stops and goes on another day, as always.
- **How often it happens.** In the tie-break, 30 reports of the team or of the single agent had some bad answer. They were made again with their recorded answers, for free. 27 give the same as before, and three get to the third chance: two of the team, and one of the 228 readings that the reinforced agent joins. Of its 114 reports, one would have the warning, and none of the 60 of the exam.
- **What is not known.** If the third answer will be good. It was not asked to the model, because one case would prove nothing. That is why the warning is there.
- **Alternatives.** A program that repairs the answer: it could change what the model said. Asking the provider to force the shape of the answer: it changes every answer, so everything would have to be measured again. Only the warning, without a third chance.
- **What it costs.** Less than 0.01 $ for a reading, and only when two answers are bad. Nothing has to be measured again.

## D-106. The system knows the boxes of a form

2026-12-29 · Step 5.5 · Active. It closes what was left of E-069

- **Decision.** Juan chose it. A sentence that starts just after the "no" of a box is accepted by the agents, by the reviewer and in the approval of the person, as the judge already did. The program of the marks does not change.
- **Example.** 19965168 says "Habilitación empresarial o profesional. ☒ SI ☐ NO Se exigirá certificado expedido por ESRI". The agent quoted the requirement well, and the program said that its sentence was not on the page.
- **Why.** In the 114 reports of the tie-break, the reinforced agent has 234 sentences that are told as not found, and 40 of them, in 15 tenders, only because of a box. A person who sees too many false warnings stops reading them.
- **What it changes in the reports.** 179 reports of the reinforced agent were made again with their recorded answers, for free. 175 are the same. In two, of the same exam tender, one page is corrected. In 17501967 the reviewer can take out a false contradiction, because its proof is just after a box. The other one, of the rehearsal, cannot be made again because its question changed with E-068.
- **Why the marks stay as they were.** Changing the rule after seeing the exam would be choosing the figure. With the new rule the good citations of the reinforced agent would go up some 0.4 points. The marks are a little lower than they should be, with the same rule for the three systems.
- **Alternatives.** Leaving it: one of each six warnings of a sentence not found would be false. Calculating the published figures again too: see above.
- **What it does not cover.** A form with a shape that nobody has seen. Its sentence is told as not found, which is the safe mistake.
- **What it costs.** Nothing, and nothing has to be measured again.

## D-107. Each PDF is opened in a process of its own

2026-12-29 · Step 5.6 · Active. It closes E-075

- **Decision.** Juan chose it. The system opens each document in a separate process, with limits and without the keys. If something goes wrong there, only that process ends. The system says that the document cannot be read, and goes on.
- **Example.** A file of 736 bytes, made for this test, has a drawing that contains itself. Opening it fills the memory and closes the whole program, with the reports of everybody else inside.
- **The limits.** 1,000 pages, 3 million letters, 3 GB of memory, and one minute plus ten seconds for each page, up to 30 minutes.
- **Where they come from.** The 542 documents of the project. The largest one has 245 pages, the longest one 0.7 million letters, and none needs 0.4 GB. The slowest one is 184 pages without their text, and it takes 140 seconds in a machine that does nothing else. With a maximum of 10 minutes and the machine busy, that document was left out, so the maximum is higher.
- **The keys.** The process receives only the few variables that it needs to start, and not a list of what is forbidden. So a new key stays out too.
- **Alternatives.** Looking only at the size before opening: the most harmful file is the smallest one. Leaving it for phase F6: the fault would stay open until then.
- **What it does not cover.** A file that takes control of its process. It would have the same permissions as the system in that machine. In phase F6, the documents have to be read in a function of AWS without keys or permissions.
- **What it costs.** Some tenths of a second for each document. No money, and nothing has to be measured again: the text that the agents get is the same.
