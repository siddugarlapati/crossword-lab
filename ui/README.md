# Crossword Lab (static viewer)
An original, lightweight browser UI for the assignment artifacts. It is optional: all engine outputs remain independently testable with the provided checker.

From the project root, after generating the final artifacts:

```sh
python -m http.server 8000
```

Open `http://localhost:8000/ui/`. The browser loads `outputs/final-1.json` through `final-3.json` and `outputs/improvement_log.json`; missing outputs are reported instead of inventing sample results. It requires no build, third-party services, fonts, or external JS dependencies. Use the keyboard or clue list to play, and choose **Agent insights** to inspect recorded scores and actual logs. The source drawer and trace tab disclose possible spoilers only after explicit interaction. The browser necessarily fetches answer-bearing submission JSON; this is a local puzzle viewer, not a protected competitive service.

## Design reference
Original HTML/CSS/JS informed by the composable, accessible defaults and understated control styling of the MIT-licensed [shadcn/ui repository](https://github.com/shadcn-ui/ui). The crossword-specific layout, styling and interaction code are original; no upstream code or components are bundled. Editorial typography, green accents and responsive panel layout are deliberate choices to keep the puzzle readable, while the target difficulty and observed scores are visually distinct.

## Checks
```sh
node --check ui/app.js
node --test ui/ui.test.cjs
```

The six checks exercise only synthetic data and validate safe URL handling, grid consistency, coordinate handling, log formatting and the static HTML/script contract. All three actual final JSON files and five improvement rounds were also checked for compatibility with the viewer's parsers. A Chromium interaction test was attempted but the browser executable was unavailable in the test environment; full interactive browser verification remains pending. The real output artifacts must still be checked using the assignment's validator. URL links are restricted to HTTP(S); all external text is rendered through textContent.
