# Problem, user and output

Step 0.1. Version 1, 22 December 2026. Status: draft for review.

This document fixes who uses the system, what they decide with it, what they receive and how each part will be checked. It comes before any code. Decisions are recorded in [decisions.md](decisions.md).

## 1. The problem

Spanish public bodies buy through tenders. A company that wants to bid has to read long documents, check whether it meets the requirements, estimate the competition and choose a price, all before a deadline. The structured record published with a tender is not enough: the important conditions are often only in the PDF documents.

A real case, used as the running example in this document:

| | |
|---|---|
| Tender | 038/26-IA, support service for adopting AI tools in the workplace |
| Buyer | Red.es |
| Maximum price | 90,560 € without VAT |
| Deadline | 8 January 2027, 23:59 |
| Documents | 3 PDF files, 112 pages: specific administrative clauses (53), general administrative clauses (32), technical specification (27) |

The structured record says this about solvency: "Según lo establecido en los pliegos" (as set out in the documents). The figures a bidder needs are on pages 10 and 11 of the specific clauses.

## 2. The user and the decision

**User.** The person in charge of tenders at a small or medium IT company. They know their company and their costs. They do not have time to read every document in full.

**Decision.** Whether to spend time preparing a bid for this tender, and in what price range.

**When.** After the tender is published and before the deadline. The system may only use what was public at that moment.

**Who decides.** The user. The system recommends, shows its sources, and a person approves, corrects or rejects the report.

## 3. Scope

| Piece | Tenders it covers |
|---|---|
| Competition and price model | All sectors |
| Agents that read the documents | IT only |

- A tender counts as IT when its first CPV code starts with 72 or 48. In 1,790 tenders from 14 December 2026, 132 had an IT code somewhere, but in 33 of them the first code belonged to another sector. The [data audit](data_audit.md) (step 0.2) shows that the first code is the main one only since the platform changed the order in November 2023.
- Minor contracts (`contratos menores`) are out.
- Tenders divided into lots are handled separately, because budget and winner are set per lot.
- In phase F3, the general price model is compared with one trained only on IT tenders, on the same IT tenders. The better one is kept.

## 4. The report

The report has fixed fields, so that each one can be checked on its own. Four rules apply to all of them:

1. Every fact taken from a document carries the document name and the page.
2. "Not found" and "missing information" are valid answers. An invented requirement is worse than an admitted gap.
3. When the structured record and the document disagree, the report shows both.
4. When the documents are silent and the law sets a default, the report gives the default and cites the article instead of a page. It never presents a legal default as something the document says.

### 4.1 Fields and how each is checked

| Block | Fields | How it is checked | Measurable |
|---|---|---|---|
| A. Summary | Object, budget without VAT, estimated value, deadline, duration, procedure, lots | Against structured fields hidden from the agents, after checking by hand how reliable those fields are | Yes |
| B. Award criteria | Each criterion, its weight, its type (formula or judgement), the price formula, the abnormally low bid rule | Weights: against structured fields. Formula and rule: against hand-labelled cases | Yes |
| C. Requirements | Economic solvency, technical solvency, required team, certificates, registrations, guarantees | Recall, precision and citation accuracy on hand-labelled cases | Yes |
| D. Eligibility | For each requirement: meets, does not meet on its own, missing information, not required | A company that won alone should rarely be marked "does not meet on its own". This finds false rejections. It does not find false approvals | In part |
| E. Competition | Probability of receiving a single bid | Against the published number of bids, once awarded | Yes, with delay |
| F. Price | Range for the winning discount, with its probability | Coverage and width of the range against the awarded price, once awarded | Yes, with delay |
| G. Risks | Penalties, unusual clauses, tight deadlines, disagreements between record and documents | Hand-labelled cases. What counts as a risk needs a written labelling guide | In part |
| H. Recommendation | Bid, do not bid, or not enough public information (D-083), with reasons that point to blocks A to G | Only its consistency with the other blocks can be checked. Nobody publishes what would have happened with a bid that was not made | Not directly |
| I. To prepare | List of documents and evidence the bidder has to provide | Hand-labelled cases | Yes |

