# kicadcheck
Puts a Veins board into KiCad and runs the KiCad DRC. Python 3, standard library only; `kicad-cli` 9 runs on an ssh host.

`python3 -B check.py <board.json> <routed.json> --out <dir> [--filled <routed with fill>] [--host user@host] [--render]`
Prove the check with `--fault track|open|drill|fill`: KiCad must report each one.
`kicad.py` writes `.kicad_pcb`, `.kicad_pro` and `.kicad_dru` (board clearance and edge, JLCPCB hole and ring limits).
`routed.json` has no GND fill: make it with `blood run fill.main`. Silkscreen and courtyards are not converted.
