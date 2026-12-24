# Tests

Every test of the project, what it protects and its history. T1.4 keeps this page in step with the code.

## How a test is added

1. It is reviewed before it is proposed: can it be stronger, and can it get in the way of normal work? When money is at stake, the code is attacked first, and the proposal says what was found (E-010).
2. Juan approves it before it is written.
3. It is reviewed again once it is written, and it has to be seen failing: what it protects is broken on purpose.
4. It gets a row here and a line in the history.

A good test here is strong and not rigid:

| Strong | Not rigid |
|---|---|
| It names the real failure it catches | It includes a correct case that has to pass |
| It uses real data where it can | Its false alarms are measured with real data |
| It protects against a family of errors, not one case | It checks the result, not the inner details |
| It has been seen failing | An exception is possible when it is written down with its reason |

A test has a number such as T1.1, written in a comment just above each of its functions. The first figure is the phase.

## Catalogue

### Phase F1. Foundations

| ID | What it protects | Where |
|---|---|---|
| T1.1 | A key cannot be committed. Three made-up OpenRouter keys are refused: in a variable, loose in the code and in a header. The same files without the key enter, and so do two texts that only look like a key: the real SHA-256 fingerprints of the audit and the example of a manual | `tests/repository/test_commits.py` |
| T1.2 | Careless code cannot be committed: a badly formatted file and a type error are refused, and correct code enters. No Python file escapes the checks, except a short list with its reasons | `tests/repository/test_commits.py` |
| T1.3 | Nothing private or heavy is published: no PDF except one exact file (D-014), no compressed data and no tax number of a person. Files are recognised by their content, not by their name | `tests/repository/test_contents.py` |
| T1.4 | This catalogue is true: every test has a row and every row has a test | `tests/repository/test_catalogue.py` |
| T1.5 | A real document is read page by page: the announcement of a tender in the official gazette has 3 pages, and its reference, its deadline and the day it was sent are each on the right one. It is read twice: directly, and inside the image as Lambda runs it, without network, privileges or a disk to write on | `tests/image/test_image.py` |
| T1.6 | The image answers as in AWS Lambda, tried with the official emulator and two requests in a row, because Lambda uses the same container again | `tests/image/test_image.py` |
| T1.7 | No forgotten secret enters the image. Made-up keys and data are left in the main folder and inside `src`, the image is built, and they must not be in any of its layers or its history (E-007) | `tests/image/test_image.py` |
| T1.8 | The image carries only what it needs: no development tools and at most 400 MB (241 MB today, without the price model, D-040). A higher limit needs its reason in the decisions | `tests/image/test_image.py` |
| T1.9 | No test can spend money. A call to OpenRouter is refused while the tests run, also from a program that a test starts, and other addresses still work. No workflow of CI reads a key (E-008) | `tests/conftest.py`, `tests/repository/test_money.py` |
| T1.10 | CI checks the same as `make check`, for every pull request. No step hides a failure, no job can be left out, and each one stops after 10 minutes | `tests/repository/test_ci.py` |
| T1.11 | Each of the two minimums of coverage stops a change by itself (D-016). It runs `make coverage` on a small made-up project: everything tried, half of the branches not tried, and new lines not tried | `tests/repository/test_coverage.py` |
| T1.12 | A serious vulnerability with a fix stops a change (D-015), tried with a real one of PyYAML 5.3. A written exception lets it pass until its date, and not after | `tests/image/test_scan.py` |
| T1.13 | The documents do not contradict each other. Every link between them arrives, every decision and every error is in its index, and every number that is mentioned exists, also in the code. Links to other sites are not visited | `tests/repository/test_documents.py` |
| T1.14 | The limits of money hold (D-019). A loop, many reports at once, a program that dies halfway, accounts left half written and a cost that cannot be believed never pass 0.10 $ per report or the limit of the round. The longest tender of the audit still fits on the worst day, and a report that is stopped does not stop the others | `tests/client/test_limit.py` |
| T1.15 | A failed call does what was decided (D-018): refused, it waits and then uses the backup; lost, it is asked again once and counts as spent; with an error that waiting does not fix, it stops at once | `tests/client/test_backup.py` |
| T1.16 | No call leaves without a fixed provider, a maximum price and a maximum length, and no other file can call the model. The model and the provider change only in the configuration, which travels in the image | `tests/client/test_brakes.py`, `tests/image/test_image.py` |
| T1.17 | A recorded answer is repeated without paying, and a question that changed is never answered with an old one nor paid without asking. The real reading of the BOE announcement, paid on 22 December 2026, is repeated whole, our prices match its invoice, and the imitation answers with the same shape | `tests/client/test_recordings.py` |
| T1.18 | The key is never written: not in the logs, the accounts, the recordings or the messages of any failure | `tests/client/test_key.py` |

