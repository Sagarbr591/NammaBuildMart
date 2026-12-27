# NammaBuild Mart — temporary GitHub Codespaces demo

This is a separate copy of the Flask project. It uses MariaDB, a MySQL-compatible relational database, inside the Codespace. The original Windows/XAMPP MySQL installation is unchanged. This is for fictional academic demonstration data, not real orders, payments, customers, or production hosting.

1. Extract the zip. Upload the **contents** of the NammaBuildMart_GitHub folder to a private GitHub repository, including the hidden .devcontainer directory and .gitignore. Do not upload the full submission archive, local instance folder or personal data.
2. In the GitHub repository choose Code > Codespaces > Create codespace on main. Allow the container to build and dependencies to install.
3. In the Codespaces terminal run `bash cloud/start.sh`. It starts the private local database, creates sample products and distinct randomized demo account passwords, and starts Gunicorn.
4. In Ports, open port 5003 using the forwarded HTTPS URL. Keep the port private until you have tested the site. For a short presentation, if the repository policy allows, set only port 5003 to Public and share the forwarded link with your teacher and teammates. Never forward the MySQL port (3306).
5. Each demo login email is listed below; passwords are in the private `instance/cloud-config.json` file. View it only in your own Codespace terminal using `cat instance/cloud-config.json`. Never paste the file, database credentials, admin password or secret key in chat or a repository. Share customer or supplier demo credentials only with trusted teammates if necessary.
6. When finished, return port 5003 to private and stop the Codespace. The public link is unavailable while the Codespace is stopped and can stop after inactivity or quota exhaustion.

Demo account emails (separate randomly generated passwords):
- admin@nammabuild.test (project operator only)
- customer@nammabuild.test
- supplier1@nammabuild.test
- supplier2@nammabuild.test
- pending@nammabuild.test

Cloud-specific changes: random server secret, secure HTTPS session cookies, disabled demo password recovery, unique randomized seed accounts, per-email login throttling (single worker), fictional-data warning. New registrations must use invented names, addresses and contact details. No real transactions. The source still supports the original local mode.

Do not upgrade or add billing details to continue usage; stop when the included free quota is exhausted. Codespaces is a development preview, not an always-on hosting platform. This package was tested locally; actual Codespace setup requires a GitHub account, container build and remote test.

For the original Windows-only development workflow, see LOCAL_SETUP.md.
