# Reference

Details of the commands, the board file, the MCP server and the window. Start with the [README](../README.md).

## Parts on the back

A part has `"side": "front"` or `"side": "back"`. `"parts_side": "back"` in the board file is the side of each part that has no side. As seen from the front, a back part is mirrored: x is negated about the origin of the part, then the part is turned by `rotation` (in KiCad: angle plus 180). Flat (SMD) parts may lie over flat parts of the other side (`board_place` does not stack them). No body may stand over a leg of a part on the other side.

One call with `board_set` sets this: `{"parts_side": "back", "front": "H*,M*"}`. Then call `board_place`.

## Printed texts

`"texts": [{"text": "1..12", "x": 55, "y": 55, "r": 40, "size": 3}]`. With `r` above 0 the words stand around the circle: `1..12` (12 at the top), `5..60 step 5`, `dots 60`. `"side": "back"` prints on the back; x and y are as seen from the front. `"turn": 90` (or 180, 270) turns a text against the clock, as you read it on its side. Instead of `x` and `y`, `"at"` names an edge or a corner: `top-left`, `top`, `top-right`, `left`, `right`, `bottom-left`, `bottom`, `bottom-right`, as seen from the front. The text then follows the size of the board and stands beside a mounting hole of the same corner. `{version}` in a text prints the `"version": "1.0"` of the board; `{date}` prints the day when the factory files are made (before that the pictures show YYYY-MM-DD). In the window, "Move parts" and then "+ Text" adds a text; a press on a text takes it. `"front_names": "no"` removes the part names from the front. For one part, `"printed_name": {"at": "below", "turn": "flat", "side": "back"}` sets the place (`inside`, `above`, `below`, `left`, `right`), the turn (`flat`, `upright`) and the side of its name; each may be left out. `"printed_name": "no"` prints no name. `"name_size": 1.5` on the board sets the height of all part names in mm, and `"size"` in `printed_name` that of one part. A set height is never made smaller: a name that does not fit is an error.

## The board JSON, in chapters

`veins help json` shows the index; `veins help json start` is the first chapter. The MCP tool `help` gives the same text with the topic `json <chapter>`. Read the chapters to write a board file. This page is the full list of commands and fields.

`veins build script.lua [--out name.board.json]` makes a board file with a Lua 5.1 script. The default file is the script name with `.board.json`. `veins help lua` shows the chapters: start, functions, repeat, traps, errors. The calls `buy` and `also_buy` and the option `have` fill the shopping list; in a script, the field `for` of `also_buy` is named `what_for`, because `for` is a word of Lua.

- The script has no files, network, `os`, `io` or `require`. The limits are 10 million steps, 64 MB and 2000 board calls.
- Each refused call and each error names the script line. Nothing is written while there is an error.
- `{find="need"}` on a part is refused with at most three choices. Veins does not choose for you.
- A new build keeps the places of the parts that did not change.
- There is no MCP tool for scripts. A model needs a shell.

## The veins command

`bin/veins <command>` works on a board file. It needs no LLM. It calls the same code as the MCP server and the window. The first run builds `out/veins`. The binary also works from any directory.

The folder `parts/` beside the board file holds copies of the library parts that the board uses, also after a command that only reads; you may keep it.

```sh
bin/veins new mine.board.json           # an empty board file (a name alone makes a project)
bin/veins check mine.board.json         # errors, warnings and hints
bin/veins place mine.board.json         # place the parts
bin/veins route mine.board.json         # route and wait
bin/veins finish mine.board.json
bin/veins optimize mine.board.json --moves vias,length,parts --minutes 2
bin/veins try mine.board.json             # picture and the parts that may move
bin/veins try mine.board.json '[{"ref":"R1","dx":-5,"dy":2}]'   # kept only if better
bin/veins export mine.board.json --out gerber
bin/veins answer mine.board.json        # all notes from the window, with their answers
bin/veins answer mine.board.json 1 "Done: the LED is at the edge now."   # answer a note from the window
bin/veins probe mine.board.json J1.1 R1.1 --amps 2   # the copper between two pins
bin/veins distance mine.board.json C4 U2.1 R1 'edge left' --json  # smallest distances in mm
bin/veins simulate mine.board.json --scenario dry.json   # what lights up, the current, volts at points
bin/veins show mine.board.json --view 3d
bin/veins open mine.board.json          # the board window
bin/veins help
bin/veins find BC337                    # a table; --json for machines
bin/veins parts list                    # a table; --json for machines
bin/veins providers                     # the sources of parts; --json for machines
bin/veins providers off jlc-community   # this source gets no request
bin/veins providers test jlc-community  # ask it one small question
```

`veins providers` shows each source of parts: what it gives, on or off, official or community data, what it needs, ready or not. `words` and `own` are part of Veins and stay on; `kicad` and `jlc-community` can be switched off. A source that is off is not used for anything new, also when its library is on the computer: no search, no pins, no new part, no download. Parts that a board has already (in `parts/`) always work. All sources are on until you switch one off. The settings are in one file, `providers.json`, in the settings directory (`~/Library/Application Support/veins/`, or `~/.config/veins/` on Linux; `VEINS_PROVIDERS` names another file), never in a board. A broken file switches `kicad` and `jlc-community` off. The KiCad libraries come with `veins parts fetch all-footprints all-symbols` (about 40 MB to download, 170 MB on disk): ask the person first. A model can list and test the sources (MCP tool `providers`), not switch them.