T1.14 to T1.18 use an imitation of OpenRouter on the same machine, `tests/client/imitation.py`, because the real one cannot be asked to fail. It keeps its own bill, so the client is not judged by its own accounts.

### Phase F2. Data

| ID | What it protects | Where |
|---|---|---|
| T2.1 | A tender is never counted twice. A month loaded twice leaves the same data, a corrected month replaces the old one, and an entry that is in two months counts once, with the first time it was seen, whichever month is loaded first | `tests/ingest/test_store.py` |
| T2.2 | The past is not lost. Two copies with the same time and different content are both kept, each with the time of the file that brought it (E-013) | `tests/ingest/test_store.py` |
| T2.3 | A damaged file does not enter, and the month that was there stays. Tried with a file that is cut, empty or a web page, with one bad record, with about 800 damaged bytes one by one (E-015), and with the program killed at every step that moves files | `tests/ingest/test_store.py` |
| T2.4 | Only a whole file is kept as an original. A download that is cut is tried again, up to three times. An original is never written over, a month that is not over is not downloaded, and a month that fails does not stop the others | `tests/ingest/test_download.py` |
| T2.5 | Nothing is lost on the way. The values of a real tender with two lots and of a real contract under a framework agreement are the ones read by hand, and `make recount`, which counts a month again in another way, notices when something is missing | `tests/ingest/test_store.py` |
| T2.6 | Nothing of a person is kept: neither the number and name of a person who wins, nor a number written inside a title, a document or a buyer. Those of companies stay, also when the platform labels their number as "others" (E-016). The person is made up, because a real one cannot be published | `tests/ingest/test_store.py` |
| T2.7 | A broken month does not enter, the message says what fails, and the month that was there stays. Tried without weights, budgets, documents or company numbers, with prices multiplied by 100 and with a new code. A month with one strange tender enters, and a real change of the platform is accepted by writing the reason (D-024) | `tests/ingest/test_checks.py` |
| T2.8 | Each strange value has its mark, the marks are the only ones, and the value is not touched. Each of the 11 rules has a real tender that breaks it, and four real tenders that look strange and are right have no mark | `tests/ingest/test_checks.py` |
| T2.9 | The checks give no false alarms. None of the 214 real months is refused, and 12 ways of breaking a real month are. A month with half of its records is only a notice | `tests/ingest/test_checks.py` |
| T2.10 | Nobody sees the future. The files of twelve real tenders arrive one by one, and after each one the data made only with them says the same as all the data asked about that moment. An award with an old time is not seen before it arrives, a tender whose award is already known is not published, and one that is opened again without a winner is (D-025) | `tests/ingest/test_past.py` |
| T2.11 | Only what is allowed is seen. The price, the bids, the winner and the appeals are never in a tender, a field that the reader starts to keep is hidden, and no other program of `src/` reads the store | `tests/ingest/test_past.py` |
| T2.12 | The lots are copied only when the platform did not give them, with a mark and without prices or winners, and all of them, not only the first one that was awarded. A tender of 2026 whose lots came later gets none (D-026) | `tests/ingest/test_past.py` |
| T2.13 | The answer is always the same: loading the months in another order, or twice, changes nothing | `tests/ingest/test_past.py` |
| T2.14 | A page whose text is not in the file never passes for good: it has one of the two marks, `unread` or `recognised`. The announcement of the gazette is turned into photos of paper, also with a stamp of text or with only a few lines, and into the three things seen in real documents: letters drawn as shapes, control codes and a table pasted as a picture. The announcement as it is, turned, trimmed, with a logo and a bar code on every page, or as a scan that already has its text, has no marks | `tests/documents/test_pdf.py` |
| T2.15 | A file that is empty, cut or not a PDF gives an error and never an empty text, and a giant sheet does not fill the memory | `tests/documents/test_pdf.py` |
| T2.16 | The platform is never asked too much (D-008): 10 seconds between requests, 100 in any 24 hours, 300 tenders, and a stop after three failures in a row until a person looks. Also when the program starts again, and with two programs at once | `tests/documents/test_download.py` |
| T2.17 | A document is asked for once, and it is saved only if its fingerprint is the one that the platform publishes. Refused, moved, cut, changed, endless or interrupted, it does not enter and the request counts. No other site is asked | `tests/documents/test_download.py` |
| T2.18 | The exam is clean (D-028): 20 tenders and 2 framework agreements from June to September 2026, and 200 and 8 for the automatic checks, without repeated tenders or documents. None of the 22 appears in another file of the repository | `tests/repository/test_exam.py` |
| T2.19 | No contract comes from the future (D-029). The files arrive one by one, and after each one the contracts of every company are the same with and without the later files. An award that was withdrawn a year later counts until that day | `tests/ingest/test_company.py` |
| T2.20 | Each contract is counted well: each lot for its winner, a repeated award once, the vote of the board never, a framework agreement with its mark, the year 0024 as 2024, and the first day it was known when there is no date or it is impossible. The values were read by hand in the original records | `tests/ingest/test_company.py` |
| T2.21 | What is not known is not made up. A company without public contracts has an empty list, a contract of a joint venture is not given to a partner, and a filler such as B88888888 is not a company (E-020) | `tests/ingest/test_company.py` |
| T2.22 | The figures of the exploration are right and do not see the future (D-030). Each award goes with its own budget, the corrected one if there was a correction. No tender from June 2026 on enters, nor one published when its winner was known. The error is the same when it is calculated apart in Python, and the earlier contract is of the same buyer, for the same thing and already known that day (E-021) | `tests/ingest/test_exploration.py` |
| T2.23 | The accented letters are the ones that a person sees (E-031). The announcement of the gazette, in a file that does not say its alphabet, is read with all its accents and without marks, and so is each letter of Spanish and Catalan. In a file that joins several, the pages and the stamps that were right do not change, nor do "col·legi", "Òrgan" or "500 £". A page that cannot be put right has a mark | `tests/documents/test_alphabet.py` |

