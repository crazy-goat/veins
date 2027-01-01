---
name: veins-change
description: Use when a finished or started Veins project must change, for example in a new session with only its ID.
---
change: change a finished project

Read the state first. Do not write anything before this:
  veins projects                      the ID, name, folder of each project
  veins review p-7k2m                 the circuit in words
  veins check p-7k2m                  errors, warnings and the next step
  veins show p-7k2m --view board --out before.png
The answer of each starts with "name (id)" and says the path of the board file.
Check that it is the project that the person means.

Then change only what the person asked for:
- Edit the board file. Keep all other lines, also "overrides".
- A part with x, y, or with "by_hand" in "overrides", was placed by someone.
  Do not move it, unless the person asks.
- Do not rewrite the file from a script or from memory. Do not rename refs.
- A new part gets no x, y: the program finds its place.

Then:
  veins check p-7k2m                  repair until 0 errors (veins help repair)
  veins place p-7k2m                  places only what has no place
  veins route p-7k2m                  keeps each track that still fits
  veins finish p-7k2m                 again at the end, when content (optional)
Do not use `veins place p-7k2m --all` or `veins route p-7k2m --full`, unless the
person wants a new board. When the route says open connections, move only the
new part, or ask.

Tracks that the person wants to keep exactly as they are (a mains track, a
track laid with care): lock them before the change.
  veins lock p-7k2m MAINS_L          a net; or two pins: veins lock p-7k2m J1.1 F1.1
  veins unlock p-7k2m MAINS_L
No command moves a locked track, and a part under it stays. To lay an own path,
write it in the board file, then route:
  "locked": [{"net": "MAINS_L", "side": "front", "width": 1.5, "points": [[10, 8], [30, 8]]}]

Show what changed:
  veins show p-7k2m --view board --out after.png
Say in plain words: what changed in the circuit, which parts moved, what you did
not check. Then make the factory files again; the old ones are wrong now.
A project without tests needs `veins test p-7k2m --first` before:
  veins export p-7k2m
  veins manual p-7k2m
