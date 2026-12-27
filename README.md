# Bartec GUB / GUBW parametric enclosures for FreeCAD 26.3

`bartec_gub.py` builds a FreeCAD assembly of the flameproof junction and pull boxes of the
Bartec datasheet 413607 (GUB00 to GUB5, GUBW1 to GUBW4), with or without a window.

## Preview
<img width="1500" height="800" alt="preview" src="https://github.com/user-attachments/assets/a757dfc4-69a6-4150-8043-b59a212b0eac" />

## Concept

The script is a **generator**, not a plug-in. It writes a document made only of native FreeCAD
objects (Part, Spreadsheet, Assembly) whose dimensions are expressions. Once generated, changing
the model needs no Python code.

| Object | Role |
|---|---|
| `Configuration` | Drop-down lists: `Reference`, `Window`, `Wall`, `Color` |
| `Models` | Parametric table of the 11 references; row 3 mirrors the selected one |
| `Parameters` | Global values that the datasheet does not give |
| `Calc` | Derived dimensions (thread, dome, cavity, plate) |
| `Report` | Live mass budget against the datasheet, engaged threads |
| `Construction` | Hidden primitives and booleans |
| `Assembly` | Body, cover, mounting plate, glass, retaining ring, joints |

The body and the cover are two separate parts. The cover screws into the neck of the body with a
modelled ISO metric thread (3 mm pitch by default). The material is cast aluminium (2.70 g/cm3).

### Wall thickness

The datasheet gives no wall thickness. The walls are uniform, and for each reference the generator
searches the thickness that makes the model weigh what the datasheet says. The result is stored in
the `Wall t` column of `Models`, where it can be overwritten.

## Requirements

* FreeCAD 26.3 (the version used for testing), which includes the Assembly workbench.
* No additional Python package.

## Usage

### Open the generated document

1. Open `Bartec_GUB.FCStd`.
2. Select `Configuration` and pick the values in the property editor.
3. The model recomputes. Large sizes with their threads take a few seconds.

### Generate from the graphical interface

1. `Macro > Macros...`, point to the folder holding `bartec_gub.py`, then `Execute`.
2. The document is built (GUB03 by default), calibrated and saved in the `BartecGUB` folder of the
   FreeCAD user data directory.

### Colours

| `Color` | Name | Screen value |
|---|---|---|
| `RAL 2004` (default) | Pure orange | `#E25303` |
| `RAL 7047` | Telegrey 4 | `#D0D0D0` |
| `RAL 5012` | Light blue | `#0089B6` |

The screen values are approximations; use a physical RAL chart for paint matching.

Changing `Configuration.Color` updates the model immediately, with no macro. FreeCAD expressions
cannot drive a colour, so the body, cover and ring each have one pre-coloured link per shade
(`Body_paint`, `Cover_paint`, `Ring_paint`), and an expression shows only the selected one.

A manual `File > Export` of the assembly may include the hidden links. Use `--step`, which exports
only the fitted parts, or disable the export of invisible objects in the STEP export options.

### Command line

`freecadcmd` keeps command-line options for itself, so they are passed in `BARTEC_ARGS`.

```sh
BARTEC_ARGS="--ref GUBW1 --color 5012 --step --out ./out" freecadcmd bartec_gub.py
```

```bat
set BARTEC_ARGS=--ref GUBW1 --color 5012 --step --out out
freecadcmd bartec_gub.py
```

| Option | Meaning |
|---|---|
| `--ref REF` | Model (default `GUB03`) |
| `--window auto\|yes\|no` | Window option; `auto` follows the catalogue |
| `--color 2004\|7047\|5012` | Paint colour |
| `--pitch MM` | Thread pitch |
| `--param name=value` | Any value of `Parameters`, repeatable (`g_` prefix optional) |
| `--lang en\|fr` | Language of the document and messages |
| `--all` | One file per reference, with and without window (22 files) |
| `--step` | Also export STEP |
| `--no-calibration` | Skip the mass calibration (10 mm walls) |
| `--out DIR` | Output folder |

Files produced by `freecadcmd` carry no colours or visibility settings, because those belong to the
graphical interface. Open such a file, run the macro once to style it, then save.

### Language

The document labels and messages exist in English and French. They follow the FreeCAD interface
language, unless `--lang` or the `LANG` constant at the top of the script says otherwise. The
language is fixed at generation time. Internal object names stay in English, and the source code
comments are bilingual.

## Changing dimensions

* **One model:** overwrite a blue cell in `Models` (wall, ribs, lugs, glass, edge radius, dome sag).
* **All models:** edit `Parameters`.
* **Front face edges:** the body front is filleted. Set `g_k_front` (radius / wall, default 1.2) or
  the `Front radius` column. The radius is kept below the vertical corner radius.

## Design assumptions

* Values estimated from the pictures and drawings: cover dome and edge radius, ribs, lug shape,
  corner and front edge radii, glass and ring, plate standoffs, window diameter of the GUB models.
* GUBW1: the datasheet table gives E=170 and F=225, while view F shows E larger than F, as on GUB1.
  The model uses E=225, F=170. Set `g_fix_gubw1` to 0 for the printed values.
* With uniform walls, the cavity is (A - 2t) x (B - 2t), which leaves at least L x M free.
  `Wall = L x M cavity` forces the printed L x M instead, and the mass then differs.
* Adding or removing a window keeps the wall thickness of the reference.
* The thread nominal diameter is `floor(H - 2t)`.

## Limitations

* Cable entries, screws, earth terminal, markings and seals are not modelled.
* The assembly joint lets the cover slide and turn, without coupling the two to the pitch.
* This is a study model. It is **not** a certified flameproof (ATEX / IECEx) manufacturing
  definition.

## License

This project is licensed under the terms of the MIT License.
(c) 2026 SCTG Develomment - Ronan Le Meillat. See [LICENSE.md](LICENSE.md) for details.
