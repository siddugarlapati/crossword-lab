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

The code uses five distinct training days (December 23–27) and three held-out days (December 28–30). The final date is one day before the planned submission of December 31. **If you send on a later date, first add verified news for the new preceding day and rerun** using the actual `--submission-date`; the program refuses a missing date rather than relabeling old news.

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
| `data/news.json` | Source-attributed factual evidence, clue candidates, article metadata |
| `engine/grid.py` | Bounded connected layout search, deterministic numbering |
| `engine/player.py` | Independent stateless lexical search, crossings, and persona-specific miss limits |
| `engine/policy.py` | Feedback-driven clue clarity and topical weights |
| `engine/validation.py` | Independent constraint and play-trace validation |
| `engine/run.py` | Five rounds, frozen final run, paired baseline and exact artifacts |
| `ui/` | Optional accessible human-play and agent insights viewer |
| `outputs/` | Actual generated puzzles and improvement log |

Detailed engineering decisions, evaluation limitations and setup: [ENGINE_README.md](ENGINE_README.md). UI design reference and local tests: [ui/README.md](ui/README.md).

## Submission artifacts

- `outputs/final-1.json`, `outputs/final-2.json`, `outputs/final-3.json`
- `outputs/improvement_log.json` (actual per-round scores, policy updates, and post-freeze paired baseline)
- One-page engineering decision brief (PDF supplied separately)

The employer's starter sample/checker are not redistributed. Run its provided checker from your own copy on all final puzzles:
```bash
python /path/to/check_puzzle.py outputs/final-1.json outputs/final-2.json outputs/final-3.json
```

The data contains publisher URLs and original paraphrased summaries, not copied article bodies. By design, the experiment does not claim a real human difficulty benchmark or certification. AI assistance was used in implementation and research, as permitted by the assignment; the comparison reports observed results rather than target-fitted scores.
