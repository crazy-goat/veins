---
name: veins-repair
description: Use when veins check or veins route reports errors, warnings, hints or open connections.
---
repair: what each message of `veins check` and of the route means, and what to do

Loop: `veins check <board>`, repair the FIRST error, check again, until 0 errors.
A line is: file:line: level: message -> repair (rule). `--json` gives it as data.
An error stops the next step. A warning is yours to decide. A hint is advice.

NEVER do this to get 0 errors:
- delete a net, a pin of a net, or a part that the person wants;
- put a pin that must be connected into "nc";
- make a power track narrow, or accept a warning that you did not understand;
- move or delete a part that the person placed by hand, without asking.

File and parts
`syntax`, `file`: the JSON cannot be read. Repair the line that it names.
`unknown-field`: Veins drops this key on the next write. Fix its name or place.
`parts`: unknown type, two equal refs, no part chosen. `veins parts find "need"`.
`footprint`: compare the footprint with the data sheet of your part.
`value-odd`, `voltage-unknown`, `part-words`, `pin-names`: read the data sheet;
  write the right value. Do not guess.
`pin-order-unconfirmed`, `terminal-text-order`: confirm the pin order in the data
  sheet or with the person. Never from memory.
`module-size`: give "module" with the size of the person's module.
`buzzer_kind`: write "active" or "passive" in the value of the buzzer.
`capacitor_kind`: the value and the footprint are of two sorts: correct one.
`pins_by_hand`, `own_component`: compare the pins with the data sheet.
`notes_of_old_name`: the board file got a new name: give <old>.notes.json the
  new name too, then read the notes: `veins answer <board>`.
`manual_text_missing`: `veins note <board> '{"first_power": "..."}'`.

Schematic
`wiring`: a net names a pin that does not exist, or a pin is in two nets.
`open-pin`, `input-not-connected`, `input-undriven`, `floating`,
`transistor-pin-open`: connect the pin, or list it in "nc" if the data sheet
  says that it may stay open.
`all-nc`: the part does nothing: connect it or ask the person why it is there.
`no-supply`, `supply-no-source`, `ground-not-joined`, `ic-supply`,
`module-supply`: a supply connector must be in the supply net and in GND.
`supply-short`, `supply-connector-shorted`, `part-shorted`, `outputs-joined`,
`output-into-output`, `ground-pin-on-supply`, `supply-pin-on-ground`: two things
  are joined that must not be. Split the net.
`capacitor-reversed`, `diode-reversed`, `polarity-reversed`,
`protection-reversed`, `transistor-reversed`, `base-collector-swapped`: swap the
  two pins in the nets, by pin NAME.
`led-no-resistor`, `no-current-limit`, `led-current`, `base-no-resistor`: add a
  resistor in series, or change its value.
`capacitor-voltage`, `pin-overvoltage`, `high-voltage-on-signal`,
`divider-voltage`, `charge-current`: a part gets too much. Change its value.
`no-decoupling`, `ic-no-decoupling`: add 100n from the supply pin to GND.
`no-flyback-diode`: add a diode across the coil. `relay-on-gpio`: a transistor
  drives the coil. `relay-contact-on-logic`: keep contacts off the logic nets.
`gate-pull-to-supply`, `bus-no-pullup`, `usb-c-cc`: add the resistor that the
  message names.
`supply-from-module`, `near-net-names`, `clock-fixed`, `works-once`: check that
  it is what you want; tell the person when it limits the device.

A warning of the circuit that is right as it is: add to the file
  "accepted": [{"rule": "...", "at": "...", "reason": "why"}]

Placement and print
`placement`: parts overlap or leave the board. Remove x, y that you invented,
  `veins place <board>`; if a part has no place, make the board larger.
`width`: give the net "track": "power".
`printed-name` as an error: a part name does not fit on the board. Give the part
  more room, or make the board larger. As a warning or a hint it is optional.
`board-use`, `free-side`, `smaller-board`: optional.
`connector-inside`, `decoupling-far`, `drill-size`: give "edge" or "near".
`no_mounting_hole`: add M3 holes, or "mounting": "none". `not_checked`: nothing.
`no_tests`: `veins test <board> --first`, then write tests of what the board must do.
`tests-changed`: a person marked the tests as seen and some are looser or gone. Put the tests back, or tell the person why; only they set a new mark, in the window.
`text-owner`, `zone-owner`: the hint gives the line with "of".

Tracks and factory
`tracks`, `unfinished-run`, `tracks-outdated`, `width-changed`: `veins route <board>`. A hint
"finish not done" is no fault.
`missing-connection`, `clearance`, or "nets with missing connections" above 0:
  give room near the named pins (move a part, larger board), route again.
  `veins route <board> --full` lays all anew. Never drop the net.
`neck`: nothing to do. `neck-open`: give room at the pad.
`factory`, `factory-...`: give more room there, or choose a larger part.
