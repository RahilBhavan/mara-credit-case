"""Windows only. Run against an unchanged copy with Excel and pywin32 installed."""

import hashlib
import sys
from pathlib import Path


def check(path):
    import win32com.client as com

    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != "4c837a2b2e482a1c1bce2bf287128027fea692caf0de0e1964cee6d474b8515b"
    ):
        raise ValueError("Wrong workbook for this test")
    app = com.DispatchEx("Excel.Application")
    book = None
    try:
        app.AutomationSecurity = 3
        app.DisplayAlerts = False
        app.EnableEvents = False
        book = app.Workbooks.Open(str(path), UpdateLinks=0, ReadOnly=True)
        print("Microsoft Excel", app.Version, app.Build)
        summary = book.Worksheets("Summary")
        inputs = book.Worksheets("Assumptions")
        app.CalculateFullRebuild()
        for address, expected in [
            ("D11", 3046480),
            ("D14", 3000000),
            ("D24", 0),
            ("D25", 58100),
        ]:
            if summary.Range(address).Value2 != expected:
                raise ValueError(address)
        for address, value, expected in [
            ("D18", 3940266, 2900000),
            ("D18", 3940267, 3000000),
            ("D22", 14, 2900000),
            ("D33", 1000000, 1000000),
            ("D18", 0, 0),
        ]:
            cell = inputs.Range(address)
            original = cell.Formula
            cell.Value2 = value
            app.CalculateFullRebuild()
            actual = summary.Range("D14").Value2
            print(address, value, actual)
            if actual != expected or summary.Range("D24").Value2 != 0:
                raise ValueError(address)
            cell.Formula = original
        print("Native decision checks passed")
    finally:
        try:
            if book is not None:
                book.Close(SaveChanges=False)
        finally:
            app.Quit()


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
