import pyotp
import base64
from datetime import datetime, timedelta
import secrets


class AuthService:
    """
    Service class for handling authentication-related operations.
    """
    
    def __init__(self):
        pass
    
    def generate_secret(self):
        """
        Generate a base32 secret for OTP generation.
        
        Returns:
            str: A base32 encoded secret key
        """
        return base64.b32encode(pyotp.random_base32()).decode('utf-8')
    
    def generate_otp(self, secret):
        """
        Generate a time-based one-time password (TOTP).
        
        Args:
            secret (str): The base32 secret key
            
        Returns:
            str: A 6-digit OTP
        """
        totp = pyotp.TOTP(secret)
        return totp.now()
    
    def verify_otp(self, secret, otp, valid_window=1):
        """
        Verify a one-time password.
        
        Args:
            secret (str): The base32 secret key
            otp (str): The OTP to verify
            valid_window (int): Number of time steps to check on either side of the current time
            
        Returns:
            bool: True if the OTP is valid, False otherwise
        """
        if not secret or not otp:
            return False
            
        totp = pyotp.TOTP(secret)
        return totp.verify(otp, valid_window=valid_window)
    
    def generate_reset_token(self, user_id, expires_in=3600):
        """
        Generate a password reset token.
        
        Args:
            user_id (int): The user's ID
            expires_in (int): Token expiration time in seconds
            
        Returns:
            str: A JWT token for password reset
        """
        from flask_jwt_extended import create_access_token
        
        # Include a random jti to make the token single-use
        jti = secrets.token_urlsafe(32)
        
        # Create a token with the user ID and jti as claims
        token = create_access_token(
            identity=user_id,
            expires_delta=timedelta(seconds=expires_in),
            additional_claims={"type": "reset", "jti": jti}
        )
        
        return token
    
    def verify_reset_token(self, token):
        """
        Verify a password reset token.
        
        Args:
            token (str): The JWT token to verify
            
        Returns:
            tuple: (is_valid, user_id) where is_valid is a boolean and user_id is the user ID if valid
        """
        from flask_jwt_extended import decode_token, get_jwt_identity, get_jwt
        from flask_jwt_extended.exceptions import JWTExtendedException
        
        try:
            # Decode the token to verify it's valid
            payload = decode_token(token)
            
            # Check if this is a reset token
            if payload.get('type') != 'reset':
                return False, None
                
            # Get the user ID from the token
            user_id = payload['sub']
            
            # Verify the token hasn't been blacklisted
            # In a real app, you would check a database of blacklisted tokens
            
            return True, user_id
            
        except JWTExtendedException:
            return False, None
    
    def generate_api_key(self):
        """
        Generate a secure API key.
        
        Returns:
            str: A secure random API key
        """
        return secrets.token_urlsafe(32)
    
    def hash_password(self, password):
        """
        Hash a password for storage.
        
        Args:
            password (str): The plaintext password
            
        Returns:
            str: The hashed password
        """
        from werkzeug.security import generate_password_hash
        return generate_password_hash(password)
    
    def check_password(self, hashed_password, password):
        """
        Check a password against a hash.
        
        Args:
            hashed_password (str): The hashed password
            password (str): The plaintext password to check
            
        Returns:
            bool: True if the password matches, False otherwise
        """
        from werkzeug.security import check_password_hash
        return check_password_hash(hashed_password, password)
