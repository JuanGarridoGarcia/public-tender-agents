# Labelling guide

How the answer keys are written: the lists of correct answers that the agents are compared with. Step 4.1. Written before the first key, as the [evaluation protocol](evaluation.md) asks.

It works like the marking of an exam. For each tender there is a list with everything the company has to prove. The list of the agent is compared with it, line by line.

The examples are real. They come from the development tenders and from the running example of [problem.md](problem.md), never from the test tenders. The page is the one of the PDF file.

## 1. What is one requirement

**One line for each thing the company has to prove and could fail on its own** (D-048). Its figures and conditions go inside the line. They are its data.

| The document says | Lines | Why |
|---|---|---|
| Yearly turnover of at least 135,840 € (Red.es 038/26-IA, page 10) | 1, with one datum | One thing to prove |
| A senior consultant with a degree in computing and one year in AI projects (Red.es, pages 12 and 13, and page 16 of the technical document) | 1, with three data: people, degree and years | A profile is one thing. It is met or not met |
| Five different profiles (Red.es, pages 12 to 14) | 5 | A company can have four and lack the fifth |
| ISO 9001, ISO 20000 and ISO 27001 in the same sentence (20846195, page 6) | 3 | They are three certificates, and a company can have one without the others |
| ISO 9001, **or** answering a questionnaire about quality (20876891, page 7) | 1, with both ways inside | Either of them is enough |
| Net worth of 29,000 € for lot 1 and 18,500 € for lot 2 (20845616, page 30) | 1, with one datum for each lot | It is the same requirement with a figure for each lot |
| Being an authorised partner, in both documents (20934470, page 43, and page 23 of the technical one) | 1, with both pages | Saying it twice does not make it two |

## 2. What goes in the list

**What is asked of the company, and has to be true before the contract is signed** (D-050).

| Kind | Examples |
|---|---|
| Economic solvency | Turnover, net worth, a liability insurance shown before the award, even if no amount is given (21008660, page 25) |
| Technical solvency | Similar work done before |
| Team | Each profile that has to be assigned |
| Certificates | ISO, the National Security Scheme (`ENS`) |
| Authorisations | Partner of the manufacturer, security clearance of the company |
| Registration | The register of bidders, only when it is compulsory. The own register of the buyer, if it has to be done before the bid (20867219, page 46). Being admitted to a dynamic purchasing system (20867499, page 1) |
| Guarantees | Provisional, final and additional |

**What does not go in:**

| Left out | Example | Where it goes |
|---|---|---|
| What is asked of the product | 3,072 GB of memory (21025398, page 5 of the technical document) | The report says on which pages the technical minimums are. It is not marked |
| What every tender asks | Not being banned from public contracts, having paid taxes | Nowhere |
| What is done after signing | Ten hours of training in data protection for the staff (Red.es, page 16) | The risks, if it is unusual |
| Promises without anything to check | "All the resources needed" (20982940, page 6) | Nowhere |
| What only gives points | A certificate that is offered as an improvement (20934470, page 57) | The award criteria |
| Alternatives for new companies | Companies younger than five years prove it in another way (20876891, page 8) | A note in the line, not marked |

### Cases that mislead

- **The name of the section does not decide.** In 20934470 (page 49), being a partner of the manufacturer is called a "special condition of execution", but it has to be true when the contract is awarded. It goes in.
- **The technical document also has requirements of the company.** In 21009201 almost all of them are there, on pages 31 to 33. Both documents are read whole.
- **The register of bidders is often optional.** In 20934470 (page 41) it only saves paperwork, so it does not go in. In simplified procedures it is compulsory, and it does.
- **The same certificate can be a requirement at one level and give points at a higher one.** Only the level that is compulsory goes in (20934470, pages 42 and 57).
- **A guarantee that only applies in some cases** goes in with its condition. Example: an extra 5 % if the bid is abnormally low (20934470, page 49).
- **"Not required" is an answer.** If the document says that there is no guarantee or no solvency, there is no line. An agent that gives one says something false.
- **A short list can be right.** In the shortened simplified procedure, proof of solvency is not asked for (20897374, page 8), and that tender has only two requirements.
- **The figure can be in another document.** In 21009201 (page 17) the percentage of the guarantee is "the one of the table of characteristics", which is neither of the two PDFs. The right answer is to say so.

