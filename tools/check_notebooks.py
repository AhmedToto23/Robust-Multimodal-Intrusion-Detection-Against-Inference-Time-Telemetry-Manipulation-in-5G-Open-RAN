"""Check that every notebook can start in the current environment (issue R3).

For each notebook: every code cell must be valid Python, nbconvert must be able to export it, and every
import statement must run in a fresh Jupyter kernel. No other notebook code is executed, so this
does not train, manipulate data or write results, and it does not show that a notebook runs to the end.

    python tools/check_notebooks.py            # writes docs/evidence/notebook_start_check.csv
    python tools/check_notebooks.py --check    # writes nothing; exit 1 on a failure
"""
from __future__ import annotations

import argparse
import ast
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import nbformat
import pandas as pd
from IPython.core.inputtransformer2 import TransformerManager
from nbclient import NotebookClient
from nbconvert import PythonExporter

ROOT = Path(__file__).resolve().parents[1]


def imports_of(tree: ast.AST) -> list[str]:
    return [ast.unparse(node) for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]


def check(path: Path) -> dict:
    name = path.relative_to(ROOT).as_posix()
    result = {"notebook": name, "code_cells": 0, "imports": 0, "starts": False, "problem": ""}
    try:
        notebook = nbformat.read(path, as_version=4)
        PythonExporter().from_notebook_node(notebook)
        cells = [c.source for c in notebook.cells if c.cell_type == "code"]
        result["code_cells"] = len(cells)
        statements = list(dict.fromkeys(s for c in cells for s in imports_of(ast.parse(TransformerManager().transform_cell(c)))))
        result["imports"] = len(statements)
        # The notebooks add the folders of their own helper modules to sys.path; do the same here.
        folders = sorted({str(p.parent) for p in ROOT.rglob("*.py") if any(p.stem in s for s in statements)})
        source = f"import sys\nsys.path[:0] = {folders!r}\nimport matplotlib\nmatplotlib.use('agg')\n" + "\n".join(statements)
        NotebookClient(nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(source)]), timeout=180, kernel_name="python3").execute()
        result["starts"] = True
    except Exception as error:  # every failure is reported, not raised
        result["problem"] = str(error).strip().splitlines()[-1][:200]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="do not write the file; only set the exit code")
    arguments = parser.parse_args()
    notebooks = sorted(p for p in ROOT.rglob("*.ipynb") if ".ipynb_checkpoints" not in p.parts)
    with ThreadPoolExecutor(4) as pool:
        table = pd.DataFrame(pool.map(check, notebooks))
    if not arguments.check:
        table.to_csv(ROOT / "docs" / "evidence" / "notebook_start_check.csv", index=False, lineterminator="\n")
    print(table.to_string(index=False))
    print(f"{int(table.starts.sum())}/{len(table)} notebooks start")
    sys.exit(int(not table.starts.all()))
