"""Static checks of paper/main.tex: references resolve, and tables match the stored records."""
import re
import runpy

from conftest import ROOT

PAPER = ROOT / "paper"
TEX = (PAPER / "main.tex").read_text(encoding="utf-8")
SOURCE = re.sub(r"(?<!\\)%.*", "", TEX)


def test_citations_and_bibliography_match():
    cited = {k.strip() for group in re.findall(r"\\cite\{([^}]*)\}", SOURCE) for k in group.split(",")}
    keys = re.findall(r"^@\w+\{([^,]+),", (PAPER / "refs.bib").read_text(encoding="utf-8"), re.M)
    assert len(keys) == len(set(keys))
    assert cited == set(keys)


def test_labels_environments_and_files():
    labels = re.findall(r"\\label\{([^}]*)\}", SOURCE)
    assert len(labels) == len(set(labels))
    assert set(re.findall(r"\\ref\{([^}]*)\}", SOURCE)) == set(labels)
    stack = []
    for kind, name in re.findall(r"\\(begin|end)\{([^}]*)\}", SOURCE):
        if kind == "begin":
            stack.append(name)
        else:
            assert stack.pop() == name
    assert not stack
    plain = re.sub(r"\\[{}]", "", SOURCE)
    assert plain.count("{") == plain.count("}")
    for name in re.findall(r"\\input\{([^}]*)\}", SOURCE):
        assert (PAPER / f"{name}.tex").is_file()
    for name in re.findall(r"\\includegraphics\[[^]]*\]\{([^}]*)\}", SOURCE):
        assert any((PAPER / "figures" / f"{name}{suffix}").is_file() for suffix in ("", ".pdf"))


def test_tables_match_records(tmp_path):
    module = runpy.run_path(str(ROOT / "tools" / "make_paper_tables.py"))
    module["write"].__globals__["OUT"] = tmp_path
    for name in ("clean", "fusion", "paired", "by_type", "holdouts", "payload", "variant"):
        module[name]()
        assert (tmp_path / f"{name}.tex").read_text(encoding="utf-8") == (PAPER / "tables" / f"{name}.tex").read_text(encoding="utf-8")
