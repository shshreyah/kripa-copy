# Kripa Group Pokhara dark dashboard update

Use this update with the existing Django IMS after applying the stock receipts update. You should already have a Stock receipts page in your IMS.

1. Stop the development server with Ctrl+C.
2. Extract this ZIP. Copy the three folders (factory, static, templates) into your existing kripa-group-ims folder, where manage.py is located. Merge the folders and replace files with matching names.
3. If you edited factory/views.py yourself after installing the stock receipts update, merge the changes to the dashboard function into your edited version. Keep your changes to the other views.
4. In the VS Code PowerShell terminal, run:

   ```powershell
   .\.venv\Scripts\python.exe manage.py check
   .\.venv\Scripts\python.exe manage.py runserver
   ```

5. Open http://127.0.0.1:8000/dashboard/ and sign in with your existing account. If the old styling appears, press Ctrl+F5 to refresh.

The update reads your existing database. It includes no demo records and requires no new migration or dependency. The seven-day chart is rendered by the dashboard and has a Daily totals table. Available navigation and dashboard actions follow your existing permissions.
