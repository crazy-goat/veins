# Developer notes

Veins has two engines. The `veins` command, the MCP server and the window use boards with `parts` and `nets`: two copper layers with vias. The older one-layer router below reads boards with `pads`, as in `examples/`. It gives the live view in the browser (`bin/veins <file>`).

The MCP tools and the `veins` commands need no approval of a person. `mcp.may_continue` holds the only gates of `board_place`, `board_route`, `board_bend` and `board_export`: incomplete parts, open pins and electrical errors.

## Quick start

Run these commands in the `veins` directory:

```sh
export PATH="$HOME/.blood/bin:$PATH"
bin/veins examples/twist.board.json
```

`bin/veins` routes the board, starts the live server and opens the browser with live animation. It writes `out/twist.svg`, `out/twist.html`, `out/twist.metrics.json` and `out/twist.routed.json`. Set `VEINS_NO_OPEN=1` to skip the browser:

```sh
VEINS_NO_OPEN=1 bin/veins examples/twist.board.json
```

`bin/veins` accepts a `.board.json` file or a `.kicad_pcb` file and an optional output directory. The command `bin/veins pick` chooses a file in a macOS dialog. If the Blood compiler is not at `$HOME/.blood/bin/blood`, set `BLOOD=/path/to/blood`.

## Modes

The CLI has three modes: `route`, `optimize` and `live`.

| Mode | Command | Function |
|---|---|---|
| `route` | `blood run cli.main -- route examples/spark.board.json out` | Route a board. It runs the staged router and four net orderings in parallel. Then it fills the missing connections of the best board. |
| `optimize` | `blood run cli.main -- optimize examples/spark.board.json out 16` | Try `attempts` net-order variants in parallel and keep the best result. The default is 16. |
| `live` | `blood run cli.main -- live examples/twist.board.json out` | Route a board and write live JSON Lines events to `out/<name>.events.jsonl` or `VEINS_EVENTS`. |

`route` and `live` accept an optional net name after the output directory. `route --order inside` or `route --order rough` uses one start order of the connections and not the default candidates. `optimize` uses the attempts value as the variant count. `live` does the same work as `route` on one thread and emits events for the live viewer.

`route` and `live` rank boards by DRC violations, then missing connections, then incomplete nets, then copper length. The missing connections of a net are its connected terminal groups minus one. A partly routed net keeps its copper. The CLI summary and the metrics JSON report `missing_connections` for each board.

Each mode writes `<name>.svg`, `<name>.html`, `<name>.metrics.json` and `<name>.routed.json` into the output directory. The CLI exits with an error when the design rule check (DRC) finds a violation. It also reports routed and unrouted nets. The live server can also run separately:

```sh
blood run live.main -- out/twist.events.jsonl 8080
```

Open `http://127.0.0.1:8080/` to watch the event stream. The server serves the live canvas page and the final static HTML page.

## Inputs

### Board JSON

A `.board.json` file defines `name`, `width`, `height`, `track_width`, `clearance`, `nets`, `pads` and `routes`. While the server changes a board, `.veins-agent.json` lies beside the board (process id, client name). The window uses it to stop edits by a person.

A part that is not placed and an open pin are work to do, not errors: an edit answer counts them in `todo`, and `board_check` lists them.

`board_check`, `board_place`, `route_status` and `board_measure` give a field `next`: what to do now and with which tool. Red numbered circles in the picture mark the errors.

Units are millimetres.

- A pad has `id`, `x`, `y`, `w`, `h`, `shape` (`round` or `rect`), `side` (`top`, `bottom` or `through`) and `net`. A through-hole pad also has `hole`.
- A route has `net`, `width` and `pieces`. A piece is a `line`, an `arc` or a `bezier`.
- Example boards are in `examples/`.

### KiCad import

`pkg/kicad` imports KiCad `.kicad_pcb` files to Veins board JSON. Run the importer directly:

```sh
blood run kicad.main -- board.kicad_pcb out/board.board.json --name board --track-width 0.3 --clearance 0.2
```

`--name`, `--track-width` and `--clearance` are optional. `bin/veins <file.kicad_pcb>` imports the file to `<out>/<base>.board.json` and then routes it. The importer runs in Blood and does not use Python.

## Verification

The independent verifier in `pkg/verify` checks schema, board bounds, trace continuity, clearance, crossings and net connectivity. It accepts a board file or a routed board file. It prints a JSON report and exits with an error when the report is not ok.

```sh
blood run verify.main -- out/twist.routed.json
blood run verify.main -- examples/twist.board.json
```

Add `--factory rules/jlcpcb-2layer.json` to check also the limits of the factory (DFM). A second JSON line lists the findings.

## Benchmark

`bin/bench` routes each `examples/*.board.json` board, reads `out/<name>.metrics.json`, verifies `out/<name>.routed.json` and prints a Markdown table. It writes the table to `out/bench.md`.

