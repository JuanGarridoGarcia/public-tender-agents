# Technical document

How the system is built and where each thing is. The reasons are in [decisions.md](decisions.md), and each section links to the ones it depends on. This page describes what exists today. What is only planned says so.

## 1. The whole picture

| Piece | What it does | State |
|---|---|---|
| Data audit | Measures what the public data contains | Done, in `audit/` |
| Evaluation protocol | Sets the rules before there is anything to judge | Written in [evaluation.md](evaluation.md) |
| Documents | Downloads them slowly and gives the text page by page, reads the pages without text from their picture, and marks them | Works (steps 2.4 and 4.1) |
| Image | Carries the system, the same on every machine and on AWS Lambda | Works, without real work inside |
| Client of the paid model | Calls Qwen with a limit of money | Works, and its accounts match the invoice |
| Data store | Tenders as they were known on each date | The monthly files are loaded and checked (steps 2.1 and 2.2). They are read as they were known on each date (step 2.3) |
| Model of competition and price | Estimates a single bid and the winning discount | What it learns from and its two rivals are ready (step 3.1). The model comes in step 3.2 |
| Agents | Read the documents and write the report | The single agent (phase F4), the reinforced one and the team (phase F5) work and have been compared. The reinforced one stays (D-104), and it is still in `evaluation/` |
| Cloud | Runs the system on AWS without servers | Planned, phase F6 |

## 2. Where each thing is

| Folder | Content |
|---|---|
| `src/tender_agents/` | The system. The only code that enters the image |
| `ci/` | Small programs that check the project and are not part of the system |
| `training/` | The programs that train and compare the price model, and their results. They are not part of the system and do not enter the image |
| `infra/` | The programs that create the private bucket and copy the originals to it (D-023) |
| `tests/repository/` | Tests that do not need Docker |
| `tests/client/` | Tests of the client of the model, with an imitation of OpenRouter |
| `tests/ingest/` | Tests of the download, the reader and the data store, with real records |
| `tests/training/` | Tests of the price model, its rivals, the score, and the locks of its exam |
| `tests/documents/` | Tests of the slow download and of the reader of PDF, with the announcement of the gazette turned into what a program cannot read |
| `tests/tools/` | Tests of the tools of the agents, directly and through MCP |
| `tests/team/` | Tests of the team, with recorded answers for each agent |
| `tests/image/` | Tests that build the image and use it |
| `tests/fixtures/` | The one real document of the repository, with its source (D-014), the real answers of the model about it, a few real records of tenders, and a draw of real awards |
| `audit/`, `evaluation/` | The analysis of phase F0, what the bids and the discount depend on (`audit/exploration.py`, D-030), the measurement of the cost the draw of the tenders for the exam, the answer keys and the program that gives the marks. They are not part of the system |
| `docs/` | These documents |

## 3. Working on it

`make help` lists every command. The usual ones are `make install` once, `make format` while writing and `make check` before a pull request.

- **Environment.** uv creates it from `uv.lock`, with Python 3.12. Everybody gets the same versions. The version of uv is fixed too, in `pyproject.toml` and in the `Dockerfile`, and both change together (E-009).
- **Style and types.** ruff and mypy, in strict mode for the system. The analysis of phase F0 is only formatted.
- **Before each commit.** The git hooks check style, types, large files and secrets.

## 4. What a pull request must pass

Three jobs run in parallel, and each one stops after 10 minutes (D-042). The tests are shared among the cores of the machine (D-066). The rules of main ask for the three, for a branch that is up to date with main, and for a pull request. Nobody can skip them.

| Job | What it checks | The same on your machine |
|---|---|---|
| `quality` | Style, types, the lock file, the workflows, and secrets in the whole history | `make lint secrets` |
| `tests` | All the tests, with and without Docker, and the two minimums of coverage (D-016) | `make test test-image coverage` |
| `security` | Known vulnerabilities in the image and in every package (D-015) | `make build scan` |

Every Monday another run looks for new vulnerabilities in main. Dependabot proposes updates once a week, when they are at least 7 days old.

## 5. The image

