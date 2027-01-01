# Veins

Veins makes printed circuit boards with two copper layers. An LLM writes the board through an MCP server. You can watch in a window. You can also write the board file by hand. Tracks are smooth curves, not 45 degree lines.

**State: early.** Veins is a research prototype. File formats and commands can change. Read the [known limits](#known-limits) before you order a board.

![A wall clock board with 102 parts and 4 mounting holes, placed and routed by Veins](docs/img/clock.png)

![The window with the finished wall clock board, ready for the factory](docs/img/window.png)

The column on the left has four rows: **Parts**, **Schematic**, **Placement** and **Tracks**. The yellow button does the next step: **Draw the tracks**, **Finish and optimize**, then **Make the factory files**. **Optimize more…** searches longer for a better board. Click **Parts** to see **What to buy**.

The start page shows your projects.

![The start page: a new project and the list "Your projects"](docs/img/start.png)

## Download

Linux (x86_64): every change of `main` that passes the tests makes a `dev` build, see [Releases](https://github.com/crazy-goat/veins/releases). A dev build can have faults. Take `veins_linux_amd64.tar.gz`, then:

```sh
tar xzf veins_linux_amd64.tar.gz
mkdir -p ~/.local/bin && cp --remove-destination veins_linux_amd64/bin/* ~/.local/bin/
~/.local/bin/veins version
veins_linux_amd64/tools/linux-menu.sh   # optional: Veins in the menu of your desktop
```

Add `export PATH="$HOME/.local/bin:$PATH"` to your shell profile, so that `veins` works. The copy also takes the window (`veins-desktop`) and the library that it draws with (`libwgpu_native.so`, [wgpu-native](https://github.com/gfx-rs/wgpu-native), licence files in the archive).

The window (`veins open`) needs these system packages on Ubuntu or Debian (built and tried on Ubuntu 24.04):

```sh
sudo apt-get install libwayland-client0 libxkbcommon0 libxcb1 libxcb-randr0 libharfbuzz0b libfreetype6 libfontconfig1 libvulkan1 mesa-vulkan-drivers
```

It also needs a Vulkan driver of your graphics card (`mesa-vulkan-drivers` has most). `wl-clipboard` or `xclip` let "Copy picture" use the clipboard. `veins` and `veins-mcp` need none of these. The Linux window was tested only under a virtual display; nobody tried the window of the download on a real desktop yet.

Mac: there is no download; build it from the source, see [On a Mac](#on-a-mac).

## Install

### On a Mac

There is no download for a Mac: you build it. On a new Mac, first run `xcode-select --install`. It gives `git` and the C compiler.

Then copy this into Terminal. The build takes some minutes.

```sh
curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/v0.0.25/tools/install/install.sh | sh -s -- --version 0.0.25
git clone https://github.com/crazy-goat/veins.git
cd veins
bin/install.sh
```

`bin/install.sh` puts `veins`, `veins-mcp` and the window into `~/.local/bin`. It uses no `sudo`. If it asks you to, add the line `export PATH="$HOME/.local/bin:$PATH"` to your shell profile. An alias is not enough: your LLM agent runs commands without your aliases.

A downloaded build updates itself with `veins update` (`veins update --check` only looks, `veins update --back` returns). A build from source updates like this:

```sh
cd veins && git pull && bin/install.sh
```

If `git pull` stops because you changed files, run `git stash` and then the command again. `git stash` keeps your changes aside.

### Remove Veins

Run `rm -f ~/.local/bin/veins{,-mcp,-desktop}{,.old} ~/.local/bin/libwgpu_native.so{,.old}`, then delete your copy of the source. Your boards stay in `~/Documents/Veins`.

Veins also keeps lists and caches in `~/.local/state/veins`, `~/.config/veins`, `~/.cache/veins` and (Mac) `~/Library/Caches/veins`; your own parts are in `~/Library/Application Support/veins` (Linux: `~/.local/share/veins`). On Linux, also delete `~/.local/share/applications/veins-desktop.desktop`.

### On Linux

The [download](#download) has the commands and the window. You can also build both from the source. The build from the source was tested on Ubuntu with GNOME.

1. Install the packages (Ubuntu, Debian). Clang must be 19 or newer:

   ```sh
   sudo apt install clang pkg-config libwayland-dev libxcb1-dev libxcb-randr0-dev libxkbcommon-dev libfreetype-dev libharfbuzz-dev libfontconfig-dev libdbus-1-dev librsvg2-bin
   ```

2. Unpack `wgpu-linux-x86_64-release.zip` of [wgpu-native v29](https://github.com/gfx-rs/wgpu-native/releases/tag/v29.0.1.1) into `~/.local/wgpu-native` (it has `include/` and `lib/`). For another directory set `WGPU_NATIVE`.
3. Do the same steps as on a Mac. `bin/install.sh` also puts Veins into the menu of the desktop.

If something is missing, `bin/install.sh` names it and builds only the commands.

### What you need

- macOS on Apple silicon (tested). Linux x86_64 has the commands and the window (see [Download](#download) and [On Linux](#on-linux)); it is not fully tested.
- The [Blood](https://github.com/anomalyco/blood) compiler 0.0.25 (the first line above installs it).
- `rsvg-convert` for PNG pictures (`brew install librsvg`, `apt install librsvg2-bin`). Without it you get SVG only.
- `curl` for the part search.

For work on the source, `bin/veins` builds and runs the program from the checkout.

## First board in 5 minutes

You can write the board file yourself (this section) or let an LLM do it ([Connect an LLM](#connect-an-llm)).

A 5 V terminal, a resistor and an LED. Make an empty directory, then save this text as `led.board.json`:

```json
{
  "name": "led",
  "width": 20,
  "height": 18,
  "parts": [
    {"ref": "J1", "type": "Terminal-3.5-1x2", "value": "5V"},
    {"ref": "R1", "type": "R-7.62", "value": "330"},
    {"ref": "D1", "type": "LED-5mm"}
  ],
  "nets": [
    {"name": "+5V", "track": "power", "pins": ["J1.1", "R1.1"]},
    {"name": "LED_A", "pins": ["R1.2", "D1.2"]},
    {"name": "GND", "track": "ground", "pins": ["D1.1", "J1.2"]}
  ]
}
```

Sizes are in millimetres. Pin 1 of the LED is the cathode (minus). The [reference](docs/reference.md) lists the part types. `veins new name.board.json` makes an empty board file.

```sh
veins check led.board.json                     # what is wrong and what is next
veins review led.board.json                    # the circuit in words: is this what you want?
veins show led.board.json --view schematic     # look at the circuit
veins open led.board.json                      # look at the board; you can check the schematic here
veins place led.board.json
veins route led.board.json
veins try led.board.json                       # show parts that can move to a better place (optional)
veins finish led.board.json                      # content? fewer vias, round tracks (optional)
veins show led.board.json --view 3d
```

![Schematic of the first board](docs/img/first-board-schematic.png)

![The first board in 3D](docs/img/first-board-3d.png)

## A board with USB-C

A USB-C socket, an LED and its resistor. **A USB-C socket needs two 5.1k resistors, one from CC1 to GND and one from CC2 to GND.** Without them, a USB-C supply gives no power.

The socket is a part from the KiCad libraries. Get the libraries one time (this downloads about 40 MB, 170 MB on disk):

```sh
veins parts fetch all-footprints all-symbols
veins parts pins USB_C_Receptacle_PowerOnly_6P    # shows the pin names
veins parts find "resistor 330" "transistor 24 V 3 A"   # write voltage and current in the need
```

`parts find` gives exit code 1 if one need has no result.

Save this text as `usb.board.json` in an empty directory. Then use the same commands as for the first board.

```json
{
  "name": "usb",
  "parts": [
    {"ref": "J1", "type": "USB_C_Receptacle_PowerOnly_6P", "from": "lib:USB_C_Receptacle_PowerOnly_6P", "value": "5V in", "rotation": 0, "side": "both"},
    {"ref": "R1", "type": "R-7.62", "value": "330", "rotation": 0, "side": "both"},
    {"ref": "D1", "type": "LED-5mm", "value": "red", "rotation": 0, "side": "both"},
    {"ref": "R2", "type": "R-7.62", "value": "5.1k", "rotation": 0, "side": "both"},
    {"ref": "R3", "type": "R-7.62", "value": "5.1k", "rotation": 0, "side": "both"}
  ],
  "nets": [
    {"name": "+5V", "track": "power", "pins": ["J1.A9", "J1.B9", "R1.1"]},
    {"name": "LED_A", "pins": ["R1.2", "D1.2"]},
    {"name": "GND", "track": "ground", "pins": ["J1.A12", "J1.B12", "J1.S1", "D1.1", "R2.2", "R3.2"]},
    {"name": "CC1", "pins": ["J1.A5", "R2.1"]},
    {"name": "CC2", "pins": ["J1.B5", "R3.1"]}
  ],
  "width": 30,
  "height": 24,
  "overrides": {"placement": [
    {"ref": "J1", "x": 19, "y": 3.4, "rotation": 180},
    {"ref": "R1", "x": 16, "y": 11, "rotation": 180},
    {"ref": "D1", "x": 11, "y": 6, "rotation": 180},
    {"ref": "R2", "x": 19.5, "y": 11, "rotation": 0},
    {"ref": "R3", "x": 19.5, "y": 14.5, "rotation": 0}
  ]}
}
```

## A larger example

`examples/clock/` is a wall clock with an LED ring (102 parts and 4 mounting holes). Copy it, then place and route it. The route takes under a minute on an Apple M4.

```sh
cp -R examples/clock ~/veins-clock
veins check ~/veins-clock/clock.board.json
veins place ~/veins-clock/clock.board.json
veins route ~/veins-clock/clock.board.json
veins show ~/veins-clock/clock.board.json --out ~/veins-clock/clock.png
```

## Check the schematic (optional)

No tool and no command waits for a person. The order is: parts, schematic, board, placement, tracks, factory files. Incomplete parts, open pins and electrical errors stop it.

You can look at the schematic at any time in the window (`veins open`). Click **Go through the schematic**, read each block, then click **Done**. This keeps the mark "a person checked this version". Without the mark, `check` and the order text say: "No person has checked the schematic yet."

## Connect an LLM

The usual way is the command line. Start `veins open` (or the window program): the page "New project" makes a folder and gives you a text for your agent (Claude Code, Codex or another one that can run commands). The window shows the board when the agent writes it. There is one window, and each project is a tab in it. `veins` must be in the `PATH`.

Each project has a name and a short ID (`p-7k2m00`) that never changes: `veins new lamp "a red lamp"`, then `veins check lamp` or `veins check p-7k2m00`. `veins help <id or name>` starts the work on one project. An ID is `p-` and six characters, the last two are `00`; the short form of before still works. `veins new lamp --id p-7k2m00 --about "a red lamp"` makes the project that the window announced. `veins projects` lists them; `veins projects rename <id> <name>` and `veins projects forget <id>` change only the list, never your files.

Install the skill, in the folder where you work with the LLM:

```sh
mkdir -p .claude/skills && cp -R /path/to/veins/skills/veins* .claude/skills/
```

MCP is the second way, for an agent that cannot run commands:

```sh
claude mcp add veins -- /path/to/veins/bin/veins mcp
```

Other MCP clients (stdio):

```json
{"mcpServers": {"veins": {"command": "/path/to/veins/bin/veins", "args": ["mcp"]}}}
```

On macOS, `tools/app.sh` makes `out/Veins.app` with the icon.

If a client gives no pictures, its `PATH` probably has no `rsvg-convert`.

## Factory files

```sh
veins export led.board.json
```

The program writes the first tests itself: what a person measures before the first power on (no short between each supply and the ground). `veins test led.board.json` runs them. A failed test stops the factory files and the manual. Write more for what your board must do: [tests of a board](docs/reference.md#tests-of-a-board).

This writes Gerber files, drill files, a parts list and `led-order.txt` to `led-gerber/`, and `led-upload-to-factory.zip` beside it. Upload this one file to the factory. `led-order.txt` gives size, thickness, layers and colours for the order form. `--out dir` writes the files to `dir`; a `led-gerber/` folder of an earlier export stays as it was. Look at the files in a second Gerber viewer before you order.

### A box for the board

`veins export led.board.json --step` writes `led.step`: the board with its holes and parts in 3D, in mm. Open it in a free program such as FreeCAD and draw the box around it. `--stl` writes an STL file for programs that only print. The answer names the highest part, the pins below the board, and the heights that are only estimates. Check those in the data sheet.

You do not need it, but `veins export led.board.json --kicad` also writes a KiCad board file (into `led-kicad/`), for people who want to check the board in KiCad.

If `export` refuses, it gives the reason, for example "First place the parts". Do this:

1. Run `veins check led.board.json`.
2. Repair the first error. Each error says what to do.
3. Run `veins check` again until it shows `OK`.
4. If a stage is missing, run `veins place` or `veins route`.
5. Run `veins export` again.

## Assembly manual

```sh
veins manual led.board.json --lang en
```

This writes `led.manual.html`: one soldering step on each page, a parts list and checks before the first power on. It has English and Polish. Add `--open` to open it.

The manual needs a few words that only you know: what to connect first and what happens then. `check` and `manual` say what is missing. Add it with `veins note`, then make the manual again:

```sh
veins note led.board.json '{"first_power": "Connect 5 V to J1. The red light goes on."}'
veins note led.board.json '{"first_test": [{"do": "Press the button.", "see": "The red light comes on.", "else": "Check the battery."}]}'
veins note led.board.json '{"also_buy": [{"text": "5 V power adapter"}]}'   # not on the board
veins parts buy led.board.json --lang pl                                  # what to buy
```

## Check the copper

`veins probe led.board.json J1.1 R1.1 --amps 2` shows if two pins are connected, the resistance and the lost voltage. `veins test led.board.json` runs the [tests](docs/reference.md#tests-of-a-board) that the board file has: connections, and distances that must stay, for example between the holes for a box. It gives exit code 1 if the file has no test.

## Try the circuit on the computer

`veins simulate led.board.json` calculates the circuit: which lights and buzzers are on, how often they blink, the current of the supply and the hours of a battery. It needs no tracks. With `--scenario file.json` you say how the switches and sensors stand, which signal goes in and where to [measure](docs/reference.md#simulate-the-circuit). All part values are typical values, so a real board can differ. A part without a model is named, and every point that depends on it is `NOT CALCULATED`.

## Commands

| Command | What it does |
|---|---|
| `veins new <name>` | Makes a project in `~/Documents/Veins`; with `name.board.json`, only an empty board file |
| `veins projects` | Lists, renames or forgets projects |
| `veins check <board>` | Errors, warnings, hints and the next step |
| `veins review <board>` | The circuit in words, with questions to answer |
| `veins build <script.lua> [--json]` | Makes a board file from a Lua script |
| `veins place <board> [--all]` | Places the parts |
| `veins route <board> [--again] [--full]` | Connects the pins (enough to make the board) and waits. After a change of a routed board it lays only the tracks that no longer fit; `--full` routes everything with all steps |
| `veins try <board> [moves]` | Tries other places for parts. Keeps a move only if the board gets better |
| `veins finish <board>` | When you are content: fewer vias, shorter and round tracks, round pads; then the check |
| `veins optimize <board>` | Tries to make a finished board better (vias, length) within a time |
| `veins lock <board> <net>\|<pin> <pin>`, `veins unlock ...` | Keeps tracks: no command moves them |
| `veins clear <board>` | Takes the tracks away; locked tracks stay |
| `veins history <board> [--back <n>]` | Lists the changes and goes back to one |
| `veins component <file.json\|-> [--board <board>] [--user]` | Makes a part that no library has, with a picture |
| `veins show <board> [--view board\|schematic\|3d] [--out f.png]` | Draws a picture |
| `veins export <board> [--out dir]` | Factory files |
| `veins export <board> --step [--stl]` | 3D file of the board, to design a box |
| `veins manual <board> [--lang en\|pl]` | Assembly manual (HTML) |
| `veins drawing <board>` | The board with its sizes, to print at true size (HTML) |
| `veins note <board> <json>` | Adds your texts and `also_buy` things |
| `veins answer <board> [<id> <text>]` | Lists the notes that the person wrote in the window, or answers one |
| `veins parts buy <board> [--lang en\|pl]` | The shopping list |
| `veins probe`, `veins test` | [Check the copper](#check-the-copper) |
| `veins simulate <board> [--scenario file.json]` | [Try the circuit](#try-the-circuit-on-the-computer) |
| `veins open [board or directory]` | Starts the window |
| `veins find <words> [--json]` | Searches parts on the web |
| `veins parts find "need" ...` | Finds the best parts for each need, with pin names |
| `veins parts pins <name> ...` | Shows the pins of parts |
| `veins parts [list\|fetch <name>] [--json]` | KiCad libraries of parts |
| `veins mcp` | MCP server |
| `veins help [command]`, `veins version` | Help and version |

Exit code: 0 done, 1 errors or refused, 2 wrong use or unreadable file.

## Known limits

| Limit | What you can do |
|---|---|
| The checks do not find a voltage regulator with IN and OUT swapped. | Compare the regulator pins with its data sheet. |
| A board with no findings can still be wrong. The checks know a list of parts only. | Read the data sheets. Ask a person who knows electronics. |
| A very full board can end with an open connection. The program names it. | Move a part, or make the board larger. Then route again. You can also use `veins try` or **Optimize more**. |
| Narrow pads (fine pitch chips) are hard. A track can stay missing or break a rule. | Run `veins check`. Select a part with legs if you can. |
| Some parts have no height. This changes only the 3D picture. | Read the height in the data sheet before you select a case. |
| USB-C is always a flat part (SMD). | Solder it with care, or ask the factory to solder it. |
| Veins makes no program for a chip. | Write the program with other tools. |
| No real order proved the factory files yet. Six example boards were checked with other programs (gerbv and the rule check of KiCad 9): outline, copper, mask, print, paste and holes agree, with no errors. | Order a small quantity first. |
| Two copper layers only. | Make the board larger if the tracks do not fit. |
| More than 120 parts: **Connect pins** stops after a fixed quantity of work, so pins can stay open. With a ground plane or many flat (SMD) parts it has no limit (not measured). | Give the parts more room. Stop a run that is too long. |
| There is no simulation. Veins does not calculate what the circuit does. | Test the circuit on a breadboard, or ask a person who knows electronics. |
| The currents of parts are the lowest value found at one to four makers, in data sheets and shop pages. A cheap copy can take less. For the slide switch and the barrel jack no data sheet was read: Veins takes a careful low limit (see `pkg/mcp/needs_honest.blood`). The voltages are not compared. | For a load above 1 A, read the data sheet of the part yourself. |
| The program does not check safety distances. | Do not use it for mains voltage. |
| The window has tests without a mouse only. On Linux, a build from the source was used on GNOME only; the window of the download was tested only under a virtual display. | If the window fails on Linux, use the commands. |
| Linux was tested on Ubuntu only. Windows was not tested. | Use macOS on Apple silicon or Ubuntu. |

Parts from the KiCad libraries have the licence CC-BY-SA 4.0 with the KiCad library exception.

## More

- [Reference](docs/reference.md): commands, board file, MCP tools, window.
- [Developer notes](docs/developer.md): tests, packages, the one-layer router and its live view.
- [Contributing](CONTRIBUTING.md) and the [workflow](docs/workflow.md).

## License

MIT, see [LICENSE](LICENSE). Parts from the KiCad libraries keep their own licence, see [NOTICE.md](NOTICE.md).