Each block is scored separately. There is no single overall mark, so a good summary cannot hide a missed requirement. The metrics and thresholds are set in step 0.3.

### 4.2 What the report would contain for the example

Taken from the specific administrative clauses unless another document is named. The company side is left open because no company has been chosen.

| Block | Content | Page |
|---|---|---|
| A | Maximum price 90,560 € without VAT | 18 |
| A | Duration: 20 weeks from signing. The structured record says 3 months | 17 |
| B | Price 49 %, additional team experience 51 % in six criteria, all by formula | 27 |
| B | Price formula: a 20 % discount earns 80 % of the price points | 28 |
| B | With one bidder, a discount above 25 points is treated as abnormally low. With two or more, more than 20 points below the average bid | 39 |
| C | Yearly turnover of at least 135,840 € in the best of the last three years | 10 |
| C | Similar services worth at least 63,392 € in the best of the last three years | 11 |
| C | Named team with degrees and at least one year in AI projects | 12 to 14 |
| C | Registered as a public sector bidder by the deadline, or with the application already filed | 24 and 25 |
| C | Final guarantee: 5 % of the price offered, without VAT | 30 of the general clauses |
| D | Similar services: public contract history can help. Turnover: missing information, because it is not in that history | |
| G | 0.06 % of the contract price per day of delay. This is the legal default (article 193.3), so it is not an unusual risk | 23 |
| G | Page 21 says "IVA = 16%", but the amount shown (19,017.60 €) is 21 % of the budget | 21 |

The two disagreements in this table came from reading one tender. The [data audit](data_audit.md) compared 20 more.

## 5. What the system does not do

- It does not give legal advice.
- It does not write or submit the bid.
- It does not say that a price will win. It estimates the discount that won in similar tenders, which also depends on quality and on rivals.
- It does not judge whether a buyer or a company acted correctly. "A single bid" describes a market, not an irregularity.
- It does not invent company data. Turnover, certificates and private contracts are "missing information" unless the user provides them.

## 6. Constraints

| Constraint | Consequence |
|---|---|
| No monthly fees | Pay per use only, prepaid balance, a spending cap per run |
| Only what was known at publication | The award result is hidden from the model and from the agents |
| Real data only | Tenders, awards and company histories come from public sources. Only the attacks in the security tests are made up, and they are labelled |
| Documents are downloaded one at a time, slowly, and only when needed | Evaluation sets are small and kept, not downloaded again |
| A person approves every report | The system stops and waits before a report is final |

## 7. Risks

| Risk | Effect | Response |
|---|---|---|
| A requirement is missed | The company prepares a bid that is excluded | Recall is the first metric for reading |
| Structured fields are wrong | Agents are marked wrong when they are right | Check a sample by hand before using a field as the answer |
| The result leaks into the input | Results look better than they are | Read tenders only through a function with a cut-off date, with a test |
| The PDF text is damaged | Formulas and tables are misread. The price formula of the example comes out garbled with `pdftotext` | Choose the PDF reader by measuring it (step 2.4) |
| The user trusts the recommendation too much | A bad business decision | Show reasons and pages, mark it as not directly measurable, require approval |
| Hidden instructions inside a document | The report is manipulated | Treat document text as data, and test attacks (step 5.6) |
| The team of agents does not beat a single agent | More cost for nothing | Compare both with the same budget and publish the result either way. It happened against the agent with the same budget (D-104) |

## 8. Legal concepts