It starts from the official slim Python image (D-013) and is built in two stages, so the tools that build it are not inside. It runs without privileges and does not need to write on the disk. `.dockerignore` lets in only the code (E-007).

AWS Lambda starts `tender_agents.lambda_handler.handler`, which today only answers with its version. Any other command runs like this:

```
docker run --rm --entrypoint python -v "$PWD/document.pdf:/document.pdf:ro" \
  tender-agents:local -m tender_agents.pdf /document.pdf
```

## 6. Keys and money

- No key is written in the repository, in the image or in a log. The scanner knows the format of the OpenRouter keys (E-006).
- No test can call the paid model, on any machine (E-008). Continuous integration has no key.
- What does spend goes through one door, which is the next section.

## 7. Calling the model

| File of `src/tender_agents/` | What it does |
|---|---|
| `model.toml` | The model, the provider, the prices and the limits. Changing them does not touch the code |
| `settings.py` | Reads that file |
| `model.py` | The only code that calls the model. It waits, repeats and uses the backup as decided in D-018 |
| `budget.py` | The accounts of a round, in a file. It refuses a call that may not fit (D-019) |
| `journal.py` | A file where things are only added, by one user at a time. A line cut in half never happened |
| `recordings.py` | Saves answers and repeats them without paying |

What happens in each call:

1. The most it can cost is computed. A token takes at least one byte, so the size of the question is a safe maximum.
2. That amount is written in the accounts, or the call is refused.
3. The call leaves with a fixed provider, a maximum price and a maximum length.
4. The real cost replaces the maximum in the accounts. If the program dies before, the maximum stays.

The accounts also keep the provider, the rate and the tokens of each call. They are a file on the disk, so phase F6 has to find them another place in AWS Lambda.

## 8. The data store

`make ingest MONTH=202611` downloads a month and loads it. With `DATASET=regions` it takes the platforms of the regions instead. Everything goes to `data/`, which is never published.

| File of `src/tender_agents/` | What it does |
|---|---|
| `download.py` | Gets the original of a month, one at a time. It gives the file its name only when it is whole, and writes down its SHA-256 |
| `placsp.py` | Reads the original. A file that is damaged anywhere is refused whole |
| `checks.py` | Compares the month with the ones around it and refuses it if it looks broken (D-024) |
| `store.py` | Writes the month in Parquet and opens all the months with DuckDB (D-022) |
| `ingest.py` | The command that joins the others |
| `past.py` | Says what was known at each moment. The model and the tools only read from here (D-025) |
| `prices.py` | Joins each tender with what had happened before it and with its own answer, for the price model |

There are six tables. `versions` has one row for each version of the record of a tender, and `lots`, `results`, `documents` and `notices` hang from it. `deletions` has the tenders that the platform withdrew.

- **Two times.** `updated` is the time that the record says. `seen_at` is the time of the file that brought it, and it is the one that tells what was known on a date (E-013).
- **Repeated entries.** Exact copies count once. Copies with different content are all kept, so a question about a tender has to choose a version.
- **Loading again.** A month is prepared aside and then takes the place of the old one, so a program that dies does not leave it halfway.
- **Broken months.** They are refused with the reason. If the platform has really changed, `make ingest MONTH=202611 ACCEPT="the reason"` loads the month anyway.
- **Strange values.** They stay as the platform wrote them. The view `problems` has one row for each one, with the tender, the version, the award if there is one, and the name of the problem. Whoever uses the data decides what to leave out.
- **Framework agreements.** `system` says how a contract is made: 1 sets up a framework agreement, 2 a dynamic system, and 3 and 4 are contracts under one of them. `procedure` does not say it since February 2024 (E-017).
- **Changing the reader.** `content` is a fingerprint of what was read, so all the months have to be loaded again after a change in the reader. Months read in two ways would look like different copies.

On 22 December 2026 all the months from January 2018 to November 2026 were loaded: 107 files of the national platform and 107 of the regions. They were loaded again in step 2.2, with more fields. It took 33 minutes and the data takes 1.9 GB. No month was refused, and counting them again in another way found nothing missing.

| Without repeated entries | National platform | Regions |
|---|---|---|
| Versions | 3,957,655 | 1,916,612 |
| Tenders | 1,131,037 | 460,809 |

