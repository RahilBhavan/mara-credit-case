"""Optional independent in-memory calculation check with aspose-cells-python 26.12.0."""

from math import isclose
from aspose.cells import Workbook
from audit_workbook import WORKBOOK, load_workbook

book = Workbook(str(WORKBOOK))
book.calculate_formula()
checks = 0
errors = []
for sheet, cells in load_workbook(WORKBOOK).items():
    for addr, cached in cells.items():
        if not cached.formula:
            continue
        actual = book.worksheets.get(sheet).cells.get(addr).value
        checks += 1
        if isinstance(actual, (float, int)) and cached.kind != "str":
            if isclose(float(cached.value), actual, abs_tol=1e-8, rel_tol=1e-12):
                continue
        elif str(actual) == cached.value:
            continue
        errors.append((sheet, addr, cached.value, actual))
print("Recalculated", checks, "formulas. Cache differences:", errors)
summary = book.worksheets.get("Summary").cells
conditions = book.worksheets.get("Conditions").cells
for addr in ("D11", "D14", "D16", "D24", "D25"):
    print("Summary", addr, summary.get(addr).value)
for row in range(14, 23):
    conditions.get("G" + str(row)).put_value("Verified")
    conditions.get("L" + str(row)).put_value(70000)
book.calculate_formula()
assert summary.get("D24").value == 0
from datetime import date

for row in range(14, 23):
    for col, value in zip(
        "NOPQ", ["SIM-DOC", "SIM-REVIEW", "SIM-USDC-BASE-01", "SIM-CUSTODY-01"]
    ):
        conditions.get(col + str(row)).put_value(value)
conditions.get("S17").put_value("SIM-PRICE")
serial = (date.fromisoformat(conditions.get("D12").value) - date(1899, 12, 30)).days
conditions.get("R17").put_value(serial - 1)
book.calculate_formula()
assert summary.get("D24").value == 0
conditions.get("R17").put_value(serial)
book.calculate_formula()
assert summary.get("D24").value == 3000000
for row in range(14, 23):
    for col, bad in (("G", ""), ("G", "Expired"), ("L", 1), ("L", ""), ("C", "")):
        cell = conditions.get(col + str(row))
        previous = cell.value
        cell.put_value(bad)
        book.calculate_formula()
        assert summary.get("D24").value == 0, (row, col, bad)
        cell.put_value(previous)
for row in range(25, 29):
    cell = book.worksheets.get("Assumptions").cells.get("D" + str(row))
    cell.put_value("No")
    book.calculate_formula()
    assert summary.get("D24").value == 0
    assert summary.get("D16").value == "BLOCKED PENDING CONDITIONS"
    cell.put_value("Yes")
print("Synthetic funding controls passed: 1 clear and 51 blocked")
assert not errors

a = book.worksheets.get("Assumptions").cells
sc = book.worksheets.get("Scenarios").cells
for cells, addr, value, expected in [
    (a, "D18", 0, 0),
    (a, "D10", 250000, 2800000),
    (a, "D33", 1000000, 1000000),
    (a, "D34", 0.25, 0),
    (a, "D18", 3940266, 2900000),
    (a, "D18", 3940267, 3000000),
    (a, "D22", 13, 3000000),
    (a, "D22", 14, 2900000),
    (sc, "I7", "Blocked", 0),
]:
    cell = cells.get(addr)
    previous = cell.value
    cell.put_value(value)
    book.calculate_formula()
    assert sc.get("P7").value == expected, (addr, value, sc.get("P7").value)
    assert sc.get("O7").value == ("Conditional" if expected else "Decline")
    if cells is a:
        assert summary.get("D14").value == expected
    cell.put_value(previous)
print("Nine synthetic workbook changes passed.")