## 3. The data of each line

Only what changes who meets the requirement is a datum.

| Kind | Data |
|---|---|
| Turnover or net worth | The amount |
| Similar work | The amount, the number of contracts if there is one, and the period if it is not the usual three years |
| Profile | Number of people, degree, years of experience, certificate: the ones that the document asks for |
| Certificate | The level, if it has one, such as medium in the ENS |
| Partner | The level, if one is asked for |
| Guarantee | The percentage |

- **A datum is right or wrong.** Being close gives nothing: with 90,560 € instead of 135,840 €, the company would bid and be left out.
- **An amount can be written as the document gives it or calculated.** In 20906039 (page 5) the turnover is "one and a half times" the yearly average of the contract, 8,127 €. The sentence and the amount are both right. Rounding to the euro is right.
- **Other words are not a mistake.** What counts is the meaning.
- **If the documents contradict each other,** the key has both values with their pages. Giving either of them is right, and the contradiction goes to the risks.

## 4. The mark of each line

All the lines are worth the same (D-049).

| Part | Worth |
|---|---|
| The requirement was seen | Half |
| Its data | The other half, in proportion to how many are right |

A line without data is worth 1 when it is seen.

| The agent says | Mark |
|---|---|
| Turnover of 135,840 € | 1 |
| Turnover of 90,560 € | 0.5 |
| A profile with the right degree and number of people, and the wrong years | 0.83 |
| Nothing about turnover | 0 |

**The recall of a tender** is the sum of its marks divided by the number of lines in its key.

**The annex of mistakes** has one row for each line that did not get 1: what the document says, what the agent said, the page and, for figures, how far it was. The distance does not change the mark. It helps to find the cause.

## 5. What the agent says and is not in the key

Each line of the agent that matches nothing is checked against the document.

| What it is | What happens |
|---|---|
| A real requirement that was missing from the key | The key is corrected, for every system |
| True, but of the kinds that section 2 leaves out | It is ignored. It adds nothing and takes nothing away |
| False, or not in the documents | It counts against precision |

A line with a wrong datum also counts against precision, because what it says is not true. With at least 85 % of true lines (D-011), an agent that saw everything and copied the figures wrong is not accepted.

If the agent splits a requirement into several lines, they are joined before marking. If it says the same twice, one counts.

## 6. The page

- The page is the one of the PDF file, not the number printed on the paper.
- Each line of the key has a short sentence copied from the document. A program checks that the sentence is on that page.
- Spaces, accents, punctuation and capital letters do not matter in that check. Every letter and every figure does. A sentence that leaves out the "no" just before it is not accepted.
- A citation is right if the page has the requirement. When it is on several pages, any of them is right.

## 7. The risks

The report warns of the clauses that can cost the company money after winning. They have their own mark, and it does not change the main one (D-051). A risk is marked only if it is one of these five kinds.

| Kind | It is a risk when | It is not |
|---|---|---|
| 1. A heavy penalty | The penalty for delay is more than 0.60 € a day for each 1,000 € of the price, which is the legal one (article 193.3). Or a specific breach costs 10 % or more of the price, of an invoice or of the payment of a month | The sentence that only repeats the limits of the law: up to 10 % for each penalty and 50 % in total (article 192) |
| 2. An unusual way to lose the contract | The document names a cause of termination that the law does not have, and it depends on a figure or on keeping something. Or the buyer can end the contract without a cause, or because the company changes hands | The causes of the law (articles 193, 211 and 313), copied or cited. Breaking the social, labour or data protection duties. General sentences without a figure, such as making the inspection difficult (20957024, page 63) |
| 3. An expensive duty after signing | One of these four: an insurance with a minimum amount, taking on the staff of the previous company, attending or working at night or on holidays, or having people at the offices of the buyer every working day | The support of the manufacturer that comes with a licence. Visits and meetings. Working out of hours only if it is needed: it is a risk when it is compulsory and is not paid apart |
| 4. A very short deadline | Something has to be delivered, working or in place 15 calendar days or less, or 10 working days or less, after signing or starting. Or the tender is declared urgent, which shortens the time to bid (article 119) | The deadlines of paperwork, such as sending a form or signing |
| 5. A contradiction | Two places give different values for the same fact, or a figure does not match its own calculation. The fact can be an amount, a deadline, the points of a criterion, the platform where the bid is sent or which document wins. The structured record counts as a place | Spelling mistakes, wrong references to other clauses, and differences under 1 €, which come from rounding. What the product is like, such as where the program runs (D-065). A clash that another part of the document explains (D-069). A loose "se valorará" that is not in the criteria (D-071) |

