# Engine: News crosswords with feedback-driven difficulty

An original, deterministic Python 3.10+ implementation (standard library only; no keys,
paid services, external model calls or network traffic at runtime).

## Run exactly once

```sh
python run.py --submission-date 2026-12-31
python -m unittest discover -s tests -v
```

This uses the eight recorded news dates Dec 23–30, 2026: the first five train the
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

- **Input evidence:** dated source snapshots with title, URL, headline, factual
  article summary and per-article word/clue candidates. No scraping at runtime,
  no invented URLs or reconstructed article prose. Candidate extraction uses
  human/AI-curated facts checked against the article text, deduplication and
  answer normalization; it intentionally avoids a live generative model
  hallucinating a daily source.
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
  label. It receives article headlines and the supplied body (where available)
  only for that persona's topic; on the bundled corpus the body surrogate is
  a condensed factual summary, not the publisher's full article. The lexical
  retrieval algorithm ranks candidate tokens by IDF overlap, neighborhood,
  proper noun salience, fill-in-the-blank patterns, and known crossing letters.
  Correctness feedback alone reveals letters, wrong guesses reveal none.
  The environment enforces the three persona-specific miss limits; no
  guesses happen after giving up.
- **Creator learner:** after each actual play round, the creator's bounded
  proportional controller adjusts clue-context probabilities using average
  score error and per-topic observed success rates; selection weights adapt
  to the corresponding persona's difficulty. There are no hard-coded round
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
strategies; also, the bundled article summaries are not complete article
bodies. Adding authorized full bodies is supported via optional `body`.
The supervised corpus is curated, not a live news-fact extraction benchmark.
A newsroom-scale system would add authorized feed ingestion, evidence review,
semantic retrieval and a human evaluation panel before claiming generalization.

A preflight integration pass exposed awkward partial-token redactions and repetitive
clue prefixes. Before the final run, the generic presentation layer was adjusted to
mask whole lexical tokens and append context only if at least two new terms are
provided. No player scores, target-specific heuristics, or per-date settings were
changed to improve the benchmark. The dates stay held out from creator learning, but
this is an internal development benchmark, not an external blinded human trial.
