# Kripa Group combined website and IMS update

This update goes on top of the existing Kripa public website and shop updates. It combines the separate website pages, IMS order tracking and the black-background IMS styling fix.

1. Stop the VS Code server with **Ctrl+C** and back up your existing `db.sqlite3`.
2. Extract this ZIP. Copy its **contents** into your existing `kripa-group-ims` folder next to `manage.py`. Merge the folders and replace the matching files from the previous Kripa updates. If you edited any matching file yourself, merge your edits into the new version before replacing it.
3. In `config/settings.py`, make sure both `"website.apps.WebsiteConfig",` and `"shop",` are inside `INSTALLED_APPS`. Add either entry only if it is missing.
4. From the VS Code terminal in `kripa-group-ims`, run these one at a time.

   ```powershell
   .\.venv\Scripts\python.exe manage.py check
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py runserver
   ```

5. Open the website and IMS dashboard. Press **Ctrl+F5** in the IMS to load the updated dark backgrounds and high-contrast text.

## Public pages

- Home at `/`
- Products at `/products/`
- Shop with Us at `/shop/`
- About Us at `/about/`
- Get a Quote at `/quote/`
- Contact at `/contact/`

The six links appear across the website, including checkout and customer order pages. Quote requests stay in the IMS **Wholesale inquiries** section. Add confirmed contact details via the existing `KRIPA_WEBSITE_CONTACT` setting.

## Website orders in the IMS

- Customers add packs to the cart, sign into their customer account, enter delivery details, review the order summary, and click **Place Order**. They receive a reference such as **KG-123** and can track it in **My Orders**.
- Sign into `/ims/login/` with an IMS account, then choose **Website Orders** in the sidebar. Search by order number, customer name, or phone. Open the order for the delivery details, pack quantities, prices, and any linked IMS SKU.
- Update the order through **Order placed → In process → Dispatched → Received**. Staff can cancel before dispatch. Mark **Received** once delivery is confirmed.
- After **Received**, the customer can submit one rating and optional comment in **My Orders**. Feedback appears on the matching IMS order.
- Superusers automatically have access. For other IMS staff, assign **Shop | order | Can view order** to read orders and **Can change order** to update status from the IMS. Customer accounts stay restricted to their own orders.
- Existing order references and line items are retained. The migration maps previous **Confirmed** orders to **In process** and **Completed** orders to **Received**.
- The shop records orders in the same SQLite database. The factory confirms payment and delivery charges directly with the customer. Record fulfilled sales in the existing IMS sales workflow to update stock and produce an invoice.