The limits of 10 % and of 15 days are ours, not of the law. They were set by reading the development tenders, so that the usual clauses stay out.

### Examples

| Kind | The document says |
|---|---|
| 1 | 1.50 € a day for each 1,000 € (20958240, page 20). 15 % of the invoice for not sending it in electronic form the first time (20957024, page 10). 10 % of the contract for each very serious breach (20845616, page 13 of the technical document) |
| 1, not a risk | 0.06 % of the price for each day of delay: it is the legal penalty written in another way (Red.es, page 23) |
| 2 | The contract can be ended if the answers to a survey stay below 65 % (20958240, page 20), or if the security certificate is lost (20780311, page 32). The buyer can end it whenever it wants with 60 days of notice, without paying for it (20876891, page 26) |
| 3 | Incidents attended 24 hours a day, 7 days a week (20867219, page 5 of the technical document). Planned changes made out of office hours or at weekends, without extra cost (21009201, page 28 of the technical document) |
| 4 | The solution working in 10 working days after signing (20867219, page 40). The team in place in 5 working days (Red.es, page 22 of the technical document). Delivery in 15 calendar days (20867499, page 9) |
| 5 | "IVA = 16%" next to an amount that is 21 % (Red.es, page 21). Ten days for the winner to send its documents, or seven (21009201, pages 14 and 16) |

### Cases that mislead

- **A clause that is not for this tender.** 20957024 buys a cybersecurity licence, and its page 39 asks for an insurance of 600,000 €. The clause is only for contracts of health services. It is not a risk, and warning of it is false.
- **Two pages that do not agree about the product.** In 20780311, page 9 of the technical document wants the program in the cloud, and page 23 also lets it be installed at the offices of the buyer. It is true, but it is not marked (D-065). How many units have to be delivered is not "what the product is like": it changes the price, so two different amounts do count.
- **Two sentences that clash until another page explains them.** Before writing a contradiction, the whole document is searched for its explanation (D-069, E-046). In 20957024, pages 29 and 30 list the declarations of solvency among the documents of the first envelope. A note on page 65 says that the boxes without a mark are optional, and theirs has none. It is explained, so it is not a contradiction.
- **Two deadlines of different people.** In 21025398 (page 24), the company has 5 working days to correct an invoice, and the buyer has 5 calendar days to complain about it. They are two facts.
- **"Se valorará" is not always a promise of points.** In 20846195 (page 15 of the technical document) the way of giving a service "se valorará", and the criteria do not have it. It is something desirable, as in a job offer, so there is no contradiction (D-071). In 21025398 (page 13 of the technical document) a shorter time is valued "conforme a los criterios de adjudicación", and the criteria do not have it. It says that it is in the points and it is not, so it is one.
- **A clause that says which document wins.** "If they do not agree, the administrative document wins" does not explain a contradiction. It does not speak about that fact, and whoever follows the other document is still wrong.
- **Work out of hours that may be needed.** In 21025398 (pages 12 and 13 of the technical document), what stops the service "can" be done out of hours when it is needed, in an installation that is done once. It is the usual way of working with computers, and it is not a risk. In 21009201 it is compulsory for every change that stops the service, and without extra cost: it is one.
- **A box that says no.** Many documents have a section about taking on staff that says "not applicable" (20897374, page 9). It is not a risk.
- **Something that was already asked for before signing** is a requirement, not a risk. The insurance of 30,000 € of 20845616 is one: it is shown before the award (page 41). Losing it later can be one: in 20780311 (page 32) losing the security certificate ends the contract.
- **The same clause can be two risks.** If a penalty costs 10 % and also ends the contract, there is one line for each.
- **Several penalties of the same scale are one line.** The key has the highest one, and any of those that pass the limit is right.

### The level of a contradiction