Keys are for the shops that come later; no source uses one today. Type a key only yourself, in your own terminal: `veins providers key <shop>` (`tme-token`, `tme-secret`, `mouser`, `digikey-id`, `digikey-secret`, `farnell`). The key does not show. The command refuses an argument as a key and a standard input that is not a terminal. The key is in the file `provider-keys` of the settings directory (rights 600, directory 700), or in a variable such as `VEINS_KEY_MOUSER`, which wins. A file that others can read is not used; the message names the command that repairs it. No answer, board or log holds a key: `veins providers` says only `set` or `missing`.

When a web source does not answer, the JSON of `veins find` and `part_find` has `not_answered` (the text) and `reasons` (`provider`, `code`: `no_network`, `limit`, `missing`, `broken`, `local`, `off` or `no_key`). The text names the same cause and what to do. To add a source, see "A new source of parts" in [developer.md](developer.md).

`veins parts buy <project or board> [--all] [--json] [--csv] [--lang en|pl]` (`--lang pl`: the Polish names of the manual, `--shop lcsc|tme`: an order file for this shop, with its codes (the field `lcsc` of a part, or `tme` of an own component), the quantities and a search link for each part without a code) is the shopping list, one or two lines for each row (`--all`: every field): one row for each product, in three sections (solder on the board, connect to the board, also needed). It shows the fields `why` and `take_care` of the parts and the entries of `also_buy` (a text, or `{"text","qty","for"}`). Missing data shows as "not given". In `--json` each row also has `kind`, `smd`, `pitch` (mm), `uses` (what each connector is for) and `what` (a plain sentence); `why` is what the part does on this board; `missing_values` counts the facts that a buyer needs and that are not given.

`--shop lcsc --codes` also asks the source `jlc-community` for the code, the stock and the price of one in US dollars. Veins takes a code only when the part is certainly the same: the exact type in a body of the same sort, or a resistor or capacitor with the same value, body, legs and enough voltage. All other rows keep their search link. This is community data, not data of LCSC: compare each part on the page before you pay. The board file does not change. It works without an account or a key; `veins providers off jlc-community` stops it.

`check`, `place`, `route`, `finish`, `bend`, `optimize`, `show` and `build` show the notes that the person wrote in the window, each with its `veins answer` command. A note that was shown and has no answer is named again (at most the 3 newest, then "and N more"); with `--json` it has `"shown_before": true`. The MCP tools that work on the board do the same. `veins answer <board> [--json]`, without number and text, lists all notes in full.

`place`, `route`, `bend` and `export` need no approval. Incomplete parts, open pins and electrical errors stop them. You can check the schematic in the window; the commands that write refuse when an agent holds the file.

## Tests of a board

The field `tests` of the board file says what the copper must do and which distances must stay. `veins test <board>` runs all tests, `veins check` runs them too.

You do not need to write a test. The program writes the first tests itself: no short between each supply net and the ground, or, without a supply, one pair of pins that must be joined. It does this when a run connects all pins, and inside `veins export` and `veins manual` (also the window and the MCP tools), when the board has no test of its connections. The history names `program`. It does not change a test of yours, also with the same name. A test that you removed with `test_remove` (`veins test <board> --remove <id>`) is not written again (`<name>.removed-tests` keeps the names).

Only a failed test stops `veins export` and `veins manual`. When no connection joins two parts, there is nothing to measure, and the answer says so.

Change the tests on the command line:

```sh
veins test led.board.json --add wide distance "edge left" "edge right" max=60
veins test led.board.json --remove wide
```

`veins test <board> --first` (tool: `test_add` with `first: true`) writes the first tests again, also removed ones. The manual tells the person to measure them. The 3D file and the KiCad file need no test.

In the window the row **Measurements** opens the tests with their results. **I have seen the tests** keeps them in `<name>.seen-tests.json`. When a test is later changed or removed, the window, `veins check` (`tests-changed`) and the manual say so until you mark the tests again. A new test, or other words in `why` and `if_wrong`, give no message. No tool of an agent sets the mark.

```json
"tests": [
  {"id": "no-short", "kind": "open", "a": "net +5V", "b": "net GND", "when": "before_power", "why": "A short overloads the charger", "if_wrong": "Look for solder between the pins of J1"},
  {"id": "power", "kind": "connected", "a": "J1.1", "b": "R1.1"},
  {"id": "drop", "kind": "drop", "a": "J1.1", "b": "R1.1", "amps": 1, "max_mv": 50},
  {"id": "holes", "kind": "distance", "a": "H1", "b": "H2", "mm": 50, "tol": 0.1, "why": "The holes of the box"},
  {"id": "plug", "kind": "distance", "a": "J1", "b": "edge left", "max": 5},
  {"id": "box", "kind": "distance", "a": "edge left", "b": "edge right", "max": 60}
]
```

- `connected`: copper joins `a` and `b`. `open`: they are in two different nets, and no copper joins these. It does not mean "no current": parts between the nets are not looked at. `drop`: the copper loses at most `max_mv` at `amps`, or have at most `max_mohm`.
- `distance`: a measure that the person gave, for example for a box. `mm` with `tol` (default 0.1), or `min`, `max` or both. `a` and `b` are a part (its `x`, `y`; the centre of a mounting hole), a pin (the middle of its pad) or `edge left`, `edge right`, `edge top`, `edge bottom`: the sides of the rectangle around the board. Straight, or along `"axis": "x"` or `"y"`. It needs places, not tracks. It does not move a part: for this use `near`, `far` and `edge` of the placement.
- Each test is passed, failed or not checked. Not checked (a pin or part that is gone, no tracks, a kind that Veins does not know) never counts as passed.
- `veins test`: exit code 0 when there is a test and all passed, else 1. In `veins check` a failed test is an error, a test that is not checked is a warning.
- The history names each test that was added, changed or removed. A change of a test does not make tracks or factory files old.
- Lua: `test{id="power", kind="connected", a="J1.1", b="R1.1"}`. A new build keeps the tests of the file when the script has none.

