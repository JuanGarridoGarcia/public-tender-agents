# Documents used by the tests

| File | What it is | SHA-256 |
|---|---|---|
| [BOE-B-2026-41491.pdf](https://www.boe.es/boe/dias/2026/12/18/pdfs/BOE-B-2026-41491.pdf) | Announcement of a tender of Red.es, reference 030/26-AF, published on 18 December 2026. Copied without changes on 22 December 2026 | `ac0a68ae74a4c4c1623011a6c2677b28e0b53b560a6a98ca951cedc4fbc6a85a` |

Fuente de los datos: [Agencia Estatal Boletín Oficial del Estado](https://www.boe.es). The agency does not take part in this project or endorse it.

It is the only PDF of the repository (D-014). T1.3 accepts it by its fingerprint and refuses any other.

`answers/` has what the model answered about that announcement on 22 December 2026, without changes, and the configuration of that day. T1.17 repeats it without paying. The text was written by a model and can be wrong: it is not a source of anything.

`two_versions.txt` is what the model answered about the tender 19607417 in the rehearsal, on 27 December 2026, without changes: it corrects itself in the same text (E-068). T5.22 uses it. It was also written by a model. Origin of the sentences that it quotes: Ministerio de Hacienda.

## The contracts of a company

`contracts.json` has the tender 20697894, selling the tickets of a theatre, and the public contracts that the company that won it had on the day it was published. `evaluation/companies.py` wrote it on 25 December 2026 from the monthly files of the platform, without changes. T4.31 to T4.34 use it. Origin of the data: Ministerio de Hacienda.

`practice.json` has nine of the 40 practice tenders (D-078): 16615944, 17223009, 17275189, 17283095, 17595538, 17999276, 18516821, 18972434 and 19746294. The last two that were added, 18516821 and 18972434, do not ask for earlier work (D-083). Each one has the requirements about earlier work and turnover that the agent found, with their sentences, the public contracts of the company that won, and the two answers of the model of 25 December 2026. The company of 18972434 has no contracts, so nothing was asked. Only the contracts that the model chose and the largest ones are kept, and their numbers in the answers were changed for it. For 16615944, with 185, only 31 are kept. The company is not named. The advice of each one was checked by hand. T4.35 uses it. Origin of the data: Ministerio de Hacienda.

## Records of tenders

`months/` has a small part of some monthly files, downloaded on 22 December 2026. `months/make.py` cuts it from the originals. The records are copied letter by letter, except for the contact persons of each buyer, which are taken out: they are personal data and no test needs them.

| Tender | Why it is here |
|---|---|
| 20139733, a padel court in Yebes | It came twice with the same time and different content (E-013) |
| 19994393, Christmas lights in the ports of Palma and Alcudia | It has two lots, and a company won both. T2.5 compares its values with the ones read by hand |
| 20593407, fresh fish for a hotel in El Hierro | The same entry is in the files of two months. It is a contract under a framework agreement that the platform calls open, and its budget is zero |
| 20305387, 20496667 and 20570866 | Taken off the platform. The last one is in both months |

These ones have a strange value, and T2.8 checks that each one gets its mark and no other:

| Tender | What is strange |
|---|---|
| 20877030, a bar in Albatera | The budget is zero |
| 20836596, a lease | The estimated value is zero, under the budget |
| 20779925, the electricity of an auditorium | The weights add up to 35 |
| 18848840, the plenary room of a town hall | The deadline is in the year 2206 |
| 20897341, a contract under a dynamic system | The budgets of the lots do not add up to the one of the tender |
| 20934721, chairs | The price is zero |
| 20877496, nuts | The price is over the budget |
| 20611690, Christmas events | The price is under the budget of the tender and over the one of its lot |
| 18570993, an insurance | The price is 0.01 € |
| 18670405, the bar of a school of engineering | The price is 49,920 €, with bids from 99.80 to 143.88 € and a budget of 0.01 € |
| 19994393, the Christmas lights | The prices are over the highest bid |
| 19058758, a service for a hospital in Almería | The lowest bid is over the highest one |
| 19763494, trucks in Burgos | It was awarded in the year 26 |

And these look strange but are right, so they have no mark:

| Tender | Why it is right |
|---|---|
| 20877184, a public service run with a private partner | A contract of 2011 that still has news |
| 20827688, machining services | A list of suppliers that is open until 2040 |
| 20050284, the supervision of a construction site | The price is zero because nobody won it |

`months/past/` has the life of twelve tenders, file by file, to ask what was known at each moment (T2.10 to T2.13):

| Tender | Why it is here |
|---|---|
| 20417387, Adobe licences | The published version is missing, and a record with the time of 1 September 2026 has the award of the 22nd |
| 9297953, a factory of mobile applications | It has three lots, and the first versions do not say it |
| 6960404, maintenance of servers | Its two lots appeared one by one, as each was awarded |
| 7750536, a campaign for tourism in the Costa del Sol | The same file brought it open and awarded |
| 5603539, the helpline 016 | It was published again when its award was already known |
| 9105488, an old school in Almería | Nobody won it, and it was published again |
| 10875879, paints | One of the first tenders with its lots from the first version, in July 2022 |
| 18812355, the roof of a sports court | It was closed and opened again |
| 18849016, two vehicles | The lots came later, in 2026 |
| 19957503, an old house for the police | The platform took it off after a day |
| 20697652, cooling for an auditorium | Its budget of 1,211,359 € was corrected to 12,113.59 € before the next file |
| 19965524, a demolition | It is only announced, not open |

`months/company/` has awards that are easy to count wrong for a company (T2.19 to T2.21). The ones marked with an asterisk come from the file of the regions with their own platform:

| Tender | Why it is here |
|---|---|
| 17303985, the head of a project for the port of Barcelona | A contract under a framework agreement, awarded in 2025 and withdrawn in May 2026 |
| 17494259, loudspeakers and cabins for the beaches | Each lot has its winner and its codes |
| 5514369, support of software for the INTA | The record repeats the award |
| 4064941, lighting in Garachico | The record has the award, and also the vote of the board before it, with a price of zero |
| 14481764, virtual reality for a university * | A framework agreement with three companies, each with the same maximum |
| 15025993, a web system for Andújar | It was awarded in the year 0024 |
| 13426955 and 19579405 | They were awarded in the years 2029 and 1926 |
| 9595502, the tax program of Navàs * | It has no date, and it came again two years later |
| 2016989, docks in the port of Cabo de Cruz *, and 4475989, tunnels in Asturias | The buyer wrote a filler instead of the number of the joint venture: U00000005 and B88888888 |
| 2354200, support for electronic administration * | The winner was Everis, and it was corrected to its joint venture |

`months/exploration/` has tenders of two buyers that buy the same thing again, to check the figures of the exploration together with `months/past/` (T2.22):

| Tender | Why it is here |
|---|---|
| 15667375, support for a project of Isdefe | Its budget of 72,000 € was corrected to 120,000 € the next day (E-021) |
| 16051904, the next one of Isdefe | Its award was known three days before 16559659 was published, and signed a month later |
| 16559659 and 16616258, also of Isdefe | They were open at the same time, so neither can be the earlier contract of the other |
| 13689318, software for the government of Asturias | Its price is more than twice its budget, and it is the only earlier contract of 17275270 |
| 17275270, a project office for the government of Asturias | Its earlier contract had a single bid |
| 16264501, repairs in the dock of Ribadesella, also of Asturias | It is not for the same thing, so it is not the earlier contract of 17275270 |

`months/prices/` has awards that the price model has to pair well or to leave out, to check what it learns from together with the folders above (T3.1 to T3.3):

| Tender | Why it is here |
|---|---|
| 6142194, the administration of SAP for a public company | Its award came with 4 bids, and a year later they were corrected to 2 |
| 8027306, software that writes down court hearings | It has the same buyer and code. It was published between both, and nobody won it |
| 6352985, fire protection in two Paradores | The lots came with the award. A month later their codes were changed |
| 7542539, licences for a public company | Two lots, with 2 and 6 bids |
| 8619205, other licences for the same company | Its earlier contract is the one above, with 4 bids on average |
| 11284743, material for the marines | It was published without lots, and the only award is of one of them |
| 12870425, kits to diagnose bluetongue in cattle | The price is 0.38 €, the one of a unit, and the budget is 44,160 € |
| 13327482, dampers for trains | Two winners, each with its price |
| 13689504, a bus for the staff of a foundation in Asturias | Its budget is zero |
| 13943943, a laboratory to study vibrations | A later version of its award lost the number of bids |
| 14133026, fuel for a town hall | The first lot has the price of a litre, and the second one has two winners |
| 14395403, technical help to change the lights of a Parador | The award was withdrawn a year later |
| 14860932, paving in Los Hinojosos | The price is zero |
| 14870356, a summer school and sports days | The budgets of the lots were corrected while it was open |
| 14799321 and 14989563 | The sale of the wood of a forest, and a concert agreed with only one company. The model does not learn from them |
| 15481118, the maintenance of optical fibre in ships | A framework agreement. The model does not learn from it either (D-033) |

`make.py` refuses to copy a tender that was won by a person.

`months/history.json` is a summary of the 214 months from 2018 to 2026, made by `months/history.py`: how many records each one has and which share of them has each field, each strange value and each unknown code. It also has 13 ways of breaking a real month. There are only numbers, no tender can be told from them.

## Awards of the price model

`awards/learn.csv` and `awards/ask.csv` have 1,266 and 399 real awards, of 900 and 300 tenders drawn at random by `awards/make.py`. Each row has what the price model knows of a tender, the number of bids and the discount. The first file is from the months to learn and the second one from the months to adjust. None is from the exam (D-034). T3.4 to T3.6 use them.

Origen de los datos: Ministerio de Hacienda, Plataforma de Contratación del Sector Público. The Ministry does not take part in this project or endorse it.