### What was known at each moment

The tables above have the answers: prices, bids and winners. The model and the tools of the agents do not read them. They use `past.py`, which has three tables without the future:

| Table | What it has |
|---|---|
| `tenders` | Every version of a tender, with its lots and documents, and nothing about the result |
| `published` | One row for each tender, as it was published. The model learns from it. `lots_from_later` marks the lots that were copied (D-026) |
| `awards` | Who won and for how much, for the history of companies and buyers |

Each row says from when it was known, and until when. This condition gives what was known at a moment:

```sql
known_from <= moment AND moment < known_until
```

```python
from datetime import UTC, datetime
from pathlib import Path
from tender_agents.past import open_past, tender_at

with open_past(Path("data/store/state")) as db:
    print(tender_at(db, 20417387, datetime(2026, 9, 15, tzinfo=UTC)))
```

- **Allowed fields.** Only the fields of a list are shown. A new field of the reader stays hidden until somebody adds it to the list.
- **No other way in.** A test fails if another program of `src/` reads the store or uses DuckDB (T2.11). Loading and checking the months are the only exceptions.
- **The history.** To use `awards` for a tender, compare its `known_from` with the one of the tender. An award that arrived later was not known.
- **A company.** `contracts_at(db, "B99344319", moment)` gives the public contracts that a company had won at a moment: date, title, lots, codes, buyer, price and length in days. What counts and what cannot be seen is in D-029. The national platform and the regions are two stores, so it is asked twice. It takes about 10 seconds and 600 MB with all the months.

With the 107 months of the national platform, `published` has 599,309 tenders since July 2020, 24,943 of them with copied lots. None has its own award in sight.

### What the price model learns from

`prepare(db)` of `prices.py` adds four tables to a database of `open_past`. With all the months it takes about half a minute.

| Table | What it has |
|---|---|
| `questions` | One row for each tender without lots, or for each lot, with what was known the day it was published. Open and simplified tenders for works, supplies and services, without framework agreements (D-033) |
| `answers` | The number of bids and the winning discount, and from when and until when that was known. The discount is on the last budget before the award. An impossible one is left empty, but its bids count |
| `history` | The usual discount and the share of single bids of each kind of purchase and of each buyer, on the first day of each month. A group with few awards is pulled to the general value, as if it had 20 more |
| `examples` | Each question with its history and the earlier contract of the same buyer for the same thing |

`answered(db, since, until, moment)` joins the examples with their answers, as they were known at a moment. An award that was corrected or withdrawn later counts as it was that day.

An award has no answer when it cannot be paired: two winners with a price each, or one lot of a tender that was published without lots.

`python -m training.rivals data/store/state` trains the two rivals (D-032) and writes their errors in `training/results/rivals.json`. It takes about a minute. Every program of `training/` reads with `training.rivals.read`, which has two locks:

- **The exam.** It refuses the months from June 2025 on (D-034). Only `training/exam.py` and `training/latest.py` can open it (T3.29).
- **The day of learning.** It asks for the moment, and `compare` refuses to learn from an award that was not known on the first day it is asked about (E-023).

### The price model

`python -m training.model data/store/state MODEL` trains the model (D-036, D-040), compares it with the rivals and writes `training/results/model.json`. `MODEL` is a folder, and there it leaves the two files of the model. It takes about six minutes, and the same data always gives the same files.

Before the trees, a linear regression turns the words of each title into three hints (D-039). `tender_agents.titles` adds the words, and `training/titles.py` learns how much each one weighs.

CatBoost gives the chance of a single bid. LightGBM has four groups of trees: the middle of the discount, and the ends that one winner in ten does not reach, that one in five passes and that one in ten passes. The two high ends go up by what was missing in the last twelve months of the learning, measured with trees that had not seen them (D-035).

`tender_agents.forecast` uses those files without LightGBM (D-037), and with the engine of CatBoost that the image carries (D-040):

```python
from pathlib import Path
from tender_agents.forecast import PriceModel

model = PriceModel(Path("MODEL"))
print(model.forecast(example))  # a row of the table `examples`, as a dictionary
```

