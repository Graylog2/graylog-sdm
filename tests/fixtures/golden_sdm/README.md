# Golden-test fixture SDM

A small, fixed SDM source tree for `tests/test_golden_outputs.py` (follow-up F1). Its snapshots in
`tests/golden/fixture/` test plugin behavior independently of the live data in `src/sdm/`: a change
to the live data never touches them, and a change to a plugin's output shows up there even when the
live data doesn't exercise it.

The data is made up and isn't part of the SDM. Each file covers specific plugin features; the
comments in each file say which. Keep it small: add data only to cover a behavior the snapshots
don't yet show, then refresh the snapshots with
`uv run pytest tests/test_golden_outputs.py --update-golden`.
