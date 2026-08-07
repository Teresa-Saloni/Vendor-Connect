# VendorConnect

Voice-powered vendor-supplier marketplace connecting street vendors directly with
suppliers in regional languages, removing middlemen for low-tech users.

**Stack:** HTML, CSS, JavaScript, Bootstrap 5, Python (Flask), SQLAlchemy, Azure Speech-to-Text API

## Features

- **Voice-first ordering** in Telugu, Hindi, Tamil and English. Browser Web Speech API
  captures speech; Azure Speech-to-Text transcribes server-side when configured.
  Falls back to a keyword simulator so it never breaks without credentials.
- **Marketplace** with search, price sorting, stock and supplier trust scores.
- **Purchase tracking** with a full order lifecycle: confirmed -> accepted -> shipped
  -> delivered, cancellable until shipped. Cancelling restores stock.
- **Auto-repeat orders** - schedule a routine purchase every N days; the app places
  the order automatically and notifies both sides.
- **Bulk group ordering** - vendors pool demand on a product to unlock tiered
  discounts (5% / 7.5% / 10% / 15%).
- **Supplier reputation** derived from review quality and delivered-order volume.
- **WhatsApp alerts** via Twilio (simulated and logged when unconfigured).
- **Festival season price spike notifications** - a calendar of Indian festivals
  (Pongal, Holi, Onam, Diwali, ...) warns vendors of expected rises per category.
- **Supplier dashboard** - inventory CRUD, live revenue, incoming order fulfilment.
- **Admin dashboard** - platform analytics, supplier verification, alert triggers.

## Run

```bash
pip install -r requirements.txt
python run.py
```

Open http://localhost:5000 - the database is created and seeded on first start.

## Demo accounts

| Role     | Email                | Password    |
|----------|----------------------|-------------|
| Vendor   | vendor@example.com   | vendor123   |
| Supplier | supplier@example.com | supplier123 |
| Admin    | admin@example.com    | admin123    |

## Configuration

Copy `.env.example` to `.env`. Every integration is optional and degrades gracefully:

| Feature  | Variables                                                        | Without credentials         |
|----------|------------------------------------------------------------------|-----------------------------|
| Voice    | `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`                        | Browser speech + simulator  |
| WhatsApp | `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM` | Simulated and logged        |

Set a real `SECRET_KEY` before deploying.

## Tests

```bash
python test_app.py
```

## Scheduling alerts and auto-repeat in production

`services/recurring.process_due()`, `services/alerts.festival_price_alerts()` and
`services/alerts.daily_price_alerts()` are plain functions. Call them from cron:

```bash
0 6 * * * cd /path/to/app && python -c "from vendorconnect import create_app; from vendorconnect.services.recurring import process_due; app=create_app(); app.app_context().push(); process_due()"
```
