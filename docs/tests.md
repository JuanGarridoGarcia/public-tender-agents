# Tests

Every test of the project, what it protects and its history. T1.4 keeps this page in step with the code.

## How a test is added

1. It is reviewed before it is proposed: can it be stronger, and can it get in the way of normal work?
2. Juan approves it before it is written.
3. It is reviewed again once it is written, and it has to be seen failing: what it protects is broken on purpose.
4. It gets a row here and a line in the history.

A good test here is strong and not rigid:

| Strong | Not rigid |
|---|---|
| It names the real failure it catches | It includes a correct case that has to pass |
| It uses real data where it can | Its false alarms are measured with real data |
| It protects against a family of errors, not one case | It checks the result, not the inner details |
| It has been seen failing | An exception is possible when it is written down with its reason |

A test has a number such as T1.1, written in a comment just above each of its functions. The first figure is the phase.

## Catalogue

### Phase F1. Foundations

| ID | What it protects | Where |
|---|---|---|
| T1.1 | A key cannot be committed. Three made-up OpenRouter keys are refused: in a variable, loose in the code and in a header. The same files without the key enter, and so do two texts that only look like a key: the real SHA-256 fingerprints of the audit and the example of a manual | `tests/repository/test_commits.py` |
| T1.2 | Careless code cannot be committed: a badly formatted file and a type error are refused, and correct code enters. No Python file escapes the checks, except a short list with its reasons | `tests/repository/test_commits.py` |
| T1.3 | Nothing private or heavy is published: no PDF, no compressed data and no tax number of a person. Files are recognised by their content, not by their name | `tests/repository/test_contents.py` |
| T1.4 | This catalogue is true: every test has a row and every row has a test | `tests/repository/test_catalogue.py` |

## History

| Date | Tests | Change | Why |
|---|---|---|---|
| 2026-12-22 | T1.1 to T1.4 | Written (step 1.1) | First version |