An empty value is `None`. A tender without a budget has no forecast. Outside the image, the second argument of `PriceModel` is the file `libcatboostmodel.so`.

The system does not open a folder like that. It calls `released(folder)` of `tender_agents.release`, which first checks that the files are the ones of [`price_model.json`](../src/tender_agents/price_model.json), the record of the version in use (D-044). `python -m training.release MODEL VERSION LEARNT_UNTIL RESULTS` writes that record. The files are kept in the private bucket.

There are two versions (D-046):

| Version | What it knows | What it is for | Record |
|---|---|---|---|
| 2 | Until 1 June 2025 | The marks of the exam, and testing the agents | `price_model.json` |
| 3 | Until 1 December 2026 | Asking about future tenders | `price_model_latest.json`, without marks |

- `python -m training.latest data/store/state MODEL VERSION LEARNT_UNTIL` trains the model that knows everything until a day. It measures nothing.
- `python -m training.future data/store/state MODEL MONTH` keeps in `training/future/` what version 3 and the two rivals say of the IT tenders of a month that nobody has won (D-047). It takes about three minutes. A month that is in main never changes.

`explain(model, example)` of `tender_agents.explain` says why (D-041). It gives a start, which is what the model says on average of 40 real tenders of IT, and what each of six groups of facts adds to it: `title`, `buyer`, `purchase`, `earlier contract`, `size and dates` and `rules`. The sum is the forecast. It also gives what each word adds to the hints of the title. It takes about 7 seconds for each tender.

What the model is for, how much it misses in each kind of tender and where it should not be used is in [its card](model_card.md).

## 9. The documents

| File | What it does |
|---|---|
| `evaluation/choose.py` | Draws the tenders, with the conditions of D-028, and writes `evaluation/tenders.csv` |
| `evaluation/frameworks.py` | Adds ten framework agreements to the list, in groups of their own (D-028) |
| `src/tender_agents/documents.py` | Downloads that list with the limits of D-008 |
| `src/tender_agents/pdf.py` | Reads a document page by page and marks what it cannot read (D-027) |
| `src/tender_agents/apart.py` | Opens each document in a process of its own, with limits and without the keys (D-107). The system reads the tenders through it |
| `src/tender_agents/ocr.py` | Reads the letters of a page from its picture (D-052) |
| `src/tender_agents/alphabet.py` | Puts back the accented letters of the documents that do not say their alphabet (E-031) |
| `audit/documents.py` | Compares every page with a second reader, `pdftotext` |

`python -m tender_agents.documents evaluation/tenders.csv FOLDER` goes on where it stopped. The documents and `register.csv` stay in that folder, which is not published. Origen de los datos: Ministerio de Hacienda.

- **The register.** It has a line for each request, also for the failed ones. The limits of each day and of the total are counted with it, so they hold when the program starts again. Two programs cannot download at the same time.
- **Three failures in a row.** Everything stops, also the next time. A person looks at what happened and then uses `--after-stop`.
- **The fingerprint.** The platform publishes the SHA-1 of each document. A file with another one is not saved, and a document that is already in the folder is not asked for again. The register adds its SHA-256.
- **A page.** `read_document` gives its number, its text and its three marks, `unread`, `recognised` and `pictures`. A file that is not a PDF, or is damaged, gives a `DocumentError` and never an empty text. So does one that passes the limits of `apart.py`, or that makes the reader fail.
- **What is not seen.** The stamps of electronic signatures are not part of the text. A table drawn with lines and letters as shapes, on a page that has more text than table, has no mark.

## 10. The answer keys

