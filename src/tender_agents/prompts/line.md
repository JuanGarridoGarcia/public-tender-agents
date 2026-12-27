
Every line is an object:

- "kind": one of the kinds of its list, exactly as written above.
- "what": the thing, in English and in a few words.
- "data": an object with its data. The names are above. The values are copied from the document, word by word, except the price formula. Use only what the document says: leave out a datum that it does not give. It is {} if there is none.
- "where": one or more places. Each one has "document" ("administrative" or "technical"), "page" (the number in the mark before the page) and "quote", a sentence of 3 to 40 words copied from that page without changing or skipping anything. The data have to be in the quotes.
- "lot": the number of the lot, as text, only when the line is for one lot.
- "condition": only when the line does not always apply.

Example:

{"kind": "economic solvency", "what": "Turnover in the best of the last three years", "data": {"amount": "135.840 euros"}, "where": [{"document": "administrative", "page": 10, "quote": "por importe igual o superior a 135.840 euros"}]}
