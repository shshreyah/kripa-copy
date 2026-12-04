# Deploy Kripa Group on your .com.np domain

Use Render Free for Django, Neon Free for PostgreSQL, and Cloudflare Free for DNS. Your domain stays registered at register.com.np.

## 1. Prepare your existing VS Code project

Extract the deployment ZIP into your existing **kripa-group-ims** folder next to **manage.py**. It adds a production settings file and a first-admin command. Your local settings and database stay as they are.

Upload your project source to a **private** GitHub repository. The repository root should contain `manage.py`, `config/`, `factory/`, `website/`, `shop/`, `static/`, `templates/`, and the requirements files. Include the migrations folders and preserve the existing `.gitignore`. Keep `db.sqlite3`, `.env`, virtual environments, exports and passwords out of GitHub.

## 2. Create the database

Open [Neon](https://console.neon.tech/), choose **Free**, create a PostgreSQL project, and copy the connection URL from **Connect**. Use the direct connection URL when available. Paste it only into Render's private environment settings.

## 3. Deploy the Django service

Open [Render](https://dashboard.render.com/), choose **New → Web Service**, connect the private repository, and select **Python** and **Free**. Leave Root Directory blank if the repository root contains `manage.py`. Leave payment details blank for a no-payment setup.

**Build Command**

```bash
pip install -r requirements-render.txt && python manage.py collectstatic --noinput
```

**Start Command**

```bash
python manage.py migrate --noinput && python manage.py bootstrap_kripa_admin && exec python -m gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 2
```

Add the following in **Environment** before deploying.

| Key | Value |
| --- | --- |
| `DJANGO_SETTINGS_MODULE` | `config.render_settings` |
| `DATABASE_URL` | Private PostgreSQL connection URL from Neon |
| `DJANGO_SECRET_KEY` | A new long random Django key |
| `DJANGO_ALLOWED_HOSTS` | `yourdomain.com.np,www.yourdomain.com.np` (replace with your domain, without `https://`) |
| `DJANGO_SUPERUSER_USERNAME` | A new username for the online IMS admin |
| `DJANGO_SUPERUSER_PASSWORD` | A new, strong password for the online IMS admin |

Generate a new secret key in your local VS Code PowerShell terminal with:

```powershell
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Open the temporary `onrender.com` URL first. Check the homepage, shop and `/ims/login/`. The first deploy creates a new online admin and uses a new Neon database. Existing records in local SQLite stay on your computer unless you separately import them. After confirming the online login, remove the two `DJANGO_SUPERUSER_*` settings from Render. The admin account stays in Neon.

## 4. Connect your registered domain

1. In [Cloudflare](https://dash.cloudflare.com/), add your existing domain and select the **Free** plan. Keep any existing email records if you already use the domain for email.
2. Copy the two nameservers Cloudflare assigns. Sign in to [register.com.np](https://register.com.np/), select the domain, choose **Edit DNS**, and enter those nameservers. The .np registry says propagation can take up to 24–48 hours after the update.
3. In Render, open the service's **Settings → Custom Domains** and add your `.com.np` domain.
4. In Cloudflare **DNS → Records**, create CNAME records for `@` and `www`, each pointing to the exact `onrender.com` hostname Render assigned. Select **DNS only** for both. Remove conflicting old web A/AAAA/CNAME records for those same names if present. Keep mail records.
5. In Render click **Verify** and wait for HTTPS. Then test the shop, a quote request and the IMS login using the .com.np address.

Render Free sleeps after 15 minutes of inactivity, so the first visit can take about a minute. Its disk resets, which is why the online data uses Neon. Before sharing the domain with customers, publish the confirmed catalog, contact details and prices, and verify an online order reaches Website Orders in the IMS.

## Provider instructions

- Render Free and its limits — https://render.com/docs/free
- Neon Free plan — https://neon.com/pricing
- Cloudflare DNS for Render — https://render.com/docs/configure-cloudflare-dns
- .np nameserver changes — https://register.com.np/how-to-apply-dns
