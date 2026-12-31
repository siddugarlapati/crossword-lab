# Crossword Lab
**A reproducible, feedback-driven news crossword experiment.**  
Garlapati Siddu · dubdub AI Engineer Internship · December 2026

## Browser demo

[Play Crossword Lab](https://siddugarlapati.github.io/crossword-lab/) (static viewer; engine runs locally).

## Run the complete experiment

Python 3.10+ is the only runtime requirement for the engine. No API keys, external model endpoints, or paid services are needed.

```bash
python run.py --submission-date 2026-12-31
python -m unittest discover -s tests -v
```

Open the optional local browser viewer:

```bash
python -m http.server 8000
# http://localhost:8000/ui/
```

The code uses five distinct training days (December 22, 23, 24, 26 and 27) and three held-out days (December 28–30). The final date is one day before the planned submission of December 31. **If you send on a later date, first add verified news for the new preceding day and rerun** using the actual `--submission-date`; the program refuses a missing date rather than relabeling old news.

## System overview

```text
Dated news evidence ──> Creator policy ──> Constrained 9x9 grid
                            ▲                     │
                            │             Masked public puzzle
                            │                     ▼
                     Per-round traces <── Stateless persona players
                            │                     │
                            └── Grades & misses ─┘
                                 (training only)

Freeze policy -> three held-out puzzles -> separate paired baseline
```

| Component | Responsibility |
|---|---|
| `data/news.json` | PIB-attributed source metadata and candidate clues from actual releases |
| `engine/grid.py` | Bounded connected layout search, deterministic numbering |
| `engine/player.py` | Independent stateless lexical search, crossings, and persona-specific miss limits |
| `engine/policy.py` | Feedback-driven clue clarity and topical weights |
| `engine/validation.py` | Independent constraint and play-trace validation |
| `engine/run.py` | Five rounds, frozen final run, paired baseline and exact artifacts |
| `ui/` | Optional accessible human-play and agent insights viewer |
| `outputs/` | Actual generated puzzles and improvement log |

Detailed engineering decisions, evaluation limitations and setup: [ENGINE_README.md](ENGINE_README.md). UI design reference and local tests: [ui/README.md](ui/README.md).

## Observed results (full-text experiment)

| Round | Sports | Entertainment | Current affairs |
|---|---:|---:|---:|
| Training 1 | 6 | 5 | 5 |
| Training 2 | 6 | 5 | 5 |
| Training 3 | 4 | 5 | 7 |
| Training 4 | 6 | 6 | 5 |
| Training 5 | 5 | 5 | 6 |
| Held-out Dec 28 | 5 | 6 | 5 |
| Held-out Dec 29 | 5 | 5 | 6 |
| Held-out Dec 30 | 4 | 5 | 7 |

13/15 training and 7/9 held-out plays reached the 5–6 target. On identical held-out dates, the frozen creator reduced target-band loss from 0.3333 to 0.2222 (33.3% lower) versus the initial creator with the same player. The target was not fully met, and scores were not edited to fit it. Strict evidence coverage: 24/24 full official articles. The supplied independent checker accepted all eight generated puzzles.

## Submission artifacts

- `outputs/final-1.json`, `outputs/final-2.json`, `outputs/final-3.json`
- `outputs/improvement_log.json` (actual per-round scores, policy updates, and post-freeze paired baseline)
- One-page engineering decision brief (PDF supplied separately)

The employer's starter sample/checker are not redistributed. Run its provided checker from your own copy on all final puzzles:
```bash
python /path/to/check_puzzle.py outputs/final-1.json outputs/final-2.json outputs/final-3.json
```

The offline snapshot contains the actual headlines and full textual releases from **Press Information Bureau (PIB), Government of India** under its [published reuse policy](https://www.pib.gov.in/ContentPage.aspx?lang=1&menuid=542&reg=22). See [data provenance, license and reproduction steps](data/SOURCE_LICENSE.md). The engine validates the date and SHA-256 for each body and fails before training if a required own-topic body is missing. Players receive the full body only for their own topic, and the exact headline for all others. The corpus is India-centric; entertainment includes film, performing arts and entertainment-media reporting. It is not a broad human difficulty benchmark. AI assistance was used in implementation and research, as permitted by the assignment; the comparison reports observed results rather than target-fitted scores.

## Live quality assurance

[Ten interactive browser playthroughs](qa/LIVE_PLAYTHROUGHS.md) passed on the published site. They verify gameplay, not the automated persona difficulty benchmark.
