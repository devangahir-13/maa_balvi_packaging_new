# Before going live — checklist
1. Change/delete the demo accounts (`admin@maabalvipackaging.com`, `customer@example.com`).
2. Set a strong `SECRET_KEY`, `FLASK_DEBUG=0`, `SESSION_COOKIE_SECURE=1` and serve over HTTPS.
3. Create a dedicated MySQL user with limited privileges (not `root`) and a password.
4. Run behind a production WSGI server (e.g. Waitress on Windows, Gunicorn on Linux) and a reverse proxy; do not use `app.run`.
5. Configure SMTP (`MAIL_*`) so enquiry/reset emails are actually sent.
6. Replace placeholder company details, images, team, testimonials and legal pages; review the Privacy Policy and Terms with a professional.
7. Back up the database and `app/static/uploads` + `instance/private_uploads`.
8. Consider a CAPTCHA and a shared-store rate limiter for public forms (the built-in login throttle is per-process memory).
