"""Run: pytest"""
from datetime import date
import fox2odoo as fx

ROW = {"RE_IS": 2, "DATE": date(2026, 4, 1), "PCODE": "05001", "BILLNO": 7, "CNAME": "ABC",
       "INAME": "TYRE", "QTY": 2, "AMOUNT": 200.0, "CGSTP": 9, "SGSTP": 9}

def frame(*rows):
    """Build a table from sample rows."""
    import pandas as pd
    return pd.DataFrame(fx.to_lines(list(rows), {}, fx.DEFAULTS))

def test_sale_line():
    """Price and tax name are derived correctly."""
    x = frame(ROW).iloc[0]
    assert (x["type"], x[fx.LINE[3]], x[fx.LINE[4]]) == ("Sale", 100, "18% GST S")

def test_purchase_igst():
    """Purchases use the supplier bill number and IGST tax name."""
    x = frame({**ROW, "RE_IS": 1, "IGSTP": 18, "P_BILL": "INV9"}).iloc[0]
    assert (x["ref"], x[fx.LINE[4]]) == ("INV9", "18% IGST P")

def test_other_rows_skipped():
    """Rows that are not sale or purchase are ignored."""
    assert fx.to_lines([{**ROW, "RE_IS": 3}], {}, fx.DEFAULTS) == []

def test_header_only_on_first_line():
    """A two-line invoice has one header."""
    t = fx.odoo_table(frame(ROW, {**ROW, "INAME": "TUBE"}), "Sale")
    assert t["partner_id"].tolist() == ["ABC", ""]

def test_exports():
    """Excel and PDF files are produced."""
    df = frame(ROW)
    assert fx.excel(df)[:2] == b"PK" and fx.pdf(df, "t")[:4] == b"%PDF"

def test_uploaded(tmp_path, monkeypatch):
    """Marked IDs are remembered."""
    monkeypatch.setattr(fx, "DONE", tmp_path / "u.json")
    fx.mark_uploaded(["a"])
    assert fx.uploaded() == {"a"}
