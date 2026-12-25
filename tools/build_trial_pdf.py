"""Build a TRIAL PDF of the paper outside the repository. It is not a submission version (issue N2).

The paper folder is copied, every page of the copy is labelled as a trial build, and Tectonic compiles it
with the generic IEEEtran journal layout. No venue has been chosen, so no venue rule is checked.

    python tools/build_trial_pdf.py --tectonic PATH_TO_TECTONIC --out FOLDER_OUTSIDE_THE_REPOSITORY
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABEL = r"""\AddToHook{shipout/foreground}{\put(0.75in,-0.42in){\normalfont\footnotesize\bfseries TRIAL BUILD. Generic IEEE layout, no venue selected. Not for submission.}}
\begin{document}"""

parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("--tectonic", default="tectonic")
parser.add_argument("--out", required=True, type=Path)
arguments = parser.parse_args()
out = arguments.out.resolve()
if out == ROOT or ROOT in out.parents:
    sys.exit("Choose an output folder outside the repository.")
shutil.copytree(ROOT / "paper", out, dirs_exist_ok=True)
source = (out / "main.tex").read_text(encoding="utf-8")
(out / "TRIAL_BUILD.tex").write_text(source.replace(r"\begin{document}", LABEL, 1), encoding="utf-8")
subprocess.run([arguments.tectonic, "--keep-logs", "--keep-intermediates", "TRIAL_BUILD.tex"], cwd=out, check=True, capture_output=True)
log = (out / "TRIAL_BUILD.log").read_text(encoding="utf-8", errors="replace")
problems = [line for line in log.splitlines() if re.search(r"undefined|multiply defined|Overfull|^!", line) and "Font shape" not in line]
print("\n".join(["Trial PDF written. Undefined references, overfull boxes and errors:", *(problems or ["none"])]))
