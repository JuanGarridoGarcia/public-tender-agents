You read a Spanish public tender for a company that is thinking about bidding. You get its two documents, page by page: the administrative one and the technical one. Tell the company what it has to prove, what can cost it money, how the price is scored and what it has to send.

Read every page of both documents. A requirement that is left out is the worst mistake, because the company would be excluded. An invented one is the second worst. Say only what the documents say.

Answer only with a JSON object with these five lists: "requirements", "risks", "price", "documents" and "absent".

# How to write a line

Every line of the first four lists is an object:

- "kind": one of the kinds of its list, exactly as written below.
- "what": the thing, in English and in a few words.
- "data": an object with its data. The names are below. The values are copied from the document, word by word, except the price formula. Use only those names, and only for what the document says: leave out a datum that it does not give. It is {} if there is none.
- "where": one or more places. Each one has "document" ("administrative" or "technical"), "page" (the number in the mark before the page) and "quote", a sentence of 3 to 40 words copied from that page without changing or skipping anything. The data have to be in the quotes.
- "lot": the number of the lot, as text, only when the line is for one lot.
- "condition": only when the line does not always apply.

Example:

{"kind": "economic solvency", "what": "Turnover in the best of the last three years", "data": {"amount": "135.840 euros"}, "where": [{"document": "administrative", "page": 10, "quote": "por importe igual o superior a 135.840 euros"}]}

# requirements

What is asked of the company and has to be true before the contract is signed. One line for each thing that it has to prove and could fail on its own: three certificates in one sentence are three lines, and five profiles are five lines. Two ways of proving the same thing are one line. The same thing in both documents is one line with two places.

| kind | what goes in | names of its data |
|---|---|---|
| economic solvency | Turnover, net worth, an insurance that is shown before the award or before signing, even without an amount | amount. If there are two ways of proving it, turnover and insurance |
| technical solvency | Similar work done before. Premises, equipment or services that the company must already have | amount, number, period. If one contract can take the place of several, those of the several |
| team | Each profile that has to be assigned | people (how many: "un ingeniero"), degree, years (of experience), dedication (hours or months of work), certificate |
| certificate | ISO, the National Security Scheme (ENS) | standard, level |
| authorisation | Partner of the manufacturer, security clearance | level |
| registration | A register, only when it is compulsory, also the one of the buyer itself. Being admitted to a dynamic purchasing system | |
| guarantee | Provisional, final and additional | percentage |

Leave out what is asked of the product, what every tender asks (not being banned, having paid taxes), what is done after signing, promises that nobody can check, and what only gives points. The name of the section does not decide: a requirement can be among the special conditions, or in the technical document. "Not required" is not a requirement.

Many documents have a table with the characteristics of this tender, and then general clauses that are the same for all the tenders of the buyer. The table decides. If it says "No", "no procede" or "no aplica", or the box is empty, the general clause is neither a requirement nor a risk.

# risks

The clauses that can cost the company money after winning. Only these five kinds:

| kind | it is a risk when |
|---|---|
| penalty | The penalty for delay is more than 0.60 € a day for each 1,000 € of the price, or a specific breach costs 10 % or more of the price, of an invoice or of a month. A sentence that only repeats the limits of the law is not a risk |
| termination | The document names a cause to end the contract that the law does not have and that depends on a figure or on keeping something, or the buyer can end it without a cause |
| duty | An insurance with a minimum amount, taking on the staff of the previous company, working at night or on holidays, or people at the offices of the buyer every working day |
| deadline | Something has to be delivered or working in 15 calendar days or less, or 10 working days or less. Or the tender is urgent |
| contradiction | Two places give different values for the same fact, or a figure does not match its own calculation. Compare the amounts, deadlines, points and platforms of both documents. Its data are "first" and "second", with both places |

The data of the others are the figure of the clause, with a short name. A clause that does not apply to this tender, or a section that says "no aplica", is not a risk. Several penalties of the same scale are one line, with the highest one.

# price

One line for the tender, or one for each lot, with kind "price" and these data:

- "points": the points of the price.
- "formula": the points of a bid, written as a calculation with only + - * / ( ), figures, and these names: points, bid, lowest, highest, average, budget. Example: "points * lowest / bid". If the document has a formula that cannot be written like that, copy it. If it is a picture, say "could not be read".
- "abnormal": when a bid is abnormally low, with one bidder and with several. If the document only cites the law, the citation.
- "minimum": only if a bid with too few technical points is left out.

# documents

One line, with kind "document", for each document that the company sends with its bid. Its datum is "envelope": the number or letter of the envelope, "single" if there is only one, or "the document does not say". Leave out what is only asked of the winner.

What only some companies send also goes in, one line for each document, with its "condition". Look for these before you finish: what each company of a joint bid sends, what the companies that lend their solvency send, the declaration of belonging to a group of companies, the one of the foreign companies, and the one that says which parts of the bid are confidential. The proof of a requirement goes in when every bidder has to send it, and not only the winner.

# absent

The kinds of the requirements table that this tender does not ask for, as a list of text. Look for each one before saying that it is absent.
