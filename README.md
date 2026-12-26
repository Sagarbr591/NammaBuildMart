# NammaBuild Mart — BuildMart Industrial Edition
UBDT College of Engineering, Davangere · Academic mini project

## Run on Windows
1. Extract the ZIP fully (do not run from inside the ZIP).
2. Open XAMPP Control Panel. Start **MySQL only** on port 3306. Flask supplies the web server, so Apache and PHP are not required.
3. Confirm Python 3.10+ is installed: open Command Prompt, run `py --version` (or `python --version`).
4. Use the manual Python setup below from inside the project folder. The optional START_NAMMABUILD.bat launcher performs the same first-time setup. If Windows blocks a file or application, stop and consult the device administrator; do not disable Windows security. Internet access is needed for installation.
5. Once the terminal says Running on http://127.0.0.1:5003, open that URL in your browser. Keep the terminal open. Ctrl+C stops Flask.

If MySQL has a custom port, password, or username, set NB_DB_PORT, NB_DB_PASSWORD, NB_DB_USER and NB_DB_HOST in your own Command Prompt before running the script. Defaults: 127.0.0.1, 3306, root, blank password (local XAMPP convention). Do not put actual credentials in source code. Never expose the demo to the internet.

Optional offline-database demo: double-click START_SQLITE_DEMO.bat. It uses a separate local SQLite file, not MySQL, while showing the same workflows. Use MySQL mode for your requested database demonstration. Do not disable Windows security settings; if an installer or dependency is blocked, consult the device administrator or use a college lab computer.

Manual setup from project folder:
```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
set NB_DB_MODE=mysql
python seed.py
python app.py
```

For an already configured installation, activate its existing virtual environment, keep MySQL running, and run python app.py. Do not recreate or reseed the database unnecessarily.

## Dedicated sign-in portals
Open the header Sign in link for the account-type chooser, or use /login/customer, /login/supplier, /login/admin on your local server. The backend checks the actual saved account role. Existing demo accounts and orders are preserved.

## Demo accounts
All newly seeded demo accounts have password **DemoBuild@123**.
- customer@nammabuild.test — shopping, cart, checkout, delivery OTP, reviews
- supplier1@nammabuild.test — approved seller, products, order processing
- supplier2@nammabuild.test — second approved seller for comparisons
- pending@nammabuild.test — waiting for admin approval
- admin@nammabuild.test — approval, moderation, categories, reports, announcements
All listings, suppliers, prices and payments are fictional demonstration records. Existing accounts are not overwritten by seed.py.

## Folder structure
- app.py — Flask routes, authentication, authorization, marketplace rules and JSON API
- storage.py — parameterized queries, transactions and MySQL/SQLite connection
- seed.py — database creation and nine sample materials (18 seller offers)
- db/mysql.sql — MySQL schema; db/sqlite.sql — separate demo/test schema
- templates/ — shared Jinja templates, role dashboards, marketplace pages and components
- static/css/style.css — responsive navy, amber and cyan interface, hover lift and tilt, drawer
- static/js/main.js — interactive filtering, quantity estimator, checkout calculations and cart drawer
- static/images/ — locally bundled construction photographs (generated for demonstration)
- tests/ — integration and frontend logic tests
- docs/ — manual verification plan and project notes

The primary stack is Python Flask, MySQL, HTML, CSS and vanilla JavaScript; custom CSS instead of Tailwind/Bootstrap makes core UI independent of external style CDNs. Google Fonts are optional enhancements. All major pages and data actions are server-backed. Admin adds/updates/deactivates catalog materials; approved suppliers set their own offers, prices and stock. Soft deletion protects historical orders. The checkout is a dedicated responsive page rather than a modal, for clear address and order review.

## JSON API
Session cookies are used. GET /api/session returns CSRF token and role. Send token using X-CSRF-Token on JSON POST requests. Sign-in rotates the token; retrieve a new one afterward.
- GET /api/products?category=1&q=cement — public filtered offers
- POST /api/register — name, email, phone, password, role (customer/supplier); supplier shop fields required
- POST /api/login — role (customer/supplier/admin), email, password
- GET /api/cart — customer cart, count, totals, stock validity
- POST /api/cart/add — id, quantity; POST /api/cart/update — id, quantity (0 removes)
- POST /api/orders — same validated fields as checkout form: source, quote, fulfillment, address_id, payment, demo_confirm
- GET /api/orders — role-restricted order summary
- POST /api/admin/materials — category_id, name, optional id/name_kn, brand, unit, specifications
- POST /api/admin/materials/toggle — id (soft deactivate/restore)
- POST /api/admin/products — id (moderate/hide or restore supplier's offer)
The API supports the actual UI workflow; checkout's signed quote is supplied by the checkout page. No real payment gateway or mail service.

## Quick classroom demonstration
Customer: browse and compare → add item → select pickup or address → place order.
Supplier: login → order list → confirm → preparing → ready dispatch → out for delivery.
Customer: open order and view order-specific OTP.
Supplier: verify OTP → mark delivered.
Customer: submit a review → print invoice.
Admin: approve pending supplier → manage material catalog → monitor orders/reviews → reports.

## Verification
Run `.venv\Scripts\python.exe tests\workflow.py` for the automated SQLite integration suite. Run `.venv\Scripts\python.exe tests\localization.py` to check English and Kannada page rendering. Optional Node.js: `node tests/check_frontend.js` and `node --check static/js/main.js`.
Passed in the development environment: all role pages, catalog API, session cart API, insufficient-stock rejection, checkout stock decrement, cancellation restock, transition validation, wrong/correct delivery OTP, one-review constraint, supplier approval and cross-user authorization. Also tested registration role toggle, checkout totals and estimator logic. The student successfully initialized MySQL on Windows and demonstrated the storefront, login, cart, checkout, simulated payment and order cancellation; the updated Kannada homepage was visually confirmed. The student also confirmed the separate portals and reported that testing was done. Full independent Windows end-to-end and mobile browser testing remain unverified. The homepage, shared navigation, catalog, comparison, product controls, cart, checkout and estimator include Kannada localization; some dashboard/login labels and user-entered data remain English. Original Figma design is not edited. Not a production deployment: demo account passwords and localhost-only password reset are intentional demo conveniences. 
