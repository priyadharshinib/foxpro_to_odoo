# Fox to Odoo

Reads FoxPro `.DBF` files and creates Odoo 19 import files for sales invoices and vendor bills.
You can review and edit the lines on a screen, filter by day, month or date range, and download Excel or PDF.

| File | Purpose |
|---|---|
| `fox2odoo.py` | Reads the data and builds the Odoo files. Also the daily command-line run. |
| `app.py` | The browser screen. |
| `test_fox2odoo.py` | Tests (`pytest`). |
| `START HERE.bat` / `run_daily.bat` | Windows one-click start and the daily run. |

Your `.DBF` data, settings and exports are never committed to Git (see `.gitignore`).

## Windows (easiest)
1. Unzip the folder (right-click > Extract All).
2. Double-click **START HERE.bat**. If Windows shows a blue "protected your PC" box, click **More info** > **Run anyway**.
3. The first time, it installs Python and everything else by itself (a few minutes, internet needed). Then a window asks you to choose the folder with the `.DBF` files.
4. The app opens in your browser. Next time, just double-click **START HERE.bat** again. Close the black window to stop the app.
5. To change the data folder later, use the left sidebar in the app and click **Save settings**.
6. Optional daily export, run in Command Prompt (change the path):

        schtasks /create /tn Fox2Odoo /sc daily /st 20:00 /tr "D:\fox2odoo\run_daily.bat"

   Files are written to the `exports` folder.

## Install on Ubuntu / Linux
    sudo apt install -y python3 python3-venv
    python3 -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    streamlit run app.py

Daily run: `crontab -e` and add `0 20 * * * cd /path/to/fox2odoo && venv/bin/python fox2odoo.py`

## Run the tests
    pytest

## Import into Odoo (try 2 or 3 invoices first)
1. Contacts > import the partners file. Products > import the products file. Remove names that already exist in Odoo.
2. Invoicing > Customers > Invoices > Import records (sales file).
3. Invoicing > Vendors > Bills > Import records (bills file).
4. Compare totals with the old software, then press **Mark as uploaded**.

Importing the same invoice twice can add duplicate lines. Tax names in the sidebar must match Odoo exactly.
