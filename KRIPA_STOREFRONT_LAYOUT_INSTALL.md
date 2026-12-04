# Kripa storefront layout update

This update goes on top of **Kripa Shop Ready to Order**. It keeps the same product records, prices, customer accounts and IMS order workflow.

1. Stop the server with **Ctrl+C**.
2. Extract this ZIP. Copy its `shop` and `website` folders into your existing `kripa-group-ims` folder, next to `manage.py`. Merge the folders and replace the matching files.
3. Start the server in the VS Code terminal.

   ```powershell
   .\.venv\Scripts\python.exe manage.py runserver
   ```

4. Open [Shop with Us](http://127.0.0.1:8000/shop/) and press **Ctrl+F5**.

The shop grid shows the product image, name, short description, price, **Add to Cart**, and **Get Bulk Quote**. Adding from the grid adds one selling unit or pack and keeps you on the same page. The cart icon and item count are visible in the header.

Click a product photo or name for its detail page. Choose a quantity there. **Buy Now** opens checkout for that product and quantity. Your other cart items stay in your cart. **Add to Cart** adds the chosen quantity. **Get a Quote** sends the selected product and quantity to the quote form.

Placed orders still appear in **IMS → Website Orders**. This layout update requires no new database migration.
