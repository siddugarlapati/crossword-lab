# Data provenance and attribution
The source publisher of each of the 24 full-text press releases is the **Press Information Bureau (PIB), Ministry of Information and Broadcasting, Government of India**. Each record has its actual headline, publication date, official URL, topic, text SHA-256, HTML SHA-256 and extraction method. See [the official PIB copyright policy](https://www.pib.gov.in/ContentPage.aspx?lang=1&menuid=542&reg=22). The policy permits reuse of PIB material without a fee or prior approval, provided the source is prominently acknowledged, the material is accurately presented, and it is not used misleadingly; third-party material is excluded. This dataset contains verbatim normalized release text, not third-party embedded media or images. The original source links remain available in the manifest and in the puzzle viewer. No affiliation with or endorsement by PIB is implied.
 
- `news.json`: metadata and deterministic, source-grounded clue candidates (masked short excerpts). The `summary` field contains the title only; strict execution uses the verified full body map.
- `pib_bodies.json`: full official release text in the publisher's original paragraph order, with formatting whitespace normalized, navigation and embedded media excluded.
- `pib_manifest.json`: independent hashes, URLs and word counts (without article bodies).
- Training: December 22, 23, 24, 26 and 27, 2026. Holdout: December 28, 29 and 30. December 25 is not included because a clearly relevant official sports release was not identified. The assignment requires distinct dates, not consecutive ones.
- All three topic categories are represented each date. Entertainment includes government news about film, performance arts, and entertainment-media channels; the December 28–30 releases are adjacent arts/media policy coverage, not conventional celebrity or film-industry reporting. The training dataset is government-led, India-centric and narrower than general newspaper coverage.

The curated list and extraction rules were fixed before final evaluation. Reproduce the offline run without downloading anything:

```bash
python run.py --submission-date 2026-12-31
```

For an independent source refresh, optional ingestion requires `lxml` and internet access to the listed official PIB URLs only. In the repository root, run:

```bash
python -m pip install lxml
python tools/pib_fetch.py
python tools/make_pib_candidates.py
python run.py --data tools/pib_candidates.json --body-map tools/pib_bodies_private.json --submission-date 2026-12-31
```

The refresh deliberately writes to local tools paths rather than overwriting the committed snapshot. URL, publication date and body digest are validated before training; missing bodies cause a strict-mode failure. Do not use third-party text unless its rights and access permit it.
