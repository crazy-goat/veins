# Third-party notices

Veins is under the MIT License (see [LICENSE](LICENSE)). The parts below keep their own licences.

## KiCad libraries

- Source: the KiCad libraries, release 9.0.0, <https://gitlab.com/kicad/libraries>.
- Licence: CC-BY-SA 4.0 with the KiCad library exception, <https://kicad.org/libraries/license/>.
- In this repository: the part files in `examples/clock/parts/`. Veins converted them from KiCad footprints and symbols to the Veins format. Each file names its source in the `origin` field.
- At run time: `veins parts fetch` downloads libraries into your user directory. This repository does not include them.

The KiCad exception lets you use the parts in your own board designs without the CC-BY-SA conditions. If you share the part files as a library, the licence applies to them.

## Blood

Veins is written in [Blood](https://github.com/anomalyco/blood) (MIT). A binary of Veins contains parts of the Blood standard library and UI packages. See the `LICENSE` and `THIRD-PARTY-NOTICES.md` files of the Blood toolchain.

## Other

- `rules/` holds limits of PCB factories. The values come from their public web pages. Each file names its source.
- Data sheets are links only. The repository does not include data sheets.
- The router contains no code from other routers.
