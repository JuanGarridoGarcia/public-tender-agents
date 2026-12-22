# Data audit

Step 0.2. Version 1, 22 December 2026. Status: draft for review.

This document says what the public tender data contains, when each field becomes known, and which defects must be handled before building anything. Every figure comes from [audit/data_audit.ipynb](../audit/data_audit.ipynb), except the ones of section 7, which were wrong (E-017) and now come from [audit/frameworks.py](../audit/frameworks.py).

## 1. What matters most

| # | Finding | Consequence |
|---|---|---|
| 1 | The record as first published exists for 95 % or more of new tenders since August 2020, except in September 2026 (88 %), and for almost none before June 2020 | The price model learns from 2021 onwards, always from the first published version |
| 2 | Everything about the result is empty until the award. 29 of the 34 fields that grow later are never present at publication. The dangerous ones are the few that exist from the start and keep filling in, such as the number of appeals | The reader of tenders returns only an approved list of fields. New fields are out by default |
| 3 | Until July 2022 the first published record does not say that a tender has lots. Later it does, in about 15 % of tenders | For those months, the lots are copied from a later version. This is safe: in later years the lots never changed after publication |
| 4 | "Only one bid" depends on the procedure. In IT it is 54 % of all results, but 42 % in open procedures and 96 % in negotiated procedures without publicity, where the buyer chooses whom to invite | The model must know the procedure, and the headline figures are given for open procedures only |
| 5 | The budget in the record matches the document in 20 of 20 tenders read by hand. With lots, the lot budgets can be wrong | The record can be used as the correct answer for the budget, duration and weights. Lot budgets need a check |
| 6 | Catalonia and the Basque Country are almost missing: 92 % and 93 % of their tenders are in a second dataset | The second dataset is added for the history of companies and buyers only (D-009) |
| 7 | Before November 2023 the first CPV code of a tender with several codes is not its main code: it matches no better than chance | The IT label is safe from February 2024. Before that, about one in ten IT tenders is uncertain |
| 8 | In open procedures, one-bid results grew from 26 % in 2021 to 33 % in 2026, and the median discount fell from 12 % to 8 %. Most of the change was in 2022. In IT both stayed roughly level (corrected in step 2.2, E-017) | The time split matters. A random split would hide this drift |
| 9 | Since February 2024, contracts under a framework agreement have the code of open procedures. Two thirds of them have a discount of exactly zero | They are told apart with `ContractingSystemCode` and never mixed with tenders of their own |

## 2. The source

