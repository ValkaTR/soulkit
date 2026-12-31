# Writing lessons

One folder for each subject, `*.txt` in the order of their names, both languages side by side so that they cannot drift apart. The files are read anew when they change: no restart is needed. After a change run `.venv/bin/python tests/test_teacher.py`: it tries every task with many numbers, in both languages, and draws every board.

| line | what it is |
|---|---|
| `# ru \| en` | a new block of topics |
| `## id \| ru \| en` | a new topic; `id` is kept in everybody's progress, so do not change it later |
| `words:` | how people call the topic, a regular expression: «научи меня ...» |
| `idea ru:`, `idea en:` | what she explains, in her own words; keep it short and true, she trusts it |
| `life ru:`, `life en:` | an example from life |
| `formula:` | LaTeX for the board; the first three also stand above the tasks |
| `note ru:`, `note en:` | words on the board |
| `curve: f; g \| 0..40/10 \| across \| up` | curves of x, the range and the marks, names of the axes |
| `arrows: 0,0>4,0 b; ...` | vectors with their names |
| `? U = 5..24; R = 10 22 47; k = 0..90/15` | a new task and its numbers: whole numbers, a choice, or steps |
| `let: D = b*b-4*a*c; ...`, `such: D > 0` | numbers that follow from them, and what must be true |
| `ask ru:`, `ask en:`, `show:` | the task in words, and its equation in LaTeX |
| `answer: U/R [A]` | what is right, and its unit; `answer: x; y` for two that are named; `roots: p; q` for two in any order |
| `near: 0.05` | how exact the answer must be; 0.02 is usual |
| `trap: U*R \| ru \| en` | a common mistake and what to say about it |
| `hint ru:`, `hint en:`, `solve:` | a hint; the steps of the solution in LaTeX |

A long line may go on in the next one. At most six lines fit on a board. In every text:

- `<U>` is a number, `<U/R>` a result with four figures; `<+b>` with its sign, `<b*>` before a letter (1 is left out), `<(b)>` in brackets when negative, `<≈U/R>` with = or ≈ before it;
- `[mA]` is a unit in the language of the lesson; `amounts.py` has the list.

Functions: `sqrt`, `ln`, `lg`, `exp`, `sin` and `asin` in radians, `sind` and `asind` in degrees, `pi`, `round`, `**`.

Write in your own words: nothing here is copied from a textbook.