## Simulate the circuit

`veins simulate <board>` (MCP: `board_simulate`) calculates the circuit from the moment when the supply comes on. It needs no places and no tracks. It is no stage and no judgement of the design. A scenario file says what Veins cannot know; each field is optional:

```json
{
  "sources": [{"at": "J1.1", "ref": "J1.2", "volts": 5}],
  "set": {"SW1": "2-3", "S1": "pushed", "K1": "on", "RV1": 0.3, "LDR1": 50000},
  "join": [{"from": "J2.1", "to": "J2.2", "ohms": 10000}, {"from": "J3.1", "to": "J3.2", "led": "white"}],
  "pins": {"U1.2": "high", "U1.3": {"hz": 1000, "duty": 0.5}},
  "probe": ["V5", "U1.3", "R1"],
  "time_ms": 5000,
  "samples": 20
}
```

| Field | What it says |
|---|---|
| `sources` | A supply, or a signal: `"wave": "square"` or `"sine"` with `low`, `high`, `hz`, `duty`, or `"steps": [[ms, volts], ...]`. Without it, the supply connectors count by their value (`5V`, `9V battery`, `3xAA holder`). `mah` gives battery hours. |
| `set` | How parts stand that a person moves: the two pins that a switch joins, `off`, `pushed`, `on` for a relay, 0 to 1 for a potentiometer, the ohms of a light or heat sensor. |
| `join` | What is connected outside: a resistance, a light (`led`, a colour), or a wire (no `ohms`). |
| `pins` | What the program does with the pins of its chip: `high`, `low`, `input` or a wave. Veins does not run the program. |
| `probe` | Points to measure: a net, a pin, or a resistor (its current). |

The answer lists each light and buzzer, the supply current, the battery hours and the probes; the values are of the second half of the time. `assumed` names what nobody said. A light over 30 mA `burns`. A light that is off says why when Veins knows it: it is the wrong way round, or a pin of it is not connected. A part that you plug into a connector with the supply is not in the current; the answer names the connector. Without `time_ms`, a light or buzzer that is off but still changes is calculated ten times as long. Veins has typical values for resistors, capacitors, coils, LEDs by colour, common diodes, transistors, MOSFETs, regulators, the 555, comparators (LM339, LM393) and some logic chips (4013, 4040, 4060, 4081, 74HC164). Any other part is `NOT CALCULATED`, and so is every point that depends on it. A supply net keeps its voltage then, and the supply current is without that part.

Compared with ngspice on seven ready circuits with the same typical values, currents on average agree within 1.2 % and blink frequencies within 0.5 %.

## Boards joined by a plug (links)

`veins.set.json` beside the boards has the pin names of each link one time, and the list of the boards:

```json
{"links": {"sensor": ["5V", "GND", "SDA", "SCL"]},
 "boards": ["main.board.json", "sensor.board.json"]}
```

A connector part names its link: `{"ref": "J1", "type": "PinHeader-1x4", "link": "sensor"}`. Its pins get the names of the link, in this order. Write `J1.SDA` in nets (`J1.3` also works). A net that uses a link pin has the name of that pin. A link pin that no net uses stays open. The names are printed beside the pins.

`veins check veins.set.json` checks all boards against the links. The check does not say that a plug is safe: join the same names (5V to 5V); a pin header can be turned around. Both files complete: `veins help link`.

## Check a board file

`bin/veins check` checks a board file like a compiler. It needs no LLM. It only reads files. It gives the same findings as the MCP tool `board_check`, plus the state of the routed file.

```sh
bin/veins check out/blinker.board.json
```

```
checked up to stage tracks (the last one that the file has reached)
  parts: done
  schematic: done
  placement: done
  tracks: done
OK
The board is ready. Next: veins export out/blinker.board.json (veins review and veins finish are advice)
```

A `hint` line is advice. It never changes the exit code. Options: `--no-hints`, `--json`, `--factory <rules.json>`, `--stage parts|schematic|placement|tracks`. The exit code is 0 when the stage has no error and nothing is missing, 1 when it has, and 2 when the file cannot be read or the use is wrong. The first run builds `out/veins`.

## Assembly manual

```sh
veins manual <board> [--lang en|pl] [--out file.html] [--open]
```

It writes one self-contained HTML file (default `<name>.manual.html`) in English and Polish, with an EN / PL switch (`--lang` sets the language shown first; own texts stay as written): all parts, one soldering step on each page, direction marks, a list of parts with a direction and the check before the first power on. Arrow keys change the page. Print it as A4 landscape. MCP tools: `board_manual`, `manual_note`.

The optional field `assembly` of the board file sets the steps: `[{"title", "parts": [...], "note"}]`. Without it, equal parts make one step: low parts first, modules last, and the block order decides between equal ones. The texts of the owner are in `overrides.manual`: `{"parts": {"U1": {"text", "own_page": true}}, "pages": [{"title", "text", "parts", "after"}]}`.

