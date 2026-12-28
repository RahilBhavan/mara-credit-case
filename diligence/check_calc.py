"""Round-trip copies through Calc. Remove all formula caches before conversion."""

import math
import subprocess
import sys
import tempfile
from pathlib import Path

import openpyxl as xl

source = Path(sys.argv[1]).resolve()
expected = xl.load_workbook(source, data_only=True)
original = xl.load_workbook(source)
variants = [
    (None, None, None, 3000000),
    ("Assumptions", "D18", 3940266, 2900000),
    ("Assumptions", "D18", 3940267, 3000000),
    ("Assumptions", "D22", 14, 2900000),
    ("Assumptions", "D33", 1000000, 1000000),
    ("Assumptions", "D18", 0, 0),
]
with tempfile.TemporaryDirectory(dir=Path.cwd().parent) as tmp:
    root = Path(tmp)
    out = root / "results"
    out.mkdir()
    files = []
    for i, (sheet, addr, value, _) in enumerate(variants):
        book = xl.load_workbook(source)
        if sheet:
            book[sheet][addr] = value
        files.append(root / f"case{i}.xlsx")
        book.save(files[-1])
    subprocess.run(
        [
            "soffice",
            "-env:UserInstallation=" + (root / "profile").as_uri(),
            "--headless",
            "--convert-to",
            "xlsx",
            "--outdir",
            out,
            *files,
        ],
        check=True,
        timeout=300,
    )
    errors = []
    total = 0
    for path, (sheet, addr, value, limit) in zip(files, variants):
        result = xl.load_workbook(out / path.name, data_only=True)
        if not sheet:
            for tab in original:
                for row in tab:
                    for cell in row:
                        if cell.data_type != "f":
                            continue
                        total += 1
                        a = expected[tab.title][cell.coordinate].value
                        b = result[tab.title][cell.coordinate].value
                        if a == b or (
                            isinstance(a, (int, float))
                            and isinstance(b, (int, float))
                            and math.isclose(a, b, abs_tol=1e-8, rel_tol=1e-12)
                        ):
                            continue
                        errors.append((tab.title, cell.coordinate, a, b))
        actual = [result["Summary"][k].value for k in ("D14", "D24")]
        print(path.name, addr, value, actual)
        if actual != [limit, 0]:
            errors.append((path.name, actual, limit))
    print("Formulas", total, "differences", len(errors), errors[:12])
    if errors or total != 319:
        raise SystemExit(1)
