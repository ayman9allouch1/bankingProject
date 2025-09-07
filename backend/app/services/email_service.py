from flask import render_template, current_app
from flask_mail import Message
from app import mail
import logging

logger = logging.getLogger(__name__)

def send_email(subject, recipients, text_body, html_body=None, sender=None):
    """
    Send an email using Flask-Mail.
    
    Args:
        subject (str): Email subject
        recipients (list): List of recipient email addresses
        text_body (str): Plain text email body
        html_body (str, optional): HTML email body
        sender (str, optional): Sender email address. Defaults to MAIL_DEFAULT_SENDER.
    
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    try:
        msg = Message(
            subject=subject,
            recipients=recipients,
            body=text_body,
            html=html_body,
            sender=sender or current_app.config['MAIL_DEFAULT_SENDER']
        )
        mail.send(msg)
        return True
    except Exception as e:
        logger.error(f"Error sending email: {str(e)}")
        return False

def send_otp_email(email, otp):
    """
    Send an OTP (One-Time Password) to the user's email.
    
    Args:
        email (str): Recipient's email address
        otp (str): The OTP to send
    
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    subject = "Your One-Time Password (OTP)"
    text_body = f"""
    Your One-Time Password (OTP) for authentication is:
    
    {otp}
    
    This OTP is valid for 5 minutes.
    
    If you didn't request this OTP, please ignore this email or contact support.
    """
    
    html_body = f"""
    <html>
      <body>
        <h2>Your One-Time Password (OTP)</h2>
        <p>Your One-Time Password for authentication is:</p>
        <div style="font-size: 24px; font-weight: bold; margin: 20px 0;">{otp}</div>
        <p>This OTP is valid for 5 minutes.</p>
        <p>If you didn't request this OTP, please ignore this email or contact support.</p>
      </body>
    </html>
    """
    
    return send_email(subject, [email], text_body, html_body)

def send_password_reset_email(user, reset_url):
    """
    Send a password reset email with a reset link.
    
    Args:
        user: User model instance
        reset_url (str): Password reset URL with token
    
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    subject = "Password Reset Request"
    
    text_body = f"""
    Hello {user.first_name},
    
    You requested to reset your password. Please click the link below to set a new password:
    
    {reset_url}
    
    If you didn't request this, please ignore this email and your password will remain unchanged.
    
    This link will expire in 1 hour.
    
    Best regards,
    The Banking Team
    """
    
    html_body = f"""
    <html>
      <body>
        <p>Hello {user.first_name},</p>
        <p>You requested to reset your password. Please click the button below to set a new password:</p>
        <p>
          <a href="{reset_url}" style="
            display: inline-block;
            padding: 10px 20px;
            background-color: #007bff;
            color: white;
            text-decoration: none;
            border-radius: 5px;
            margin: 15px 0;
          ">
            Reset Password
          </a>
        </p>
        <p>Or copy and paste this link into your browser:<br>
        <code>{reset_url}</code></p>
        <p>If you didn't request this, please ignore this email and your password will remain unchanged.</p>
        <p>This link will expire in 1 hour.</p>
        <p>Best regards,<br>The Banking Team</p>
      </body>
    </html>
    """
    
    return send_email(subject, [user.email], text_body, html_body)

def send_account_alert(user, transaction):
    """
    Send an alert for account activity (e.g., large transactions).
    
    Args:
        user: User model instance
        transaction: Transaction model instance
    
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    amount = f"{transaction.amount} {transaction.currency}"
    
    subject = f"Alert: {amount} {transaction.transaction_type} on your account"
    
    text_body = f"""
    Hello {user.first_name},
    
    We noticed a {transaction.transaction_type} of {amount} on your account.
    
    Details:
    - Amount: {amount}
    - Type: {transaction.transaction_type}
    - Date: {transaction.created_at}
    - Description: {transaction.description or 'N/A'}
    
    If you didn't authorize this transaction, please contact our support team immediately.
    
    Best regards,
    The Banking Team
    """
    
    html_body = f"""
    <html>
      <body>
        <h2>Account Activity Alert</h2>
        <p>Hello {user.first_name},</p>
        <p>We noticed a <strong>{transaction.transaction_type}</strong> of <strong>{amount}</strong> on your account.</p>
        
        <h4>Transaction Details:</h4>
        <ul>
          <li><strong>Amount:</strong> {amount}</li>
          <li><strong>Type:</strong> {transaction.transaction_type}</li>
          <li><strong>Date:</strong> {transaction.created_at}</li>
          <li><strong>Description:</strong> {transaction.description or 'N/A'}</li>
        </ul>
        
        <p style="color: #dc3545; font-weight: bold;">
          If you didn't authorize this transaction, please contact our support team immediately.
        </p>
        
        <p>Best regards,<br>The Banking Team</p>
      </body>
    </html>
    """
    
    return send_email(subject, [user.email], text_body, html_body)
