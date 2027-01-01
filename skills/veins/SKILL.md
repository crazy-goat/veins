---
name: veins
description: Use when a person wants a printed circuit board (PCB) - parts, schematic, placement, tracks and factory files with Veins.
---

# Make a circuit board with Veins

Goal: the factory files of the person's board, and the person has seen the board.

Use the command line program `veins`. Run `veins help` first; when the person gave you a project ID or name, run `veins help <ID or name>` instead and follow it. When it says that there is no such project, make it with the `veins new ... --id ... --about ...` line of the answer. A `<board>` is a file (`name.board.json`) or the ID or name of a project (`veins check p-7k2m00`); `veins projects` lists them. Each answer starts with "name (id)": check that it is your project. The window that waits for a project shows the board alone.

## The usual way

1. List all parts that you need, then search once: `veins parts find "need 1" "need 2"`. The answer has the pins.
2. `veins new <name>` for a new project. The answer says its ID and the path of the board file.
3. Write the whole design as JSON into that path (`veins help json start`).
4. `veins check <name>`. Repair the file until it says OK.
5. `veins review`, `veins place`, `veins route`, (`veins finish` when content, optional), `veins test` (the program wrote the first tests; add one with `veins test <board> --add <id> <kind> <a> <b>`), `veins export`, `veins manual`.

## Example: a lamp

```sh
veins parts find "screw terminal 2 pins" "resistor 330" "red LED 5 mm"
veins new lamp
# Write this into the path that "veins new" said:
cat > "$HOME/Documents/Veins/lamp/lamp.board.json" <<'EOF'
{"name":"lamp",
 "parts":[{"ref":"J1","type":"Terminal-3.5-1x2","value":"5V"},{"ref":"R1","type":"R-7.62","value":"330"},{"ref":"D1","type":"LED-5mm","value":"red"}],
 "nets":[{"name":"+5V","pins":["J1.1","R1.1"],"track":"power"},{"name":"LED","pins":["R1.2","D1.A"]},{"name":"GND","pins":["D1.K","J1.2"],"track":"ground"}],"tests":[{"id":"no-short","kind":"open","a":"net +5V","b":"net GND","why":"a short overloads the supply","if_wrong":"look for solder between the pins of J1"}]}
EOF
veins check lamp
veins review lamp
veins place lamp
veins route lamp
veins finish lamp
veins export lamp
veins manual lamp
```

## One task, one short instruction

- Errors, warnings, open connections: `veins help repair` (skill veins-repair).
- A part that no library has: `veins help own-part` (skill veins-part).
- Change a project of an earlier session: `veins help change` (skill veins-change).

## Rules

- Do not write a board size: leave it out and the program makes a small good board. Write `width` and `height` only when the person named a size or a box.
- Never invent a part type or a footprint. Use `veins parts find`; for a missing part read `veins help json parts`.
- While you design, give each part `"why"`: what it does here, in words for a beginner. `veins parts buy <name>` is the shopping list.
- Each answer says what is next. Do it until the factory files are made. Do not wait for approval: no command needs it.
- Ask the person only what they alone can know: their parts, power supply, box. Ask one question, then stop.
- At the end say where the factory files are and what you could not check.
- `veins open <name>` shows the work in a window, when no window is open.

## MCP, for an agent that cannot run commands

`veins mcp` is the server (`claude mcp add veins -- veins mcp`). Its tools do the same; `file` takes a path, ID or name; `help` with topic `projects` lists them. Call `help` with a `topic`.

A zone or text that belongs to a part (antenna area of a radio module): give it `"of": "U1"` and positions from the origin of that part; it then moves and turns with the part.
