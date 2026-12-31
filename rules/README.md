# Factory profiles

Limits for a standard 2-layer FR-4 board. All values are in mm. Data read on 2026-12-30.
The factory name links to the source page. Check the page before you order.

Use: `blood run verify.main -- <board.json> --factory rules/<name>-2layer.json`

| Factory | File | Track | Space | Drill via / pad | Max drill | Ring via | Ring pad | Hole to hole via / pad | Edge | Hole to copper | Board min | Board max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities) | [json](jlcpcb-2layer.json) | 0.1 | 0.1 | 0.15 (0.2) / 0.15 | 6.3 | 0.05 (0.075) | 0.18 (0.25) | 0.2 / 0.45 | 0.2 | 0.2 | 3 | 1020 x 600 |
| [PCBWay](https://www.pcbway.com/capabilities.html) | [json](pcbway-2layer.json) | 0.1 | 0.1 | 0.15 (0.2) / 0.15 (0.2) | 6 | 0.15 | 0.15 | - / - | 0.2 | - | 3 | 1200 x 600 |
| [ALLPCB](https://www.allpcb.com/advanced_pcb_manufacturing_capability.html) | [json](allpcb-2layer.json) | 0.076 | 0.076 | 0.15 (0.2) / 0.15 (0.2) | 6.5 | 0.15 | 0.18 (0.2) | - / - | - | - | 5 | 630 x 520 |
| [NextPCB](https://www.nextpcb.com/pcb-capabilities) | [json](nextpcb-2layer.json) | 0.076 | 0.076 | 0.2 / 0.2 | 6.5 | 0.089 | 0.089 | 0.203 (0.305) / 0.4 | 0.2 | 0.203 | 10 | 1500 x 600 |
| [Elecrow](https://www.elecrow.com/pcb-manufacturing.html) | [json](elecrow-2layer.json) | 0.152 (0.203) | 0.152 (0.203) | 0.25 (0.3) / 0.3 | - | 0.15 | 0.15 | 0.35 / 0.35 | 0.7 | - | 10 | 550 x 550 |
| [Seeed Fusion](https://support.seeed.cc/portal/en/kb/articles/fusion-pcb-specification) | [json](seeed-2layer.json) | 0.102 | 0.102 | 0.2 / 0.2 | 6.3 | 0.1 | 0.152 | 0.3 / 0.45 | 0.3 | 0.305 | 10 | 500 x 500 |
| [OSH Park](https://docs.oshpark.com/services/two-layer/) | [json](oshpark-2layer.json) | 0.152 | 0.152 | 0.254 / 0.254 | - | 0.127 | 0.127 | 0.127 / 0.127 | 0.381 | 0.127 | 6.35 | 558.8 x 406.4 |
| [Eurocircuits](https://www.eurocircuits.com/pcb-proto-service-default-values/) | [json](eurocircuits-2layer.json) | 0.15 | 0.15 | 0.25 / 0.25 | - | 0.175 | 0.175 | 0.25 / 0.25 | 0.25 | - | 20 | 580 x 425 |
| [AISLER](https://community.aisler.net/t/2-layer-simple-design-rules/3735) | [json](aisler-2layer.json) | 0.2 | 0.15 | 0.3 / 0.5 | 5.6 | 0.175 (0.2) | 0.3 | 0.3 / 0.3 | 0.3 | 0.25 | 10 | 500 x 500 |
| [Satland Prototype](https://www.prototypy.com/t/51,Plytki_PCB) | [json](satland-2layer.json) | 0.2 | 0.2 | 0.3 / 0.3 | 6.4 | 0.2 | 0.2 | - / - | 0.2 | - | - | 400 x 300 (panel) |

The JLCPCB file also checks plated pad hole to track (0.28) and via hole to track (0.2).

`-` = the source does not give the value, so the check does not use it. A value in brackets is the recommended value.
The `notes` field of each file says where a value comes from. Ready rule files of the factories are in `rule_files` (not imported).
The list is not a list of the largest factories by turnover. Those mostly make big series and do not sell to private persons.
