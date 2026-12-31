# The component file

One part is one JSON file, `<name>.part.json`. Units are millimetres. The
anchor is the origin (pin 1 for most parts). y goes down. Default values are
left out.

```jsonc
{
  "name": "R_Axial_7.62",                 // the type name on the board
  "description": "Resistor, axial",
  "keywords": "R res",                    // part_search finds by these words
  "datasheet": "https://example.org/r.pdf",
  "params": {"Power": "0.25 W"},          // optional values with units
  "pads": [
    // drill: left out for a surface mount pad. shape: left out for round.
    {"number": "1", "x": 0, "y": 0, "w": 1.6, "h": 1.6, "drill": 0.8},
    {"number": "2", "x": 7.62, "y": 0, "w": 1.6, "h": 1.6, "drill": 0.8}
  ],
  "pins": [
    // one for each pad number. type: left out for passive.
    {"number": "1", "name": "1"},
    {"number": "2", "name": "2"}
  ],
  "body": [0.66, -1.25, 6.96, 1.25],      // x0, y0, x1, y1
  "height": 2.5,
  "height_estimated": true,               // a guess, not from a data sheet
  "model": [                              // the 3D body: boxes and cylinders
    {"shape": "cylinder", "x": 3.81, "y": 0, "z": 1.25, "size": [2.5, 6.3], "rotation": 90, "rotation_x": 90, "colour": "#c8a165"}
  ],
  "origin": {"source": "own"}             // where the element comes from
}
```

Other fields: `holes` (holes without copper), `antenna` (a box without copper),
`under` (free height under the part), `polarity` (`diode`, `led` or
`capacitor`, for the symbol), `stl`, `source` and `confidence` (`datasheet` or
`estimated`, for own parts), `lcsc`, `params_source`.

## Fetched collection

`veins-mcp fetch all` gets all KiCad libraries. The import makes one file for
each library in `collection/` of the library directory (one component on each
line) and `index.tsv` for the search. It removes the unpacked sources. When
several footprints fit a symbol, `footprints` lists them and the first one is
used.

## Licence of KiCad parts

The libraries of KiCad are CC-BY-SA 4.0 with an exception: a board design that
uses them, and its generated files, are free of the licence. A converted
collection that you give to others stays CC-BY-SA 4.0. Each converted file
keeps this record in `origin`. The repository contains no KiCad element.
