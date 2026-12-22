# Loop log — docs/specs/30-mini-player.md

## Cold-eyes loop log

| Loop | Date | Lanes | Q1 | Q2 | Q3 | Q4 | Outcome |
|---|---|---|---|---|---|---|---|
| impl | 2026-11-20 | none — no reviewer dispatched | — | — | — | — | Built. Amended §4.2–4.4 to what the build needed: parentless window titled `CAPTION_PREFIX + tr("mini player")`; `Placement.blocks`; `show_initial()`; `fit_to_screen` moved to `services/window_placement.py`; the single-instance raise also acts on the active surface. |
| fix | 2026-12-22 | none — no reviewer dispatched | — | — | — | — | MUSI-0411/0412: width floor and default 360/420 → 560 (owner's choice; the controls alone take about 430 px); the mini player now carries the theme. Added INV-13, INV-14. |
| fix | 2026-12-23 | none — no reviewer dispatched | — | — | — | — | Owner's report: the pin could not be switched off. INV-8: the pin is filled while on. Added INV-15: §4.4 starts scripts with `Scripting.start`, not by id. |
| amend | 2026-12-23 | none — no reviewer dispatched | — | — | — | — | Owner's report: `Ctrl+Shift+M` did nothing in the mini player. §4.3: it now returns to the full window. |
| fix | 2026-12-23 | none — no reviewer dispatched | — | — | — | — | Owner's report: the full window came back at the mini player's size (Perch 2.0.2 applied it). Added INV-16. |