## Drawing with sizes

```sh
veins drawing <board> [--out file.html] [--open]
```

It writes one HTML file (default `<name>.drawing.html`) to print on A4: the board from the front with dimension lines for its size, the screw holes and the plugs at the edges, and a table with the places of holes, plugs, buttons and lights. The scale is 1:1 when the paper is large enough, else 1:2, 1:5 or smaller; the page says which. Print at 100 % and measure the line of 50 mm. An own dimension is a test of the kind `distance` in the board file: it is blue in the drawing. A side with more than 6 lines shows none of them; the table has all places.

## MCP server

The MCP server lets a model create and check a board. It uses MCP over stdio. It keeps no board state. Each call reads the board file, changes it and writes it back. A routing run is a separate process.

### Build

Run this command in the `veins` directory:

```sh
blood build mcp.main -o out/veins-mcp
```

Run `out/veins-mcp` or `bin/veins mcp`. It reads one JSON-RPC message per line from stdin and writes each reply on one line to stdout. Logs go to stderr.

### Tools

| Tool | Input | Result |
|---|---|---|
| `board_new` | `file`, `name`, `width`, `height` | Creates a board file. It does not overwrite an existing file. Returns the error list. |
| `board_design` | `file` and the whole design | Writes parts, nets and the other fields in one call. |
| `review` | `file` | The circuit in words, with questions to answer. |
| `note_answer` | `file`, `id`, `text` | Answers a note of the person: what you did, or why not. Shell: `veins answer <board> <id> "text"`. |
| `board_history`, `board_back` | `file`, `change` | Lists the changes and goes back to one. |
| `part_add` | `file`, `ref`, `type`, optional `x`, `y`, `rotation`, `value` | Adds a part. Without `x` and `y` the part is not placed. An invalid part is still written. Returns the error list. |
| `part_set` | `file`, `ref`, optional `value`, `corner`, `inset`, `edge`, `fixed`, `autoplace` | Changes settings of a part. `autoplace`: the routing may move or turn the part (default: only parts that `board_place` put; not connectors, holes or groups). `false`: it stays. `corner` keeps a mounting hole in a corner when the board size changes. |
| `part_add`, `part_set` field `near` | `{"pin": "U1.8", "max": 5}` | The part stays near the pin (decoupling capacitor). `board_place` keeps it, `board_check` tests it. |
| `schematic_approve` | `file`, `person_said` | Optional mark "a person checked this schematic" (`<name>.approved.json`). No tool waits for it; a change of parts, values, nets or `nc` makes it old. Without it `board_check`, `board_factory` and the order text say so. |
| `erc_accept` | `file`, `rule`, `where`, `reason` | Accepts one electrical warning. `board_check` and `schematic_show` list the findings in `electrical`; an error stops placing, routing and the factory files. |
| `schematic_list` | `file` | The netlist as text. |
| `net_set` | `file`, `name`, `width`, `track`, `priority` | Changes the track width, type or priority of a net. `priority`: `first`, `normal` or `last` (also on a track type, `""`: from the type); a first net is laid earlier, pushed away last and changes side by a via 5 times dearer. Locked tracks stay above all. |
| `board_route` | `ground_fill` | `lines` (default) or `full`; `auto` removes the choice. `board_factory` and `board_export` add the GND fill; the choice in the window wins. |
| `part_move` | `file`, `ref`, `x`, `y`, optional `rotation`, `side` | Writes the position in `parts` and deletes the generated position of the part. |
| `group_add` | `file`, `name`, `parts`, `at` | Parts that move and turn as one body (a module on two sockets). `zone_add` with `group` moves with it. With `max_height` (mm) a module lies over the group: only low parts may be under it. |
| `board_factory` | `file`, optional `rules` | Checks the routed board against a factory profile (default `jlcpcb`). |
| `board_export` | `file`, optional `rules`, `kicad`, `step`, `stl` | Writes Gerber and drill files into `<name>-gerber/`. Refuses with errors, lists warnings. `kicad: true`: only the KiCad file (below). |
| `board_test` | `file`, `format` | Runs the tests of the board on its copper and its distances: passed, failed or not checked. |
| `test_add` | `file`, `first` or `tests` or `id`, `kind`, `a`, `b`, `amps`, `max_mv`, `max_mohm`, `mm`, `tol`, `min`, `max`, `axis`, `when`, `why`, `if_wrong` | Adds tests, or changes one with the same `id`. |
| `test_remove` | `file`, `id`, `reason` | Removes a test; the reason goes into the history. |
| `board_probe` | `file`, `from`, `to`, optional `amps`, `format` | Two probes on the copper. `from` and `to` are pins (`J1.1`, `U1.VCC`) or whole nets (`net GND`). Two pins of one net: connected or open, the resistance of tracks, vias and ground area, the lost voltage at `amps`. Two nets: not connected or a short. Assumed: copper 35 um, wall of a via 18 um, board 1.6 mm, 20 degrees. GND has the same fill as the factory files. With a fill the value comes from a grid of 0.2 mm squares (larger ones on a very large board); it is within about 5 % of a calculation by hand. |
| `board_simulate` | `file`, optional `sources`, `set`, `join`, `pins`, `probe`, `time_ms`, `samples`, `format` | The circuit on the computer, see [Simulate the circuit](#simulate-the-circuit). |
| `board_distance` | `file`, `pairs` (or `from`, `to`), optional `format` | Smallest distance in mm for each pair, with the two closest points and the board side. A name is a pin (`U2.3V3`, `U2.1`), a part (`C4`), a hole (`H1`), `edge`, `edge left/right/top/bottom`, a point (`12.5,30`), or `net NAME` (tracks, pads and vias; ground fill is not counted). A part is its body, or its pads when no body is known; pins stay pins. A mounting hole uses the edge of the drilled hole, and the note gives the copper-free radius. For two parts or holes also middle to middle; for two nets the same-side distance comes first, then between sides, through the board. An unknown name gives the nearest correct name. It only reads. |
| `board_measure` | `file` | Numbers: placed parts, airwires, open connections, vias, copper, errors per rule, change since the last different call, stage and `next`. |
| `board_place` | `file`, optional `all` | Places the parts that have no position (with `all`: all but mounting holes and parts with `"fixed": true`). Screw terminals and parts with `"edge": true` go to a board edge. Writes only `overrides.placement`. |
| `part_remove` | `file`, `ref` | Removes a part. Its pins stay in the nets. Returns the error list. |
| `net_add` | `file`, `name`, `pins`, optional `width` | Adds pins (`R1.2`) to a net. It makes the net if necessary. `width` is the track width in mm. Returns the error list. |
| `zone_add` | `file`, `name`, `points` (`[[x,y],...]`), `of` | Adds a zone without copper. A zone with the same name is replaced. With `of` (a part) the points are from its origin at rotation 0 and the zone moves and turns with it. Returns the error list. |
| `connections` | `file`, `from`, optional `to` | Answers questions about the planned nets. `from` and `to` are a pin, a part or a net. Without `to`, it lists the pins. With `to`, it says if both are on one net. If not, it gives the shortest path through parts. Connectors and chips are not part of a path. It does not look at copper. |
| `board_check` | `file` | Returns all errors. Each error has a location, a reason and a hint. |
| `board_set` | `file`, `ground_plane` | Without it (the default) GND is laid as tracks, with no copper area and no fill; also `no`. `yes` or `auto` is a choice for GND connections that tracks cannot complete (`auto`: the program takes the area or tracks). Tracks that are already laid keep their area until the next route. With GND tracks, a GND net without its own width or track type is as wide as the widest supply net; with a narrower written width, `check` warns. With the plane the back side is GND copper: SMD GND pads get a short track and a via, the router routes the other nets, then the fill is poured and each GND piece is connected. The fill is full. GND is routed as tracks when open pads stay, or with `auto` when the plane has more than 6 loose pieces before they are connected. |
| `board_set` | `file`, `track_width` | Sets the board track width. A net with the same width loses its own width. Returns the error list. |
| `net_remove` | `file`, `name`, optional `pins` | Removes a net, or only these pins. A net without pins goes away. Returns the error list. |
| `zone_remove` | `file`, `name` | Removes a zone. Returns the error list. |
| `board_route` | `file`, optional `stages` | Starts a routing run and returns at once. `fast` (default): connect the pins. `full`: route, devia, relay, move. It does not start when the board has errors or a run is active. |
| `board_finish` (old: `board_bend`) | `file` | Optional, when content with places and connections. Removes vias, shortens and rounds tracks, adds drops in a background run. It refuses when there is no routing or the routing is out of date. |
| `track_lock` | `file`, `net` or `pins`, optional `unlock` | Locks tracks: no tool moves or changes them. |
| `board_optimize` | `file`, `goal`, `percent`, `minutes`, `move_parts`, `moves` | Optional last step for a finished board. Optimizes it in a background run. `goal`: `shorter` (less copper), `fewer_vias` or `both` (default). `percent`: the aim, default 20. `minutes`: the time limit, default 2. Bending and drops run after it. The factory files are old afterwards. With 12 or more movable parts, it first places all of them again and routes several candidates. Then it turns, shifts or swaps parts with `autoplace` (at most half of the time) and writes their places to the board file. `move_parts: false`: the parts stay. `moves` is a list of what may change: `vias` (remove vias), `length` (shorten tracks), `parts` (move and turn parts); it wins over `goal`. `board_route` (`full`) does the same in a stage `move` of about 5 s and also takes `move_parts`. |
| `places_look` | `file` | The picture with a mm grid (also `<name>.look.png`) and each part that may move: place, turn, size, `near` limit, longest connections with the place of the other end; then the fixed parts as boxes. |
| `places_try` | `file`, `moves` | Optional, up to 6 rounds after routing. `moves`: `[{ref, x, y, dx, dy, rotation}]`. Moves a copy and routes it in the background (`route_status` gives the answer), keeps it with its tracks as one history step only when the price is lower: 1000 per open connection, 20 per via, mm (without GND when only one board has the plane). A part with a set place, moved by a person, in a group, a hole or an edge connector does not move. A collision is refused with a free place. |
| `route_status` | `file` | `never started`, `running` (stage and seconds), `done` or `failed` (reason). After each finished stage: vias, copper mm, missing connections and verify errors. |
| `route_stop` | `file` | Stops the run of this board. |
| `part_find`, `part_search` | `words` | Search real parts on the web, or components and footprints on this computer. |
| `providers` | optional `test` | The sources of parts: what each gives, on or off, ready or not. `test`: ask one source. It switches nothing. |
| `component_show`, `component_create` | see `tools/list` | Show or make a component (symbol and footprint). |
| `library_list`, `library_request` | `words` or `name` | KiCad libraries. A request waits for the person in the window. |
| `board_manual`, `manual_note` | `file` | The assembly manual and the texts of the owner. |
| `parts_buy` | `file`, `format`, `lang` | The shopping list: table, json or csv. |
| `schematic_show` | `file` | Returns the schematic drawing (parts and connections, no positions). Writes `<name>.schematic.svg` and `.png`. A red circle is an open pin; a cross is a pin in `nc`. |
| `schematic_note` | `file`, `title`, `text`, `header`, `rows`, `block`, `x`, `y` | A note or a small table on the schematic (field `notes`), in a block or on the sheet. Without `text` and `rows` it is removed. Changes nothing in the circuit. |
| `block_set` | `file`, `name`, `parts` | Names a block of the schematic drawing (field `blocks`): a frame with a title. Empty `parts` removes it. |
| `pin_nc` | `file`, `pins` or `rest`, `remove` | Marks pins that are connected to nothing on purpose (field `nc`). |
| `board_show` | `file`, optional `view` (`routed`, `placement`), `side`, `marks` | Returns a PNG image with the routed tracks. Writes `<name>.svg` and `<name>.png` next to the file. |

Units are millimetres. The origin is the top left corner. The y axis goes down.

| Type | Part | Position |
|---|---|---|
| `M3` | Mounting hole, drill 3.2 mm, copper-free radius 3.5 mm | Centre |
| `R-7.62` | Axial resistor, pin pitch 7.62 mm. Pin 2 is to the right of pin 1. | Pin 1 |
| `PinHeader-1xN`, `PinSocket-1xN` | N pins in one row (1 to 40), pitch 2.54 mm. The row goes down from pin 1. | Pin 1 |
| `Terminal-3.5-1xN` | Screw terminal, pitch 3.5 mm. The pins go right from pin 1. | Pin 1 |
| `C-5.0` | Disc capacitor, pitch 5 mm | Pin 1 |
| `CP-6.3` | Electrolytic capacitor, 6.3 mm, pitch 2.5 mm. Pin 1 is plus. | Pin 1 |
| `D-7.62` | Axial diode, pitch 7.62 mm. Pin 1 is the cathode. | Pin 1 |
| `LED-5mm` | LED, pitch 2.54 mm. Pin 1 is the cathode. | Pin 1 |
| `TO92-Wide` | Transistor, 3 leads in one row, pitch 2.54 mm | Pin 1 |
| `DIP-N` | N pins (even, 4 to 40), rows 7.62 mm apart. Pins go down the left row and up the right row. | Pin 1 |
| `R-0603`, `R-0805`, `R-1206`, and the same with `C-`, `LED-`, `D-` | SMD parts with two pads. Pin 1 of an LED or a diode is the cathode. | Pin 1 |
| `SOIC-8`, `SOIC-14`, `SOIC-16` | SMD chip case, pitch 1.27 mm, body 3.9 mm wide. Pins go down the left row and up the right row. | Pin 1 |
| `SOT-23`, `SOT-223` | SMD case with 3 pins. The tab of `SOT-223` is pin 2. | Pin 1 |
| `TO-220` | Upright case with 3 pins, pitch 2.54 mm | Pin 1 |
| `Relay-SRD` | SRD relay. Pins 2 and 5 are the coil. Pin 1 is common. Pins 3 and 4 are contacts. | Pin 1 |
| `Button-12mm` | Push button 12 x 12 mm. Pins 1 and 2 have two pads each. | Pin 1 |

`part_add` takes no `pins`: the pin order comes from the library. A transistor or a chip is not a bare case such as `TO92-Wide`, `TO-220`, `SOT-23`, `DIP-N` or `SOIC-N`: add it with `from` (for example `lib:BC547`), for a TO92 with `footprint` `TO92-Wide`. A part that no library has needs `component_create`; pins with names need a data sheet link.

The board file has an optional `track_width`: the width of each net without its own `width`.

The rotation is counterclockwise in degrees, the same as in KiCad. It must be a multiple of 90. In the picture, front tracks are red and back tracks are blue. A dashed line is a connection without copper. The part labels do not cover pads.

The check also reports: pads that are too near each other, the edge or a mounting hole; part bodies that overlap; a pad in a zone.

`board_show` needs `rsvg-convert` on the PATH to make the PNG. Without it, the SVG is still written.

### Routing

The routing is a derived result. The board file stays the only source of data. You can delete each of these files and make it again.

| File next to the board file | Content |
|---|---|
| `<name>.routed.json` | The newest result. The worker writes it after each stage (temporary file, then rename). |
| `<name>.straight.routed.json` | The result before bending. `board_bend` always starts from it. |
| `<name>.route-status.json` | The state of the newest run |
| `<name>.route.log` | Messages of the worker |
| `.<name>.route.lock` | The worker holds this lock while it lives. A free lock with the state `running` means that the worker died. |

A run of `board_optimize` adds `optimize` to `<name>.route-status.json`:

| Field | Meaning |
|---|---|
| `goal`, `percent` | What the person asked for |
| `start_vias`, `vias`, `target_vias` | Vias at the start, now, and the aim |
| `start_mm`, `mm`, `target_mm` | Copper in mm at the start, now, and the aim |
| `seconds_left` | Time left, with the time kept for bending |
| `tracks` | What start and now both count: `straight` tracks, or `rounded` ones at the end of a run that rounds |
| `gains` | Changes kept |
| `ended` | Empty while it runs, else `target reached`, `time` or `no more gain` |

The `optimize` object also has `moves`, `moved` and the tries and kept changes of `loops`, `tracks` and `parts`. `route_status` also gives `optimize_says`, one line for people. `<name>.live.json` holds the best board (stage `optimize`). The two routed files are written at each gain. `<name>.live.try.json` holds the try that runs, as in the other stages. The time limit covers bending too.

The worker is the same program with the arguments `route-worker <file> <kind>`. It runs in its own session and does not write to stdout. It **survives the end of the server**, so a client restart does not lose a long run. Use `route_stop` to end it.

The routed file records a hash of the board input (`input_hash`). A change of a `value` or of the board name does not change it. When the copper input changes, `board_show` does not draw the old tracks, and `route_status` says `out_of_date`. Run `board_route` again.

When pins stay open after "Connect pins", the program repairs it itself (boards up to 120 parts, not with `move_parts` false):

1. It moves a part that the program placed, near an open pin, and routes all nets again.
2. It places the parts of the program on a larger board, up to 1.5 times the sides. A size that the person gave never changes: the larger size is then only tried and named in the answer.

A part with a set position, a part that a person moved and a locked track stay. Only a board with all pins connected is taken; else the board stays and the answer names the open pins. The repair takes at most 60 s and 2 s more for each part (at most 180 s; a step that runs then ends first). The field `repair` of `route_status` says what changed. Undo takes the change back in one step.

A full run on a large board takes minutes. Set `BLOOD_THREADS` to limit the number of threads.

Example, one message per line on stdin:

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"board_route","arguments":{"file":"boards/demo.board.json"}}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"route_status","arguments":{"file":"boards/demo.board.json"}}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"board_show","arguments":{"file":"boards/demo.board.json"}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"board_bend","arguments":{"file":"boards/demo.board.json"}}}
```

### Example board file

```json
{
  "name": "demo",
  "width": 100,
  "height": 61,
  "parts": [
    {"ref": "H1", "type": "M3", "x": 4, "y": 4, "rotation": 0, "side": "both"},
    {"ref": "H2", "type": "M3", "x": 96, "y": 4, "rotation": 0, "side": "both"},
    {"ref": "H3", "type": "M3", "x": 4, "y": 57, "rotation": 0, "side": "both"},
    {"ref": "H4", "type": "M3", "x": 96, "y": 57, "rotation": 0, "side": "both"}
  ]
}
```

Each part line has `ref`, `type`, `x`, `y`, `rotation` and `side`. `side` is `front`, `back` or `both`.

The file can also have `nets` and `zones`, one line for each. A net line has `name`, `pins` and an optional `width`. A zone line has `name` and `points`.

A zone, a text (`texts`), a hole part (M2, M3, ...) or a cutout (`{"of": "U3", "path": [...]}`) can name the part that it belongs to: `"of": "U3"`. Its points (or `x`, `y`) are then in mm from the origin of the part at rotation 0. It moves, turns and changes side with the part, by every way of moving. The placement keeps other parts out of it. It may leave the board only where the part stands at that edge. A line without `of` has board positions; `check` proposes an owner when a zone or text lies beside one part, and never changes the file.

`board_export` also writes `<name>-F_Silkscreen.gto` (front side only) and `<name>-parts.csv` (ref, value, footprint, quantity, LCSC number, data sheet).

`veins export <board> --step` (tool: `step: true`) writes `<name>.step` beside the board file: a 3D file to design a box around the board, for example in FreeCAD, Fusion or Onshape. In the window, the menu **⋯** has **Save a 3D file**; it writes both files beside the board. `--stl` (tool: `stl: true`) writes `<name>.stl`, for programs that only print. You can give both; `--out dir` chooses the folder. It needs the places of the parts, not the tracks: you can design the box first. While the tracks are not complete, the answer says that the places can still change. Save the file again when the board is ready.

- Units are mm. x = 0, y = 0 is the lower left corner of the board. z = 0 is the lower side of the board, +z is its top.
- The board has its outline, cutouts, thickness (1.6 mm), mounting holes and pin holes. Small via holes are left out. There is no copper and no print.
- Each part is a body of its own with its name and about its colour. The shapes are those of the 3D view. Pins stay 1.4 mm past the board.
- The answer gives the board size, the highest part, the pins below, the places where the box needs an opening, and the parts whose height is only an estimate.

`veins export <board> --kicad` (tool: `kicad: true`) is an extra for a check with a second program. It writes `<name>-kicad/<name>.kicad_pcb` (format of KiCad 8) and `<name>.kicad_pro` with the limits of the factory (`--rules`); `--out dir` chooses the folder. It needs a routed board, and it is written also when the board has errors. It holds the outline, holes, keepouts, parts with pads, the print, nets, tracks, vias and the GND fill with the copper of the factory files. The print is made of board lines, not of footprint items. Surface pads without a net are in the file. Veins does not read back a change that you make in KiCad.

## Track types

A net can use a type: `{"name": "PUMP1", "track": "pump", ...}`. Own types are in the board file:

```json
"track_types": {"pump": {"width": 1.5, "clearance": 0.3, "current": 2, "note": "12 V pumps"}}
```

The value of a net comes from, in this order: its own `width`, its type, the type `default`. The built-in `default` is `track_width` and the clearance of the board. An own type replaces the predefined type of the same name. An own type without `width` gets the width from `current`.

| Type | Current | Width |
|---|---|---|
| `signal` | 0.75 A | 0.25 mm |
| `fine` | 0.2 A | 0.16 mm |
| `power` | 1.5 A | 0.55 mm |
| `high_current` | 5 A | 2.8 mm |
| `ground` | 2 A | 0.8 mm |
| `relay_contact` | 3 A | 1.4 mm |

The widths follow IPC-2221 for an outer layer: `I = 0.048 * dT^0.44 * A^0.725` (A in square mil), 35 um copper, 10 K rise, rounded up to 0.05 mm, at least 0.16 mm. No type is for mains voltage: this program does not check safety distances. A type has no own via size.

The MCP tools are `track_types`, `track_type_set` and `net_set` with `track`.

## Board colour

The board file can have `color` (solder mask: `green` default, `red`, `blue`, `black`, `white`, `yellow`, `purple`) and `silk_color` (`white` or `black`; default: black on a white mask, else white). Set them with `board_set` or with the buttons in the 3D tab of the window. Tracks stay valid and no new approval is necessary. The Gerber files hold no colour: `board_export` and `veins export` write `<name>-order.txt` with size, thickness, layers and colours. Choose them in the order form of the factory.

## Board window (desktop)

The window runs on macOS and on Linux (Wayland or X11; on Linux it was tested only under a virtual display, see the [README](../README.md#download) for the system packages). It is for you to watch and to control. It updates when a file changes.

### Start

```sh
veins open                        # the start page and your projects
veins open mine.board.json        # one board, or a project name or ID
```

There is one window. Each project is a tab. `+` or Cmd+T opens a new tab.

### What you see

- The column on the left: **Parts**, **Schematic**, **Placement** and **Tracks**. A green mark shows a finished row. Click a row to see its view. Below **Tracks** are **Connect pins** and **Finish and optimize** with its four steps.
- The yellow button does your next step: **Draw the tracks**, **Finish and optimize**, **Make the factory files** or **Show the files**. **Make the manual** is below it.
- **Optimize more…** searches longer for a better board.
- **Parts** shows **What to buy**, with **Copy list** and **Save CSV**.
- The gear beside **Tracks** sets how GND is connected: tracks (normal) or the whole back.
- **2D** and **3D** change the view of the board. The magnifier finds a part. The camera copies a picture. The eraser removes the tracks.
- **Labels**, **Parts**, **Both sides**, **Front** and **Back** below the board show or hide things.
- **What changed** (bottom left) is the history of the board. You can go back.
- The menu **⋯** has **Show the code**, **Save a 3D file**, **Drawing with sizes, to print** (the page of `veins drawing`, it opens in the browser), **Show the folder**, the theme, **Part libraries** and **Keys**. In the code view, Cmd+S (Ctrl+S on Linux) saves.

In the schematic, **Go through the schematic** shows one block at a time. **Done** keeps your mark in `<name>.approved.json`. No tool waits for it.

While an agent works on the board, you can look at it. The button **Take over from** gives you the control.

### Tracks

The window draws the tracks when they belong to the present board. When the board changed after that, it says that the tracks are old.

### Mouse

- Turn the wheel to zoom. The point under the pointer stays in place.
- Drag the board to move it.

## Clear tracks

The tool `tracks_clear` and the eraser button remove the tracks, vias, drops and GND fill. Parts, outline and zones stay. The history keeps the tracks. No board has tracks laid by hand, thus `which` = `automatic` and `all` do the same.

## Move parts in the window

The button **Move parts** is off at the start and opens when the schematic is complete. Drag a part with the mouse: grid 0.1 mm (0.5 mm in a far view), Shift slow, Alt free. R or the right button turns by 90°. F or "Other side" puts the chosen part on the other side; a part on the back has a double blue frame. The "Back" view is mirrored, as a board turned over; the pointer and the arrow keys move as seen. Arrows move 0.5 mm (Shift 0.1, Alt 5). A small card beside the chosen part has **Turn**, **Other side** and **Lock** or **Unlock**. Escape puts the part back. Cmd+Z and Shift+Cmd+Z undo and redo. A place over other pads or outside the board is not taken. A part with a set place is grey with a lock; "Unlock" and "Lock" change it (Cmd+Z reverses). A moved part gets `by_hand` in `overrides.placement`; `board_place` does not move it again. Undo returns places and tracks. When you click **Done**, only the nets of the moved parts are routed again, then bent and given drops as after a normal run; if that leaves a fault, the whole board is routed.

## Locked stages

The stages open in order. The window and the tools use one rule set (`gates` in `pkg/mcp/stage.blood`).

| Stage | Complete when | Locked tools until the stage before is complete |
|---|---|---|
| Schematic | each part has a symbol and a footprint; each pin is on a net or marked NC; no net has one pin | (always open) |
| Placement | a size; each part has a place; no errors (overlap, outside the outline) | `board_place` |
| Tracks | the tracks fit the board, all connected, no rule errors | `board_route`, `board_bend`, `board_optimize` |
| Measurements | the board has tests and they passed ([rules](#tests-of-a-board)) | |
| Outputs | | `board_factory`, `board_drawing`, `board_show` with `view: "3d"` (after the tracks); `board_export`, `board_manual` (after the measurements) |

A later change locks the later stages again. No file is deleted.

## veins update

`veins update` puts the newest published build of the same channel (dev or stable) in place of the program files, after a sha256 check. `--check` only looks. When you have the newest build but not the window, it adds the window. `--back` brings the old version back. It runs only when you ask, and sends nothing about you or your project. A build from source says how to update with `git pull` and `bin/install.sh`.
