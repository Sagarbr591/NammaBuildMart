NAMMABUILD MART — KANNADA LAYOUT AND CATEGORY IMAGE UPDATE

This cumulative patch includes the previous separated login update.
1. In the running Flask terminal, press Ctrl+C.
2. If you have changed your own source, save a backup first.
3. Extract this ZIP directly INTO the existing NammaBuildMartFlask folder.
   Choose Replace files in destination. app.py must remain beside seed.py.
4. Do not delete or change the .venv folder, instance folder, MySQL database,
   or any uploaded files.
5. Keep MySQL running in XAMPP. In the same Command Prompt run:
     set NB_DB_MODE=mysql
     python app.py
6. Open http://127.0.0.1:5003/ and click Kannada. If CSS or images are cached,
   refresh the page using Ctrl+F5.
7. Check the hero heading, both hero buttons, category thumbnails and labels.
   Click English to return to the original English interface.

Fixed: language-specific hero typography and content-sized banner; translated
home sections, navigation, footer, catalog filters, comparison, product
labels, cart and checkout controls and estimator controls; images for tools,
electrical and safety gear.

Database records and supplier-entered descriptions/reviews remain unchanged.
Login form and some dashboard/notification labels remain English; this is not
a complete application-wide Kannada translation.

Verified in the development environment: English/Kannada template rendering,
cart API localized product names, frontend logic, and full workflow integration
tests using a temporary SQLite database. Actual browser rendering and the
MySQL-backed deployment should be checked on the user's computer.
