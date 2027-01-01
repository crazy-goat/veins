# e2e
End to end tests of a packed Veins, without a language model. Python 3, standard library only. They run for each release candidate and each version, not for a pull request: see [docs/release-workflow.md](../../docs/release-workflow.md).

`xvfb-run python3 -B run.py <veins_linux_amd64.tar.gz> --out <new dir> --old <older archive>`

| Test | What it does |
|---|---|
| `update` | An older published program runs `veins update` to the candidate, and goes back. The list of releases is a local file. |
| `mcp` | The calls of `mcp-calls.json` to `veins-mcp`, from a design to the factory files. |
| `window` | Clicks make tracks and open the schematic and the 3D view. Then the real window opens on the display. It needs Vulkan; `mesa-vulkan-drivers` is enough. |
| a name of `boards.json` | A fixed design goes through place, route, finish, check, export, KiCad file, manual and pictures. |

- For each board: no open pin, no rule error, all files there. [gerbercheck](../gerbercheck/README.md) reads the factory files and compares them with the board.
- `limits` of a board: the most vias, millimetres of copper and seconds. Raise a limit only with a reason in the pull request.
- `--only clock,mcp` runs some tests. `--library ~/.cache/veins/libraries` saves the download of the part libraries.
- `<dir>` keeps `summary.md`, and for each test the board, `log.txt` with each command, and the pictures.
- New look of the window: the clicks in `window()` are points of a window of 1400 x 900. Look at the pictures, then change them.
