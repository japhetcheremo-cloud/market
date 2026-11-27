# 🛒 CHEREMO PROMISED SHOP — WORLD-CLASS E-COMMERCE MARKETPLACE

**Cheremo Promised Shop** is a high-performance, full-stack online shopping marketplace engineered for Kenya and international expansion. Designed with a commercial, trusted Kilimall-grade user experience, it features genuine Kenyan farm-fresh cereals and groceries, electronics, phones, sneakers, fashion, and household goods.

---

## 🌟 Key Features

### 1. Brand Identity & Design System
- **Kenyan Focus**: Default currency in Kenyan Shillings (**KES / KSh**), local fulfillment in Nairobi and nationwide parcel delivery to all 47 counties.
- **Color Palette**: Professional Red (`#c62828`, `#b71c1c`), Crisp Black (`#111827`, `#000000`), and Clean White with subtle gray accents.
- **Responsive Layout**: Designed for high-converting mobile shopping with sticky bottom navigation, touch-friendly product cards, and desktop multi-column grids.

### 2. High-Converting Homepage
- **Promotional Announcement Bar**: Nationwide free delivery thresholds, live customer support desk, and direct WhatsApp hotline.
- **Search & Live Autocomplete**: Real-time product search suggestions dropdown with image thumbnails, categories, and prices.
- **Category Navigation**: 14 structured product categories (Groceries, Electronics, Phones, Shoes, Fashion, etc.).
- **Hero Slider**: Auto-playing promotional banners with callouts for flash discounts, wholesale cereals, and electronics.
- **Flash Sales with Live Countdown**: Dynamic timer (Hours : Minutes : Seconds) highlighting limited-time discounts.
- **Curated Sections**: Best Sellers, Trending Products, New Arrivals, Featured Brands, and Recently Viewed items (session-persisted).
- **Comprehensive Footer**: Customer care, return guarantee, FAQs, delivery counties, and Lipa na M-Pesa payment badges.

### 3. Product Catalog & Detail Experience
- **Advanced Filtering & Sorting**: Filter by category, brand, price slider range, stock status; sort by price, popularity, customer rating, or newest arrivals.
- **Product Gallery**: High-resolution image view with dynamic thumbnail switcher.
- **Variants & Stock Control**: Choose available colors and sizes with visual pills; real-time stock counters.
- **Technical Specifications**: Structured key-value spec tables.
- **Customer Ratings & Reviews**: 1–5 star ratings, verified purchase tags, and interactive review submission.
- **Buyer Protection**: 7-Day return policy badges, tested quality warranty, and 1-click WhatsApp order inquiry button with pre-filled product details.

### 4. Shopping Cart & Wishlist
- **Dynamic Cart**: Real-time quantity increment/decrement, variant tags, and subtotal calculation.
- **Free Delivery Progress Meter**: Interactive notice calculating how much to add to qualify for Free Nairobi Delivery.
- **Coupon System**: Apply voucher codes (e.g., `WELCOME10`, `CHEREMO500`) with instant validation and discount deduction.
- **Wishlist & Compare**: 1-click heart toggle and 4-product side-by-side comparison table.

### 5. Checkout & Safaricom M-Pesa Payment Architecture
- **Multi-Step Checkout**:
  1. Delivery details with saved address auto-fill.
  2. Shipping method selection (Standard, Express Nairobi Priority, CBD Station Pickup).
  3. Payment selection (Safaricom M-Pesa STK Push, Credit/Debit Card, Pay on Delivery).
- **M-Pesa STK Push Integration (`dool/mpesa.py`)**:
  - Direct integration with Safaricom Daraja API (`/mpesa/stkpush/v1/processrequest`).
  - Automatically formats Kenyan phone numbers (`07...`, `01...`, `+254...`).
  - Automated STK prompt sent to customer phone.
  - Live status polling endpoint (`/mpesa/status/<order_number>/`) checking actual transaction confirmation without fake simulation.
  - Instant webhook callback receiver (`/mpesa/callback/`) updating order to `PAID`.
  - Manual Paybill fallback instructions with unique order number as account reference.

### 6. Order Tracking & Customer Hub
- **Public & Account Tracking (`/track-order/`)**: 5-step interactive milestone tracker:
  `Order Placed` ➔ `Payment Verified` ➔ `Processing` ➔ `Dispatched` ➔ `Delivered`.
- **Customer Dashboard**: Overview of order history, printable receipts, saved addresses, and profile settings.

### 7. Custom Merchant Admin Center (`/admin-dashboard/`)
- **Executive Metrics**: Total paid revenue in KES, order volume, customer counts, and product catalog status.
- **Low-Stock Alerts**: Instant warning flags for products running below 5 units.
- **Product Management**: Add, edit, upload multiple gallery images, configure flash sales, and toggle active status.
- **Category Management**: Create, edit, and delete categories and subcategories with custom emoji icons.
- **Order Management**: Filter orders by status (Pending, Paid, Shipped, Delivered, etc.), update payment statuses, and assign courier tracking numbers.
- **Coupon Management**: Create percentage or fixed-value discount codes with validity periods and usage limits.
- **Inventory Control**: Bulk inline restock table.
- **Store & M-Pesa Settings**: Edit announcement bar, phone numbers, WhatsApp, and Safaricom Daraja API keys.

---

## 🛠️ Technology Stack
- **Backend**: Python 3.13, Django 6.0.3
- **Database**: SQLite (Development) / PostgreSQL (Production via `dj_database_url`)
- **Static Assets**: Whitenoise 6.12.0
- **Payments**: Safaricom Daraja API (STK Push & Webhooks)
- **Frontend**: Semantic HTML5, CSS3 Custom Properties Design System (`marketplace.css`), Vanilla JS (`marketplace.js`)

---

## 🚀 Local Development Setup

### 1. Clone & Enter Directory
```bash
git clone https://github.com/japhetcheremo-cloud/market.git
cd market
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run Migrations & Seed Data
```bash
python manage.py migrate
```

### 4. Run System Check & Tests
```bash
python manage.py test dool
```

### 5. Start the Development Server
```bash
python manage.py runserver
```
Visit `http://127.0.0.1:8000/shop/` in your browser.

---

## 🔑 Administrative Access
Access the Merchant Admin Center at:
`http://127.0.0.1:8000/admin-dashboard/`

Or standard Django Admin at:
`http://127.0.0.1:8000/admin/`

To create a new superuser:
```bash
python manage.py createsuperuser
```

---

## 📲 Configuring Safaricom M-Pesa (Daraja)
1. Log into the **Merchant Admin Panel** at `/admin-dashboard/settings/`.
2. Enter your Safaricom Developer credentials:
   - **Environment**: Sandbox or Production
   - **Business Shortcode**: Paybill (e.g. `174379`) or Till Number
   - **Passkey**: Lipa na M-Pesa Online passkey
   - **Consumer Key**: Safaricom Daraja App Consumer Key
   - **Consumer Secret**: Safaricom Daraja App Consumer Secret
   - **Callback URL**: `https://your-domain.com/mpesa/callback/`
3. Click **Save All Settings**.

---

## 🌐 Production Deployment Instructions
- Set `DEBUG=False` in environment variables.
- Configure `DATABASE_URL` for PostgreSQL.
- Add your live domain to `ALLOWED_HOSTS`.
- Collect static files:
  ```bash
  python manage.py collectstatic --noinput
  ```
- Start using Gunicorn:
  ```bash
  gunicorn cool.wsgi:application --bind 0.0.0.0:8000
  ```