```sh
bin/bench
bin/bench --all --timeout 180
```

`bin/bench` skips a board that has a file `examples/<name>.slow`. Use `--all` to include it. Use `--timeout SECONDS` to set the timeout for each board (default 120). The command exits with an error when any board is not ok. At present it exits with an error because `bypass` and `crossbar` are not fully routed.

## Packages

| Package | Function |
|---|---|
| `pkg/geom` | Points, distances, intersections, arcs and Beziers |
| `pkg/board` | Board JSON model, validation, DRC and metrics |
| `pkg/route` | Grid A* path search and live event sink |
| `pkg/smooth` | Fillets, Catmull-Rom Bezier chains and organic vein curves |
| `pkg/elastic` | Elastic band relaxation around pads and routes |
| `pkg/router` | Net trees, rip-up, net order selection and live routing |
| `pkg/opt` | Deterministic net-order optimizer |
| `pkg/par` | Parallel route variants with deterministic output |
| `pkg/render` | Static SVG and animated HTML output |
| `pkg/verify` | Independent verifier in Blood |
| `pkg/kicad` | KiCad `.kicad_pcb` import |
| `pkg/providers` | The sources of parts behind one interface: `words`, `own`, `kicad`, `jlc-community` |
| `pkg/drops` | Optional last step after bending: `blood run drops.main -- <routed.json> <out.json>` adds teardrops at pads, vias and junctions |
| `pkg/gerber` | Factory files: `blood run gerber.main -- <routed.json> <outdir>` writes Gerber and Excellon |
| `pkg/fill` | Ground fill, a last step: `blood run fill.main -- <routed.json> <out.json> [--net GND] [--side front\|back\|both] [--size 0..1]` writes the board with `fills` and a picture `<out.json>.svg` |
| `pkg/live` | Live event server and canvas viewer |
| `pkg/bench` | Benchmark harness for the example boards |
| `pkg/cli` | Command line entry point |
| `pkg/relay` | Relay pass: lays the worst connections of a routed board again, keeps a new one only when the score is better. `blood run relay.main -- in.routed.json out.routed.json` |

The helper scripts are `bin/veins` and `bin/bench`. The workspace pins Blood 0.0.25 in `workspace.blood`.

## A new source of parts

1. Add `pkg/providers/<name>.blood`: a search function, and a shape function if the source gives pins.
2. In `pkg/providers/provider.blood` add the variant to `Provider`. `blood check` names each `match` that needs an arm.
3. A web source answers `Answer`: its parts and its `Problem`s (`no_key`, `no_network`, `limit`, `broken`). Add it to `search_all`.
4. A new local source needs its own call in `pkg/mcp` (`needs.blood`, `browse.blood` or `find.blood`), because the order is the rank.
5. Two web sources need more work first: equal parts are not merged, and `part_find` names `jlc-community` and its two sites.
6. Take pins only from shape data, never from a shop or a list. Add a test with a local server.

## Examples

Most example boards use `track_width` 0.3 mm and `clearance` 0.2 mm. Units are millimetres.

| Board | Size (mm) | Pads | Nets | Status | Purpose |
|---|---|---:|---:|---|---|---|
| `spark` | 26 x 18 | 8 | 3 | Routed 3/3; DRC 0 | Smoke test with SMD and through-hole pads |
| `twist` | 12 x 12 | 4 | 2 | Routed 2/2; DRC 0 | Diagonal 2-pin nets around a 2x2 through-hole header; free-angle detours |
| `bypass` | 22 x 14 | 15 | 5 | Routed 4/5; DRC 0 | DIP-8, bottom 0805 capacitor, 3-pin power and signal trees |
| `crossbar` | 16 x 8 | 4 | 2 | Routed 1/2; unroutable by design without a jumper | Edge SMD pads and reversed nets |
| `weave` | 32 x 20 | 26 | 10 | 4/4 top and through-hole nets routed; bottom SMD pads not routed; DRC 0 | Two SOIC-8 parts on opposite sides, reversed bus, through-hole header and 0805 parts |

The verifier counts nets with at least two top or through-hole pads. It does not count bottom SMD pads.

## Tests

Run these commands from the `veins` directory with Blood in `PATH`:

```sh
blood check
bin/test.sh
blood lint
tools/build.sh veins.main out/veins
```

The last command makes the program that a person gets; `out/veins version` and `out/veins help` must work. `cli.main` is another program: only the router for the commands of the table above. It has no `version` and no `help`.

`bin/test.sh` runs `blood test` and gives 120 s to the MCP tests that route a whole board. They need about 30 s alone, and the default limit is 30 s.

## Limits of the one-layer router

- One copper layer, no vias, no jumpers. Bottom SMD pads are not routed.
- `bypass` routes 4/5 nets. `crossbar` is unroutable by design on one layer.
