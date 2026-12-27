NAMMABUILD MART — SEPARATE LOGIN UPDATE

1. Stop Flask using Ctrl+C in its existing Command Prompt.
2. Back up the source folder if you have made your own changes.
3. Extract the contents of this ZIP directly into the existing NammaBuildMartFlask folder.
   Choose Replace files in destination when prompted.
   app.py must be alongside seed.py, not inside a new subfolder.
4. Do NOT delete or replace the instance folder, .venv folder or MySQL database.
5. Keep MySQL running in XAMPP.
6. In the existing Command Prompt, run:
     set NB_DB_MODE=mysql
     python app.py
   If starting a new terminal, navigate to the project folder and activate .venv first.
7. Open http://127.0.0.1:5003/ and click Sign in.
   Direct URLs:
   http://127.0.0.1:5003/login/customer
   http://127.0.0.1:5003/login/supplier
   http://127.0.0.1:5003/login/admin

Demo accounts (existing password DemoBuild@123):
customer@nammabuild.test
supplier1@nammabuild.test or supplier2@nammabuild.test
admin@nammabuild.test

All three portals check the role on the server. Admin registration is not public.
No database migration, reseeding, or new dependencies are needed.
The updated source was verified by automated end-to-end tests using SQLite.
The new sign-in UI still needs a live browser check on your Windows installation.
