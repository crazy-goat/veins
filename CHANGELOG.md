# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/). Versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `veins distance <board> <A> <B> [<A> <B> ...] [--json]` and MCP tool `board_distance` give the smallest distance in mm between pins, parts, holes, edges, points and net copper, with the two closest points and the board side; parts measure from their bodies or pads, holes from the drilled edge, `edge` follows the real outline and cutouts, two parts or holes also middle to middle, and two nets give the same-side gap first then through the board (#250).
- `veins help json nets` shows the current and the width of each track type, and how to make an own type from a current. `veins help track_types` opens the same page (#245).
- Links for boards that are joined by a plug: `veins.set.json` gives the pin names one time, a connector part has `"link"`, and `veins check veins.set.json` checks the boards (`veins help link`, issue 225).
- In the window, while "Move parts" is on, drag an edge of a rectangular board to change its size (issue 226).
- The cases `SOIC-8`, `SOIC-14`, `SOIC-16`, `SOT-23`, `SOT-223` and `TO-220` are in the program: a board can use them with no library and no network. `veins parts find` answers a need with a size ("10k 0603 resistor", "TO-220 transistor", "regulator SOT-223") with a part of that size (#117).
- `veins parts buy <board> --shop lcsc --codes`: the order file gets the codes, the stock and the prices of LCSC, without an account. Only where the part is certainly the same (#20).
- Schematic: a wire between two blocks is at most 600 units long. For a longer way the name of the net stands at both ends, so fewer wires cross the page (#38).
- When pins stay open after "Connect pins", the program repairs it itself: it moves a part that it placed, or makes the board larger when you gave no size; else it says which size connects all pins (issue 231).
- The window shows the ID of the project above the row "Parts"; one click (or the menu "...") copies a text for your agent to go on with this project (issue 209).

### Changed

- The text for your agent says how to call Veins: if `veins` in your PATH is not this program, the commands have the full path (issue 229).
- While the program places the parts, the window shows them moving to their places, also for `veins place` on the command line (issue 230).
- The line with the ID at the top of the left column says "Project ID"; the ID and the copy sign stand at the right, as the values below (issue 227).
- `veins finish` no longer leaves a short connection on a long way round after it lays a wide net again; on the block `quiz` one such track goes from 87 mm to 23 mm (issue 207).
- A 3.5 mm screw terminal counts as 7 A again, the lowest rating in the data sheets of three usual cheap parts; for more, Veins says which mark to buy (issue 213).
- `simulate` is easier to read: a slow blink is calculated longer and does not read as off; a light over 30 mA "burns"; a light that is off says why (wrong way round, not connected); the current says which plugged-in parts are not in it; a scenario `{}` is accepted (issue 214).
- Messages on a small finished board say one true thing: examples use the parts of the board, `check` says "The board is ready" and `veins export`, and a supply gets a width warning only for a current that a part names (issue 212).
- `simulate` names a part of an unknown type first, with the same advice as `check`.
- On a board with more than 200 pads and GND as tracks, `veins route` after a moved part removes vias, shortens, rounds tracks and makes pad drops only on the nets that changed; the other nets keep their tracks, and a small move is several times faster (issue 194).
- The GND choice has only Tracks and Whole back; small and large copper areas are gone, and old boards with them count as Tracks (issue 198).
- The program writes the first tests of a board itself, so export and the manual never stop for a missing test; only a failed test stops them. Test results are in plain words, and `veins test` has `--add` and `--remove` (issue 188).
- `veins probe` uses the words of the tests; the manual says "first try"; removed first tests and a supply that no test checks are said plainly; the window shows the sentence of a test in bold and its name small (issue 196).

### Fixed

- The rules `near` and `far` take pin names, as the nets do; a wrong pin name gives an error in `check` and `place` (#248).
- `veins check` no longer warns "unknown field" about `first_test` and the step keys `do`, `see` and `else`; a misspelt short key in another place still warns (#246).
- The advice for an unknown part type, such as SlideSwitch or Header-4, now finds the right part.
- 19 of the 25 ready circuits have a smaller board: together 18 % less area, with the same number of vias and about the same copper (#131).
- An unknown type such as Screw-5.08-2 or Header-4 gets a part of the same kind, or the search to run; never a part of another kind for similar letters (issue 215).
- A search for a built-in type name asks no shop, says so when the shop does not understand the text, shows its pins and size in the long list, and says "NO 5 mm found" only when no part has that size (issue 201).
- `veins test` and other messages at the command line show a command that runs, or the part of the board file, and no longer a piece of the agent tool's JSON call (issue 203).
- With the source `kicad` off, its parts are not used for anything new, also when the library is on the computer: no pins and no new part. The help and the library dialog say that it is off (#176).
- A search for a built-in type takes small letters too, keeps the notes of the part, and `veins find` says it in one line (issue 199).
- The part search gives a built-in type first when you write its exact name, and every place gives the same advice for a short type (issue 195).
- A short unknown type such as `R` or `LED` gets real parts of that kind, never a screw hole, and one error names all parts with it (issue 191).
- Answers name your board file and give full examples, not words in `<brackets>`. Parts with the same unknown type get one advice (issue 180).
- In 3D a resistor or diode that stands has its wire from the top down to the second hole. The bodies of a light in the STL file no longer share edges, which print programs can complain about (#186).
- A slow part search no longer switches off the server of makers and data sheets for 10 minutes: a pause starts only when that server had its full time and did not answer (#182).
- Three messages now give the next step: a missing library part, a missing element, and `veins finish` on a board with no tracks.
- A part that `component_create` makes from a template or a built-in type now says that its height is an estimate, unless you give the height. A drawn 3D model alone does not make a guessed height known.
- A part of a template or of a `base` takes the height of its family from the table with data sheets, also with another name (`base: C-5.0`, template `dip`). A component file from before the mark with the default height of its template gets it too (issue 183).
- `veins find` asks a server that did not answer only after 10 minutes again, and says so; `veins providers test jlc-community` asks it at once. A link to a web page now stands under "page with the data sheet" (issue 174).
- A `distance` test also works for a part that the program placed. Before, it said that the part has no place (#50).
- `veins providers test jlc-community` gives one line for each of its two servers, with the answer and the time. It says "works in part" and not FAILED when only the maker and data sheet server does not answer. `veins find` then shows the parts first and one short line.
- With the KiCad source off, a library request is refused, the window fetches nothing and the search offers no KiCad part; a KiCad part without known pins says how to get them (issue 168).
- In the text fields of the window two clicks mark a word, three mark all and a drag marks a part. The line "The text is long" goes away at the end of the text (#129).
- A board that has all its library parts in `parts/` no longer says `error: The part library is not on this computer yet`. When a part is missing, the message names the part and the way to get it.
- 3D view and 3D file: a part that stands above the board has legs from its holes to its body (issue 178).
- 3D heights: one height for each part in the 3D view, the 3D file and the texts. Common families take the largest height of a data sheet; the others are in the list of estimates.
- The schematic of a large board is drawn about 3 times faster.
- After a run that died, each command puts your files right first (also `veins export` and `veins show`) and says it in one line. Before, `veins export` refused good tracks or used half-done ones.
- With the KiCad source off, the search says that the source is off and gives `veins providers on kicad`. It no longer tells you to download the libraries.
- `veins find` names the true cause when a source does not answer (no network, limit, missing file, broken answer) and what to do. It no longer says "check the network" for each cause.

### Added

- `veins simulate <board>` and the tool `board_simulate` calculate the circuit: lights, sound, supply current, battery hours and volts at points, also with a signal or with pin states that you give. A part without a model is named (#19, #29).
- The menu of the window has **Drawing with sizes, to print** (#68).
- A thin line on the print between the pin words of two plugs that face each other. "GND GND" now reads as two words (#42).
- The button **I have seen the tests** in the window. When a test changes or goes away later, the window, `veins check` and the manual say so until you look again (#73).
- The stage **Measurements**: `veins export` and `veins manual` need a test of the board that passed, so that a person knows what to measure before the first power on. `veins test <board> --first`, the MCP call `test_add` with `first: true` and the button **Write the first tests** write the first ones (#50).
- `veins drawing <board>` writes a page to print with the sizes of the board in mm: size, screw holes, plugs at the edges, and the distances of the tests. It prints at true size when it fits on A4 (#68).
- The 3D file for a box (`veins export <board> --step`, **Save a 3D file** in the window) works as soon as the parts have their places. The answer says while the places can still change (#163).
- The 3D view starts with a sharp picture that stands still; the button Turn starts and stops the turn. Its buttons look like those of the 2D view (#130).
- The window lists the places where tracks touch or are too near. A click on one shows it on the board with a ring around it (#133).
- A place for the keys of shops that come later: `veins providers key <shop>`. Only you type the key, in your terminal, and it does not show. It is in a file that only you can read, never in a board, a log or an answer.
- `veins providers`: the sources of parts, with what each gives, on or off, official or community data, and what it needs. `veins providers on|off <name>` and `veins providers test <name>`. A source that is off gets no request. The MCP tool `providers` lists and tests them.
- The schematic gives blocks without a name a title in plain words: "Timer", "Soil sensor", "Knob 10k" and not "U103 ICM7555" or "J101 soil sensor" (#38).
- `veins parts buy <board> --shop lcsc` (or `tme`) writes an order file for this shop: codes, quantities, and a search link for each part without a code. No account is needed, and the person pays on the page of the shop (#20).
- `veins export` and `veins manual` say when a board has no tests, with an example to write, or when a test failed. The manual lists the tests that a person can do with a meter, with why and what to do when the result is wrong (#50).
- `veins parts find` gives exit code 1 when one need has no result.
- `veins` command: make, check, place, route, bend, optimize and show a two-layer board.
- MCP server: an LLM designs a board in stages (parts, schematic, board, placement, tracks, factory files).
- Window for macOS: watch and control the board, schematic, 3D view and soldering steps.
- Factory files (Gerber, drill, parts list, order text) and limits of ten PCB factories.
- Assembly manual in English and Polish.
- Parts from the KiCad libraries, on request.
- Window for Linux (x86_64) in the Linux archive: tried under a virtual display only.
- `veins probe` and the MCP tool `board_probe`: two probes on the copper of the board. They tell connected, open or short, the resistance of tracks, vias and ground area, and the lost voltage at a given current.
- Tests of a board: the field `tests`, `veins test`, `veins check` and the MCP tools `board_test`, `test_add` and `test_remove`. The history names each changed or removed test.
- Lua scripts: `also_buy{...}` adds things to the shopping list that are not on the board, as in the board JSON.
- Equal circuits (for example two pump drivers) get equal places more often, also on a board without a given size: all copies look for one good arrangement together.
- Each ready block has a short text for the person: what it does, what each light, button and knob means. The help gives it to the agent; the manual shows it in English and Polish.
- The printed name of a part: `printed_name` sets its place beside the part, its turn and its side of the board, or switches it off. In the board JSON, in Lua and in `part_set`.
- Window: "Finish and optimize" is a step of its own after "Tracks". It holds the four steps that make quick tracks better, and the yellow button with the same name runs them. The longer search is now "Optimize more".
- Printed letters are smooth, and small letters exist: "red" is no longer printed as "RED". The window draws them with round ends, as the factory does, so the corners have no gaps.
- The height of the printed part names: `name_size` for the board, and `size` in `printed_name` for one part. A set height is never made smaller; a name that does not fit is an error.
- Printed texts without a part: `turn` (0, 90, 180, 270 degrees), a place such as `"at": "bottom-left"`, and the words `{version}` and `{date}`. The board has a field `version`. In the board JSON, in Lua and in `board_set`.
- Window: "+ Text" beside "Move parts" adds a printed text. A press takes a text: move it with the mouse or the arrow keys, change its words and height, turn it, put it on the other side, or delete it. Undo works for each step.
- Window: no headline while the tracks are drawn. The list of steps stays in its place and shows which step runs (#100).
- Manual: a first test with numbered steps. The field `first_test` has an action, a result and what to check for each light and control; each ready block gives its steps in English and Polish. `veins manual` and `veins export` ask for them when they are missing (#37).

- The small pictures of the start page are in the cache directory (`~/.cache/veins/thumbs`), are smaller, and go away when a project is forgotten (#51).
- Release candidates (`vX.Y.Z-rc.N`): end to end tests of the packed program, without a language model, run on each one. A version goes out only when its last candidate passed (#72).

- Tests of distances: `"kind": "distance"` between parts, pins and board edges, for example holes that must fit a box. `veins check` and `veins test` tell the wanted and the measured value (#69).
- `veins export --step` and `--stl`: a 3D file of the board with its holes, parts and pins, for the design of a box (#43).

### Fixed

- A screw terminal with 3.5 mm pitch takes 10 A, as the data sheet of Wurth says. Veins said 7 A, which no data sheet confirmed (#132).
- Schematic: a part with a wrong pin name in a connection keeps its symbol, and a numbered note names the wrong pin (#121).
- The history names a person, and not the agent, when a person types `veins history <board> --back <n>` at a terminal. A command during a run does not record the half-done tracks of the run (#158).
- The current and power values of the part search are compared with the data sheets. An L78 regulator without a heat sink is good for 0.28 A, not 0.3 A (#132).
- Linux window: without `zenity` and `kdialog`, the button that opens a file or a folder says what to install (#129).
- Schematic: the red numbers and the names of parts stand beside the symbols, not on them (#128).
- The window names an electrical error of the schematic, for example an LED without a resistor, before the parts that wait for a place (#135).
- Shopping list: "Also needed" does not repeat the parts of the board, a voltage in the note of a capacitor counts as its voltage, and "5 volt charger" is not five chargers (#134).
- Notes of the person are not lost when the board file gets a new name by hand: `veins check` and `veins answer` name the notes file of the old name and say how to keep it (#122).
- `veins route --json` and the other runs: after Ctrl+C or a stop signal they print one JSON value, the same as after `veins stop` (#124).
- `veins check`: for the type `Terminal-3.5-1xN` the answer says to put the number of pins in place of N, and no answer proposes a name that does not exist (#127).
- Print: the direction of each part is easy to see. A "+" stands outside a capacitor and a light, at the right pin; a TO-92 has its flat side, a chip its notch; the mark at pin 1 is larger, and a part that fits both ways has none (#111).
- 3D view: a TO-92 transistor has its flat side, at the same side as on the print (#112).
- Window, What to buy: one thing is "1 thing", not "1 things" (#113).
- 3D file (STEP and STL): a TO-92 transistor is round with one flat side and has its full height, not a low block. A form of a body that the file does not know is a named box and an estimate (#150).
- `veins update` of a release candidate never goes back to an older version: it takes the next candidate or the version (#72).
- `board_show` with `side: back` turns the outline and the cutouts over too (#104).
- `veins show` draws the part names and texts where the factory prints them, those of the back pale (#102).
- KiCad file: the rule check of KiCad does not warn any more about an unknown library for each part (#47).
- A part name that does not fit on the board is an error: `veins check` does not pass, and no factory files are written.
- The window shows the names of the parts as the factory prints them: with the value, in mm, at the same place. Zoom does not change their size on the board. A name without a place in the print is pale.
- The window draws wide tracks with round ends, as the factory makes them.
- The "+" in a printed text such as +12V is a clear cross, not a dot.
- A pin no longer stays open when the wide track of its net finds no way to it: the track gets as wide as the pin, when that is enough for the current. A note says how long the narrower part is.
- `veins update` adds the window when it is missing, also when the programs are the newest already.
- A board with the whole GND net locked can be routed again: a locked track whose copper joins another one no longer counts as "ends on nothing".
- The router lays no new track across a track that the person locked: a net that cannot get past it stays open and is named.
- `bin/install.sh` builds the window on Linux too, when what it needs is there; the README tells how.
- Linux: links, the manual, the folder of a project and the file dialogs open with `xdg-open` and `zenity` (or `kdialog`).
- `veins check` and `veins route` work without the part library: they no longer stop at the message about it.
- The window starts on Linux when you build it from the source: it no longer calls macOS functions there.
- The window has a title bar on GNOME: you can move it, maximize it and change its size.
- The button "Find a part" shows its pictogram on Linux.
- Part libraries: a click on the words checks the box too, and without a library "All KiCad" is already checked.
- `tools/linux-menu.sh` puts Veins with its icon into the menu of a Linux desktop.
- `tools/linux-menu.sh` renews the icon cache, so the Dock shows the icon of Veins.
- The window and the 3D file name the same parts with an estimated height; a shape of a part family no longer counts as a known height.
