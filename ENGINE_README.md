# Engine: News crosswords with feedback-driven difficulty

An original, deterministic Python 3.10+ implementation (standard library only; no keys,
paid services, external model calls or network traffic at runtime).

## Run exactly once

```sh
python run.py --submission-date 2026-12-31
python -m unittest discover -s tests -v
```

This uses the eight recorded news dates Dec 22, 23, 24, 26, 27, 28, 29 and 30, 2026: the first five train the
creator chronologically; the last three are genuinely disjoint evaluation dates.
The final date is the calendar day before the specified submission date. If
submission moves later, add sourced candidates for the missing prior-day news,
update the date argument and rerun from scratch; the program fails clearly when
that prerequisite is absent. Do not relabel old news. By default, the date is
2026-12-31 to reproduce this particular run.

Artifacts under `outputs/`: five training puzzles, the three final JSON files, and
`improvement_log.json`. Every puzzle is independently validated before writing;
the separately supplied official checker (not redistributed) can also check the
outputs. The optional `--data`, `--out`, `--seed`, `--beam-width` flags support
other fixtures and reproducibility. The improvement log records the canonical
dataset SHA-256 and seed.

## Design choices

- **Input evidence:** dated source snapshots with title, URL, headline, full official article body (stored separately), and per-article short source-grounded clue candidates. The offline snapshot is sourced from Press Information Bureau, Government of India, under its [reuse policy](https://www.pib.gov.in/ContentPage.aspx?lang=1&menuid=542&reg=22). The original article title is the headline, candidate extraction is deterministic and source-backed, and the body hash/date are checked before running. No model API or scraping is required at runtime. Optional retrieval and attribution: [data/SOURCE_LICENSE.md](data/SOURCE_LICENSE.md).
- **Crossword creation:** translation-invariant constrained beam search over
  partial layouts, using shared letters only. It enforces same-letter crossings,
  no extra unintended runs or touching parallel words, a bounded 9×9 box,
  eight distinct words, all connected. It ranks partial states by topical mix,
  compactness, crossings, short fill, and source diversity; deterministic
  fallback beam sizes broaden the search. Center the finished layout, then
  number starts in row-major order. A source-aware clue policy selects a terse
  or contextual clue without answer leakage.
- **Player:** each persona gets a new solver instance with only masked grid,
  clue, length and coordinates, not the solution or the word's source/topic
  label. It receives the exact publisher headlines and full body only for their own topic. Default strict mode refuses to treat summaries as complete bodies. The lexical
  retrieval algorithm ranks candidate tokens by IDF overlap, neighborhood,
  proper noun salience, fill-in-the-blank patterns, and known crossing letters.
  Correctness feedback alone reveals letters, wrong guesses reveal none.
  The environment enforces the three persona-specific miss limits; no
  guesses happen after giving up.
- **Creator learner:** after each actual play round, the creator's bounded
  proportional controller adjusts clue-context probabilities using average
  score error and per-topic observed success rates; selection weights adapt to the corresponding persona's difficulty. An additional bounded quota adjusts the target number of entries recoverable from the headlines visible to every persona. There are no hard-coded round
  recipes, per-round hand edits, future-date feedback or target-score spoofing.
  Each policy snapshot and exact reason/change is preserved. Both policy
  and player remain unchanged for all three final dates. Once the final
  artifacts are fixed, a separate initial-policy replay on those same dates
  supplies the paired baseline. The baseline and holdout feedback are never
  used to change the trained policy.
- **Validation:** independent grid-run extraction, entry numbering, connectivity,
  distinct answers, source date/URL shape, clue leak rejection, exact replay
  grading and streak validation. Official checker is a separate external
  contract, not a replacement for source verification.

## Evidence and limitations

The log is the authority for measured results. A score is achieved only if
the answer matches the player's actual guess. There is no invented score,
answer key in player inputs, or special-case correction based on the desired
5–6 target. The baseline comparison is paired on the same held-out dates,
rather than assuming progress from easier later dates. A measured improvement
does not imply every persona hits the target: report both band distance and
target coverage. The player is a constrained lexical proxy and lacks human
world knowledge, inference, partial recall, re-reading and human puzzle
strategies; the government release corpus is narrower than commercial news and the clue bank relies on short masked excerpts rather than sophisticated semantic riddles. Full text is available for all own-topic articles in the run. Entertainment classification includes adjacent arts and media news. The corpus is curated, not a live news-fact extraction benchmark.
A newsroom-scale system would add authorized feed ingestion, evidence review,
semantic retrieval and a human evaluation panel before claiming generalization.

Development refined generic word/phrase handling and clue quality using five training dates only; the PIB corpus and final code were fixed before revised held-out execution. The Dec28–30 dates were used in the earlier summary-only version, so the revised evaluation is not an entirely blind human benchmark; however, the revised creator receives no future-date feedback, and each final persona play uses only its dated evidence.
