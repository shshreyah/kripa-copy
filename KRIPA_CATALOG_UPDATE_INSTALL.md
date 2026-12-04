# Kripa Group catalog and IMS update

Use this ZIP with your existing `kripa-group-ims` Django project and SQLite database.

1. Stop the VS Code server with **Ctrl+C** and make a backup copy of `db.sqlite3`.
2. Extract the ZIP. Copy its contents into the same folder as `manage.py`. Merge the folders and replace the earlier Kripa update files when asked. If you made local edits, merge those edits before replacing the files.
3. Check `config/settings.py`. Both `"website.apps.WebsiteConfig",` and `"shop",` should appear once inside `INSTALLED_APPS`. Keep these authentication settings.

   ```python
   LOGIN_URL = "ims:login"
   LOGIN_REDIRECT_URL = "ims:dashboard"
   LOGOUT_REDIRECT_URL = "website:home"
   ```

4. Run in the VS Code PowerShell terminal.

   ```powershell
   .\.venv\Scripts\python.exe manage.py check
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py load_kripa_examples
   .\.venv\Scripts\python.exe manage.py runserver
   ```

5. Open [the public website](http://127.0.0.1:8000/) and [the IMS](http://127.0.0.1:8000/ims/login/). Press **Ctrl+F5** to refresh the styling if the old page is cached.

## Demo records

The load command is for a local demonstration. It adds twelve sample stationery items with illustrations, plus three raw materials, suppliers, customers, stock receipts, production batches, sales with invoice references, quote inquiries, and website orders. Reports use these recorded example transactions. The demo catalog also includes linked product stock entries for all twelve items. The command can be run again without duplicating its records. Existing records are kept. Run it with an existing active IMS superuser. To load only the sample catalog and its linked product stock, run `load_kripa_examples --catalog-only`.

The first full run prints the demo buyer password in the terminal. Use it to sign into [My Orders](http://127.0.0.1:8000/shop/orders/) as `buyer@kripa-demo.example`. That account has three example orders. The cart displays products you can add directly. Shopping carts are personal and start empty.

## Manage products and orders

- **Inventory** contains two tabs, **Raw Materials** and **Product Stock**. Inventory counts, production, and sales use their respective stock records under the same menu.
- **Sales & Invoices** opens the sales register. Select an invoice number to see the invoice or print it.
- **Website Orders** contains checkout orders and delivery status. **Wholesale inquiries** remains available for quote requests.
- The public footer links to **Staff IMS Login**. From the IMS sign-in screen choose **Admin sign-in**, or open **Admin workspace** from the signed-in IMS profile menu.
- To add an item in both public catalogs, open **Admin → Website → Public products → Add public product**. Enter the name, category, description, and **Retail price per pack**, add an optional HTTPS photo URL, and keep **Published** checked. Saving the product creates its Shop listing. Existing pack information and availability can still be managed under **Shop → Listings**. Unpublished items are hidden from both pages.
- The supplied product prices are editable examples in NPR. The product illustrations are original. The website header uses the logo cropped from the supplied Kripa letterhead.
- The site uses the supplied email and phone number and embeds a Google Maps area search for Majheripatan, Pokhara. A factory-specific map pin can replace that search later through `KRIPA_WEBSITE_CONTACT`.