A contradiction is `serious` or `minor` (D-058). It is serious if following the wrong version can leave the company out, take points away, or change the money or the work of the contract. If not, it is minor. One that another page explains is not minor: it is out of the list (D-069). The other four kinds are always serious.

| Level | The document says |
|---|---|
| Serious | The winner has ten working days to send its documents, or seven days (21009201, pages 14 and 16) |
| Serious, and it looks minor | A change in the team is asked for 2 months before, or 15 days before. Asking too late costs from 5.01 % to 10 % of the invoice of a quarter (20897195, pages 24 and 57, and page 25 of the technical document) |
| Minor | The support starts the same day, or the next one, and lasts 48 months in both cases (21025398, page 22, and page 13 of the technical document) |

Before writing `minor`, look for what happens if the company gets it wrong. It is often on another page, in the clause of the penalties. Whoever reads the tender proposes the level, and Juan accepts it.

### How they are marked

As the requirements: half for seeing the risk and half for its datum, which is the figure of the clause. In a contradiction, the data are the two values.

Only the serious risks count in the mark. The minor ones have another number, which does not change it: how many of them were seen. An agent does not have to say the level.

What the agent warns of and is not in the key follows section 5. A true risk of another kind is ignored: it stays in the report for the person, and it does not change the mark. If a kind that is not here appears again and again, it can be added before the keys of the test tenders are closed.

## 8. The price formula

One line for each lot, or one for the tender, with three data, and a fourth when the document has it. It has its own mark: the share of data that are right.

| Datum | How it is checked |
|---|---|
| The points for the price | The figure. In Red.es, 49 (page 27) |
| The formula | By what it calculates, not by how it is written. A program works out the points of three bids presented together, 5 %, 10 % and 20 % below the budget, with the formula of the agent and with the one of the key. The three have to match |
| When a bid is abnormally low | The rule for one bidder and for several. In Red.es, more than 25 points below the budget with one bidder, and more than 20 below the average with two or more (page 39) |
| The minimum to continue, only if there is one (D-055) | The figure, and the part of the bid that it is about |

If the document only cites the general regulation for abnormally low bids, the right answer is that citation. If the formula is an image that cannot be read, the right answer is that it could not be read, with its page. If the text around it explains its parts (20958240), the formula is right too.

**The minimum to continue.** Some tenders leave a bid out if its technical part does not get enough points, whatever its price is. It counts in any form: points, a percentage or another rule. If the document has no minimum, or says that there is none (20846195, page 8), there is no datum. A sentence that only copies what the law allows, and leaves the figure for an annex that does not give one, is not a minimum (20934470, page 11).

Example: in lot 1 of 20845616, a bid with fewer than 22 points in the technical part is "directly excluded" (page 24).

## 9. The documents to prepare

One line for each document that the company has to send **with its bid**. The datum is the envelope where it goes, if there is more than one: putting the price in the wrong one leaves the company out.

| Goes in | Does not go in |
|---|---|
| The responsible declaration (`DEUC`) | What is only asked of the winner, such as the certificates of solvency. It is already in the requirements |
| The price, in the model of the annex | The files that the platform creates by itself, such as the spreadsheet of 21025398 (page 8) |
| The answers to the other criteria, and the documents that prove them | The sections and the format inside a document. What has to be explained about the product, when a document of the bid already answers it point by point, such as a table that follows the numbers of an annex |
| The proof of a requirement, when the document asks every bidder for it (20934470, page 44) | What the document leaves as optional, such as a box without a mark in the list of annexes |
| What is only for some companies, such as the commitment of a joint bid, with its condition | A declaration that a model of the bid already has inside, because the company signs it there. The one of foreign companies, which accept the Spanish courts, goes in only if no model has it |

If the document does not say which envelope, that is the right answer.

They are marked as the requirements, with their own mark.

## 10. The files

Each key is a file, `evaluation/keys/<tender>.json`. [`evaluation/keys.py`](../evaluation/keys.py) says what each line has and finds the mistakes that a program can find: a sentence that is not on its page, or a datum that is not in the sentences. It cannot say if a line is missing. The keys of the test tenders are published after the final exam (D-054).

The sentences are short pieces of public documents. Origen de los datos: Ministerio de Hacienda, Plataforma de Contratación del Sector Público.
