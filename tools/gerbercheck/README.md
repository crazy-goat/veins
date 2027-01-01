# gerbercheck
An independent reader of the factory files. It shares no code with `pkg/gerber`. Python 3, standard library only.

Make the files: `veins export <board> --out <dir>`
Check them: `python3 -B check.py <board.json> <routed.json> <dir> [--parts <dir>] [--png out.png] [-v]`
Check a GND fill: `python3 -B fillcheck.py <board.json> <filled routed.json> <dir>`
Prove the check: `python3 -B mutate.py <board.json> <routed.json> <dir> <work dir>` (four faults, each must be found)
Back side: `testdata/bottom/`. Copy it, approve the schematic, route, export, then run `check.py` with `--parts`.
Pin names (`D1.A`) come from `--parts`, or from a small table for the built-in parts (K and A, + and -).
Limits: copper gap is good to about 0.025 mm; pinholes of 1 pixel are reported; bottom silkscreen was not tested.
