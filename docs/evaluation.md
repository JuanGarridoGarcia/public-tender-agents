# Evaluation protocol

Version 1, 22 December 2026. Written before any agent or model exists, so that the results cannot shape the rules. On 24 December 2026, still before any agent, the [labelling guide](labelling_guide.md) fixed how the requirements are counted and marked (D-048 to D-050), and which risks count (D-051).

The result is in [section 12](#12-the-exam). It was written on 27 December 2026, after opening the exam, and no rule was changed because of it.

Data source: "Origen de los datos: Ministerio de Hacienda". The Ministry does not endorse this project.

## 1. The question

Does a team of agents read a tender better than one agent with the same budget? If it does not, the single agent is kept and the result is published.

## 2. Four sources of correct answers

| Level | What it checks | Where the correct answer comes from | Report blocks |
|---|---|---|---|
| 1. Automatic | Budget, duration, criteria and weights | Fields of the public record, hidden from the agents | A, B |
| 2. Answer keys | Requirements, evidence to provide, risks, price formula | Lists written by two readers and settled by Juan | B, C, G, I |
| 3. Judge | Clarity and usefulness of the text | A model that is not Qwen, used only after its agreement with Juan has been measured | H |
| 4. The future | Number of bids, winning discount, false rejections | The award, weeks or months later | D, E, F |

The record can be wrong. In the [data audit](data_audit.md), budget and weights matched the documents in 20 of 20 tenders, and duration in 19 of 20. When an agent and the record disagree at level 1, a sample of the cases is checked against the document before it counts as an error.

## 3. The sets

| Set | Size | Use |
|---|---|---|
| Development | 20 tenders, the ones of the data audit | Find mistakes and adjust the agents, as often as needed |
| Test | 20 new tenders | The final comparison. Never used to adjust anything |
| Automatic | About 200 tenders | Level 1. Of the ones with a known winner, 43 are for practising with companies, 5 for the rehearsal and 114 for a last trial close to real use (D-078) |
| Rehearsal | 5 tenders, taken from the automatic set | Once, just before the final comparison, to find technical surprises (D-076, D-100). Their keys are in `evaluation/rehearsal/`: 25 requirements, 24 risks, 44 documents and 5 prices |

Rules:

- A tender is in one set only. Different calls of the same framework or purchasing system stay in the same set, because their documents repeat.
- Test tenders are published after the release of the model that is examined, when possible, so that the model cannot have seen them during training.
- The test set is closed before the first agent runs. Each use of it is written down with its date and reason.
- If a test tender is used to adjust something, it moves to development and is replaced.
- All sets count towards the limit of 340 tenders (D-008).

## 4. The answer keys

Who writes them, and the limits on cost, are in D-010. In short:

1. Two models from different companies write their lists separately.
2. A program checks that every quote is on the page it cites.
3. What both agree on is accepted. Juan settles the rest.
4. Claude read the 20 test tenders in full a second time, to check their contradictions, and Juan decided each doubt (E-047).

**Known limits.** Something that both readers miss is not in the key, so recall can look better than it is. This affects every system in the same way. How much is missing is not measured: Juan was going to review 3 test tenders in full, but he is not a specialist (D-010). Someone who prepares bids for a living could do it. When an agent finds a requirement that is not in the key, it is checked, and the key is corrected for every system.

The [labelling guide](labelling_guide.md) says what counts as one requirement, which ones go in and how each one is marked. It was written before the first key.

**How much both readers agreed.** Gemini read the 20 test tenders without seeing the keys that Claude had written (D-056). A program paired the two lists of each tender:

| | The same | The same line with some difference | Only in the key | Only in Gemini |
|---|---|---|---|---|
| Requirements | 92 | 37 | 5 | 12 |
| Risks | 63 | 17 | 46 | 8 |
| Documents | 179 | 20 | 38 | 15 |
| Price | 1 | 18 | 1 | 0 |

Most differences in the price are the same formula written in another way. Juan decided the 35 lines that only Gemini had, with the sentence and the page (E-033). He accepted 15: 8 requirements, 4 risks and 3 documents. Four of those requirements were already in the key, as risks. The keys ended with 142 requirements, 127 risks, 235 documents and 20 prices. Two rules that Juan set later changed some lines (D-069 and D-070, with the story in E-047), and they now have 142 requirements, 105 risks, 233 documents and 20 prices.

So one reader alone had missed or misplaced 8 of the 142 requirements, about 6 %. What both missed is not measured.

The keys of the test tenders were not in the repository until the final exam, so that nobody could adjust the agents to them. Their fingerprints were, in `evaluation/exam_keys.txt` (D-054). Since 29 December 2026 the keys are in [`evaluation/opened`](../evaluation/opened/README.md), with the ones of the tie-break. A program checks them and opens the exam, only once (D-102).

**The keys of the tie-break.** The 114 closed tenders also have keys, because the exam ended in a tie (D-101). Two sessions of Claude wrote them on 27 and 28 December 2026. Each tender was read in full twice, the second time without seeing the first list, and every difference was settled with the document. They have 834 requirements, 843 serious risks, 153 minor ones, 1,294 documents and 125 prices.

| Lines | |
|---|---|
| The same in both readings | 2,113 |
| In both, with some different data | 607 |
| Right, and missing in the first reading | 372 |
| Right, and missing in the second reading | 185 |
| Wrong or out of place in the first reading | 191 |
| Wrong or out of place in the second reading | 339 |

- **What a second reading gives.** The first one alone would have left out 372 lines, of any kind. In the exam, the second reader found 15.
- **Two limits.** The two readers are the same model, so they can forget the same thing. And in 11 of the 114 tenders the second reading was not completely blind.
- **Nobody who builds the agents opened them** until the three systems had read those tenders. Their fingerprints are in `evaluation/tie_break_keys.txt`, published before any system reads those tenders.

## 5. Metrics

Chosen in D-011, and changed in D-072.

| Metric | Question | Role |
|---|---|---|
| **Recall of requirements** | Of the requirements in the key, how many were found, and with the right data? (D-049) | **Decides** |
| **Serious risks** | Of the serious risks in the key, how many were found, and with the right data? (D-058) | **Decides** (D-072) |
| Precision | Of the requirements given, how many are true? | Minimum 85 % |
| Correct citations | Does the cited page say it? | Minimum 95 % |
| Cost per tender | How much does one report cost? | Maximum 0.03 $ on average (D-020) |
| Recall of requirements that exclude a bidder | How many of the ones that leave a company out were found? | Reported apart |
| Tenders with nothing missed | In how many tenders were all the requirements that leave a company out found? (D-074) | Reported apart |
| Tenders with all of it right | In how many were they found, and with all their data right? (D-074) | Reported apart |
| Abstention | When the information is not there, does the system say so? | Reported apart |
| Stability | Does it give the same answer when repeated? | Reported apart |
| Time per tender | How long does it take? | Reported apart |

The time is given next to the least that is needed to read the words of each test tender (D-075).

**A limitation: the time saved is not measured.** The words say how long it takes to read, not to find the requirements and the risks. To know what a company saves, people who prepare bids for a living would have to do the same task with a clock. If they read 3 test tenders in full without seeing the keys, that measures two things at once: the time, and what is missing from the keys. Juan is not one of them, and his time would favour the agent.

When the system compares the tender with a company, three more figures are given: of the tenders that the company won, in how many it said "bid" and in how many "do not bid", and in how many it said "bid" to a company that did not meet the requirements (D-077). "Bid" always comes with what the company has to confirm, because certificates, staff and insurance are not public (D-081). They come first from the test tenders, and the ones about winners are given out of 19, because one of the 20 has no company with a tax number as its winner (D-102). Then the system that wins reads the 114 automatic tenders that are still closed, and its figures are given apart (D-078).

**Is the team worth what it costs more?** Asked by Juan on 27 December 2026, before opening the exam. Three figures, with the test tenders:

- **The cost of each tender more that is read well**: how much more the team costs in 100 tenders, divided by how many more it reads with nothing missed. It is the incremental cost-effectiveness ratio.
- **The same, the other way round**: how little a tender would have to be worth for the team not to pay. It is told next to the real amounts of the awards.
- **How many of the tenders that a company really won** each system would have told it to bid for.

It is not told as money that the company would earn: reading a tender well is not winning it, and there are no data for that.

Every requirement is worth the same: the recall is the sum of the marks of all of them, in all the tenders, divided by how many there are. The mean of the tenders is given next to it (D-059). The risks have a mark of their own, which only counts the serious ones (D-058).

How the metrics that are reported apart are measured:

- **Requirements that exclude a bidder.** All of them except the guarantees, which are only asked of the winner. They are 94 of the 109 of the development set.
- **Whole tenders.** The guarantees do not count here either. One requirement that is missed is enough for the whole tender not to count. This is what a company lives: either it can trust the report or it cannot.
- **Abstention.** The agent lists the kinds of requirement that the tender does not ask for. The mark is how many it says rightly, out of all the kinds that it says or that are really absent (D-061).
- **Stability.** The share of the requirements that are seen in all the repetitions, or in none.

A program gives the marks ([`evaluation/score.py`](../evaluation/score.py)). What it cannot decide is a doubt (D-057). Another AI, which was measured first, settles it with the document, and a person settles what the AI does not know (D-064). In the exam, the AI is asked once more before that, with a note about what went wrong (D-103). This makes the precision look about 3 points better than it is. While a metric has doubts, the program gives the lowest and the highest mark that it could get, whatever line of the key the judge names (E-039), and it refuses to say which system wins.

There is no single overall mark. An example with invented numbers: an agent with recall 70 %, precision 100 % and citations 100 %, and another with 90 %, 80 % and 80 %, both score 85 with weights of 50, 30 and 20. The first one misses almost 4 requirements out of 12 and the second one misses 1.

The minimums of 85 % and 95 % are choices, not findings. They are not lowered after seeing results. A change needs a new decision with its reason.

## 6. The price model

The price model has its own metric: the mean absolute error of the winning discount, in points. If the winner offered 27 % and the model said 20 %, the error is 7 points. It only uses what was known on the day the tender was published.

| What is judged | How | Decided in |
|---|---|---|
| The discount | The mean absolute error, in points | D-011 |
| The chance of a single bid | The squared distance between what was said and what happened, from 0 to 100. Always saying 50 % gives 25 | D-031 |
| The range of the discount | It has to contain the real one eight times in ten. Its width is given too | D-035 |

- **Against whom.** Two rivals that were fixed before the model: the mean of three usual discounts, and a linear regression. The model stays only if it beats both in IT, with the whole 95 % interval on its side. Each answer is judged apart, and with a tie the simple rival is used (D-032).
- **With which tenders.** It learns until May 2024, is adjusted with the twelve months after, and the exam has the ones published from June 2025 to May 2026. The exam is opened once for each recipe, and it was opened twice (D-034, D-045).
- **The interval.** It comes from a bootstrap over tenders, not over awards, because the lots of a tender look like each other. Between two models that are the same it is wrong 6 % of the times, close to the 5 % expected.
- **What is given too.** The results with all the sectors, and the exam with and without the discounts of zero that have five bids or more (D-033).

**The exam.** It was opened on 23 December 2026 with rules written before (D-043), and repeated the same day after searching the settings again (D-045). This is the second reading, the one that counts. The model learnt again from everything known on 1 June 2025, and answered about the tenders published from June 2025 to May 2026.

| | Discount, IT | Single bid, IT | Discount, all | Single bid, all |
|---|---|---|---|---|
| Nothing known | 13.65 | 24.21 | 12.03 | 22.50 |
| Rule of three | 12.94 | 22.58 | 10.61 | 20.55 |
| Linear regression | 12.27 | 20.89 | 10.10 | 19.24 |
| **The model** | **11.95** | **20.57** | **9.59** | **18.78** |

There are 5,322 awards of IT and 97,927 in total. In IT the regression misses more than the model by 0.20 to 0.43 points in the discount, and by 0.11 to 0.54 in the single bid, so the model stays for both answers. Its range has the real discount 76 % of the times in IT and 82 % with all the sectors. The figures are in [`training/results/exam_2.json`](../training/results/exam_2.json).

- **The range is not right eight times in ten in IT.** It is a little more than three times in four. The report has to say so.
- **It says "only one bid" too often in IT**: 44 % on average, and it was 39 %.
- **The likely reason.** That year was different: in the months before, 43 % of the IT awards had a single bid. Even the guess that knows nothing missed more than before. The model learnt from the past and did not know it.
- **The doubtful zeros.** Without the 1,859 discounts of zero that have five bids or more, the discount in IT is missed by 11.97 points, and the model still wins.
- **Nothing was changed after the second reading.** Another recipe cannot be examined with these months. It would need the exam with future tenders (D-034).

**The first reading.** The same exam a few hours before, with the settings that had been chosen without the title (E-028).

| | Discount, IT | Single bid, IT | Discount, all | Single bid, all |
|---|---|---|---|---|
| **The model** | **11.95** | **20.56** | **9.59** | **18.75** |

The discount and the rivals are identical, because nothing changed in them. The single bid ties: the small gain of the new settings in the months of adjustment did not show here. The new ones stay, because that was decided before opening it. These months had been seen once, so the second reading is not as clean as a first one. The figures are in [`training/results/exam.json`](../training/results/exam.json).

**Before the exam.** With the twelve months of adjustment, from June 2024 to May 2025. The settings of the model were chosen with these same months, and all the facts it uses (D-045).

| | Discount, IT | Single bid, IT | Discount, all | Single bid, all |
|---|---|---|---|---|
| Nothing known | 12.94 | 25.71 | 12.25 | 21.73 |
| Rule of three | 12.34 | 23.35 | 10.81 | 19.55 |
| Linear regression | 11.83 | 21.28 | 10.34 | 18.36 |
| **The model** | **11.41** | **20.75** | **9.91** | **18.05** |

There are 5,183 awards of IT and 100,320 in total. The model is LightGBM for the discount and CatBoost for the single bid (D-040). The regression also gets the hints of the title (D-039): without them it was 12.30 and 22.90. In IT it misses more than the model by 0.30 to 0.55 points in the discount, and by 0.33 to 0.72 in the single bid, so the model wins both answers. Its range has the real discount 80 % of the times in IT and 82 % with all the sectors. The figures are in [`training/results/model.json`](../training/results/model.json).

**After the exam.** What version 3 and its rivals say of future tenders is kept each month in [`training/future/`](../training/future/), before anybody knows who wins (D-047). There is one look on 1 June 2027, which decides nothing, and the verdict is on 1 May 2028. Version 2 has a second exam before, about March 2027, with the tenders published from June 2026 on (D-034).

## 7. Repetitions and noise

The same agent can give two different answers to the same tender. Each tender is therefore run 3 times by each system, and systems are always compared on the same tenders. The 95 % interval of the difference comes from a bootstrap over tenders, not over requirements, because the requirements of one tender are not independent.

### What 20 tenders can and cannot show

Share of simulated experiments in which a real improvement in recall is detected, with 3 runs per tender:

| Test tenders | 3 points | 5 points | 8 points | 10 points | 15 points |
|---|---|---|---|---|---|
| **20** | 21 % | 38 % | 78 % | **91 %** | 100 % |
| 30 | 21 % | 49 % | 88 % | 98 % | 100 % |
| 40 | 26 % | 61 % | 95 % | 99 % | 100 % |
| 50 | 32 % | 69 % | 97 % | 100 % | 100 % |
| 80 | 42 % | 87 % | 100 % | 100 % | 100 % |

With 20 tenders and a single run, an improvement of 10 points is detected 75 % of the time instead of 91 %.

So this test is made for improvements of about 10 points. A real improvement of 5 points will usually look like a tie. With no real difference, the interval leaves out zero in 5 % to 9 % of the experiments, slightly more than the 5 % expected, because the bootstrap is optimistic with few tenders.

The table comes from [`evaluation/sample_size.py`](../evaluation/sample_size.py). It assumes a recall of 75 %, about 12 requirements per tender, and two systems that often fail on the same ones. These are assumptions. They are replaced with measured values in step 4.3, and the table is computed again.

**The exam has fewer requirements than that.** The keys were written in step 4.1, and the 20 test tenders have 142 requirements: 7 each on average, not 12. With 3 runs and that many requirements, spread as in the development keys, the figures are lower:

| | 3 points | 5 points | 8 points | 10 points | 15 points |
|---|---|---|---|---|---|
| With 12 on average, as above | 21 % | 38 % | 78 % | 91 % | 100 % |
| **With the 142 of the exam** | 16 % | 28 % | 60 % | **80 %** | 99 % |

So a real improvement of 10 points will look like a tie one time in five. The rule to accept a version does not change (section 9).

## 8. A fair comparison

The single agent and the team get:

- the same model, documents and tools;
- the same maximum cost per tender, counting every call, retry and re-read;
- the same tuning effort: the number of rounds on the development set is written down for both.

A third and simpler system, one call with the whole document, is also measured.

### The two rivals of the team

The team is built to be as good as it can be, and the comparison has to be hard for it. If it were only the single agent with more parts and more money, it would be normal that it won, and that would not say anything about working as a team. So it has to beat two rivals (D-090):

1. **The single agent of step 4.3** (D-073), which costs 0.010 $ per tender.
2. **The reinforced single agent.** The same agent can spend as much as the team. It reads the tender twice, joins what it finds and checks its own warnings. What it does is fixed before the team is measured.

The team wins only if it is clearly better than both, with the rule of section 9. If it only beats the first one, what helps is spending more, and not the team.

- **The same effort.** The single agent had six rounds on the development set: the three ways of reading, the complete instructions, the second look, the rule about what the tender explains, the groups again, and thinking more. The team has six at most.
- **Each agent earns its place.** The team is measured without each of its agents. The one that does not improve anything is removed.
- **The verdict comes from the exam,** with tenders that none of them has seen. If the team does not win, it is said.

**Why the second rival is needed.** On 27 December 2026 the readings of the section "Thinking more" were joined, with the tenders of development and without spending anything:

| Readings joined | Serious risks | True risks | Recall of requirements | Cost per tender |
|---|---|---|---|---|
| 1 | 75.9 % | 80.6 % | 94.0 % | 0.010 $ |
| 2 | 84.2 % | 70.3 % | 95.4 % | 0.020 $ |
| 3 | 89.7 % | 63.1 % | 95.9 % | 0.030 $ |

The same agent finds more only by reading more, and it also gives more false warnings. Some answers of the joined reports have not been settled: 25 in the 60 pairs and 11 in the 20 groups of three.

## 9. When a new version is accepted

A new version replaces the current one only if all of this is true:

1. The recall of requirements or the mark of the serious risks is clearly better.
2. Neither of the two is clearly worse.
3. Its precision is at least 85 %.
4. Its citations are correct at least 95 % of the time.
5. It stays within the maximum cost per tender.
6. Its share of true warnings is not clearly lower (D-093).
7. It does not miss a requirement that leaves the company out in more tenders than the other version, except one of each 20 (D-093, D-101).

"Clearly" means that the whole 97.5 % interval of the difference is on one side of zero. Two marks can win, so there are two chances of a lucky win. The 5 % of a 95 % interval is shared between the two, which is the correction of Bonferroni.

These two marks are the mistakes that cost money to a company. A requirement that is missed can leave it out, and a serious risk that is missed can cost it penalties after winning.

**Until 25 December 2026 only the recall counted,** with its 95 % interval (D-011). That rule was older than the mark of the risks. D-072 says why it changed and what it would have decided before. The comparisons below that are older than that day were judged with the first rule.

**The last two are a veto of the business.** They were added on 27 December 2026, before the team was measured, and they are not applied to the comparisons of before.

**A tie is won by the simpler and cheaper system.** For the final question, this means that the single agent stays unless the team clearly beats it. If the team beats it and ties with the reinforced agent, the 114 closed tenders break the tie, with a 98.75 % interval and rules that were written before the exam (D-101).

**Every figure below in this section comes from the development tenders.** The agent was improved while looking at them, so it will probably do worse with others. They must not be quoted as the result of the project.

During development this rule is applied on the development set. Repeated comparisons on the same 20 tenders will sooner or later produce a lucky win, so those results are used to choose, never to claim. The only result that is published as a claim is the one on the test set. This includes what is told to a company, such as in how many tenders it can trust the report.

### The first round of the single agent

24 December 2026, step 4.3: the 20 development tenders, three times with each way of reading (D-062). The doubts were settled by the judge of D-064, and the ones that it did not know, by a person. The marks were calculated again the same day, when the keys got the lines that were missing.

| | Whole | Searching | In groups | Minimum |
|---|---|---|---|---|
| Recall of requirements | 86.2 % | 87.0 % | 90.4 % | |
| Precision | 97.9 % | 97.6 % | 92.7 % | 85 % |
| Citations | 95.9 % | 94.8 % | 94.4 % | 95 % |
| Cost per tender | 0.0030 $ | 0.0039 $ | 0.0109 $ | 0.03 $ at most |
| Time per tender | 51 s | 44 s | 185 s | |

**With the rule, the whole tender in one call stays.** Reading in groups finds 4.2 points more, and the 95 % interval of that difference goes from 0.3 to 8.5 points, so it is not a tie. But it does not reach the minimum of citations, and the whole tender is the only way that does.

Its other marks: serious risks 61 %, minor risks 64 %, true risks 79 %, price 80 %, documents 72 % and abstention 87 %. For the other two ways only the requirements were settled, to spend less.

- **The first table said that it was a tie.** The recall was 88.1 %, 88.8 % and 91.2 %, and the interval went from -0.2 to 7.5 points. Then the keys got five requirements that were missing, all of them accepted by Juan with the document. Reading in groups finds more of them.
- **That helps the way that says more.** A line was added to the keys because an agent had said it. What no agent said is not looked for. Without the five new lines the interval includes zero again, so the difference is at the edge of what 20 tenders can show.
- **More than a third of the wrong citations of the groups are in one tender,** 20897195: 70 of 193.
- **Three tenders have more than half of what it misses:** 21009201, 20876933 and 20934470. In 21009201 it never sees the workshop, the platform for tests or the equipment for remote maintenance.
- **It is the development set.** These figures are used to choose, never to claim.

All the figures are in [`evaluation/results/single_agent.json`](../evaluation/results/single_agent.json). The 180 runs cost 1.06 $, and the judge 0.60 $.

### The second version: complete instructions and checked pages

24 December 2026, step 4.3: the same 20 tenders, three times, with the whole tender in one call. Two things changed. The instructions now ask for everything that the guide counts (E-044), and a program checks the page of each sentence (D-067).

| | First version | Second version | 95 % interval of the difference, in points |
|---|---|---|---|
| Recall of requirements | 86.2 % | 92.3 % | 1.8 to 11.8 |
| Precision | 97.9 % | 98.4 % | -0.6 to 1.6 |
| Citations | 95.9 % | 97.8 % | 0.6 to 3.5 |
| Documents | 72.0 % | 87.8 % | 10.8 to 20.9 |
| Serious risks | 61.0 % | 59.3 % | -6.8 to 2.8 |
| True risks | 79.4 % | 87.7 % | 3.0 to 14.3 |
| Price | 79.8 % | 81.3 % | -5.9 to 8.9 |
| Abstention | 87.1 % | 89.1 % | -3.9 to 8.0 |
| Cost per tender | 0.0030 $ | 0.0025 $ | |

**The four conditions are met, so the second version stays.** Without the check of the pages it would not: its citations were 94.1 %.

- **Part of the improvement may not be seen in other tenders.** The instructions were completed after looking at what was missing in these 20. Five requirements of three of them give about three quarters of the improvement. All the new instructions come from the guide, and none names a tender, but only the exam can say how much is left.
- **The serious risks did not move.** The agent sees about a third of the contradictions. It is the next thing to improve.
- **The minor risks went from 64 % to 33 %.** They are only three, so one of them is a third of the mark.

The figures are in [`evaluation/results/single_agent_2.json`](../evaluation/results/single_agent_2.json). The 60 readings cost 0.15 $, and the judge 0.38 $.

### The third version: a second look for contradictions

25 December 2026, step 4.3: the same 20 tenders, three times. After the report, the agent reads the whole tender again with only one task, finding where it contradicts itself (D-068). The keys also changed: the contradictions that the document explains are out (D-069, E-046). So the second version was marked again with these keys, and its figures are not the ones of the table above.

| | Second version | With the second look | 95 % interval of the difference, in points |
|---|---|---|---|
| Serious contradictions seen | 31.5 % | 53.6 % | |
| Serious risks | 58.1 % | 64.6 % | 2.5 to 11.1 |
| True risks | 85.4 % | 75.1 % | -16.0 to -5.3 |
| Citations | 97.8 % | 97.7 % | -0.2 to 0.0 |
| Cost per tender | 0.0025 $ | 0.0043 $ | |
| Seconds per tender | 25.5 | 43.3 | |

The recall of requirements (92.3 %), the precision, the documents, the price and the abstention are the same, because the second look only adds contradictions.

**The rule of this section does not accept it, and Juan decided to keep it.** The rule asks for a better recall of requirements, and the second look cannot change it. It was kept because it finds more of what costs money after winning, and a person reads the warnings before deciding.

- **One warning in four is false.** The 60 reports have 193 warnings that count, and 145 are true. Before, they were 135 of 158. For each true warning that it adds, it adds two or three false ones.
- **It was measured twice.** In the first try, two of the 60 second looks were lost (E-045). With the instructions corrected none is lost, and the serious risks are the same: 64.8 % and 64.6 %.
- **Its instructions did not have the rule of D-069.** They did not ask the agent to look for a page that explains the contradiction. The fourth version has it.
- **Changing the instructions more was left there.** They would end up made for these 20 tenders.

The figures are in [`evaluation/results/single_agent_3.json`](../evaluation/results/single_agent_3.json). The two measures cost 0.23 $, and the judge 0.06 $.

### The fourth version: leaving out what the document explains

25 December 2026, step 4.3: the same 20 tenders, three times. Only the instructions of the second look changed. They now ask it to look in the rest of the tender for something that explains the contradiction, and to leave it out if there is (D-069).

| | Third version | With the rule | 95 % interval of the difference, in points |
|---|---|---|---|
| True risks | 74.7 % (145 of 194) | 78.4 % (149 of 190) | -0.8 to 8.8 |
| Serious contradictions seen | 56.1 % | 55.7 % | |
| Serious risks | 65.4 % | 65.3 % | -3.9 to 4.2 |
| Citations | 97.7 % | 97.7 % | -0.3 to 0.2 |
| Cost per tender | 0.0043 $ | 0.0043 $ | |

- **It is not shown that it helps.** The true warnings go up a little, but the interval has the zero inside, so it can be chance. Juan decided to keep the rule because nothing gets worse, it costs the same, and the agent is told the rule that it is marked with.
- **Telling it is not enough.** In some of its readings it still warns of things that the tender explains, such as the 10,220 € of 20845616 or the stations of 21009201. Finding the explanation means going back over the whole document for each contradiction, and one reading does not do it well. A separate check of each contradiction is an idea for the team of agents, and it has not been measured.
- **The keys changed again.** They have three documents less (D-070) and one serious contradiction less (D-071). Both columns are marked with these keys, so the first one is not the same as in the table above: the serious risks were 64.6 %, and the documents go from 87.9 % to 87.7 % in the two versions.
- **One warning more is false.** The judge had said that the two ways of calculating the guarantee of 20958240 (pages 13 and 41) were a contradiction. Page 41 sends to the section of the table that gives the one of this contract, so it is explained. The true risks were 75.1 % and 78.8 % before.
- **The last change to these instructions.** More changes would end up made for these 20 tenders.

The figures are in [`evaluation/results/single_agent_4.json`](../evaluation/results/single_agent_4.json). The measure cost 0.11 $, and the judge 0.01 $.

### In groups again, with the same improvements

25 December 2026, step 4.3: the last measure of the ways of reading (D-062). The first round of reading in groups had the old instructions and no check of the pages. It was measured again with both, and compared with the whole tender in one call. Neither of the two has the second look, so the comparison is only about the way of reading.

| | Whole | In groups | 95 % interval of the difference, in points |
|---|---|---|---|
| Recall of requirements | 92.3 % | 94.8 % | -2.7 to 7.2 |
| Precision | 98.4 % | 96.6 % | -3.4 to 0.0 |
| Citations | 97.8 % | 97.5 % | -1.2 to 0.7 |
| Serious risks | 58.9 % | 66.6 % | -0.9 to 16.4 |
| Serious contradictions seen | 33.0 % | 33.0 % | |
| True risks | 84.9 % (135 of 159) | 72.0 % (144 of 200) | -20.7 to -6.0 |
| Price | 81.3 % | 80.8 % | -5.0 to 4.6 |
| Documents | 87.7 % | 84.2 % | -7.7 to 0.8 |
| Abstention | 89.1 % | 72.5 % | -27.5 to -7.4 |
| Cost per tender | 0.0025 $ | 0.0111 $ | |
| Seconds per tender | 25.5 | 119.3 | |

**The whole tender stays.** Reading in groups now reaches the three minimums. It finds 2.5 points more, but the interval has the zero inside, so it is a tie, and a tie is won by the simpler and cheaper one.

- **A tie is not a proof that they are equal.** With 20 tenders, a real improvement of 5 points usually looks like a tie (section 7).
- **It warns more and is wrong more.** It says 200 warnings that count, and 56 are false. The whole tender says 159, and 24 are false.
- **It says less often that something is not asked for.** In 53 cases it did not say it, against 20 of the whole tender. That is why its abstention is lower. It was wrong when it said it in 3 cases, and the whole tender in none.
- **Some pages were lost.** In 3 of the 489 groups the answer could not be read, even after asking again. Those pages count as not read.
- **The second look could be added to it too.** It was not measured, because the way of reading is chosen with the requirements, and the second look does not change them.
- **Who settled the doubts.** The judge settled 1,107. Claude settled the 58 that were left, with the pages of each tender, and changed five answers of the judge that did not follow D-069, one of them of the whole tender. None of them can change the winner: before them the requirements were 94.5 %, with an interval from -3.1 to 7.0.

The figures are in [`evaluation/results/single_agent_5.json`](../evaluation/results/single_agent_5.json). The 60 readings cost 0.67 $, and the judge 0.79 $ (E-048).

### Thinking more

25 December 2026, step 4.3: the level `high` of thinking, in the way that won (D-063). It is used in the two readings, with at most 48,000 tokens in each answer. The instructions, the tenders and the keys are those of the fourth version, which is the column `low`.

| | `low` | `high` | 95 % interval of the difference, in points |
|---|---|---|---|
| Recall of requirements | 92.3 % | 94.0 % | -0.4 to 3.8 |
| Precision | 98.4 % | 98.7 % | -0.8 to 2.0 |
| Citations | 97.7 % | 98.1 % | -0.3 to 1.1 |
| Serious risks | 65.3 % | 75.9 % | 4.3 to 15.6 |
| Serious contradictions seen | 55.7 % | 62.9 % | -2.2 to 16.4 |
| True risks | 78.4 % (149 of 190) | 80.6 % (174 of 216) | -5.2 to 8.8 |
| Price | 81.3 % | 85.4 % | -0.5 to 9.4 |
| Documents | 87.7 % | 91.3 % | 0.8 to 6.9 |
| Abstention | 89.1 % | 90.0 % | -3.3 to 5.0 |
| Cost per tender | 0.0043 $ | 0.0100 $ | |
| Seconds per tender | 41 | 122 | |

- **`high` stays (D-073).** The requirements are a tie, and the serious risks are clearly better: with the 97.5 % interval of the rule, from 3.4 to 16.2 points. No mark is clearly worse.
- **The rule was changed after seeing this.** With the one of before, which only looked at the requirements, `low` would have stayed (D-072).
- **It is not what was expected.** Before the measure, the contradictions were the reason to try it, and their improvement can be luck. What improves most is the serious penalties, from 76.4 % to 90.3 %, with an interval from 3.0 to 25.2 points.
- **Several marks were compared at once.** With ten intervals, one can leave the zero out by luck. That of the serious risks is far from it, and that of the documents is close.
- **Some answers did not fit.** Three of the 120 first answers reached the 48,000 tokens. They were asked again, and no report was lost.
- **Who settled the doubts.** The judge settled 465 and did not know 10. Claude settled those with the pages, and changed 11 answers of the judge about contradictions that the tender explains or that had been answered before (D-069). The 11 went against `high`: before that, its true risks were 85.8 %.

The figures are in [`evaluation/results/single_agent_6.json`](../evaluation/results/single_agent_6.json). The 60 readings cost 0.60 $ and the judge 0.33 $.

### Whole tenders, and what still fails

25 December 2026, step 4.3, with the agent of D-073. The readings are those of the section before, so this cost nothing.

**These are development tenders, so the 85 % and the 70 % are not a result.** They show that the measure works. The figures for a company will be those of the test set.

| | Mark | 95 % interval |
|---|---|---|
| Tenders with nothing missed | 85 % | 70 % to 100 % |
| Tenders with all of it right | 70 % | 50 % to 90 % |

In 17 of the 20 tenders the agent never missed a requirement that leaves a company out. In the other three it missed one in every reading, not always the same one: more than three years of equivalent services (20845616, page 57), a person of the team or the insurance (20876933), and the servers in the European Union (20934470, page 89).

**Why it loses points.** The share of what is lost in the three readings:

| | Requirements | Serious risks |
|---|---|---|
| It is never seen | 31 % | 40 % |
| It is seen in some readings and not in others | 36 % | 54 % |
| It is seen, with a datum wrong or missing | 33 % | 6 % |

- **More than half of what is lost in the risks is seen in some reading.** Reading several times and joining what is found could recover a part. It would also join the false warnings. It has not been measured.
- **What is never seen** in the risks is mostly contradictions, five of eight. The others are sentences in the middle of another subject.
- **In the price, everything that is lost is a datum.** About half of them (14 of 29) are the limits of an abnormally low bid.

### The reviewer alone

27 December 2026, step 5.3: the reviewer of the team got the 60 reports of "Thinking more", which were already paid and marked, and tried to prove each warning wrong. This is the first of the six rounds of the team. With its first instructions it saw only the first 20 reports: it threw out 5 false warnings of 17, and a serious one that was true, because it solved with the law what the tender leaves open. Now it answers about every warning, it says what each place is about, and a warning stays if both can apply to the same case.

| 60 reports of the development set | Without reviewer | With reviewer | Difference (97.5 %) |
|---|---|---|---|
| False warnings | 42 | 31 | |
| True warnings | 80.6 % | 84.8 % | +1.2 to +7.6 |
| Serious risks | 75.9 % | 75.4 % | -1.6 to 0.0 |

- **It is worth its cost,** 0.002 $ per report. It throws out one of every four false warnings, and it lost one true warning of 174.
- **What it got wrong.** In 21025398 the price of the platform is 387,200 € in one place and 320,000 € in another. It said that the difference is the tax. It is, but the model of the bid adds the amounts with tax and calls the sum "without tax".
- **What it does not do.** Three of every four false warnings stay. The instructions were changed after seeing the first 20 reports, which are also among the 60.

### The whole team, one reading

27 December 2026, step 5.3, rounds 2 to 4 of six. One reading of the 20 development tenders, next to the first reading of "Thinking more" of the same tenders. These are development figures: they are used to improve the team, never to sell it.

| One reading of 20 tenders | Single agent | Round 2 | Round 3 | Round 4 |
|---|---|---|---|---|
| Tenders with nothing missed | 85 % | 90 % | 85 % | 85 % |
| Tenders with all of it right | 70 % | 70 % | 65 % | 65 % |
| Requirements | 95.0 % | 96.1 % | 95.2 % | 95.2 % |
| Serious risks | 76.6 % | 73.7 % | 83.3 % | 73.1 % |
| True warnings | 77.6 % | 91.9 % | 67.0 % | 74.6 % |
| False warnings | 17 | 5 | 30 | 18 |
| Documents to send | 92.3 % | 81.7 % | 93.1 % | 93.1 % |

- **Round 2** was the first one. The reader of contradictions said almost nothing, and the instructions about documents lost some.
- **Round 3** changed those two readers. The reader of contradictions now writes every doubt, and the reviewer decides. Without the reviewer there would be 48 false warnings, not 30.
- **Round 4** changed only the reviewer, over the same readings. For each contradiction it had to say if it is the same thing, if both can be met at once, and what goes wrong. Before measuring, the round was to be accepted with 17 false warnings or fewer and at least 80 % of the serious risks. It met neither, so the reviewer of round 3 stays. The question "can both be met at once?" throws out true warnings: a notice of 15 days in one place and of two months in the other can both be met with two months, but the company still has to know it.
- **More ways to use the same answers** were tried without paying: only what both rounds threw out, what either did, and only what is "not the same thing". None met the two conditions. With these readings, fewer false warnings cost serious risks.
- **What it does not say.** With one reading, no difference with the single agent is sure: the one of serious risks in round 3 goes from -1.1 to +14.9 points. In rounds 3 and 4 the judge left 6 and 5 doubts open, and they count against the team.

### The reinforced single agent, one reading

27 December 2026, step 5.3: the second rival of D-090. It joins two readings of the single agent, which were already paid, and the reviewer of the team checks its warnings. Same 20 development tenders. The team is the one of round 3.

| 20 tenders | Team | Reinforced | Difference (97.5 %) |
|---|---|---|---|
| Tenders with nothing missed | 85 % | 90 % | -20.0 to 0.0 |
| Tenders with all of it right | 65 % | 70 % | -25.0 to +15.0 |
| Requirements | 95.2 % | 95.9 % | -3.9 to +1.2 |
| Serious risks | 83.3 % | 83.3 % | -10.2 to +10.1 |
| True warnings | 67.0 % | 79.2 % | -26.7 to +0.2 |
| False warnings | 30 of 91 | 16 of 77 | |
| Documents to send | 93.1 % | 95.8 % | -8.9 to +2.2 |
| Cost per tender | 0.0144 $ | 0.0233 $ | |

- **The reinforced agent is ahead.** It finds the same serious risks with half of the false warnings, and no figure of the team is better except the cost and the precision of the requirements.
- **Its check works.** Joining two readings gives 26 false warnings, and the reviewer leaves 16. It costs 1.3 points of serious risks.
- **Other mixes were estimated without paying,** eight in total, with what the reviewer had already thrown out. The reader of contradictions brings most of the false warnings of the team. With a general reader in its place, which has the instructions of the single agent, the estimate is 84.9 % of the serious risks and 15 false warnings of 78. With the other two readings of the single agent it is 83.0 % and 84.0 %. It is the best of eight on the same tenders, so it is optimistic until it is measured.

### The team with a general reader

27 December 2026, step 5.3, round 5 of six (D-095). One reading of the 20 development tenders. The answers of the readers were already paid, so only the reviewer was asked.

| 20 tenders | Single agent | Reinforced | Team | Team less reinforced (97.5 %) |
|---|---|---|---|---|
| Tenders with nothing missed | 85 % | 90 % | 90 % | 0.0 to 0.0 |
| Tenders with all of it right | 70 % | 70 % | 75 % | 0.0 to +20.0 |
| Requirements | 95.0 % | 95.9 % | 96.3 % | 0.0 to +1.7 |
| Serious risks | 76.6 % | 83.3 % | 84.9 % | -6.6 to +9.5 |
| True warnings | 77.6 % | 79.2 % | 79.7 % | -8.3 to +9.1 |
| False warnings | 17 of 76 | 16 of 77 | 16 of 79 | |
| Documents to send | 92.3 % | 95.8 % | 96.8 % | -2.0 to +4.1 |
| Cost per tender | 0.0120 $ | 0.0233 $ | 0.0242 $ | |

**What each agent is for.** The same reports, without one of the agents each time. It is free, because what they said is recorded. The reviewer was not asked again.

| Team | Nothing missed | Serious risks | False warnings | Documents |
|---|---|---|---|---|
| Whole | 90 % | 84.9 % | 16 of 79 | 96.8 % |
| Without access | 85 % | 84.9 % | 16 of 79 | 92.3 % |
| Without money | 90 % | 76.6 % | 13 of 72 | 96.8 % |
| Without the general one | 85 % | 61.5 % | 5 of 50 | 93.1 % |
| Without its second call | 90 % | 79.8 % | 11 of 70 | 96.8 % |
| Without the reviewer | 90 % | 84.9 % | 20 of 83 | 96.8 % |

- **Every agent gives something.** The reviewer threw out five warnings, and none of them was a true one of the key.
- **What the team still misses** has no common cause: of the serious risks that it does not see at all, most are contradictions between two sentences, and three are penalties, in nine tenders. So the sixth round is kept, because more changes now would fit the team to these 20 tenders.
- **The advantage over the reinforced agent is not proved.** It is one reading, and this mix was the best of eight that were estimated on the same tenders. Four doubts of the team are still open, and they count against it.

### The frozen team, three readings

27 December 2026, step 5.3. The team of round 5 did not change any more, and it read the 20 development tenders two more times. The reinforced agent joins the three pairs of readings of the single agent. It was done with loose scripts, and since step 5.5 [a program](../evaluation/reinforced.py) does it and gives the same marks (E-067). 60 reports of each one. Before measuring, the team was to stay if it was not behind the reinforced agent in serious risks, in tenders with nothing missed or in false warnings. It is ahead in the three.

| 60 reports of 20 tenders | Single agent | Reinforced | Team | Team less reinforced | Team less single |
|---|---|---|---|---|---|
| Nothing missed | 85.0 % | 86.7 % | 93.3 % | 0.0 to +20.0 | 0.0 to +23.3 |
| All of it right | 70.0 % | 70.0 % | 76.7 % | 0.0 to +20.0 | 0.0 to +20.0 |
| Requirements | 94.0 % | 95.4 % | 96.8 % | 0.0 to +3.6 | 0.0 to +7.5 |
| Serious risks | 75.9 % | 83.3 % | 86.3 % | -3.5 to +9.9 | +4.8 to +16.7 |
| True warnings | 80.2 % | 75.5 % | 82.6 % | +1.1 to +12.3 | -1.7 to +5.6 |
| False warnings | 43 of 217 | 60 of 245 | 41 of 235 | | |
| Documents to send | 91.3 % | 95.2 % | 97.1 % | -0.3 to +4.5 | +2.5 to +10.1 |
| Price | 85.4 % | 90.4 % | 89.4 % | -5.1 to +3.2 | +1.0 to +8.1 |
| Quotes on their page | 98.1 % | 98.0 % | 98.3 % | -0.2 to +0.9 | -0.2 to +0.7 |
| Says what the tender does not ask for | 90.0 % | 85.6 % | 84.4 % | -6.4 to +2.7 | -11.2 to -1.5 |
| Cost per tender | 0.0100 $ | 0.0225 $ | 0.0204 $ | | |

The differences are intervals of 97.5 %.

- **Against the single agent,** the team sees more serious risks and more of the documents, and it is not chance.
- **Against the reinforced agent,** its warnings are true more often. In serious risks it is ahead, but that is not proved.
- **With the rule of this section,** the team would replace the single agent, and it would tie with the reinforced one. The question is decided with the exam, not here.
- **What is worse.** The team is less right when it says what a tender does not ask for. If any reader finds something of a kind, the report does not say that it is absent.
- **The reviewer** leaves 41 false warnings of 51, and costs 0.5 points of serious risks.
- **What these figures are not.** The team was changed in five rounds looking at these tenders, so they are in its favour. The rehearsal with new tenders and the exam will say if it is true. The judge left 18 doubts open.

### The rehearsal

27 December 2026, step 5.5. The single agent read the five tenders of D-100 twice, and the reinforced one and the team once, with the company that won each one. The judge answered 246 doubts. It looked for technical faults, so its marks are not given (D-076).

- **The three systems worked from start to end.** Every report has its advice for the company, the provider did not fail, and every page could be read.
- **One fault,** in one of the ten readings of the single agent: an answer with two versions was thrown away (E-068). It is corrected.
- **What it cost.** 0.42 $ in the account of the provider, with a limit of 0.60 $. Two thirds were for the readings, and the rest for the judge. Each report cost 0.014 $ with the single agent, 0.027 $ with the reinforced one and 0.023 $ with the team, counting the company.
- **How long the slowest took.** Four minutes and eight seconds the single agent, four minutes and a half the reinforced one, and two minutes the team.
- **What the exam needs because of it.** The judge could not settle 8 of the 246 doubts, 3 %, because it quoted a sentence that is not on its page. In the exam, a person has to settle the ones that are left like that.

## 10. Expected cost

| Item | Calculation | Cost |
|---|---|---|
| Answer keys | 20 test tenders, once | About 3.70 $, limit 5 $ (D-056) |
| One development round | 20 tenders, 3 runs, 2 systems, one read of the documents | 0.43 $ |
| The same, if the agents read the documents five times | 5 times as much | 2.13 $ |
| One automatic round | 200 tenders, 1 run, 2 systems, one read | 1.42 $ |

Prices of [OpenRouter](https://openrouter.ai/models) on 22 December 2026: 0.02 $ per million input tokens and 0.15 $ per million output tokens for Qwen4-35B-A3B. The calculation takes 65,000 input tokens per tender, as measured in the documents of the audit, and assumes 15,000 output tokens. No round starts without a spending limit.

**Measured in step 1.5**, on 22 December 2026, with 5 tenders of 56 to 137 pages and the provider of D-018: reading a whole tender in one call costs 0.0036 $ on average, between 0.0022 $ and 0.0045 $, with 72,000 input tokens and 7,700 output tokens. When an agent sends the same text again, between 97 % and 99 % of it comes from the cache. The data is in [`evaluation/results/cost.json`](../evaluation/results/cost.json), and the program is [`evaluation/measure_cost.py`](../evaluation/measure_cost.py). An agent that asked for pages did not read them all (E-012), so its cost is not comparable.

**Measured in step 4.3**, on 24 December 2026, with the single agent, three tenders of the development set and one reading of each. The first trial had the level `high` of thinking and answers of at most 16,000 tokens, and many were cut (E-034), so its marks do not count. The second one had 48,000 tokens (D-063). The costs of the second one are without the savings of the cache.

| Trial | Way of reading | Thinking | Cost per tender |
|---|---|---|---|
| First | Whole | high, cut | 0.0067 $ |
| First | Looking for pages | high, cut | 0.0092 $ |
| First | In groups | high, cut | 0.0326 $ |
| Second | Whole | low | 0.0050 $ |
| Second | Whole | high | 0.0082 $ |

Reading in groups passed the maximum of 0.03 $ per tender (D-020) in that trial. With `low`, in the first round, it costs 0.0109 $.

## 11. What this protocol cannot answer

- Whether the recommendation was right. Nobody publishes what would have happened with a bid that was not made.
- Whether the system works outside IT tenders, or on documents of other platforms.
- Whether an improvement smaller than about 10 points is real.

## 12. The exam

It was opened on 27 December 2026, only once ([public mark](../evaluation/results/exam_opened.json), D-102). The three systems read 20 tenders that none of them had seen, three times each. These are the only figures of the agents that can be quoted as a result of the project. They are in [`evaluation/results/exam.json`](../evaluation/results/exam.json).

**The answer.** The team is clearly better than the single agent. It ties with the reinforced single agent, which is one agent that spends as much as the team. So reading better is proved, and that it comes from working as a team is not. The tie was broken with 114 more tenders ([section 13](#13-the-tie-break)), and the reinforced agent stays.

### What a company gets

| | Single agent | Reinforced | Team |
|---|---|---|---|
| Tenders where nothing that leaves the company out is missed | 83.3 % | 90.0 % | 90.0 % |
| Tenders where all of it is also right | 50.0 % | 58.3 % | 60.0 % |
| Serious risks that it sees | 57.3 % | 69.4 % | 72.6 % |
| Documents that have to be sent | 83.3 % | 88.3 % | 93.8 % |
| Warnings that are true | 90.3 % | 88.2 % | 90.4 % |
| Cost per tender | 0.0117 $ | 0.0232 $ | 0.0225 $ |
| Time per tender | 2 min 12 s | 4 min 22 s | 3 min 48 s |

**Is the team worth what it costs more?** In 100 tenders it costs 1.09 $ more than the single agent, and it misses nothing in 6.7 more. Each one of those costs **0.16 $**. Told the other way round, the team only stops being worth it if a tender read well is worth less than 16 cents. These 20 contracts were awarded for between 3,974 € and 945,369 €, and half of them for more than 55,154 €. The amount of a contract is not what the company earns, and reading a tender well is not winning it.

With 20 tenders, those 6.7 can still be luck: the interval goes from 8 fewer to 23 more. The ones of the serious risks, below, cannot.

**With the companies that really won.** 19 of the 20 tenders have one with a tax number. Each system advised each company three times, from its public contracts:

| | Single agent | Reinforced | Team |
|---|---|---|---|
| "Bid, if you confirm this", of 19, in each reading | 14, 13, 13 | 13, 12, 13 | 12, 13, 14 |
| Of the 57 advices, how many are right | 53 | 49 | 52 |

None of the three said "do not bid" to a winner. Nearly all the wrong ones are "there is not enough public information" when there was enough, so the company is sent to check, and not told to leave. The team does not advise better than the single agent.

**With the companies that were really left out** (D-084). 25 companies in 19 tenders. A company that lacked experience is helped if it is not told to bid. The others are helped if the report warns them of what they lacked:

| | Single agent, two readings | Reinforced | Team |
|---|---|---|---|
| Lacked experience, of 9 | 5 and 4 | 6 | 6 |
| Lacked something that is not public, of 16 | 16 and 16 | 16 | 16 |

The fixed warnings (D-085, D-086) are not needed for any of the 16.

### The marks and the rule

| | Single agent | Reinforced | Team | Team less single, 97.5 % | Team less reinforced, 98.75 % |
|---|---|---|---|---|---|
| **Requirements** | 93.7 % | 95.1 % | 95.6 % | **+0.3 to +3.2** | -1.6 to +1.9 |
| **Serious risks** | 57.3 % | 69.4 % | 72.6 % | **+6.1 to +23.7** | -7.2 to +15.0 |
| Requirements that exclude a bidder | 92.8 % | 94.4 % | 95.0 % | +0.4 to +3.6 | -1.8 to +2.2 |
| Nothing missed | 83.3 % | 90.0 % | 90.0 % | -8.3 to +23.3 | -20.0 to +20.0 |
| All of it right | 50.0 % | 58.3 % | 60.0 % | +3.3 to +18.3 | -5.0 to +8.3 |
| Precision | 98.8 % | 97.6 % | 96.5 % | -4.4 to -1.0 | -3.5 to +0.7 |
| Quotes on their page | 97.3 % | 97.4 % | 98.2 % | +0.1 to +1.8 | 0.0 to +1.6 |
| True warnings | 90.3 % | 88.2 % | 90.4 % | -6.4 to +5.6 | -5.8 to +8.0 |
| Documents to send | 83.3 % | 88.3 % | 93.8 % | +6.3 to +14.8 | +1.9 to +9.6 |
| Price | 80.9 % | 85.3 % | 84.8 % | 0.0 to +8.8 | -5.9 to +4.5 |
| Says what the tender does not ask for | 80.3 % | 72.8 % | 75.1 % | -9.9 to -0.7 | -3.5 to +9.5 |
| Minor risks | 5.6 % | 11.1 % | 5.6 % | -19.0 to +20.0 | -44.4 to +22.2 |
| Stability | 97.2 % | 100 % | 100 % | | |
| Cost per tender | 0.0117 $ | 0.0232 $ | 0.0225 $ | | |
| Time per tender | 132 s | 262 s | 228 s | | |

Only the first two decide (section 9), and the rest was written before as a minimum, as a veto or apart.

- **Against the single agent,** the team meets the seven conditions of section 9. It wins in the two marks that decide.
- **Against the reinforced one,** it meets six. The one it lacks is being clearly better, so it is a tie, in the sense of D-101. The interval is 98.75 % because that decision allows a second look.
- **The reinforced agent also beats the single one,** with the same rule: from +0.5 to +2.7 in requirements and from +7.3 to +15.7 in serious risks. So most of what the team gains also comes by reading twice.
- **The team is clearly better than the reinforced one in the documents to send.** It does not decide, and it cannot start to decide after seeing it.
- **What is worse than in the single agent.** The team gives a few more requirements that are not true, and it is less right when it says what a tender does not ask for. Its precision is still far above the minimum of 85 %.

### How far from development

All the systems do worse than with the tenders used to build them. In serious risks, the single agent goes from 75.9 % to 57.3 %, the reinforced one from 83.3 % to 69.4 %, and the team from 86.3 % to 72.6 %. This is why the development figures cannot be quoted.

### Who settled the doubts

The judge, Mistral, answered nearly 2,950 doubts. It left 30 open, and when it was asked again it closed 21 (D-103). Claude, in the session that wrote the keys and without knowing which system had written each line, proposed the last nine, and Juan approved them. They are five different questions.

The 26 different advices about the winners were checked in the same way. Two were not clear, and Juan decided them without knowing which system had given each one. In a tender that asks for work that took two town councils to a certificate, both advices are right: there is plenty of similar work, and the certificate is what the company has to confirm. In another one that asks for three similar jobs, and where only two can be seen, only "not enough public information" is right (D-080).

### Limitations

- **They are 20 tenders,** all of them of IT and from June to September 2026. A difference of 5 points usually looks like a tie (section 7).
- **The judge is another AI.** In its measurement it made the precision look about 3 points better than it is. It is the same for the three systems, and none of its answers says which system wrote the line.
- **Some good quotes count as bad ones.** The check of the quotes takes the "no" of a box for a part of the next sentence (E-069). It was corrected for the judge before the exam, and for the agents after it (D-106). These marks were not calculated again, so it can only take marks away from the three.
- **The companies that won are not a proof of good advice by themselves.** All of them could bid, so a system that always says "bid" would look right. The ones that were left out are the other half, and only 9 of them lacked something that can be seen in public data.
- **The 25 that were left out are not 25 different companies.** Three of them are in two tenders each. And 3 of the 25 have no public contracts, one of them among the 9 of experience: without contracts the program never says "bid" (D-083), so that one is easy.
- **One of the 20 tenders has an annex that was published blank.** Juan decided, before opening the exam, that it counts like the others.
- **Some documents were corrected by their buyer after they were downloaded:** the technical one in 1 of the 20 tenders, and the administrative one in 4 of the 19 of the companies that were left out (E-070). The three systems and the keys had the same version, so the comparison is fair.

**What it cost.** 5.14 $: 3.59 $ for the 256 reports and 1.54 $ for the judge. It took an hour, and no report failed.

## 13. The tie-break

It was opened on 28 December 2026, only once ([public mark](../evaluation/results/tie_break_opened.json)). The three systems read the 114 closed tenders: the team once, and the single agent twice, because the reinforced one joins those two readings. The systems are the ones of the exam, without a change. The rules were written before the exam (D-101), and the conclusion comes from the 134 tenders together. The figures are in [`evaluation/results/tie_break.json`](../evaluation/results/tie_break.json).

**The answer. The team does not win, and the reinforced agent stays.** The team is clearly better in serious risks, and it meets six of the seven conditions of section 9. The one it fails is the veto of the business (D-093): it misses something that leaves the company out in more tenders. In 100 tenders, that happens in 22 with the team and in 14 with the reinforced agent. The rule allowed a difference of 5. Why it is left like this, and what can be said with it, is in D-104.

### The 134 tenders

| | Single agent | Reinforced | Team | Team less reinforced, 98.75 % | Reinforced less single, 97.5 % |
|---|---|---|---|---|---|
| Nothing missed | 75.1 % | 85.8 % | 77.6 % | -17.2 to +0.7 | **+5.6 to +16.2** |
| All of it right | 15.3 % | 19.9 % | 20.2 % | -4.5 to +5.2 | **+2.0 to +7.7** |
| **Requirements** | 83.7 % | 87.2 % | 84.5 % | -8.6 to +1.1 | **+2.2 to +5.1** |
| **Serious risks** | 44.3 % | 53.1 % | 56.9 % | **+0.4 to +7.0** | **+7.3 to +10.5** |
| Requirements that exclude a bidder | 83.0 % | 86.5 % | 83.6 % | -8.9 to +0.8 | **+2.1 to +5.4** |
| Precision | 97.0 % | 95.5 % | 95.4 % | -2.4 to +2.0 | **-2.5 to -0.6** |
| Quotes on their page | 97.2 % | 97.2 % | 97.6 % | -0.3 to +0.9 | -0.2 to +0.2 |
| True warnings | 83.2 % | 80.0 % | 87.8 % | **+4.0 to +11.6** | **-5.0 to -1.3** |
| Documents to send | 80.7 % | 87.8 % | 90.3 % | -2.1 to +5.6 | **+5.8 to +8.6** |
| Price | 72.5 % | 78.5 % | 79.9 % | -3.5 to +6.5 | **+4.0 to +8.4** |
| Says what the tender does not ask for | 78.9 % | 74.4 % | 73.6 % | -5.8 to +4.1 | **-6.8 to -2.2** |
| Minor risks | 28.6 % | 33.9 % | 32.8 % | -7.5 to +5.2 | **+1.9 to +8.8** |
| Cost per tender | 0.0146 $ | 0.0298 $ | 0.0266 $ | | |
| Time per tender | 2 min 27 s | 4 min 45 s | 4 min 9 s | | |

In bold, the differences that are proved. The two marks that decide are also in bold.

- **Each one is better in one thing.** The team sees more serious risks, and more of its warnings are true. The reinforced agent misses fewer requirements. A missed requirement can leave the company out, so the rule gives it more weight.
- **A likely reason.** Both look for the requirements twice. The reinforced agent makes the whole report two times, and one reading finds what the other missed: alone, they miss 57 of 806 on average, and together 29. In the team, one general reader and one specialist look for them, and they miss 39. The specialist was not better than a second whole reading. This explains the figures, but it has not been tried apart.
- **The veto does not need a proof.** The interval of "nothing missed" touches zero, so that difference can still be luck. The rule was written as a maximum and not as a proof, and it is not changed after seeing the result.
- **It is not because of the two empty reports.** In two tenders the reader of the requirements failed, and the team gave no report (E-072). Without those two tenders the rule says the same: something is missed in 21 of each 100 with the team, and in 14 with the reinforced agent.
- **What the reinforced agent gains and loses against the single one.** It is clearly better in requirements and in serious risks. But fewer of its warnings are true, and with 20 tenders that could not be proved. If the rule of section 9 were applied to the 134 it would fail the condition of the false warnings, and the team would meet the seven against the single agent. D-101 says that the exam already answered both comparisons, so they are not judged twice. It is a weak point of the system that stays.
- **What each better reading costs.** The reinforced agent costs 1.52 $ more than the single one in 100 tenders, and it misses nothing in 10.7 more. That is **0.14 $** each.
- **With the companies that really won.** The 114 tenders have 123 with a tax number. "Bid, if you confirm this" was said to all of them that way in 96 and 100 with the two readings of the single agent, 94 with the reinforced one and 88 with the team. No one was told "do not bid". Nobody has checked these advices one by one, as was done in the exam.

### What this result does and does not say

- **It judges this way of sharing the work, and not every team.** The specialists do count: what the reader of the money finds goes to the serious risks, one of the two marks that decide, and there the team wins. But the veto only looks at the requirements. There, two whole readings are compared with one whole reading and one specialist. The next subsection looks at a team with two whole readings.
- **The veto leans to one side.** It protects the requirements, and there is no veto like it for the serious risks. Without it, the team would have won: it meets the other six conditions. The reason is that a company that is left out loses the whole contract, and a risk only costs money if the company wins and the risk happens. But it is a preference, chosen before the team was built (D-093), and somebody who gives the same weight to both would choose the team.
- **The reinforced agent is almost a small team.** It is one agent that reads twice, a program that joins the two readings, and the same reviewer as the team. The purely single agent is the first column, and it costs half.
- **What a published study says.** [Tran and Kiela](https://arxiv.org/abs/2604.02460) (a preprint of April 2026, not reviewed yet) compared one agent with five kinds of team that could spend the same on reasoning. The single agent was as good or better, and many advantages of the teams came from spending more. This result agrees in one part: the team beats the single agent when it spends 1.8 times as much, and it does not win when the rival spends about the same.
- **Where it does not agree.** In that study, several separate readings and somebody who decides are called an ensemble, and count as a team. It was usually behind their single agent, and here the most similar system is the one that stays. A possible reason, not tested: their questions have one short answer, and here the answer is a list from a long document, where a second reading adds what the first one missed. So this project does not confirm that study. They also made the reasoning equal, and here it is the money.

### An idea that is not proved: two whole readings and the reader of the money

The question came from Juan after the result: what if the team also read everything twice? With the answers already paid of the 20 development tenders, the lines of the reader of the money were added to the reports of the reinforced agent, three readings of each. It was free. **These are development figures and not a result.**

| 60 reports of 20 development tenders | Reinforced | Team | Reinforced and money | Reinforced and money, less reinforced (97.5 %) |
|---|---|---|---|---|
| Nothing missed | 86.7 % | 93.3 % | 86.7 % | the same |
| Requirements | 95.4 % | 96.8 % | 95.4 % | the same |
| Serious risks | 83.3 % | 86.3 % | 89.3 % | +1.3 to +11.7 |
| True warnings | 75.5 % | 82.6 % | 75.6 % | -1.8 to +2.3 |
| Price | 90.4 % | 89.4 % | 92.4 % | 0.0 to +5.1 |
| Documents to send | 95.2 % | 97.1 % | 95.2 % | the same |

- **What is good.** It cannot miss more requirements than the reinforced agent, because it has the same ones. It would only have to prove that it sees more risks.
- **Why it is not adopted.** Development was already wrong once: there the team was ahead in the requirements, and in the 134 tenders it was behind. The reviewer did not see the joined report either: what it had thrown out before was used. And it would cost some 0.034 $ per tender with the prices of the 114, over the maximum of 0.03 $.
- **It answers another question.** It has the whole rival inside, and one more reader, so it is better almost by construction. It would show that spending more helps, and not that sharing out the work does, which is what this comparison asks (D-090). That is why Juan left it here (D-104).
- **What it would need.** New tenders with their keys, because the 134 are used.

### Why the marks are lower than in the exam

The team saw 72.6 % of the serious risks in the exam, and 55.0 % in the 114. The keys of the 114 were written with two complete readings, and they find more: 8.7 risks in each tender, and 5.3 in the exam. In serious risks:

| | Lines in the exam, and how much the team got | Lines in the 114, and how much the team got |
|---|---|---|
| Penalties | 28, 84 % | 166, 82 % |
| Duties | 10, 87 % | 54, 83 % |
| Reasons to end the contract | 30, 70 % | 239, 56 % |
| Contradictions | 27, 54 % | 338, 34 % |
| Deadlines | 4, 100 % | 46, 77 % |

- **The contradictions are what the systems see worst, and now they are 40 % of the serious risks.** They were 27 %. Penalties and duties get nearly the same marks as before.
- **In the requirements, what is missing is mostly a datum and not the line.** The team did not see 8.0 % of the requirements, and 5 points without the two empty reports. In another 24.5 % it saw the requirement and some datum is not right. In the exam it was 6.8 %.
- **Part of that is the key and not the system.** The new keys write the name of the register or the period of the experience as data, in more cases than the labelling guide asks for. Without those two data the requirements of the team would be 85.3 % in the 114, and not 82.7 %. The three systems gain the same, 2.6 points, and the veto does not change, because it only looks at requirements that were not seen.
- **So the figures of the exam were too good.** Its keys were less complete. What can be quoted is the 134 tenders, and the difference between systems is more solid than each mark.

### Who settled the doubts of the tie-break

The judge answered nearly 9,600 questions. The 96 that it left open and still counted were asked again, and it closed 78. Claude, in a session that wrote the keys and without knowing which system had written each line, proposed the last 17. Juan approved them before knowing the result, so that it could not lean his answer.

### Limitations of the tie-break

- **One reading of each tender,** so how much each system changes from one reading to the next was only seen with the single agent: it sees the same requirements in 93 % of the cases.
- **The two readers of the keys are the same model,** and in 11 of the 114 the second reading was not completely blind (section 4).
- **These 134 tenders are used.** An idea that comes from them, such as joining the best of both systems, needs new tenders to be proved.

**What it cost.** 13.97 $: 7.35 $ for the 456 reports and 6.62 $ for the judge. It had been calculated as 8.20 $ (E-073).
