from flask import Flask, request, jsonify
from flask_cors import CORS
import re
import dns.resolver
import smtplib

app = Flask(__name__)
CORS(app)

EMAIL_REGEX = re.compile(r"[^@]+@[^@]+\.[^@]+")
DISPOSABLE_DOMAINS = {"mailinator.com", "10minutemail.com", "guerrillamail.com"}
ROLE_BASED_PREFIXES = {"info", "support", "admin", "sales", "contact"}

def check_email(email):
    if not EMAIL_REGEX.match(email):
        return "invalid", "bad_syntax"

    domain = email.split('@')[1]
    local = email.split('@')[0]

    if domain.lower() in DISPOSABLE_DOMAINS:
        return "invalid", "disposable_domain"

    if local.lower() in ROLE_BASED_PREFIXES:
        return "invalid", "role_based"

    try:
        records = dns.resolver.resolve(domain, 'MX')
        mx_record = str(records[0].exchange)
    except Exception:
        return "invalid", "no_mx"

    try:
        server = smtplib.SMTP(timeout=10)
        server.connect(mx_record)
        server.helo("example.com")
        server.mail("probe@example.com")
        code, _ = server.rcpt(f"doesnotexist123@{domain}")
        server.quit()

        if code == 250:
            return "risky", "domain_accepts_all"
    except:
        pass

    try:
        server = smtplib.SMTP(timeout=10)
        server.connect(mx_record)
        server.helo("example.com")
        server.mail("verifier@example.com")
        code, _ = server.rcpt(email)
        server.quit()
    except:
        return "risky", "smtp_timeout"

    if code == 250:
        return "valid", "smtp_ok"
    elif code == 550:
        return "invalid", "smtp_reject"
    else:
        return "risky", f"smtp_{code}"

@app.route("/verify", methods=["GET"])
def verify():
    email = request.args.get("email")
    if not email:
        return jsonify({"error": "email_missing"}), 400
    
    status, reason = check_email(email)

    return jsonify({
        "email": email,
        "status": status,
        "reason": reason
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050)
