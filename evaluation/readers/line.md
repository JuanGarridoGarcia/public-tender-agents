
Each line is an object with these fields:

- "kind": one of the kinds of its list. They are written below.
- "what": the thing, in English and in a few words.
- "data": an object with the data of section 3 of the guide. The values are copied from the document, word by word. It is {} if there is none.
- "where": where the document says it, one or more places. Each one has "document" ("administrative" or "technical"), "page" (the number in the mark before the page) and "quote", a sentence of 3 to 40 words copied from that page without changing or skipping anything. The data have to be in it.
- Only if they apply: "lot" (its number, as text), "condition" (when the line does not always apply) and "note".

Example of a line of "requirements":

{"kind": "economic solvency", "what": "Turnover in the best of the last three years", "data": {"amount": "135.840 euros"}, "where": [{"document": "administrative", "page": 10, "quote": "por importe igual o superior a 135.840 euros"}]}

The kinds of each list:

