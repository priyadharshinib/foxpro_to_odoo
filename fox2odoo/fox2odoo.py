"""FoxPro DBF -> Odoo 19 import files. Daily use: python fox2odoo.py"""
import argparse, io, json, re
from datetime import date, timedelta
from pathlib import Path
import pandas as pd
from dbfread import DBF

HERE = Path(__file__).parent
CONFIG, DONE = HERE / "config.json", HERE / "uploaded.json"
DEFAULTS = {"folder": "D:/FoxProData", "files": ["TYRETRAN.DBF", "SPARTRAN.DBF"],
            "sale_tax": "{rate}% GST S", "sale_igst": "{rate}% IGST S",
            "buy_tax": "{rate}% GST P", "buy_igst": "{rate}% IGST P"}
HEAD = ["id", "partner_id", "invoice_date", "date", "ref"]
LINE = ["invoice_line_ids/product_id", "invoice_line_ids/name", "invoice_line_ids/quantity",
        "invoice_line_ids/price_unit", "invoice_line_ids/tax_ids"]

def load_config():
    """Load saved settings (folder, file names, tax names) from config.json; any missing key falls back to DEFAULTS."""
    saved = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    return {**DEFAULTS, **saved}

def save_config(cfg):
    """Write the settings to config.json next to this script so the next run reuses them."""
    CONFIG.write_text(json.dumps(cfg, indent=2))

def read_dbf(folder, name):
    """Read one FoxPro table into a list of dict rows. The file name is matched in any letter case (needed on Linux); raises FileNotFoundError if absent."""
    for p in Path(folder).iterdir():
        if p.name.lower() == name.lower():
            return list(DBF(p, encoding="cp1252", char_decode_errors="replace",
                            ignore_missing_memofile=True))
    raise FileNotFoundError(f"{name} not found in {folder}")

def masters(folder):
    """Read customer (CUSTMS) and supplier (PARTYMS) tables into one dict {party code: record}, used for names and GSTIN."""
    out = {}
    for name in ("CUSTMS.DBF", "PARTYMS.DBF"):
        out.update({r["CODE"]: r for r in read_dbf(folder, name)})
    return out

def clean(text):
    """Turn any text into a safe Odoo external-ID part (letters, digits and underscores only)."""
    return re.sub(r"\W+", "_", str(text or "")).strip("_")

def to_lines(rows, parties, cfg):
    """Convert raw DBF rows to Odoo invoice lines. RE_IS 1 = purchase, 2 = sale. Price = AMOUNT / QTY; tax name is built from the GST/IGST rate. The "id" is stable, so the same bill always gets the same ID."""
    out = []
    for r in rows:
        if r.get("RE_IS") not in (1, 2) or not r.get("DATE"):
            continue
        sale, d, code = r["RE_IS"] == 2, r["DATE"], r.get("PCODE")
        party = parties.get(code, {})
        qty, amount = r.get("QTY") or 0, r.get("AMOUNT") or 0
        igst = r.get("IGSTP") or 0
        rate = igst or (r.get("CGSTP") or 0) + (r.get("SGSTP") or 0) or r.get("STPER") or 0
        tax = cfg[("sale_" if sale else "buy_") + ("igst" if igst else "tax")]
        name = (sale and r.get("CNAME")) or party.get("NAME") or str(code)
        inv = "" if sale else str(r.get("P_BILL") or "")
        source = "S" if "HSNCODE" in r else "T"
        ident = [("sale" if sale else "bill"), source, f"{d:%Y%m%d}", r.get("BILLNO"), code, inv]
        gstin = str(r.get("GSTIN") or party.get("E_MAIL") or "").strip().upper()
        out.append({
            "type": "Sale" if sale else "Purchase",
            "id": "fp_" + "_".join(clean(x) for x in ident if x not in ("", None)),
            "partner_id": name.strip(), "invoice_date": d, "date": d,
            "ref": f"{source}-{r.get('BILLNO')}" if sale else inv,
            LINE[0]: str(r.get("INAME") or "").strip(), LINE[1]: str(r.get("INAME") or "").strip(),
            LINE[2]: qty or 1, LINE[3]: round(amount / (qty or 1), 2),
            LINE[4]: tax.format(rate=f"{rate:g}") if rate else "",
            "gstin": gstin if len(gstin) == 15 else "",
            "hsn": str(r.get("HSNCODE") or r.get("HSN") or "").strip(),
        })
    return out

