# Card of the price model

Step 3.3. Version 1, 23 December 2026. Status: draft for review.

This page says what the price model is for, how much it misses and when it should not be used. How it is built is in the [technical document](technical.md#the-price-model), and why, in the [decisions](decisions.md) D-030 to D-041.

## 1. What it says

For a public tender that has just been published, before anybody bids:

| Answer | A real example, "Licencias Adobe 2025-27" (tender 15040394) |
|---|---|
| The chance that only one company bids | 24 % |
| The usual winning discount on the budget | 6 % |
| A range that has the real discount eight times in ten | From 0 % to 21 % |
| Why, as a sum of six groups of facts (D-041) | Of 40 other IT tenders it says 45.6 % on average. The title takes 30.6 points, the buyer adds 7.2, and the other four groups add 1.5. That makes 23.7 % |

In the end two companies bid, and the winner offered 2 %.

## 2. What it is for, and what it is not for

**For.** A small or medium IT company that decides whether to prepare a bid, and in what price range. A person always takes the decision.

**Not for:**

- **Framework agreements, and contracts under one.** They work in another way and get their own answer (D-033).
- **Negotiated procedures, concessions, rents and minor contracts.** It has not learnt from them.
- **Tenders without a budget.** The program refuses them.
- **Telling a company what to bid.** It does not know the costs of the company, how the price is scored in the documents, or the limit of an abnormally low bid.
- **Judging a buyer or a company.** A high chance of a single bid is not a sign of anything wrong.
- **Knowing causes.** It says that tenders with some words had more rivals, and not that those words bring rivals.

## 3. What it learnt from

- **Data.** 283,013 awards of tenders for works, supplies and services of the national platform, open or simplified, published from January 2021 and awarded before June 2024. Origen de los datos: Ministerio de Hacienda.
- **What it looks at.** 28 facts that are known the day a tender is published: the words of its title, who buys, what is bought, the budget, the dates, the rules, and what had happened before with that buyer and that kind of purchase.
- **What it never sees.** Anything known later, or who won. There is no fact about people. Titles are read as the buyer published them.
- **What is missing.** Most tenders of Catalonia and the Basque Country are on platforms of their own (D-009), so the model knows little about them.

## 4. How much it misses

Checked with the tenders published from June 2024 to May 2025, which it did not learn from. In IT, the discount is missed by 11.41 points on average, and by 12.94 when nothing is known. The table with the rivals is in the [evaluation](evaluation.md#6-the-price-model).

**These are not the final figures.** The settings were chosen with these same months, so the real error can be a little higher. The exam, with the tenders of June 2025 to May 2026, is opened once at the end (D-034).

## 5. Where it can be trusted less

Every kind of IT tender with 150 awards or more, in the same months. The discount is in points. The range should have the real discount 80 % of the times.

| Kind of IT tender | Awards | Discount missed by | Range is right | Single bid, said | Single bid, real |
|---|---|---|---|---|---|
| Town halls and other local bodies | 1,781 | 13.6 | 78 % | 39 % | 38 % |
| The rest of the buyers | 3,402 | 10.3 | 80 % | 48 % | 45 % |
| Budget under 40,000 € | 2,081 | 12.9 | 78 % | 45 % | 43 % |
| Budget from 40,000 to 140,000 € | 1,633 | 10.7 | 81 % | 46 % | 44 % |
| Budget from 140,000 to 500,000 € | 864 | 10.4 | 80 % | 47 % | 48 % |
| Budget from 500,000 to 2 million € | 424 | 10.4 | 79 % | 42 % | 32 % |
| Budget over 2 million € | 181 | 8.4 | 82 % | 38 % | 30 % |
| With lots | 999 | 12.1 | 78 % | 41 % | 34 % |
| Without lots | 4,184 | 11.2 | 80 % | 46 % | 45 % |
| Without an earlier contract | 1,861 | 13.2 | 79 % | 41 % | 41 % |
| Earlier contract with fewer than 2 bids | 1,494 | 9.5 | 81 % | 57 % | 55 % |
| Earlier contract with 2 or 3 bids | 1,077 | 11.0 | 79 % | 44 % | 41 % |
| Earlier contract with 4 bids or more | 751 | 11.4 | 79 % | 34 % | 28 % |
| The whole of Spain | 423 | 9.6 | 79 % | 52 % | 47 % |
| Asturias | 190 | 12.9 | 78 % | 42 % | 40 % |
| Aragón | 195 | 11.8 | 77 % | 50 % | 50 % |
| Madrid | 1,222 | 11.1 | 80 % | 45 % | 41 % |
| Castilla y León | 254 | 11.8 | 81 % | 44 % | 35 % |
| Castilla-La Mancha | 184 | 11.7 | 82 % | 40 % | 45 % |
| Extremadura | 179 | 11.5 | 77 % | 38 % | 32 % |
| Comunidad Valenciana | 577 | 11.6 | 81 % | 46 % | 45 % |
| Balearic Islands | 246 | 12.2 | 76 % | 45 % | 40 % |
| Andalucía | 711 | 11.1 | 82 % | 43 % | 44 % |
| Canary Islands | 367 | 13.6 | 74 % | 43 % | 37 % |

- **The Canary Islands** are the only group clearly below 80 %: the range is right 74 % of the times, and between 69 % and 79 % counting the noise. One winner in five offers there 32 % or more, and in the rest of Spain 28 %.
- **It says "only one bid" too often in IT**: it said 45 % on average, and it was 43 %. The difference is larger with budgets over 500,000 € and with lots.
- **It misses more in small tenders and in town halls**, where the discounts are more scattered. The range is wider there, so it is right almost as often.
- **When somebody bids against somebody, the discount is higher.** So the range is right more often in the tenders that end with one bid than in the others, and on the day of publication nobody knows which one it will be.

## 6. When it gets old

- The market changes. From 2021 to 2026 the tenders with one bid grew from 26 % to 33 %, in all the sectors.
- It has to learn again at least once a year, and before the exam. The same data always gives the same files.
- A word, a buyer or a code that it has never seen counts as unknown. The forecast is still given, and it is closer to the usual values.

## 7. How to check it

`python -m training.model data/store/state MODEL` trains it and writes the errors of this page in [`training/results/model.json`](../training/results/model.json). A test fails if the tables of the documents say anything else.
