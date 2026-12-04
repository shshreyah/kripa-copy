# Kripa Group IMS

Django inventory management for a stationery and exercise book factory. The public homepage is at `/` and the IMS is at `/dashboard/`.

## Update a working Batch 4 project

Stop the running development server. Copy the update into the project folder containing `manage.py` and `db.sqlite3`, merge folders, and replace the matching source files. In PowerShell from the project folder, run:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

Open <http://127.0.0.1:8000/> and use the existing IMS account. Migration `0003_materialreceipt` adds the stock receipt table. Keep the locally generated `0001_initial.py` in `factory/migrations/`.

For a new database, assemble and migrate Batches 1–4 first, then apply this update. Batch 2 explains how to generate the initial migration.

## Using the IMS

1. Add suppliers and customers, then set up raw materials and finished goods. Enter opening quantities when creating stock items.
2. Use **Stock receipts** to record materials that arrive from suppliers. A posted receipt increases raw stock in the item's stock unit.
3. Use **Production** to deduct raw materials and add finished stock. A dozen is 12 pieces.
4. Use **Sales** to deduct finished stock and open the invoice. Prices are in NPR. Use **Print invoice** and the browser's PDF option for invoices with Nepali text. **Download PDF** is available for invoices supported by the built-in PDF font.
5. Use **Reports** to review receipts, production, and sales for a date range. The inventory value on the dashboard uses the unit cost set on each stock item.

An admin can create staff accounts at `/admin/`. Add each worker to the **Factory Staff** group. Workers can view inventory and post production. The development server uses SQLite locally.