def fetch(cfg, start, end):
    """Read the configured tables, keep rows dated start..end and return one table of invoice lines sorted by date."""
    rows = [r for f in cfg["files"] for r in read_dbf(cfg["folder"], f)
            if r.get("DATE") and start <= r["DATE"] <= end]
    cols = ["type", *HEAD, *LINE, "gstin", "hsn"]
    df = pd.DataFrame(to_lines(rows, masters(cfg["folder"]), cfg), columns=cols)
    return df.sort_values(["invoice_date", "id"], ignore_index=True)

def odoo_table(df, kind):
    """Build the Odoo import layout for "Sale" or "Purchase": header fields appear only on the first line of each invoice, and extra lines leave them blank."""
    t = df[df["type"] == kind].sort_values("id", kind="stable").copy()
    t[HEAD] = t[HEAD].astype(object)
    t.loc[t["id"].duplicated(), HEAD] = ""
    return t[HEAD + LINE]

def partners(df):
    """List unique customers/vendors (name + GSTIN) to import into Odoo Contacts before the invoices."""
    t = df.drop_duplicates("partner_id")
    return pd.DataFrame({"name": t["partner_id"], "vat": t["gstin"]})

def products(df):
    """List unique products (name + HSN code) to import into Odoo before the invoices."""
    t = df.drop_duplicates(LINE[0])
    return pd.DataFrame({"name": t[LINE[0]], "l10n_in_hsn_code": t["hsn"]})

def excel(df):
    """Return the given table as .xlsx file bytes (for download buttons or saving)."""
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    return buf.getvalue()

def pdf(df, title):
    """Return a landscape PDF report of the lines with the untaxed total in the title (non-Latin characters become "?")."""
    from fpdf import FPDF
    safe = lambda v: str(v).encode("latin-1", "replace").decode("latin-1")
    doc = FPDF(orientation="L")
    doc.add_page()
    doc.set_font("Helvetica", "B", 13)
    total = (df[LINE[2]] * df[LINE[3]]).sum()
    doc.cell(0, 9, safe(f"{title} - untaxed total {total:,.2f}"), new_x="LMARGIN", new_y="NEXT")
    doc.set_font("Helvetica", size=7)
    with doc.table(col_widths=(18, 55, 22, 70, 12, 22, 24)) as table:
        table.row(["Date", "Partner", "Ref", "Product", "Qty", "Price", "Tax"])
        for x in df.to_dict("records"):
            table.row([safe(v) for v in (x["invoice_date"], x["partner_id"], x["ref"],
                       x[LINE[0]], x[LINE[2]], x[LINE[3]], x[LINE[4]])])
    return bytes(doc.output())

def uploaded():
    """Return the set of invoice IDs already marked as uploaded (read from uploaded.json)."""
    return set(json.loads(DONE.read_text())) if DONE.exists() else set()

def mark_uploaded(ids):
    """Add IDs to uploaded.json so they are hidden from later exports; prevents duplicate lines in Odoo."""
    DONE.write_text(json.dumps(sorted(uploaded() | set(ids))))

def main():
    """Command-line entry for Task Scheduler/cron: write partners, products, sales and bills Excel files for pending invoices of the last N days (--days, --out)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7, help="look back this many days")
    ap.add_argument("--out", default=str(HERE / "exports"))
    a = ap.parse_args()
    df = fetch(load_config(), date.today() - timedelta(a.days), date.today())
    df = df[~df["id"].isin(uploaded())]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, table in {"partners": partners(df), "products": products(df),
                        "sales_invoices": odoo_table(df, "Sale"),
                        "vendor_bills": odoo_table(df, "Purchase")}.items():
        (out / f"{date.today()}_{name}.xlsx").write_bytes(excel(table))
    print(f"{df['id'].nunique()} invoices written to {out}")

if __name__ == "__main__":
    main()