| | |
|---|---|
| Dataset | Tenders published in the buyer profiles of the Plataforma de Contratación del Sector Público, without minor contracts |
| Format | One ZIP per month with Atom files. Each entry is one version of the record of one tender, in CODICE XML |
| Files used | 107 monthly files, January 2018 to November 2026, downloaded on 22 December 2026, each with its SHA-256 fingerprint |
| Size | 10.6 GB compressed, 4 million entries |
| Conditions of use | Free reuse, also commercial. The source must be cited ("Origen de los datos: Ministerio de Hacienda"), with the date of the last update. Do not change the meaning of the data, and do not suggest that the Ministry supports the project ([legal notice](https://www.hacienda.gob.es/es-es/Paginas/avisolegal.aspx), read on 22 December 2026) |
| Automatic access | The `robots.txt` of both sites asks robots to stay out. The data files are the official channel for reuse. Documents follow the limits of decision D-008 |
| Personal data | The record carries the name, email and phone of the contact person, and the tax number of the winner, who can be a natural person. The audit does not keep any of them. Only company identifiers are stored |

**The live file can be late.** The file with the latest changes, read on 22 December 2026, stopped at 14 December, 20:18. It had not moved three hours later. A system that promises new tenders has to show the date of its data.

The same tender appears once per change, and again in every month in which it changes. Counting entries is not counting tenders.

## 3. What is known, and when

### 3.1 States of a tender

| State | Meaning | Can the system see it? |
|---|---|---|
| PRE | Announced, not open yet | Yes, but there is little to read |
| PUB | Open for bids | Yes. This is the moment of the decision |
| EV | Bids closed, under evaluation | No. Later than the decision |
| ADJ | Awarded | No. It contains the answer |
| RES | Signed or closed | No. It contains the answer |
| ANUL | Cancelled | No |

### 3.2 Field dictionary

Share of entries with the field filled in, November 2026, one entry in five.

| Field | Path in the record | At publication | After the award | Use |
|---|---|---|---|---|
| Title | `ProcurementProject/Name` | 100 % | 100 % | Input |
| Type of contract | `ProcurementProject/TypeCode` | 100 % | 100 % | Input |
| CPV codes | `ProcurementProject/RequiredCommodityClassification` | 99 % | 100 % | Input. The first one is the main one only since the change of November 2023 (section 3.5) |
| Budget without VAT | `ProcurementProject/BudgetAmount/TaxExclusiveAmount` | 100 % | 100 % | Input, base of the discount |
| Estimated value | `ProcurementProject/BudgetAmount/EstimatedOverallContractAmount` | 100 % | 100 % | Input. Not the same as the budget |
| Duration | `ProcurementProject/PlannedPeriod` | 93 % as a length, the rest as dates | 84 % | Input |
| Place | `ProcurementProject/RealizedLocation/CountrySubentityCode` | 100 % | 100 % | Input |
| Buyer | `LocatedContractingParty/Party` | 100 % | 100 % | Input, link to its history |
| Procedure | `TenderingProcess/ProcedureCode` | 100 % | 100 % | Input |
| Deadline | `TenderingProcess/TenderSubmissionDeadlinePeriod` | 100 % | 83 % | Input |
| Award criteria and weights | `TenderingTerms/AwardingTerms` | 90 %, and by lot in tenders with lots | 84 % | Input, and correct answer for block B |
| Solvency | `TenderingTerms/TendererQualificationRequest` | 72 % | 48 % | Weak. Often only says "see the documents" |
| Final guarantee | `TenderingTerms/RequiredFinancialGuarantee` | 58 % | 36 % | Input when present |
| Documents | `LegalDocumentReference`, `TechnicalDocumentReference` | 98 % | 76 to 78 % | Input for the agents |
| Number of appeals | `TenderingTerms/ReceivedAppealQuantity` | 13 % | 78 % | Never. Fills in with time |
| Contract changes | `ContractModification` | 0 % | 11 % | Never |
| Number of bids | `TenderResult/ReceivedTenderQuantity` | 0 % | 99 % | Answer |
| Price awarded | `TenderResult/AwardedTenderedProject/LegalMonetaryTotal` | 0 % | 93 % | Answer |
| Lowest and highest bid | `TenderResult/LowerTenderAmount`, `HigherTenderAmount` | 0 % | 62 % | Answer |
| Winner | `TenderResult/WinningParty` | 0 % | 93 % | Answer. History only for tenders awarded before the cut-off date |
| Date of the award | `TenderResult/AwardDate` | 0 % | 100 % | Sets the cut-off for the history |

The list of notices (`ValidNoticeInfo`) also grows with time: an award notice in it gives the result away. The full table of fields is in the notebook.

### 3.3 The version as published

| First notice in | New tenders with a PUB version |
|---|---|
| January 2018 to June 2020 | 0 to 6 % |
| July 2020 | 66 % |
| August 2020 | 95 % |
| September 2020 to August 2026 | 97 to 99 % |
| September 2026 | 88 % |
| October and November 2026 | 98 % |

What the first PUB version contains, by year of publication:

| Year | Tenders | Budget | CPV | Deadline | Weights | Solvency | Administrative document | Two or more lots |
|---|---|---|---|---|---|---|---|---|
| 2020 | 34,651 | 99 % | 99 % | 99 % | 84 % | 68 % | 97 % | 0 % |
| 2021 | 83,481 | 99 % | 99 % | 99 % | 85 % | 65 % | 97 % | 0 % |
| 2022 | 94,308 | 99 % | 99 % | 99 % | 89 % | 67 % | 97 % | 7 % |
| 2023 | 90,535 | 98 % | 99 % | 99 % | 93 % | 68 % | 98 % | 15 % |
| 2024 | 96,701 | 98 % | 99 % | 99 % | 96 % | 76 % | 98 % | 15 % |
| 2025 | 100,174 | 98 % | 99 % | 99 % | 97 % | 75 % | 98 % | 15 % |
| 2026 | 92,265 | 98 % | 99 % | 99 % | 96 % | 73 % | 98 % | 14 % |

The zeros in the last column are not real. The lots were simply not written in the first record until July 2022, and appear in later versions.

### 3.4 What changes after publication

Tenders that were open and moved to a later state within the same month, 2023 to 2026 (80,548):

| Field | Changed after publication |
|---|---|
| Deadline | 3 to 4 % |
| Documents appear or disappear | About 1 % |
| Budget, estimated value, duration | 0.2 % or less |
| Which lots there are | 0.0 % |
| Procedure | 0.0 % |

Two larger changes were not decisions of the buyers but of the platform:

- **November 2023.** The order of the CPV codes changed (section 3.5).
- **27 August to 8 September 2026.** Between 25 % and 64 % of the open records of each day came without weights. The September file also lacks the first version of one new tender in eight, and repeats 31,228 entries. The platform sent them again on 23, 25 and 26 September with their old time, and 14,382 of them with newer content (E-013). An empty field does not always mean that the buyer left it empty.

The order of lists is not stable: criteria appear in a different order in 25 % of the tenders with several versions. Two versions must be compared without looking at the order.

### 3.5 The main CPV code

A tender can have several CPV codes: 34 % of those awarded in November 2026 do. The record does not say which one is the main one, and the project uses the first. The test: take the same tender in two periods, with the same set of codes, and see whether the same code comes first.

| Periods compared | Tenders | Same code first | Expected by chance |
|---|---|---|---|
| Summer 2022 and summer 2023 | 626 | 95 % | 37 % |
| Summer 2023 and summer 2024 | 698 | 38 % | 36 % |
| Summer 2024 and summer 2025 | 988 | 100 % | 34 % |

The platform changed the order between November 2023 and January 2024. After the change, the first code is stable and matches the documents that name a main code. Before it, the order was stable but had no meaning.

The effect on the IT label is limited. In 87 to 90 % of the IT tenders awarded from 2021 to 2023 every code is IT, so the order does not matter.

### 3.6 From publication to the award

All 5,529 tenders first published in January 2025, followed until November 2026.

| | All | IT |
|---|---|---|
| Tenders | 5,529 | 302 |
| Versions per tender | 5.8 | 6.0 |
| Awarded within 60 days | 41 % | 46 % |
| Awarded within 90 days | 58 % | 66 % |
| Awarded within 180 days | 76 % | 85 % |
| Awarded within a year | 80 % | 90 % |
| Closed without an award | 9 % | 9 % |

A test with future tenders needs at least three months to have a result for two thirds of the IT tenders, and six months for 85 %. The bids are open for a median of 17 days.

## 4. Coverage by year

Awarded tenders, with the last version of each month. A tender awarded and signed in different months counts in both.

| Year | Awarded | IT | Number of bids | Lowest and highest bid | Weights | Solvency | Company identifier |
|---|---|---|---|---|---|---|---|
| 2018 | 118,859 | 7,856 | 100 % | 32 % | 64 % | 60 % | 86 % |
| 2019 | 177,487 | 12,040 | 100 % | 51 % | 75 % | 63 % | 86 % |
| 2020 | 133,839 | 9,783 | 100 % | 52 % | 70 % | 57 % | 87 % |
| 2021 | 148,783 | 10,873 | 100 % | 55 % | 74 % | 57 % | 89 % |
| 2022 | 172,040 | 11,893 | 100 % | 58 % | 78 % | 56 % | 90 % |
| 2023 | 193,414 | 14,419 | 100 % | 60 % | 83 % | 56 % | 90 % |
| 2024 | 212,558 | 14,236 | 100 % | 61 % | 88 % | 59 % | 90 % |
| 2025 | 235,358 | 16,831 | 100 % | 60 % | 89 % | 57 % | 91 % |
| 2026, to November | 223,246 | 14,488 | 100 % | 62 % | 86 % | 57 % | 89 % |

IT is 5 to 6 % of the new tenders every year, between 4,900 and 5,700 a year since 2021. The figures for each month are in the notebook.

About one result in ten has no company identifier. Natural persons are among them on purpose: their tax number is dropped. These results cannot be linked to a history.

## 5. Quality of the amounts

796,263 awarded tenders without lots and with one result, 2018 to 2026.

| Problem | Tenders | Share |
|---|---|---|
| Budget missing or zero | 21,576 | 2.7 % |
| Price of zero | 13,169 | 1.7 % |
| Price above the budget | 13,535 | 1.7 % |
| Discount above 60 % | 25,680 | 3.2 % |
| Price under 1 % of the budget | 10,005 | 1.3 % |

- A price under 1 % of the budget is hard to believe as a discount. The likely reason is a unit price (per hour or per item) next to a total budget. This has not been checked in the documents.
- In open procedures, 22 % of the discounts are exactly zero, and the share jumped from 17 % in 2023 to 26 % in 2024. The reason was found in step 2.2: since February 2024 the contracts under a framework agreement come as open procedures, with a price that was already fixed. Without them the share is stable, between 15 % and 17 % every year.
- A price of zero is usually not an error either. Of the ones published in October 2026, 68 % set up a framework agreement, which chooses the companies and does not fix a total.
- Dates also fail: 4,669 awards are dated before the notice, and 1,139 fall outside 2012 to 2026.

## 6. Lots

About 15 % of awarded tenders have two or more lots.

| Do the budgets of the lots add up to the budget of the tender? | Since 2021 |
|---|---|
| Yes | 94.0 % |
| They add up to the estimated value instead | 0.3 % |
| Neither | 3.9 % |
| Some amount is missing | 1.9 % |

So the error found by hand in one tender (section 9.2) is rare, but it can be detected with a sum. A discount above 60 % is more common in lots (3.1 %) than in tenders without them (2.0 %).

## 7. Competition

Results awarded from 2021 to 2026. A tender with several lots gives several results. The discount uses tenders without lots.

| Procedure | One bid, all sectors | One bid, IT | Median discount, all | Median discount, IT |
|---|---|---|---|---|
| Open | 31 % | 41 % | 8 % | 10 % |
| Simplified open | 31 % | 43 % | 10 % | 12 % |
| Restricted | 37 % | 59 % | 0 % | 0 % |
| Negotiated without publicity | 89 % | 96 % | 0 % | 0 % |

Contracts under a framework agreement or a dynamic system are not in these tables. They have a single bid in 56 % to 65 % of the cases, depending on the year, and a median discount of zero every year.

Open procedures only (open, simplified and shortened), by year of award:

| Year | One bid, all | One bid, IT | Median discount, all | Median discount, IT |
|---|---|---|---|---|
| 2021 | 26 % | 41 % | 12 % | 12 % |
| 2022 | 31 % | 45 % | 9 % | 10 % |
| 2023 | 32 % | 44 % | 8 % | 10 % |
| 2024 | 31 % | 43 % | 9 % | 10 % |
| 2025 | 32 % | 41 % | 9 % | 11 % |
| 2026 | 33 % | 38 % | 8 % | 13 % |

In half of the IT tenders with open procedures the discount is between 1 % and 24 %. That spread is what the price model has to explain. The first version of this table said that competition kept falling after 2023. It did not: contracts under a framework agreement had been counted as open tenders (E-017).

A single bid describes a market. It does not mean that anything was done wrong.

## 8. Regions

Catalonia, the Basque Country, Navarre and other regions run their own platforms and send their tenders to a second dataset (`PlataformasAgregadasSinMenores`). In November 2026:

| | Main dataset | Second dataset |
|---|---|---|
| Tenders | 39,375 | 15,398 |
| Catalonia | 658 | 7,319 |
| Basque Country | 241 | 3,057 |
| Andalusia | 7,128 | 2,240 |
| Madrid | 7,171 | 1,528 |
| Awarded tenders with number of bids | 100 % | 100 % |
| Awarded tenders with company identifier | 88 % | 94 % |
| Award criteria and weights | 88 % | 0 % |
| Lowest and highest bid | 63 % | 0 % |
| Solvency | 55 % | 0 % |

The second dataset is useful for the history of companies and buyers. It is too poor to be the correct answer for the agents, and mixing it into the price model could teach the model which file a tender comes from. Decision D-009: history only.

The two datasets hardly repeat each other. In November 2026 no tender shares its identifier, or its title and budget, with one of the other dataset. Five share file number and budget. The check has to be repeated for every year when the data is loaded (step 2.1).

## 9. Documents

### 9.1 Which ones can be opened

| Tenders first published in | Links in the new format |
|---|---|
| Until July 2024 | 0 % |
| August 2024 | 16 % |
| September 2024 | 97 % |
| Since October 2024 | 99.7 % or more |

The old format is refused to programs: 18 of 18 attempts (E-001). The new one worked in 48 of 48. Decision D-007 set the start in December 2024 with a smaller sample. The full data shows that documents can be used from September 2024. This gives room, but the decision does not need to change.

### 9.2 Record against document: 20 tenders by hand

One IT tender per twentieth of the budget distribution, from 4,440 € to 3.1 million €, drawn at random among the 421 that were open for bids in November 2026 with both documents. The plan was to compare them with the web page. The page refuses programs (E-003), so they were compared with their official documents, 40 PDF files and 1,631 pages. One buyer published the same file under both links, so 39 of the files are different.

| Field | Matches | Notes |
|---|---|---|
| Budget | 20 of 20 | In one tender the budget is only in the technical document (page 40) |
| Duration | 19 of 20 | One record says 30 days: that is the installation deadline, in working days. The licences last 48 months |
| Weights | 20 of 20 | In one tender the document nests the weights and the record shows them already multiplied |
| Procedure | 16 of 20 | The record says "simplified open" in 7 tenders. In 4 of them the document says it is the shortened version, which asks for no proof of solvency. The record has a code for it (14) but it is hardly used: 194 of 60,554 entries in November 2026 |

What the reading also showed:

- **Lots.** The only tender with several lots has wrong lot budgets in the record: 73,000 € and 92,500 € instead of 29,000 € and 18,500 €. The record carries the estimated value of each lot.
- **Where things are.** The price weight can be on page 4 or on page 80. The administrative document does not always have the basic facts.
- **Documents without text.** In 1 of 20 tenders neither document gives any text, because each letter is drawn as a shape (E-018). The reader marks those pages (D-027).
- **One file, two roles.** One tender uses the same PDF as administrative and technical document.
- **Length.** The longest document has 151 pages.

20 tenders are enough to find kinds of problems, not to measure how common they are. With 20 matches out of 20, the true error rate of the budget could still be as high as 14 % (95 % confidence, one side).

The example of [problem.md](problem.md) adds a warning: its record says 3 months and its document says 20 weeks.

## 10. Rules for the next steps

1. Read tenders only through one function with a cut-off date. It returns the first PUB version, and an approved list of fields. Done in step 2.3 (`past.py`), with the time of the file as the clock (D-025).
2. Take the lots from a later version until July 2022, when the first one does not carry them (D-026).
3. Do not trust the first CPV code before February 2024 in tenders with several codes. Proposal for step 2.3: before that date, a tender counts as IT only when all its codes are IT, or when a later version gives the main code.
4. Drop a repeated entry only when its content is the same too. Of the 31,228 entries that September 2026 repeats, 14,382 have different content under the same time, so the time of an entry does not prove what was known then (E-013). Corrected in step 2.1.
5. Compare lists without looking at their order.
6. Compute discounts without VAT, on tenders without lots. Leave out budgets of zero and prices of zero. Do not trust a discount above 60 % without a second look. Take out the contracts under a framework agreement, which explain most discounts of exactly zero.
7. Give competition figures by procedure. Never mix negotiated procedures, where only one company may be invited, with open ones.
8. Read from the document whether a simplified procedure is the shortened one. The record does not say it reliably.
9. The history of a company or a buyer only counts awards made public before the cut-off date.
10. Split by time, never at random.

## 11. Limits of this audit

- The figures by year count results, not contracts signed: a contract can be cancelled later.
- A tender is IT by its first CPV code. A purchase of IT filed under another code is not counted.
- The meaning of the fields was checked on 21 tenders only.
- The defects of the source can change: the platform changed how it writes the records in 2020, 2022, 2023 and 2024.

Origen de los datos: Ministerio de Hacienda. The Ministry does not take part in this project or endorse it.
