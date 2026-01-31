import re
from datetime import date, timedelta
from django.core.exceptions import ValidationError


def validate_user_id(user_id):
    """
    Validate UserID: alphanumeric, no special characters, max 10 chars, no spaces
    """
    if not user_id:
        return

    if len(user_id) > 10:
        raise ValidationError("UserID must be maximum 10 characters")

    if not re.match(r'^[a-zA-Z0-9]+$', user_id):
        raise ValidationError("UserID must be alphanumeric with no special characters or spaces")


def validate_age_18_plus(dob):
    """
    Validate that user is at least 18 years old
    """
    if not dob:
        return

    today = date.today()
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    if age < 18:
        raise ValidationError("User must be at least 18 years old")

    if dob > today:
        raise ValidationError("Date of birth cannot be in the future")


def validate_doj_not_future(doj):
    """
    Validate that date of joining is not in the future
    """
    if not doj:
        return

    if doj > date.today():
        raise ValidationError("Date of joining cannot be in the future")


def validate_password_strength(password):
    """
    Validate password: alphanumeric, minimum 8 characters
    Can be made dynamic with additional rules
    """
    if len(password) < 8:
        raise ValidationError("Password must be at least 8 characters long")

    if not re.search(r'[A-Za-z]', password):
        raise ValidationError("Password must contain at least one letter")

    if not re.search(r'\d', password):
        raise ValidationError("Password must contain at least one number")


def validate_pan_number(pan):
    """
    Validate PAN: 10 chars — 5 letters, 4 digits, 1 letter
    Format: ABCDE1234F
    """
    if not pan:
        return

    if len(pan) != 10:
        raise ValidationError("PAN must be exactly 10 characters")

    if not re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]$', pan.upper()):
        raise ValidationError("Invalid PAN format. Expected format: ABCDE1234F (5 letters, 4 digits, 1 letter)")


def validate_uid_number(uid):
    """
    Validate UID (Aadhaar): numeric, 12 digits
    """
    if not uid:
        return

    if len(uid) != 12:
        raise ValidationError("UID must be exactly 12 digits")

    if not uid.isdigit():
        raise ValidationError("UID must contain only numeric characters")


def validate_voter_id(voter_id):
    """
    Validate Voter ID: 10 alphanumeric characters
    """
    if not voter_id:
        return

    if len(voter_id) != 10:
        raise ValidationError("Voter ID must be exactly 10 characters")

    if not re.match(r'^[A-Z0-9]+$', voter_id.upper()):
        raise ValidationError("Voter ID must be alphanumeric")


def validate_phone_number(phone):
    """
    Validate phone number: numeric, 10 digits
    """
    if not phone:
        return

    # Remove any spaces, dashes, or parentheses
    cleaned_phone = re.sub(r'[\s\-\(\)]', '', phone)

    if not cleaned_phone.isdigit():
        raise ValidationError("Phone number must contain only digits")

    if len(cleaned_phone) != 10:
        raise ValidationError("Phone number must be exactly 10 digits")


def validate_email_format(email):
    """
    Validate email format
    """
    if not email:
        return

    email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_regex, email):
        raise ValidationError("Invalid email format")