| File | What it does |
|---|---|
| `evaluation/keys/` | One key for each development tender, written with the [labelling guide](labelling_guide.md) |
| `evaluation/exam_keys.txt` | The fingerprint of the key of each test tender, published before the exam (D-054) |
| `evaluation/tie_break_keys.txt` | The same for the 114 closed tenders that break the tie (D-101) |
| `evaluation/opened/` | The 134 keys that have judged, published when nobody could use them any more. Its README says how to check their seals. They are not used to improve the agents |
| `evaluation/exam_excluded.txt` | The fingerprint of the list of excluded companies of the test. The list is published after the final exam (D-084) |
| `evaluation/keys.py` | Checks that each sentence of a key is on its page and that its data are in the sentences |
| `src/tender_agents/quotes.py` | Says if a page has a sentence. The system also accepts one just after the "no" of a box (D-106), and the marks do not |
| `evaluation/compare.py` | Pairs the lines of two lists of the same tender, and says which ones agree, differ or are only in one |
| `evaluation/readers.py` | A paid reader looks for what is missing in a key (D-056). **It spends money** |
| `evaluation/readers/` | The model, the price and the brakes of the reader, and what it is asked |

`python -m evaluation.readers FOLDER TENDER... --work FOLDER --limit DOLLARS` shows the most that it could cost. It only pays with `--spend`. The keys of the exam are not with the development ones (D-054), so `--keys FOLDER` says where they are, and WORK has to be out of the repository too.

- **Nothing is paid twice.** Each answer is saved before it is used. When the program runs again, it goes on where it stopped. Changing the guide, the questions or the settings of the reader changes what is asked, and that is paid again. Correcting a key is free.
- **The limit is for all the runs.** It counts everything that was spent with the same `--work` folder. Each tender has its own limit too.
- **It stops at the first useless answer:** cut, without a list, or with nothing that can be used.
- **It changes no key.** The doubts are written in `WORK/<tender>.json`, and a person settles them with the document.

## 11. The marks

| File | What it does |
|---|---|
| `evaluation/grade.py` | Compares one list of a report with the key, line by line, and says what is right, wrong, missing or in doubt |
| `evaluation/score.py` | The marks of a system in all the tenders, with their intervals, and the rule that says which system stays |
| `evaluation/verdicts.json` | The doubts of the development tenders that a person has settled, with their reasons |

`make eval RUNS=folder PDF=folder` marks every system. RUNS has a folder for each system, and in it a file for each tender and repetition, such as `single/20846195.1.json`:

```json
{"report": {"requirements": [], "risks": [], "price": [], "documents": [], "absent": []}, "cost": 0.004, "seconds": 41}
```

The four lists have the same format as the keys, and `absent` has the kinds of requirement that are not asked for (D-061). It spends nothing.

- **What it writes in RUNS.** For each system, `<system>.score.json` with the marks and `<system>.mistakes.json` with the annex of mistakes. For all of them, `doubts.json` and `look_again.json`.
- **To settle a doubt,** its `answer` and `why` are filled in and it is copied to `evaluation/verdicts.json`. An answer without a reason is refused. If the line is the same as another one of the key, its `what` goes in `line`. `--verdicts` takes several files, and the first one wins: what a person says goes before the file of the judge. The doubt does not say which system wrote the line. If two systems say the same, it is asked once.
- **When a line is added to a key,** the old answers do not know it. `look_again.json` has the ones that left out a sentence that the key has now (E-041). Each one is read again. If it is the line of the key, the answer is now `same`. If not, it stays as it is, and it will be in the file the next time too.
- **When the program is sure.** It accepts another way of writing a value ("un (1) perfil" is 1), and never another figure. When it is not clear, it is a doubt and not a mistake.
- **Formulas** are compared by what they calculate for three bids. The text is never run as a program: only the four operations are allowed.
- **Who stays.** `python -m evaluation.score RUNS PDF --winner NEW OLD` applies the rule of section 9 of the [protocol](evaluation.md). It refuses if there are doubts, or if the two systems did not read the same tenders the same times.

**Another AI settles the doubts** (D-064). [`evaluation/judge.py`](../evaluation/judge.py) asks it, with the files of [`evaluation/judges`](../evaluation/judges). **It spends money.** `python -m evaluation.judge NAME DOUBTS PDF --work FOLDER --limit DOLLARS` shows what it would send, and only pays with `--spend`. With `--against SAMPLE` it says how often the judge agrees with a sample that is already settled. With `--again` it gets a note, for the doubts that it could not settle before (D-103): use another folder, and the limit of that folder is its own. The answers of all the judges are in the same folder, and the limit counts them together.