T2.1 to T2.13 and T2.19 to T2.22 use real records, described in [the page of the fixtures](../tests/fixtures/README.md), and an imitation of the server of the platform on the same machine. `make recount MONTH=202611` does the comparison of T2.5 with a whole month. It needs the original and takes about a minute, so it is not part of CI.

### Phase F3. The price model

| ID | What it protects | Where |
|---|---|---|
| T3.1 | Nobody sees the future. The files of 24 real tenders arrive one by one, and after each one the price model knows the same, with only them, as with all the data asked about that moment. The only thing copied from later are the lots of the old tenders, and the first whole list counts (D-026) | `tests/ingest/test_prices.py` |
| T3.2 | The answers are what happened. The values were read by hand. The discount is on the last budget before the award, an impossible one is empty but its bids count, and the tenders that cannot be paired or that the model does not learn from are out (D-033). The clock of the machine changes nothing | `tests/ingest/test_prices.py` |
| T3.3 | What was usual before is well calculated. The figures of every kind of purchase and every buyer in every month, and the earlier contract, are the same when they are calculated apart in Python. An award that was corrected counts as it was that day | `tests/ingest/test_prices.py` |
| T3.4 | The rivals play fair (D-032). The rule is the one written by hand. The answers and the other tenders that are asked change nothing. The regression does not depend on the order of the awards (E-022) and uses every fact it is given | `tests/training/test_rivals.py` |
| T3.5 | The score and the margin are right. The score is the one calculated apart. More lots of the same tenders do not make a result look safer, and between two models that are the same the margin gives a false alarm about 5 % of the times | `tests/training/test_rivals.py` |
| T3.6 | Nobody cheats by accident. The months of the exam are refused (D-034), and so is learning from awards that were not known yet (E-023). No other program of `training/` reads the data by itself | `tests/training/test_rivals.py` |
| T3.7 | The system says the same as LightGBM and CatBoost, without them (D-037, D-040). It is compared with 399 real awards, and with the same ones with empty facts, unknown names, absurd values and absurd titles. Without a budget there is no forecast | `tests/training/test_model.py` |
| T3.8 | The range is honest (D-035). If the discounts of the last year go up or down by two points, the high end moves by two, which does not happen if the trees had already seen that year. It is passed as many times as it says, it is written in whole points, and the middle is always inside | `tests/training/test_model.py` |
| T3.9 | The model learns, and it can be repeated (E-024). The same awards give the same file, byte by byte. It uses every fact, an award without discount teaches nothing about it, a name with few awards counts as unknown, and what it is asked changes nothing | `tests/training/test_model.py` |
| T3.10 | The whole program, from the records to the result. It learns and is asked with the months it can, the saved file misses the same as what was measured, and an advantage means to miss less | `tests/training/test_model.py` |
| T3.11 | The price model works inside the image, without LightGBM, CatBoost or network and with the memory of AWS Lambda | `tests/training/test_model.py` |
| T3.12 | The hint of a title does not know how its award ended (D-039). The results of 25 real awards are changed: their own hints and the ones of their lots stay the same, and the ones of the other periods move | `tests/training/test_titles.py` |
| T3.13 | The words of a title are well counted. The sum is the one made by hand, capitals, accents, numbers and repeated words change nothing, the title of the tender is not mixed with the one of the lot, and the system adds as the training does | `tests/training/test_titles.py` |
| T3.14 | A broken model gives an error and never a number: a file that is missing, empty, cut or another thing, and a model that learnt with other facts (D-040) | `tests/training/test_model.py` |
| T3.15 | The buyer with the sector only moves the range, and neither the chance of a single bid nor the middle of the discount (D-038) | `tests/training/test_model.py` |
| T3.16 | The figures of the price model in the documents are the ones of the saved results (E-025) | `tests/training/test_results.py` |
| T3.17 | The reasons of a forecast add up to it (D-041), in 20 real tenders, whole and without title, buyer, days or earlier contract. The words add up to the hints of the title, and the tenders it is compared with are 40 different real ones of IT | `tests/training/test_explain.py` |
| T3.18 | Each group of facts gets its fair part: the mean of what the answer moves when it enters, in the 720 orders. A group that is the same in all the tenders gets zero | `tests/training/test_explain.py` |
| T3.19 | Each fact of the model is in one group of the explanation, and only in one | `tests/training/test_explain.py` |
| T3.20 | Each kind of IT tender is well counted for the card of the model: the awards are counted again one by one, also the ones at the limit of a group. The ones without a discount count only for the bids, other sectors do not count, and small groups are left out | `tests/training/test_groups.py` |
| T3.21 | The exam of the price model is opened only once (D-043). The second time it is refused before reading anything and the results stay as they were, and a rehearsal never writes them | `tests/training/test_exam.py` |
| T3.22 | The exam is clean: with real records read by hand, it learns only from what was known on the first day, asks only about its twelve months, and keeps the model before knowing its marks | `tests/training/test_exam.py` |
| T3.23 | The model stays only if it beats both rivals in IT with the whole interval, and a tie is not enough (D-032). The doubtful zeros are left out only of the discount | `tests/training/test_exam.py` |
| T3.24 | Only the model of the record answers (D-044). With one bit changed, a file missing, a file of another version, or a record without a file, there is an error and never a number | `tests/training/test_release.py` |
| T3.25 | The record of the version in use says the truth: until when it learnt, from how many awards, and its marks in the exam | `tests/training/test_release.py` |
| T3.26 | No program of the system opens the price model without checking its fingerprint, and the record is inside the image | `tests/training/test_release.py` |
| T3.27 | The model that is used learns from everything known until the day asked, and nothing else (D-046). If the store lacks a month or ends early, or the day is before the end of the exam, it refuses and writes nothing | `tests/training/test_latest.py` |
| T3.28 | Its record says that it has no marks, never takes the ones of the exam, and has the fingerprints of its files | `tests/training/test_latest.py` |
| T3.29 | Only two programs can read the months of the exam: the exam, and the model that is used, which measures nothing | `tests/training/test_latest.py` |
| T3.30 | The model is only asked about IT tenders and lots that nobody has won, and no answer reaches the file (D-047). A lot waits although another one of its tender has a winner. A tender that nobody bid for does not wait | `tests/training/test_future.py` |
| T3.31 | What is kept is what the model and its rivals said. The rivals learn from the same awards as the model, and nothing is measured | `tests/training/test_future.py` |
| T3.32 | A month that was kept, is not complete, was already known to the model or is badly written is refused, and another model too. A run that stops halfway leaves no month behind | `tests/training/test_future.py` |
| T3.33 | A month that is in main never changes: it is compared with main and with its whole history. New months can enter | `tests/repository/test_future.py` |

