"""Server-side validation for authentication forms (returns (clean_data, errors))."""
from ..models.models import get_user_by_email
from ..utils import clean, password_errors, valid_email, valid_phone


def validate_registration(form):
    data = {"full_name": clean(form.get("full_name"), 120), "email": clean(form.get("email"), 190).lower(),
            "phone": clean(form.get("phone"), 25), "company": clean(form.get("company"), 150)}
    password, confirm = form.get("password", ""), form.get("confirm_password", "")
    errors = []
    if len(data["full_name"]) < 2:
        errors.append("Please enter your full name.")
    if not valid_email(data["email"]):
        errors.append("Please enter a valid email address.")
    elif get_user_by_email(data["email"]):
        errors.append("An account with this email already exists.")
    if data["phone"] and not valid_phone(data["phone"]):
        errors.append("Please enter a valid phone number.")
    errors += password_errors(password)
    if password != confirm:
        errors.append("Passwords do not match.")
    return data, password, errors


def validate_profile(form):
    data = {"full_name": clean(form.get("full_name"), 120), "phone": clean(form.get("phone"), 25),
            "company": clean(form.get("company"), 150), "address": clean(form.get("address"), 255)}
    errors = []
    if len(data["full_name"]) < 2:
        errors.append("Please enter your full name.")
    if data["phone"] and not valid_phone(data["phone"]):
        errors.append("Please enter a valid phone number.")
    return data, errors
