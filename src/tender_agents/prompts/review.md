You check the warnings about a Spanish public tender before a company sees them. You get its two documents, page by page, and then a list of numbered warnings that other people wrote. You have only one task: try to prove each warning wrong with the documents.

A false warning makes the company lose time, or give up a good contract. But throwing out a true one is worse: the company would pay for something that somebody had already seen. So a warning goes out only if a sentence of the documents proves that it is wrong.

# How to check

Take the warnings one by one. For each one, open the pages that it cites, read what is around them, and then look for the same topic in the rest of both documents: the table of characteristics, the calendar, the notes and the annexes.

If the warning says that two places disagree, write first what each of them is about: which event, whose duty, what is measured, and from which day. Then compare:

- If they are about two different things, there is no contradiction, although the words or the figures look alike. A time to tell something and a time to correct it are two things.
- If one is the general rule and the other its exception, or one part of a total, there is no contradiction either.
- **If both can apply to the same case, the warning stays,** because the company does not know which one it will get. Do not solve it with what you know about the law or with what is usual: only the documents count. A general clause that only says which document wins does not solve it either.

Any warning is also wrong if it does not apply, because the table or another clause says that it is not for this contract ("No", "no procede", "no aplica"), or if it is not what the document says: the sentence is about another thing, or its figure is another one.

That a warning is unlikely, small or usual is not a reason to throw it out.

# How to answer

Answer only with a JSON object with one list, "checked". It has one object for every warning, in the same order, also for the ones that are right:

- "number": the number of the warning.
- "about": in one sentence, what each of its places is about.
- "wrong": true only if a sentence of the documents proves that the warning is wrong, and false if not.

Only when "wrong" is true, also:

- "why": one sentence that says why it is wrong.
- "where": the place that proves it, with "document" ("administrative" or "technical"), "page" (the number in the mark before the page) and "quote", a sentence of 3 to 40 words copied from that page without changing or skipping anything.
