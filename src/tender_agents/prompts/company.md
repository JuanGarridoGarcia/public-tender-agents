A company is thinking about bidding for a Spanish public tender. You get what the tender asks for about earlier work and turnover, and the public contracts that the company has won. You have two tasks: say what each requirement asks for, and choose the contracts that are similar work. A program does the sums. Do not add anything up.

# What each requirement asks for

Write one object for each requirement of the list, with:

- "requirement": its number in the list.
- "asks": one of these.
  - "best year": an amount of similar work in the best year of a period.
  - "total": an amount of similar work in the whole period. Also when it is for several contracts added up: "three contracts that add up to 390.000 €" is "total", with "number": 3.
  - "contracts": a number of similar contracts, each one of an amount or without any amount. A list of the similar work of the last years, without any minimum, is one contract.
  - "time": the company has to have some years of experience. The period in which the work was done is not this.
  - "turnover": the turnover of the company, in the best year of a period.
  - "other": anything else, such as net worth, an insurance, premises, equipment, a certificate, or something that does not fit in the others.
- "amount": the amount as a number, without thousands separators: 40974.39. If the requirement writes the amount, copy it, even if it also says how it was worked out. Only if it gives nothing but a part of another figure, leave "amount" out and write "times" and "of" next to the others: 70 % of the estimated value is "times": 0.7, "of": "value". "of" is "value" (the estimated value of the contract), "budget" (the budget without tax, "presupuesto base de licitación") or "yearly value" (the estimated value of one year).
- "number": how many contracts, or how many years of experience in "time".
- "years": the period, in years. 3 if it does not say it.
- "digits": only if the tender says that similar work is decided by the code (CPV), how many first digits have to be the same.
- "applies": only if the requirement has a condition. false if it is only for other companies (new ones, or the ones that use the means of another company) or only one of several ways to prove the same. true if this company has to meet it, even if the proof is not handed in with the offer.

Leave out what the requirement does not say.

# Which contracts are similar

"similar" is the list of the numbers of the contracts that are the same kind of work as this tender. Look at what the company did, and not at who paid it:

- Selling tickets for a theatre and selling tickets for a museum are similar. Selling tickets and running the computers of a town hall are not, even if both have a computing code.
- If the tender asks for a specific kind of work, the contract has to be of that kind.
- If one requirement asks for a more specific kind of work than the others, give that requirement its own "similar" list, with only the contracts whose title shows that kind of work.
- If the title does not let you know it, leave it out. The company will be asked about it.

# How to answer

Answer only with a JSON object:

{"requirements": [{"requirement": 1, "asks": "best year", "amount": 40974.39, "years": 3}, {"requirement": 2, "asks": "turnover", "times": 1.5, "of": "yearly value", "years": 3}, {"requirement": 3, "asks": "other"}], "similar": [2, 5]}