T3.1 to T3.3, T3.10 and the last part of T3.6 use real records, and the others a draw of 1,665 real awards. Both are in [the page of the fixtures](../tests/fixtures/README.md). No test asks a model for a mark, so changing the model breaks none. T3.7 to T3.15 and T3.17 to T3.19 train small models, because the real ones need hundreds of thousands of awards. T3.20 draws its forecasts at random, because it only checks how they are counted.

### Phase F4. The agents and their exam

| ID | What it protects | Where |
|---|---|---|
| T4.1 | A sentence is accepted only if its page says it. On the three pages of a real announcement, everything printed is accepted and any figure that is changed is refused, one by one. Spaces, accents, capital letters and cut words do not matter. A sentence that leaves out the "no" before it, starts inside a figure, jumps over something or is on another page is refused | `tests/documents/test_quotes.py` |
| T4.2 | The program finds the mistakes of an answer key: a real key is broken in 27 ways, such as another page, a figure that is not in the sentence, an empty line or the same line twice. The key as it is has no problems, and neither has one with a lot or with a calculated amount. A contradiction without a good level is told, and so is a level in any other line (D-058) | `tests/evaluation/test_keys.py` |
| T4.3 | No answer key has changed since it was checked with its documents, which are not in the repository | `tests/evaluation/test_keys.py` |
| T4.4 | The whole way, with real PDF files: a good key is approved, and it loses the approval when a line is moved to another page. Checking one key does not touch the others. The documents are found with either of their two names, and one that is missing is told | `tests/evaluation/test_keys.py` |
| T4.5 | A page without text is read from its picture, in its place, with 90 % of its words or more and with the `recognised` mark. Tried with the announcement of the gazette as photos: three pages, nine, on giant sheets, with a stamp that has its own text, and with a text of only codes. The pages that had text do not change (D-052) | `tests/documents/test_ocr.py` |
| T4.6 | When the program is not sure, it says so. Photos that are blurred, upside down, dirty, with only noise or with only a clean heading, and drawn letters, stay `unread` and without any text | `tests/documents/test_ocr.py` |
| T4.7 | The pictures do not fill the memory: a long document is looked at a few pages at a time, and a giant sheet is reduced | `tests/documents/test_ocr.py` |
| T4.8 | The photos are read, with their mark, inside the image as Lambda runs it, without network, privileges or a disk to write on | `tests/image/test_image.py` |
| T4.9 | Two lists of the same tender are compared without taking one thing for another. With the lists of the 20 real keys: told with half of the sentence, with only one of its places or with the amounts in another form, each line finds its pair. With one figure changed, or on another page, it is always a doubt. Nothing that only one list has is lost | `tests/evaluation/test_compare.py` |
| T4.10 | The paid reader, from the documents to the doubts, with an imitation of OpenRouter and with the keys out of the repository. It gets every page once, with its number. A sentence that is not on its page is thrown away and a wrong figure is told. A tender without requirements does not stop the others | `tests/evaluation/test_readers.py` |
| T4.11 | The reader never costs more than what was allowed. Nothing is paid without the order, an answer is not paid twice even if the key is corrected, the limit adds all the runs, and a useless answer stops everything. If the cheap route is busy it waits and stops, and it never pays the double price. The answers are never kept in the repository (D-054) | `tests/evaluation/test_readers.py` |
| T4.12 | The reader does not see the key, and the guide does not give away the answers of the tender that is being read | `tests/evaluation/test_readers.py` |
| T4.13 | A perfect report gets the highest mark, and an empty one gets nothing. With the 20 real keys as reports, in any order: each mark of the protocol is 100 % and there are no doubts. Writing the same in another way ("120.000 €", "un (1) perfil", "Sobre II"), saying it twice or saying a contradiction in the other order changes nothing | `tests/evaluation/test_grade.py`, `tests/evaluation/test_score.py` |
| T4.14 | Mistakes put on purpose are seen, and each one costs what the guide says. In the real keys, each figure is changed, each line and each datum is taken out, and words such as "hasta" or "sin" are added. A wrong figure is never right. Neither is a line that only looks like one of the key, a sentence that is not on its page, another envelope, or saying that nothing is asked for | `tests/evaluation/test_grade.py`, `tests/evaluation/test_score.py` |
| T4.15 | The doubts. The final mark is always inside the range that was told before settling them, tried with 50 random sets of answers in three tenders. A doubt is asked once and does not say who wrote the line. An answer without a reason, or that is not possible, is refused | `tests/evaluation/test_score.py`, `tests/evaluation/test_grade.py` |
| T4.16 | The final mark and who wins. Each requirement is worth the same (D-059). The interval tells luck from a real improvement. Each one of the four conditions can stop a new version, and a tie is for the one that was there. Nobody wins with doubts, with other tenders or with fewer repetitions. The whole way is tried from the files to the winner, with a real PDF | `tests/evaluation/test_score.py` |
| T4.17 | A price formula is right if it gives the same points, in whatever way it is written. Another formula is wrong. One that cannot be worked out is a doubt, and no text of an agent is ever run as a program | `tests/evaluation/test_grade.py` |

