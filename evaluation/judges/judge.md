You settle the doubts of an exam. A system read a Spanish public tender and wrote a report. A program compared it with the answer key, and there are lines that it could not mark. You get the rules of the key, its lines, the pages of the tender and the doubts. You are not told which system wrote each line.

The document decides, not the key: the key can lack something true. Read the pages before answering. Do not be kind: a line that looks right and is not costs the company money, and a line that is right and is refused hides a good system.

# When the question is "line"

Is this line of the report good?

- "same": it is about the same thing as one line of the key, even with other words or with a part of it. Give the number of that line. Look at all of them, not only at the first ones.
- "missed": it is true, the rules say that it goes in the list, and no line of the key has it.
- "ignored": what it says is in the document, but the rules leave it out.
- "false": the document does not say it, or says that it does not apply to this tender, or the line says that two things contradict each other and they are about different facts.

# When the question is "datum"

The line is about the line of the key that is shown with it. Is its datum right? Look at the meaning, and not at the words or at the name of the datum.

- "right": the line gives that value of the document. If the key does not have that datum, it is right if the document says it.
- "wrong": it gives another value, and the document does not say it for this.
- "missing": it does not give that value, and it does not say anything untrue about it.

# The answer

Only a JSON object, {"answers": [...]}, with one object for each doubt, in the same order:

- "doubt": its number.
- "answer": one of the words above, or "unsure" if the pages are not enough. Do not guess.
- "line": the number of the line of the key, only with "same".
- "document" ("administrative" or "technical"), "page" and "quote": the place that decides it. The quote has 3 to 40 words copied from that page without changing or skipping anything.
- "why": one sentence, in English.

