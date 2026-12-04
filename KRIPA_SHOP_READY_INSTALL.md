# Kripa Shop with Us — ready to order

This update is for the existing Kripa Group Django website and IMS. It includes the catalog, product images, cart, customer account and checkout pages, and the IMS order queue.

1. Stop the VS Code server with **Ctrl+C**. Back up your existing `db.sqlite3`.
2. Extract the ZIP and copy its contents into your existing `kripa-group-ims` folder, beside `manage.py`. Merge the folders and replace the matching shop, catalog and IMS files. Keep your local settings, homepage, and contact details.
3. In your VS Code PowerShell terminal, run:

   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py runserver
   ```

4. Open [Shop with Us](http://127.0.0.1:8000/shop/) and press **Ctrl+F5**. On a new or demo-only catalog, the migration loads the full illustrated starter range as orderable listings. Existing catalog items and their prices are kept. If you already maintain real catalog items, the migration repairs any missing shop listings for them and leaves the starter items out.
5. Choose a quantity, select **Add to Cart**, then **Checkout**. Sign in with a customer account or create one. Enter delivery details and click **Place Order**. To see the saved order, sign into the IMS separately and open **Website Orders**.

If the project is hosted on Render, apply this update to the repository and redeploy. The existing Render start command runs the migrations against the online database.

The 28 starter products have original illustrative images and sample NPR prices, based on stationery categories found in Indian catalogs. Review photos, prices and stock before promoting the shop to customers. Staff confirm availability, delivery charges and payment after receiving the order. You can update or unpublish starter products in **Admin → Website → Public products**. For bulk purchases, buyers can select pack quantities or request a quote from a product card.
