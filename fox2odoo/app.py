"""Browser screen: pick a period, review and edit invoice lines, download Odoo files. Run: streamlit run app.py"""
from datetime import date, timedelta
import inspect
import streamlit as st
import fox2odoo as fx

# Old Streamlit versions use use_container_width, new ones use width="stretch"
WIDE = {"use_container_width": True} if "use_container_width" in inspect.signature(st.data_editor).parameters else {"width": "stretch"}

st.set_page_config("Fox to Odoo", "🧾", layout="wide")
st.markdown("""<style>
h1{color:#714B67} [data-testid="stMetric"]{border-left:4px solid #017E84;padding-left:12px}
</style>""", unsafe_allow_html=True)
st.title("Fox to Odoo")

def sidebar():
    """Draw the sidebar form (data folder, file names, Odoo tax names), save it on request and return the settings."""
    cfg = fx.load_config()
    with st.sidebar.form("settings"):
        st.subheader("Data folder")
        cfg["folder"] = st.text_input("Folder path", cfg["folder"]).strip().strip('"')
        files = st.text_input("Transaction files", ", ".join(cfg["files"]))
        cfg["files"] = [f.strip() for f in files.split(",") if f.strip()]
        for key, label in [("sale_tax", "Sales GST"), ("sale_igst", "Sales IGST"),
                           ("buy_tax", "Purchase GST"), ("buy_igst", "Purchase IGST")]:
            cfg[key] = st.text_input(f"{label} tax name in Odoo", cfg[key])
        if st.form_submit_button("Save settings"):
            fx.save_config(cfg)
    return cfg

def period():
    """Draw the Day / Month / Date range filter and return (start_date, end_date)."""
    mode = st.radio("Period", ["Day", "Month", "Date range"], horizontal=True)
    today = date.today()
    if mode == "Day":
        d = st.date_input("Date", today, format="DD/MM/YYYY")
        return d, d
    if mode == "Month":
        a, b = st.columns(2)
        year = a.number_input("Year", 2000, 2100, today.year)
        month = b.selectbox("Month", range(1, 13), today.month - 1)
        nxt = date(year + month // 12, month % 12 + 1, 1)
        return date(year, month, 1), nxt - timedelta(1)
    r = st.date_input("From and to", (today - timedelta(7), today), format="DD/MM/YYYY")
    return r[0], r[-1]

def tab_view(df, kind, stamp):
    """For one tab ("Sale" or "Purchase"): show totals, an editable grid and the download / mark-uploaded buttons. Downloads use the edited values."""
    part = df[df["type"] == kind].reset_index(drop=True)
    if part.empty:
        st.info("No entries for this period. Pick another date.")
        return
    box = st.container()
    edited = st.data_editor(part, key=f"{kind}{stamp}", hide_index=True, num_rows="dynamic",
                            disabled=["type", "id"], **WIDE,
                            column_order=[*fx.HEAD[1:], *fx.LINE, "gstin", "hsn", "id"])
    edited = edited.dropna(subset=["id", "partner_id"])
    a, b, c = box.columns(3)
    a.metric("Invoices", edited["id"].nunique())
    b.metric("Lines", len(edited))
    c.metric("Untaxed total", f"₹{(edited[fx.LINE[2]] * edited[fx.LINE[3]]).sum():,.2f}")
    name = "sales_invoices" if kind == "Sale" else "vendor_bills"
    cols = st.columns(5)
    cols[0].download_button("Odoo Excel", fx.excel(fx.odoo_table(edited, kind)), f"{name}_{stamp}.xlsx", key=f"xl{kind}")
    cols[1].download_button("PDF", fx.pdf(edited, name), f"{name}_{stamp}.pdf", key=f"pdf{kind}")
    cols[2].download_button("Partners", fx.excel(fx.partners(edited)), f"partners_{stamp}.xlsx", key=f"par{kind}")
    cols[3].download_button("Products", fx.excel(fx.products(edited)), f"products_{stamp}.xlsx", key=f"pro{kind}")
    if cols[4].button("Mark as uploaded", key=f"done{kind}"):
        fx.mark_uploaded(edited["id"])
        st.rerun()

cfg = sidebar()
start, end = period()
show_done = st.checkbox("Show already uploaded")
try:
    data = fx.fetch(cfg, start, end)
except (OSError, ValueError) as e:
    st.error(f"{e}. Set the correct folder in the sidebar and save.")
    st.stop()
if not show_done:
    data = data[~data["id"].isin(fx.uploaded())]
for tab, kind in zip(st.tabs(["Sales invoices", "Vendor bills"]), ["Sale", "Purchase"]):
    with tab:
        tab_view(data, kind, f"{start}_{end}")
