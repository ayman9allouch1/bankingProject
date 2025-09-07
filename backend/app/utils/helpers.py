import random
import string
from datetime import datetime

def generate_account_number():
    """
    Generate a random bank account number.
    Format: 2 letters (country code) + 2 digits (check digits) + 20 digits (account number)
    Example: TN59123456789012345678901234
    """
    # Country code (TN for Tunisia)
    country_code = 'TN'
    
    # Generate 2 random check digits
    check_digits = ''.join(random.choices(string.digits, k=2))
    
    # Generate 20 random digits for the account number
    account_number = ''.join(random.choices(string.digits, k=20))
    
    # Combine all parts
    return f"{country_code}{check_digits}{account_number}"

def generate_card_number(bin_number='4532', length=16):
    """
    Generate a random credit/debit card number using Luhn algorithm.
    
    Args:
        bin_number (str): Bank Identification Number (first 4-6 digits)
        length (int): Total length of the card number (usually 13-19 digits)
        
    Returns:
        str: A valid credit card number
    """
    # Generate random digits for the remaining length after BIN and before check digit
    length_needed = length - len(bin_number) - 1  # -1 for the check digit
    random_digits = ''.join(random.choices(string.digits, k=length_needed))
    
    # Combine BIN and random digits
    partial_number = bin_number + random_digits
    
    # Calculate Luhn check digit
    check_digit = calculate_luhn_check_digit(partial_number)
    
    # Return the complete card number
    return partial_number + str(check_digit)

def calculate_luhn_check_digit(partial_number):
    """
    Calculate the Luhn check digit for a partial card number.
    
    Args:
        partial_number (str): The partial card number (without check digit)
        
    Returns:
        int: The check digit (0-9)
    """
    total = 0
    # Reverse the digits and process each digit
    for i, digit in enumerate(partial_number[::-1]):
        num = int(digit)
        # Double every second digit from the right
        if i % 2 == 0:
            num *= 2
            # If doubling results in a two-digit number, add the digits
            if num > 9:
                num = (num // 10) + (num % 10)
        total += num
    
    # The check digit is the amount needed to reach the next multiple of 10
    check_digit = (10 - (total % 10)) % 10
    return check_digit

def format_currency(amount, currency='TND'):
    """
    Format a number as a currency string.
    
    Args:
        amount (float or Decimal): The amount to format
        currency (str): The currency code (e.g., 'TND', 'USD', 'EUR')
        
    Returns:
        str: Formatted currency string (e.g., "1,234.56 TND")
    """
    try:
        # Format with thousands separator and 2 decimal places
        return f"{float(amount):,.2f} {currency}"
    except (ValueError, TypeError):
        return f"0.00 {currency}"

def validate_email(email):
    """
    Validate an email address format.
    
    Args:
        email (str): The email address to validate
        
    Returns:
        bool: True if the email is valid, False otherwise
    """
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_phone(phone):
    """
    Validate a phone number format (Tunisian format: +216 XX XXX XXX).
    
    Args:
        phone (str): The phone number to validate
        
    Returns:
        bool: True if the phone number is valid, False otherwise
    """
    import re
    # Match Tunisian phone numbers: +216 XX XXX XXX or XX XXX XXX or 2X XXX XXX
    pattern = r'^(\+?216)?[2579][0-9]{7}$|^(\+?216)?[0-9]{8}$'
    # Remove any non-digit characters except leading +
    phone = re.sub(r'[^\d+]', '', phone)
    return bool(re.match(pattern, phone))

def generate_reference(prefix='TXN'):
    """
    Generate a unique reference number.
    
    Args:
        prefix (str): Prefix for the reference (e.g., 'TXN' for transactions)
        
    Returns:
        str: A unique reference string (e.g., "TXN-20230806-ABCD1234")
    """
    import uuid
    # Get current date in YYYYMMDD format
    date_str = datetime.utcnow().strftime('%Y%m%d')
    # Generate a random string
    random_str = str(uuid.uuid4().hex)[:8].upper()
    
    return f"{prefix}-{date_str}-{random_str}"

def mask_card_number(card_number, visible_digits=4):
    """
    Mask a card number, showing only the last few digits.
    
    Args:
        card_number (str): The full card number
        visible_digits (int): Number of digits to show at the end
        
    Returns:
        str: Masked card number (e.g., "************1234")
    """
    if not card_number or len(card_number) <= visible_digits:
        return card_number
    
    # Replace all but the last 'visible_digits' with '*'
    return '*' * (len(card_number) - visible_digits) + card_number[-visible_digits:]

def format_date(date_obj, format_str='%Y-%m-%d %H:%M:%S'):
    """
    Format a datetime object as a string.
    
    Args:
        date_obj (datetime): The datetime object to format
        format_str (str): The format string (default: 'YYYY-MM-DD HH:MM:SS')
        
    Returns:
        str: Formatted date string, or None if input is None
    """
    if not date_obj:
        return None
    return date_obj.strftime(format_str)

def parse_date(date_str, format_str='%Y-%m-%d'):
    """
    Parse a date string into a datetime object.
    
    Args:
        date_str (str): The date string to parse
        format_str (str): The format string (default: 'YYYY-MM-DD')
        
    Returns:
        datetime: Parsed datetime object, or None if parsing fails
    """
    if not date_str:
        return None
    
    try:
        return datetime.strptime(date_str, format_str)
    except (ValueError, TypeError):
        return None

def calculate_age(birth_date):
    """
    Calculate age based on birth date.
    
    Args:
        birth_date (date or datetime): The birth date
        
    Returns:
        int: Age in years, or None if birth_date is None
    """
    if not birth_date:
        return None
    
    today = datetime.utcnow().date()
    if hasattr(birth_date, 'date'):
        birth_date = birth_date.date()
    
    age = today.year - birth_date.year
    # Check if birthday has occurred this year
    if (today.month, today.day) < (birth_date.month, birth_date.day):
        age -= 1
    
    return age
