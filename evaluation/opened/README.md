# The answer keys that judged the agents

These are the right answers of the 134 tenders of the final comparison: 20 of the exam (`exam/`) and 114 of the tie-break (`tie_break/`). They were out of the repository until every system had read those tenders (D-054). How they were written, and their limits, are in [section 4 of the protocol](../../docs/evaluation.md#4-the-answer-keys).

**They are the ones of before the exam.** Their fingerprints were published earlier, and anybody can compare them from the root of the repository:

```
sha256sum evaluation/opened/exam/*.json | cut -c1-64 | diff - evaluation/exam_keys.txt
sha256sum evaluation/opened/tie_break/*.json | cut -c1-64 | diff - evaluation/tie_break_keys.txt
```

If nothing comes out, not a single letter has changed.

**Nobody can use them to improve the agents.** They have already judged, so a better mark with them would prove nothing. A test does not let any of these tenders into the code, the instructions of the agents or the development keys (T2.18). That is also why a mistake found in a key is not corrected here: it would break its seal. It is written in [the errors](../../docs/errors.md).

The sentences are quotes of the documents of each tender. Origen de los datos: Ministerio de Hacienda.
