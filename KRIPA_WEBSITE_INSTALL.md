# Kripa Group public website

This update is for the Kripa Group Django project with the stock receipts and dark dashboard updates installed. It reuses the existing SQLite database and the `factory.FinishedGood` model. The public homepage is at `/`, staff sign-in is at `/ims/login/`, and staff land on `/ims/dashboard/` after signing in directly.

## Install in VS Code

1. Stop the Django development server. Back up your project files and `db.sqlite3`.
2. Extract the ZIP next to `manage.py`. Copy in the entire `website/` directory and the new `config/ims_urls.py`.
3. Merge `config/urls.py` from the ZIP into your existing project URL configuration. If you have extra routes, keep them and add the two includes below. Place the public include before the existing root-level `factory.urls` include so the new homepage is served at `/`. The old root URL name and existing internal paths are retained for current IMS templates.

   ```python
   path("", include("website.urls")),
   path("ims/", include("config.ims_urls")),
   ```

4. Add `"website.apps.WebsiteConfig"` to `INSTALLED_APPS` in `config/settings.py`. Set the Django authentication redirects in the same file.

   ```python
   LOGIN_URL = "ims:login"
   LOGIN_REDIRECT_URL = "ims:dashboard"
   LOGOUT_REDIRECT_URL = "website:home"
   ```

5. Copy in the two updated templates under `templates/`. If you customized them after the dark dashboard update, merge the relevant sections from the included templates. The dashboard adds the permission-gated inquiry button inside `dashboard-actions`. The login template loads the scoped dark login stylesheet and submits to `ims:login`.
6. Run these commands from the folder containing `manage.py` using your project’s Python environment.

   ```powershell
   python manage.py migrate
   python manage.py check
   python manage.py runserver
   ```

7. Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) and sign in to [Django admin](http://127.0.0.1:8000/admin/) with your existing admin account.

## Configure the catalog and contact information

- Under **Website → Public products**, create your real listings. Set the category, paper GSM, ruling, page options as a list such as `[80, 120, 160, 240]`, and the confirmed starting unit price in NPR. Pick an optional **Finished good** to link a listing to one of the internal SKUs. Public pricing is independent of IMS selling price, stock counts, and cost data. Mark a product **Featured** to put it first. Use **Published** to control its visibility.
- A database with no product records shows clearly labeled samples. Adding the first listing removes the samples automatically. If you unpublish all listings, the customer can still submit a manual inquiry.
- In `config/settings.py`, add `KRIPA_WEBSITE_CONTACT` with your confirmed details. The default location is Pokhara, Nepal. Empty fields are omitted.

   ```python
   KRIPA_WEBSITE_CONTACT = {
       "address": "Pokhara, Nepal",
       "phones": [],  # Add dictionaries with a display label and a tel-compatible href.
       "email": "",
       "hours": "",
   }
   ```

- Review the volume tiers and pricing adjustments in `website/pricing.py`. Default discounts are 0% from 500, 4% from 2,000, 7% from 5,000, 10% from 10,000 and 14% from 50,000 units. The sample prices, adjustments, and tiers are implementation defaults pending your approval. The hero uses an illustrative product photograph.
- Keep the confirmed estimate and any delivery or artwork requirements when following up. The estimator uses the selected options and displays a unit price rounded to the nearest paisa before multiplying by quantity. It excludes applicable taxes and delivery. The server recalculates the quote before saving and stores a snapshot with the inquiry.

## Review leads in the dark IMS

Open **Wholesale inquiries** from the IMS dashboard. Superusers can access it immediately. To give a staff member access, assign the Django permission **Website | wholesale inquiry | Can view wholesale inquiry** to the intended user or group. Give admin access and **Can change wholesale inquiry** to users responsible for updating lead status. The three statuses are **New**, **Contacted**, and **Converted to Customer**. The final status records the follow-up outcome. Staff create or select the customer through their usual IMS workflow.

## Deploy with the existing project

Run `python manage.py migrate` and `python manage.py collectstatic --noinput` through your existing deployment process. The public page uses the requested Tailwind Play CDN when Django is in debug mode. It defaults to self-hosted CSS when debug is off. `KRIPA_TAILWIND_CDN` can explicitly control this switch. The estimator and lead form require no front-end build process.