Checked against the consolidated text of [Law 9/2017 on Public Sector Contracts](https://www.boe.es/buscar/pdf/2017/BOE-A-2017-12902-consolidado.pdf), last modified on 21 November 2026, read on 22 December 2026. This is a working summary for building the system, not legal advice. The law must be checked again if it changes.

| Concept | What the law says | Article | What it means for the system |
|---|---|---|---|
| Tender budget (`presupuesto base de licitación`) | Maximum spending, VAT included unless stated otherwise | 100.1 | Discounts must be computed on amounts without VAT on both sides |
| Estimated value (`valor estimado`) | Total amount without VAT, as estimated by the buyer | 101.1 | It is not the same field as the budget. Do not mix them |
| Minor contract | Estimated value under 40,000 € for works, or under 15,000 € for supplies and services | 118.1 | Out of scope |
| Lots | The contract should be divided into lots when its nature allows it. The buyer may limit how many lots one bidder can bid for or win | 99.3, 99.4 | Lots need their own handling |
| Economic solvency | Yearly turnover, insurance, or net worth, chosen by the buyer. Required turnover may not exceed 1.5 times the estimated value, except in justified cases | 87.1 | The example asks for exactly that maximum |
| Economic solvency when the documents are silent | Turnover in the best of the last three years of at least 1.5 times the estimated value, or 1.5 times the average yearly value if the contract lasts more than a year | 87.3 | Default for rule 4 |
| Technical solvency for services | Among other means, similar services in the last three years. The documents may define "similar" by CPV code. If they do not, the first three digits of the CPV code are used | 90.1 a | "Similar" can be checked with code when the CPV codes are known |
| Technical solvency when the documents are silent | Similar services in the best of the last three years worth at least 70 % of the average yearly value | 90.2 | Default for rule 4 |
| New companies | In service contracts below the EU threshold, a company less than five years old cannot be asked for past services | 90.4 | The age of the company is needed. Without it, the answer is "missing information" |
| Using the capacity of others | A bidder may rely on other companies, or bid in a temporary joint venture (`UTE`) | 69, 75 | The answer is "does not meet on its own", never "cannot bid" |
| Commitment of staff or equipment | The documents may require a named team or equipment on top of solvency | 76.2 | It is a requirement, separate from solvency |
| Simplified open procedure | Bidders must be registered by the deadline, or have applied for registration | 159.4 a | A requirement that can exclude a company |
| Shortened simplified procedure | For supplies and services under 60,000 €, except intellectual services, buyers may use a version with no proof of solvency | 159.6 | "Not required" is a valid answer |
| Award criteria | Criteria based on formulas are scored after those based on judgement | 146.2 | Revealing the price in the wrong envelope can exclude a bid. The example warns about it on page 26 |
| Abnormally low bids | The documents set the thresholds. The buyer must ask for an explanation before excluding a bid | 149 | The threshold can depend on the other bids, so it cannot always be computed in advance |
| Final guarantee | 5 % of the price offered, without VAT. The buyer may waive it with reasons, except in works | 107.1 | A cost to include in the report |
| Penalties for delay | 0.60 € per day for every 1,000 € of the price, unless the documents set others with reasons | 193.3 | Block G compares penalties with this default and points out the unusual ones |
| Changes to the documents | After approval, the administrative clauses can only be corrected for errors. Any other change sends the procedure back | 122.1 | The version in force has to be tracked |
| Answers to bidders | Clarifications are binding and published when the documents say so | 138.3 | The PDF files may not be the whole picture |

### What the check changed

- "Meets or does not meet" was too simple. The report now has "does not meet on its own" and "not required".
- A winner does not always meet every requirement alone, because it can rely on others. The false rejection test in block D is a strong signal, not proof.
- Block G needs a reference to tell an unusual clause from a standard one. The legal default gives it.

## 9. Sources

- Tender data: "Origen de los datos: Ministerio de Hacienda", Plataforma de Contratación del Sector Público. The record of the example was updated on 14 December 2026 and its documents were downloaded on 22 December 2026. The Ministry does not endorse this project.
- [Record of the example tender](https://contrataciondelestado.es/wps/poc?uri=deeplink:detalle_licitacion&idEvl=%2B41J7hjnUMaP%2Bo96UAV7cQ%3D%3D).
