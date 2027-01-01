---
name: veins-part
description: Use when no Veins library has a part and you must make its component file.
---
own part: from a data sheet or a measured part to a component file

First search. Make an own part only when the search finds nothing:
  veins parts find "need"
  veins parts pins NAME

Where to look in the data sheet (never from memory, never a likely value):
  pin table                 number, name, type of each pin
  package drawing, mm       pitch, row distance, body width, length, height
  recommended land pattern  hole and pad size (when given)
No data sheet: ask the person to measure pitch, rows, body and height with a
ruler, and to read the print on the part. Say what you still do not know.

Write down before the command: name, pitch, rows, body, height, each pin with
number, name and type, the link of the data sheet and its page.

One command in the shell, in the folder of the board (led.board.json). It
takes a file, or the text on stdin:

```sh
veins component - --board led.board.json <<'END'
{"name":"R-AX10","template":"axial",
 "params":{"pitch":10.16,"diameter":2.5,"length":6.5},
 "pins":[{"number":"1","name":"1","type":"passive"},{"number":"2","name":"2","type":"passive"}],
 "source":"measured by the person","confidence":"estimated"}
END
```

It writes parts/R-AX10.part.json (footprint, symbol, 3D body) and a picture
led.component.png: look at it. --user writes it for all projects (then
"from": "user:R-AX10"). --replace writes over an old one.
Templates: axial (pitch, diameter, length), radial (pitch, diameter, height),
dip (pins, row, pitch), header (rows, cols, pitch), terminal (pins, pitch, depth,
height), to92, to220, soic, chip, sot23, sot223, module (pins_per_row, pitch, row, body,
antenna, height).
"source": the link or "measured by the person".
"confidence": "datasheet" only when each number is from it, else "estimated".

Then put the part into the file: {"ref": "R9", "from": "file:parts/R-AX10.part.json", "value": "1k"}

How to check it:
1. Read the answer of the command: it names what is wrong. Look at the picture.
2. `veins check led.board.json`.
3. `veins show led.board.json --view 3d`: does it look like the part?
4. Compare pin 1, the pin order (seen from above) and each size with the
   drawing again.
5. Tell the person to lay the real part on a 1:1 print before the order, when
   the sizes are estimated.
