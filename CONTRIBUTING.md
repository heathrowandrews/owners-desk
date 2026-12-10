# Contributing to Owner's Desk

Thank you for building with us. Owner's Desk is open source under the MIT License, and we welcome new Pieces, Look skins, bug fixes, and docs.

## Design principles

Keep every contribution aligned with four simple rules:

1. **See all the edges.** Keep screens uncluttered. Every window has clear borders and lives on the taskbar.
2. **Calm window headers.** Put app controls inside native drop-down menus (`File`, `View`, `Tools`, `Help`) and status readings in the bottom status bar. Do not stack extra header bars above window content.
3. **Visuals first.** Lead with clear glance tiles, step bars, and key-facts tables instead of long paragraphs.
4. **Plain English.** Write short, active sentences. Use simple, direct words on buttons and labels.

## How to contribute

1. Fork this repository and create a branch from `main`.
2. Add your Piece inside `pieces/<slug>/` or make your change in `core/` or `station/`.
3. Run the test suite:
   ```bash
   python3 -B -m unittest discover -s tests -v
   ```
4. Open a pull request describing what your change does and include a screenshot for UI changes.

## Asset rules

Do not commit copyrighted wallpapers, Microsoft/Apple icons, private keys, or personal data. All code and original icons in this repository are MIT licensed.

## Check the demo in a browser

For browser tests, install Playwright in a separate Python environment outside the repository.

```sh
python -m pip install playwright==1.62.0
python -m playwright install chromium webkit
python -B -m unittest discover -s tests/browser -v
```

The tests open Chromium at 1280 × 800 and WebKit at 390 × 844.
They start their own demo on a free port. The desk itself uses only the Python standard library.