No test can see that a requirement is missing from a key, or that a document is in the wrong envelope. The readers and the review of Juan are for that (D-010).

## History

| Date | Tests | Change | Why |
|---|---|---|---|
| 2026-12-22 | T1.1 to T1.4 | Written (step 1.1) | First version |
| 2026-12-22 | T1.5 to T1.8 | Written (step 1.2) | First version |
| 2026-12-22 | T1.3 | One exact PDF is accepted, by its fingerprint | T1.5 needs a real document that can be published (D-014) |
| 2026-12-22 | T1.9 to T1.12 | Written (step 1.3) | First version |
| 2026-12-22 | T1.13 | Written (step 1.4) | In `credit-risk-mlops`, 7 of 1,061 links between documents lead nowhere |
| 2026-12-22 | T1.14 to T1.18 | Written (step 1.5) | First version. The review with the tests written broke 29 things on purpose. Three were not noticed at first: the limit of calls, the turns on the accounts and an infinite cost. Those tests were made stronger, and now all 29 are noticed |
| 2026-12-22 | T1.17 | Real answers added | The first measurement was paid (step 1.5) |
| 2026-12-22 | T2.1 to T2.6 | Written (step 2.1) | First version. The review broke 35 things on purpose. Four were not noticed at first: the recovery of a month before loading it, a broken page that is skipped, the reason of a failed download and entries that disappear from the recount. Those tests were made stronger, and now all 35 are noticed. Writing them found E-015 |
| 2026-12-22 | T1.16 | The download of the monthly files is allowed | It is the second file that uses the network. It is free and has no key |
| 2026-12-22 | T2.7 to T2.9 | Written (step 2.2) | First version. The review broke 26 things on purpose. Four were not noticed at first: a field that is lost only in part, a month with few records, the budget of a lot and a tender that nobody won. Two real tenders were added for the last two, and now all 26 are noticed |
| 2026-12-22 | T2.5 | A contract under a framework agreement and five new fields | Without them, those contracts look like open tenders (E-017) |
| 2026-12-22 | T2.6 | Company numbers with another label | They were thrown away (E-016) |
| 2026-12-22 | T2.10 to T2.13 | Written (step 2.3) | First version. The review broke 27 things on purpose. Six were not noticed at first, and five real tenders were added for them. Looking for one of those tenders showed that in 2021 the lots appeared one by one, as each was awarded, so the longest list is copied and not the next one (D-026) |
| 2026-12-22 | T2.14 to T2.18 | Written (step 2.4) | First version. The review broke 48 things on purpose. Seven were not noticed at first: the hyphen at the end of a line, small icons and scans with their text that would have been marked, failed requests left out of the 100 of a day, the stop after a person has looked (two ways), and the reason of a refusal |
| 2026-12-22 | T1.16 | The download of the documents is allowed | It is the third file that uses the network. It is free and has no key |
| 2026-12-22 | T2.19 to T2.21 | Written (step 2.5) | First version. The review broke 23 things on purpose. Four were not noticed at first: a contract under a framework agreement marked as the agreement, a date refused on the day it was known, the vote of the board counted as an award, and a line of code that was not needed and is gone. Three real tenders were added, for the vote and for two impossible dates. Asking all the data about a made-up company showed the filler numbers (E-020), and two more tenders were added |
| 2026-12-22 | T2.22 | Written (step 2.6) | First version. The review broke 20 things on purpose. Five were not noticed at first: how much a small group is pulled to the general value, an earlier contract of another buyer or for another thing, and two that change nothing with these tenders. Other tenders were chosen for the first three, and 18 are noticed. Choosing them found E-021 |
| 2026-12-23 | T2.18 | Two more groups, with ten framework agreements | The agents have to be tried with them too (D-028). Seven lists broken on purpose are noticed |
| 2026-12-23 | T3.1 to T3.6 | Written (step 3.1) | First version. The review broke 77 things on purpose. Fourteen were not noticed at first. For twelve of them, the tests were made stronger and four real tenders were added. One was a condition that was never needed, and it is gone. The last one is that only the budgets from before the award count: in all the data no tender has another one after it, so nothing real can try it, and it stays as a precaution. A test was added to T3.4, because a regression that ignores a fact, or learns almost nothing, was not noticed |
| 2026-12-23 | T3.7 to T3.11 | Written (step 3.2) | First version. The review broke 57 things on purpose, and ten were not noticed at first. Nine are noticed now. The most serious was that the correction of the range could use awards that were not known yet. The last one is the setting that makes LightGBM repeat itself: here it gives the same without it, and it stays as a precaution |
| 2026-12-23 | T3.12 to T3.16 | Written (step 3.3) | First version. The review broke 41 things on purpose, and six were not noticed at first. The most serious was that the trees could learn from hints that had seen the answer, because the test looked at the regression and not at what the trees receive. The others were two hints in the wrong place, the number of bids without its logarithm, the base, the rarity of a word, and the titles of the tender and of the lot swapped in the table. The tests were made stronger, and now all 41 are noticed |
| 2026-12-23 | T3.2 | The titles of the lots are read too | The price model reads them (D-039) |
| 2026-12-23 | T3.7, T3.11 | CatBoost and absurd titles | It gives the chance of a single bid (D-040) |
| 2026-12-23 | T1.8 | The limit goes from 250 to 400 MB | The engine of CatBoost and its model (D-040) |
| 2026-12-23 | T3.17 to T3.19 | Written (step 3.3) | First version. The review broke the explanations in 20 ways, and two were not noticed: a file with fewer tenders to compare with, both when it is written and when it is read. Now T3.17 looks at them |
| 2026-12-23 | T1.10 | The longest time of a job goes from 5 to 10 minutes | A slow machine of GitHub needed more than 5 (D-042, E-027) |
| 2026-12-23 | T3.20 | Written (step 3.3) | First version. The review broke the count in 18 ways. One was not noticed: a group whose awards are enough only if the ones without a discount are counted too. Now it is tried with ten different minimums |
| 2026-12-23 | T3.16 | It also reads the results of the exam, and the card has the figures of the exam | The exam was opened (D-043) |
| 2026-12-23 | T3.21 to T3.23 | Written (step 3.4) | First version. The review broke the program of the exam in 22 ways, and four were not noticed: asking about later months, awards that were known late left out, the verdict taken from all the sectors, and a wrong count of the published tenders. Now T3.22 looks at them |
| 2026-12-23 | T3.24 to T3.26 | Written (step 3.4) | First version. The review broke the check and the record in 15 ways, and all were noticed |
| 2026-12-23 | T3.16, T3.25 | Changed (D-045) | They follow the second reading of the exam. T3.16 also checks that the first one is still told |
| 2026-12-23 | T3.27 to T3.29 | Written (step 3.4) | First version. The review broke the program and the record in 25 ways, and all were noticed. It also made the tests ten times faster |
| 2026-12-23 | T3.30 to T3.33 | Written (step 3.4) | First version. The review broke the program and the guard in 32 ways. Four were not noticed: an award of a whole tender with lots, what the rivals knew (two ways) and the last day of the data. All of them are now |
| 2026-12-24 | T4.1 to T4.4 | Written (step 4.1) | First version. T4.4 was added because Juan asked if three were enough. The review broke the two programs in 42 ways, and nine were not noticed at first: the most serious were that both documents of a tender could be the same file, and that checking one key could erase the approval of the others. Now all 42 are noticed |
| 2026-12-24 | T4.5 to T4.8 | Written (step 4.1) | First version. Writing them found two mistakes: the image did not have the file of Spanish (E-029), and a page of noise passed as read (E-030). The review broke the code in 14 ways, and two were not noticed at first: the codes of a page mixed with what was seen, and the mark that the command prints. Now all 14 are noticed |
| 2026-12-24 | T2.14 | Photos can have either of the two marks | Most photos are read now (D-052). Which mark each one gets is the subject of T4.5 and T4.6 |
| 2026-12-24 | T2.23 | Written (step 2.4) | First version. The review broke the code in 56 ways, and four were not noticed at first: a document with "ú" and without "ó", a heading with only capitals, a word that starts with "á", and a page with two fonts and hidden codes. Now all 56 are noticed |
| 2026-12-24 | T4.9 to T4.12 | Written (step 4.1) | First version. Writing T4.9 showed that figures that repeat were compared as if they did not. The review broke the code in 25 ways, and two were not noticed at first: a page left out of what the readers get, and a joint list without what the first reader found. Now all 25 are noticed. After the trial, T4.10 also tries groups of 2, 3 and 20 pages, because the real ones changed (E-032) |
| 2026-12-24 | T4.4, T4.10 to T4.12 | Changed for a single reader (step 4.1) | Mistral is not used (D-056), and the keys of the exam are out of the repository (D-054). Preparing it found two mistakes: the double price was paid when the cheap route was busy, and a tender without requirements stopped the others. The review broke the code in 27 ways. One was not noticed at first: the limit left out of the order, because the program stopped for another reason. Now all 27 are noticed |
| 2026-12-24 | T4.2 | Also looks at the level of the contradictions (step 4.2) | Only the serious risks count in the mark (D-058), so a level that is missing or in the wrong line would change it without anybody noticing. The review broke the checker in 4 ways, and all of them were noticed |
| 2026-12-24 | T4.13 to T4.17 | Written (step 4.2) | First version. Attacking the draft before writing them found nine mistakes: the worst were that "5 €" was taken for "5 %", and that saying that nothing is asked for got the highest abstention. Writing them found three more: "85 %" was taken for "article 85", a datum in doubt was listed as missing, and a mark without anything to measure was not a valid number. The review broke the two programs in 79 ways. 27 were not noticed at first: the most serious were a line of another lot, a sentence that is not on its page, and an improvement that could be luck. Now all 79 are noticed |
