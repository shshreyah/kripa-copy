# Kripa Group shop and IMS readability update

Apply this update inside your existing `kripa-group-ims` folder, alongside `manage.py`, after installing the Kripa Group public website update.

1. Stop the VS Code development server with **Ctrl+C**.
2. Extract the ZIP. Copy the **contents** of the extracted folder into `kripa-group-ims`. Windows will merge the folders. On the standard version, replace these three files with the ZIP versions.
   - `config/urls.py` adds the shop route. If you added other routes yourself, copy in just `path("shop/", include("shop.urls")),` inside `urlpatterns`, above the `factory.urls` include.
   - `website/templates/website/home.html` adds Shop to the navigation and hero. If you customized the homepage, merge these links into your copy.
   - `static/factory/css/ims-dark.css` fixes the IMS workspace and table backgrounds, form contrast, and typography. For a custom copy, merge the final block marked “Match the existing dark foreground”.
3. Open `config/settings.py` and add `"shop",` inside `INSTALLED_APPS`, directly below `"website.apps.WebsiteConfig",`. Save the file.
4. Run in the VS Code terminal, from `kripa-group-ims`.

   ```powershell
   .\.venv\Scripts\python.exe manage.py check
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py runserver
   ```

5. Open [Shop](http://127.0.0.1:8000/shop/), [Admin](http://127.0.0.1:8000/admin/) or [Staff IMS](http://127.0.0.1:8000/ims/login/). Press **Ctrl+F5** on the IMS page to load the updated stylesheet.

## Make a product available to order

1. Sign into **Admin** with your existing admin account.
2. Under **Website → Public products**, publish a product. Choose its linked **Finished good** if you want the IMS SKU recorded with the order.
3. Under **Shop → Listings**, add a listing for that product and enter its approved price per pack, units per pack and optional HTTPS photo URL. Keep **Available** checked.
4. Open the shop. The listing will appear in search, its category, and the product grid. The shop displays real listings added by your team.

## How orders work

Customers can browse and add packs before signing in. Checkout requires a customer account with email and password. They can create it during checkout and then view their own orders and status. The order form collects delivery details. 

Use **Admin → Shop → Orders** to review the request and update its status. The shop saves the order and line prices in SQLite, including the linked IMS SKU where available. The factory confirms availability, delivery charges and payment directly with the customer. Confirmed sales can be recorded through the existing IMS sales workflow so stock and invoices follow your usual process.

The upgrade includes no demo orders, payment gateway, or email verification codes. It adds shop tables to the same database. For an existing deployed project, run migrations and `collectstatic` as part of the deployment.
