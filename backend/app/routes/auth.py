from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token, create_refresh_token, 
    jwt_required, get_jwt_identity, get_jwt
)
from werkzeug.security import generate_password_hash
from datetime import timedelta

from app import db, mail
from app.models.user import User, Role, UserRole
from app.models.account import Account, Transaction
from app.utils.decorators import roles_required
from app.utils.helpers import generate_account_number
from app.services.auth_service import AuthService
from app.services.email_service import send_otp_email

# Create the auth blueprint
auth_bp = Blueprint('auth', __name__)

auth_service = AuthService()

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['email', 'password', 'first_name', 'last_name']
    for field in required_fields:
        if field not in data:
            return jsonify({
                'status': 'error',
                'message': f'{field} is required.'
            }), 400
    
    # Check if user already exists
    if User.query.filter_by(email=data['email']).first():
        return jsonify({
            'status': 'error',
            'message': 'Email already registered.'
        }), 400
    
    try:
        # Create new user
        user = User(
            email=data['email'],
            first_name=data['first_name'],
            last_name=data['last_name'],
            phone=data.get('phone')
        )
        user.set_password(data['password'])
        
        # Assign default 'user' role
        default_role = Role.query.filter_by(name='user').first()
        if not default_role:
            default_role = Role(name='user', description='Regular user')
            db.session.add(default_role)
        
        user.roles.append(default_role)
        db.session.add(user)
        
        # Create a default account for the user
        account = Account(
            account_number=generate_account_number(),
            account_type='checking',
            balance=0.00,
            user_id=user.id
        )
        db.session.add(account)
        
        db.session.commit()
        
        # Generate JWT tokens
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)
        
        return jsonify({
            'status': 'success',
            'message': 'User registered successfully',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Registration error: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': 'An error occurred during registration.'
        }), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user and return JWT token"""
    data = request.get_json()
    
    # Validate required fields
    if not data or 'email' not in data or 'password' not in data:
        return jsonify({
            'status': 'error',
            'message': 'Email and password are required.'
        }), 400
    
    # Find user by email
    user = User.query.filter_by(email=data['email']).first()
    
    # Verify user exists and password is correct
    if not user or not user.check_password(data['password']):
        return jsonify({
            'status': 'error',
            'message': 'Invalid email or password.'
        }), 401
    
    # Check if user is active
    if not user.is_active:
        return jsonify({
            'status': 'error',
            'message': 'Account is deactivated. Please contact support.'
        }), 403
    
    # If 2FA is enabled, require OTP
    if user.is_2fa_enabled:
        # Generate and send OTP
        otp = auth_service.generate_otp(user.otp_secret)
        send_otp_email(user.email, otp)
        
        return jsonify({
            'status': '2fa_required',
            'message': '2FA verification required',
            'user_id': user.id,
            'email': user.email
        }), 202
    
    # Update last login
    user.last_login = db.func.now()
    db.session.commit()
    
    # Generate JWT tokens
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    
    return jsonify({
        'status': 'success',
        'message': 'Login successful',
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    }), 200

@auth_bp.route('/verify-2fa', methods=['POST'])
def verify_2fa():
    """Verify 2FA OTP"""
    data = request.get_json()
    
    # Validate required fields
    if not data or 'user_id' not in data or 'otp' not in data:
        return jsonify({
            'status': 'error',
            'message': 'User ID and OTP are required.'
        }), 400
    
    # Find user by ID
    user = User.query.get(data['user_id'])
    if not user:
        return jsonify({
            'status': 'error',
            'message': 'User not found.'
        }), 404
    
    # Verify OTP
    if not auth_service.verify_otp(user.otp_secret, data['otp']):
        return jsonify({
            'status': 'error',
            'message': 'Invalid or expired OTP.'
        }), 401
    
    # Update last login
    user.last_login = db.func.now()
    db.session.commit()
    
    # Generate JWT tokens
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    
    return jsonify({
        'status': 'success',
        'message': '2FA verification successful',
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    }), 200

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token"""
    current_user_id = get_jwt_identity()
    access_token = create_access_token(identity=current_user_id)
    return jsonify({
        'status': 'success',
        'access_token': access_token
    }), 200

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user's profile"""
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': 'User not found.'
        }), 404
    
    return jsonify({
        'status': 'success',
        'data': user.to_dict()
    }), 200

@auth_bp.route('/enable-2fa', methods=['POST'])
@jwt_required()
def enable_2fa():
    """Enable 2FA for the current user"""
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': 'User not found.'
        }), 404
    
    # Generate a new OTP secret if not exists
    if not user.otp_secret:
        user.otp_secret = auth_service.generate_secret()
    
    # Generate provisioning URI for authenticator apps
    provisioning_uri = user.get_2fa_uri()
    
    # In a real app, you would send this to the frontend to display as a QR code
    return jsonify({
        'status': 'success',
        'message': '2FA setup required',
        'otp_secret': user.otp_secret,
        'provisioning_uri': provisioning_uri
    }), 200

@auth_bp.route('/confirm-2fa', methods=['POST'])
@jwt_required()
def confirm_2fa():
    """Confirm 2FA setup with OTP"""
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    if 'otp' not in data:
        return jsonify({
            'status': 'error',
            'message': 'OTP is required.'
        }), 400
    
    user = User.query.get(current_user_id)
    if not user:
        return jsonify({
            'status': 'error',
            'message': 'User not found.'
        }), 404
    
    # Verify OTP
    if not auth_service.verify_otp(user.otp_secret, data['otp']):
        return jsonify({
            'status': 'error',
            'message': 'Invalid or expired OTP.'
        }), 401
    
    # Enable 2FA
    user.is_2fa_enabled = True
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '2FA has been enabled successfully.'
    }), 200

@auth_bp.route('/disable-2fa', methods=['POST'])
@jwt_required()
def disable_2fa():
    """Disable 2FA for the current user"""
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': 'User not found.'
        }), 404
    
    # Disable 2FA
    user.is_2fa_enabled = False
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '2FA has been disabled successfully.'
    }), 200
