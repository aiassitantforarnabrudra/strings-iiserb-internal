# Mathematica packages

The group's own Mathematica packages. Each one appears on the **Mathematica** tab of the internal website, with download links, how to load it, and the list of its functions.

## Adding a package

Use **＋ Add a package** on the website (or GitHub's *Add file → Upload files* in this folder), and either:

- drop a single file, e.g. `QFTTools.wl`, or
- drag a whole folder, e.g. `QFTTools/` with `QFTTools.wl`, example notebooks and a `README.md`.

To update a package, upload the new version with the same file name. GitHub keeps every old version.

## What the website reads

Put the standard header at the top of the package file. Every field is optional:

```mathematica
(* :Title: QFTTools *)
(* :Author: Chiranjeeb Mahato *)
(* :Summary: Feynman rules and tree-level amplitudes for gauge-Higgs theories. *)
(* :Package Version: 0.3 *)
(* :Mathematica Version: 14.0 *)

BeginPackage["QFTTools`"]

Amplitude::usage = "Amplitude[process] gives the tree-level amplitude for process.";
SimplifyCC::usage = "SimplifyCC[expr] simplifies the coupling constants in expr.";
```

- **Author** must be the full name as on the Members page, so the package also shows on that person's card.
- Every `::usage` message becomes a line in the package's function list.
- With no header, the file or folder name is used, and the first paragraph of the folder's `README.md` as the summary.

Files and folders starting with `_` or `.` are ignored.
