# Live browser gameplay verification
**Date:** December 31, 2026 (IST)  
**Tested release:** [d3830cf](https://github.com/siddugarlapati/crossword-lab/commit/d3830cf95c8ab4b761440fa7327c3e88ede9d6fa)  
**Public demo:** https://siddugarlapati.github.io/crossword-lab/

Ten automated interactive browser playthroughs on the published website. These use known grid fixtures to check UI state and do **not** count as independent human difficulty trials or creator training rounds. The three recorded persona traces and frozen-policy results in the assignment artifacts are unchanged.

| Run | Date | Scenario | Observed result |
|---:|---|---|---|
| 1 | Dec 28 | Enter every correct cell | All cells correct; puzzle complete |
| 2 | Dec 29 | Enter every correct cell | All cells correct; puzzle complete |
| 3 | Dec 30 | Enter every correct cell | All cells correct; puzzle complete |
| 4 | Dec 28 | Enter one wrong letter | 0/26 correct; exactly one incorrect mark |
| 5 | Dec 29 | Enter two correct cells | 2/26 correct, progress 2/26 |
| 6 | Dec 30 | Lowercase letter and invalid digit | Normalized lowercase; rejected digit; 1/32 correct |
| 7 | Dec 28 | Select clue, type letter, use arrow key | Focus moved from row 3 column 1 → 2 → 3, 1 correct |
| 8 | Dec 29 | Reveal answers and hide/reset | All 26 filled cells locked; check disabled; then all 26 blank and editable |
| 9 | Dec 30 | Change date mid-game and play new grid | Reset to 0/32 on new date; one correct cell checked |
| 10 | Dec 30 | Finish with one incorrect cell, repair answer | 31/32 correct and exactly one incorrect mark; then puzzle complete |

**Result: 10/10 passed.** A minor singular/plural issue in the wrong-cell message was identified (one filled cell); the UI wording was polished with a dedicated regression test. No game rules, generated grids, player scores, or experiment artifacts were modified by this quality pass.
