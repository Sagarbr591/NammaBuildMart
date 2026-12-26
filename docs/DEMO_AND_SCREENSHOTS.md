# NammaBuild Mart — Classroom demo checklist

Project: NammaBuild Mart, UBDT College of Engineering, Davangere.
Technology: HTML, CSS, JavaScript, Python Flask, MySQL, XAMPP MySQL service.

## Run
Start only MySQL in XAMPP. From the existing project folder, activate the venv and run python app.py. Open http://127.0.0.1:5003/.

## Demonstration sequence
1. Show the main English storefront, category grid, search and price comparison.
2. Switch to Kannada and show the localized storefront, then back to English.
3. Open the three role-specific login portals. Sign in as the demo customer.
4. Add a sample material to the cart, change quantity and compare delivered total. Place a demo COD or simulated-online order with the demo delivery address.
5. Sign out, use the supplier whose shop matches the chosen offer, open incoming orders and accept the order. Advance through preparation, dispatch and out-for-delivery.
6. Sign in as customer and retrieve the four-digit order-specific OTP. Sign in as supplier, enter OTP and mark delivered. Never use a real verification code or payment.
7. Sign in as customer, show timeline, invoice print view and verified review.
8. Sign in as admin, show approval management, material moderation, orders, reviews and reports. If the seeded pending supplier has already been approved, register a fresh demo supplier to demonstrate approval.

## Screenshot checklist
Use fictional demo data only; avoid showing passwords and real names/addresses.
- English homepage
- Kannada homepage
- Shop by category / featured materials
- Product catalog and search filters
- Product details, supplier and delivery cost
- Price comparison
- Slide-out cart drawer
- Checkout
- Order tracking and invoice preview
- Login portal selection
- Customer dashboard
- Supplier dashboard, stock and order processing
- Admin dashboard and supplier approval
- Material estimator

## Known scope and limitations
The payment flow is simulated, not connected to a payment gateway; the estimator is preliminary and not a structural calculation. The core storefront is bilingual but not every administrative or user-provided field is translated. This is a localhost academic demonstration, not a production deployment. Source archive contains schema and seed data, not the student's live MySQL records or uploaded images.