## 12. The single agent

| File | What it does |
|---|---|
| `src/tender_agents/single.py` | The ways of reading a tender: `whole`, `searching` and `groups` (D-062), and `twice`, which is `whole` and then a second look for contradictions (D-068) |
| `src/tender_agents/prompts/` | What the agent is asked. `report.md` is the same for all of them, and `contradictions.md` is only for the second look |
| `src/tender_agents/report.py` | Reads the report from the answer of the model. It corrects nothing |
| `src/tender_agents/citations.py` | Puts each sentence on the page where it really is, and says what it moved (D-067) |
| `src/tender_agents/company.py` | Compares the requirements with the public contracts of a company, and gives the advice (D-079 to D-083, D-087). It also adds the fixed warnings of D-085 and D-086 |
| `src/tender_agents/trace.py` | Writes down each step of a run (D-060) |
| `evaluation/companies.py` | Writes the contracts of the companies that won the practice tenders, or with `--excluded` the ones of the companies that were excluded. It is free |
| `evaluation/excluded.json` | The practice companies that did not meet a requirement, with what they lacked and the document that says it (D-084) |
| `evaluation/business.py` | Turns the advices into the business figures (D-077). It is free |
| `evaluation/run.py` | Runs the agent over the development tenders, or over the practice ones with `--companies`. **It spends money** |
| `evaluation/exam.py` | Checks that the exam can be opened, and opens it only once with `--open` (D-102). **It spends money** |
| `evaluation/tie_break.py` | The same for the closed tenders that break the tie of the exam (D-101). **It spends money** |

`python -m evaluation.run PDF --work FOLDER --limit DOLLARS` shows the most that it could cost. It only pays with `--spend`. The reports are left in `FOLDER/runs`, ready for `make eval`.

- **Nothing is paid twice.** A run that is finished is not repeated. One that was cut goes on with the answers that it had already paid.
- **It stops** when the limit of all the runs is reached, when the provider does not answer, or when more than three runs fail.
- **A useless answer has two more chances (D-105).** The last one starts from the original question, without the bad answers in front. Then the run is an empty report with its reason, and it counts as zero. It does not disappear from the mean.
- **What the agent did** is in `FOLDER/runs/<way>/traces/`: the pages, the tokens and the cost of each step, without the text of the tender. The answers of the model are in `FOLDER/answers`, out of the repository.
- **The tenders of the exam are refused.** Only the ones with a key in the repository can be used, or the ones of `evaluation/practice.txt` and `evaluation/excluded.json` with `--companies` (D-078, D-084).
- **The business figures** come out with `python -m evaluation.business FOLDER/runs/<way> --checked FILE`. FILE says, for each company, if a person found the advice right. With `--excluded` and the folder of the excluded companies, it also says one by one which ones were helped.

## 13. The tools

The single agent and the team have the same ones (D-088, D-089).

| File of `src/tender_agents/` | What it does |
|---|---|
| `tools.py` | What an agent asks for: `search` says which pages have some words, and `read_pages` opens 12 pages at most. It writes down which ones were opened |
| `record.py` | What the program asks for: `contracts` of a company and `price` of a tender, as they were on the day the tender was published |
| `mcp_server.py` | The same tools for other programs, through MCP. The image does not have its library |

```python
from pathlib import Path
from tender_agents.record import Record

# MODELS has the folders version_2 and version_3
record = Record(Path("data/store"), Path("MODELS"))
print(record.price(21025398))
print(record.contracts(21025398, "B82387770"))
```

- **Nobody gives a date.** Each request looks for the day of the tender by itself.
- **The version of the price model** is the newest one that had learnt nothing after that day. If there is none, it refuses.
- **A wrong request** says how to ask well, and the record does not repeat what was asked (E-062). The agent goes on.
- **How long it takes.** The contracts of a large company, between 5 and 22 seconds. The first price, about half a minute and up to 7.4 GB of memory, and the next ones less than a tenth of a second. Phase F6 has to prepare those data before.

To use the tools from a program that speaks MCP, this is the command that it has to start. DOCUMENTS has a folder for each tender, with its PDF files:

```
uv run python -m tender_agents.mcp_server data/store MODELS DOCUMENTS
```

## 14. The team

It was compared with the reinforced agent and did not win, so it is not the system that goes on (D-104). It stays here with its tests.

| File | What it does |
|---|---|
| `src/tender_agents/team.py` | The three readers, the program that joins them and the reviewer (D-091, D-095), run by LangGraph (D-092) |
| `src/tender_agents/joining.py` | Puts together what the readers say. A line is left out only if it adds nothing to another one |
| `src/tender_agents/prompts/access.md`, `money.md` | What the first two readers are asked. `line.md` says how to write a line |
| `src/tender_agents/prompts/report.md`, `contradictions.md` | What the general reader is asked, in two calls. They are the ones of the single agent |
| `src/tender_agents/prompts/review.md` | What the reviewer is asked |

```
          ┌─ access ───────────────────┐
          ├─ money ────────────────────┤
tender ───┤                            ├─── join ─── review ─── report
          ├─ general                   │
          └─ general, contradictions ──┘
```

- **The program decides the order,** and never a model. There is no way back, so it cannot go round and round.
- **The reviewer needs a proof.** It can only throw out a warning with a sentence that is really in the tender, and the program checks it. What it throws out is in `dropped`, with its reason, and is not deleted.
- **If something fails.** Without the reader of the access there is no report. If the one of the money or one of the two calls of the general one fails, the report goes on, and `missing` says which. If the reviewer fails, all the warnings stay, and `missing` says it (D-094).
- **Starting again** pays only for the answers that are missing.
- **Its limits** are the ones of the single agent: the same money and calls for each report, shared by all of them. A call that does not fit waits for the others to give back what they did not use (E-064).

### The person who approves

`src/tender_agents/approval.py` keeps each report until a person approves it (D-096 to D-099). `final()` is the only way to get an approved report, and it refuses without that.

| What is done | What it does |
|---|---|
| `Approval.open(...)` | Leaves the report waiting, in a file with the number of the tender and the fingerprint of its documents |
| `case()` | How it is now, with what is left to answer (`pending`) and the lines whose sentence was not found (`unproven`) |
| `answer(...)`, `correct(...)` | What the person says of each line. A new sentence has to be in the tender |
| `advise(...)` | Makes the advice again if a requirement changed. **It spends money** |
| `published(...)` | What the Platform says today: other documents, or another deadline |
| `approve(...)`, `reject(...)` | The end. Only one fits, and the next person is told who did it and when |

The file is read from the start each time, so any program can go on with it days later.

`python -m evaluation.run PDF --work FOLDER --limit DOLLARS --ways team` measures the team. **It spends money** with `--spend`. `elapsed` is how long the report took, which is less than `seconds`, the sum of all the answers.

`--ways reinforced` measures the reinforced single agent ([`evaluation/reinforced.py`](../evaluation/reinforced.py), D-090). It joins two runs of `twice` that are already in the same folder, and it only asks the reviewer. The two readings are counted in its cost and in its time, without the companies that the single agent compared. With three readings it makes three reports: the first with the second, the first with the third, and the second with the third.

`python -m evaluation.exam EXAM PDF STORES --work FOLDER --limit DOLLARS` checks that the exam can be opened, for free ([`evaluation/exam.py`](../evaluation/exam.py), D-102). With `--open` it opens it, only once, and **it spends money**. If it is cut, the same order goes on with what is missing. EXAM is the folder with the keys, which is out of the repository.

`python -m evaluation.tie_break KEYS PDF STORES --work FOLDER --limit DOLLARS` does the same with the tenders of the tie-break ([`evaluation/tie_break.py`](../evaluation/tie_break.py), D-101). It needs `evaluation/tie_break_keys.txt`, with the fingerprint of each key, and it does not read anything if a program of the agents or a library has changed since the exam. So until then, the updates of the libraries have to wait.

## 15. Private data

The public records name the winner of each contract, who can be a person. No tax number of a person is published in this repository, and a test looks for them in every file (T1.3). The data store does not keep them either: neither the number nor the name of a person who wins, nor a number written inside a text (T2.6).
