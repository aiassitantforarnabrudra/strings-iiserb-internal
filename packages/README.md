# Mathematica packages

The group's own Mathematica packages. Each one appears on the **Mathematica** tab of the internal website, with download links, how to load it, and the list of its functions.

## Guidelines for adding a package

1. **Tests:** include a test file that runs cleanly in a fresh kernel.
2. **Documentation:** a LaTeX file, with its PDF: what the package does, how to load it, worked examples. Give every function a `::usage` message.
3. **Header:** title, authors (alphabetical by surname), version and Mathematica version at the top of the `.wl` file.
4. **Dependencies:** list any other packages it needs.
5. **Changes:** raise the version number and note what changed with each update.
6. **Keep it clean:** no unpublished data, large output files or personal paths.

A suggested layout: `PointlessQFT/` with `PointlessQFT.wl`, `PointlessQFT-doc.tex`, `PointlessQFT-doc.pdf` and a `Tests/` folder. The website shows the PDF as the package's **Documentation** button.

## Adding a package

Use **＋ Add a package** on the website (or GitHub's *Add file → Upload files* in this folder), and either:

- drop a single file, e.g. `QFTTools.wl`, or
- drag a whole folder, e.g. `QFTTools/` with `QFTTools.wl`, example notebooks and a `README.md`.

To update a package, upload the new version with the same file name. GitHub keeps every old version.

## What the website reads

Put the standard header at the top of the package file. Every field is optional:

```mathematica
(* :Title: QFTTools *)
(* :Authors: Chiranjeeb Mahato, Arnab Rudra *)
(* :Summary: Feynman rules and tree-level amplitudes for gauge-Higgs theories. *)
(* :Package Version: 0.3 *)
(* :Mathematica Version: 14.0 *)

BeginPackage["QFTTools`"]

Amplitude::usage = "Amplitude[process] gives the tree-level amplitude for process.";
SimplifyCC::usage = "SimplifyCC[expr] simplifies the coupling constants in expr.";
```

- **Authors** must be full names as on the Members page, alphabetical by surname, so the package also shows on each person's card.
- Every `::usage` message becomes a line in the package's function list.
- With no header, the file or folder name is used, and the first paragraph of the folder's `README.md` as the summary.

Files and folders starting with `_` or `.` are ignored.
