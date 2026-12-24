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
| Economic solvency | Turnover, net worth, insurance asked for as solvency |
| Technical solvency | Similar work done before |
| Team | Each profile that has to be assigned |
| Certificates | ISO, the National Security Scheme (`ENS`) |
| Authorisations | Partner of the manufacturer, security clearance of the company |
| Registration | The register of bidders, only when it is compulsory |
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
- **The technical document also has requirements of the company.** In 20780311 the security certificate is only there, on page 26. Both documents are read whole.
- **The register of bidders is often optional.** In 20934470 (page 41) it only saves paperwork, so it does not go in. In simplified procedures it is compulsory, and it does.
- **The same certificate can be a requirement at one level and give points at a higher one.** Only the level that is compulsory goes in (20934470, pages 42 and 57).
- **A guarantee that only applies in some cases** goes in with its condition. Example: an extra 5 % if the bid is abnormally low (20934470, page 49).
- **"Not required" is an answer.** If the document says that there is no guarantee or no solvency, there is no line. An agent that gives one says something false.
- **A short list can be right.** In the shortened simplified procedure, proof of solvency is not asked for (20897374, page 8).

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
- **An amount can be written as the document gives it or calculated.** In 20906039 (page 5) the turnover is "one and a half times the estimated value". The sentence and the amount are both right. Rounding to the euro is right.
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
- A citation is right if the page has the requirement. When it is on several pages, any of them is right.

## 7. What is still open

The risks, the price formula and the documents to prepare also need their rules (blocks B, G and I of [problem.md](problem.md)). They are marked apart and do not change the main metric.
