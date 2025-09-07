from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from sqlalchemy import or_
from datetime import datetime, timedelta

from app import db
from app.models.user import User, Role, UserRole
from app.models.account import Account, Card, Transaction
from app.utils.decorators import handle_errors, validate_json_content_type, roles_required
from app.services.auth_service import AuthService
from app.services.email_service import send_password_reset_email

# Create the admin blueprint
admin_bp = Blueprint('admin', __name__)

auth_service = AuthService()

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
@roles_required('admin')
@handle_errors
def list_users():
    """List all users (admin only)"""
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    search = request.args.get('search', '')
    status = request.args.get('status')
    
    # Build query
    query = User.query
    
    # Apply filters
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                User.email.ilike(search_term),
                User.first_name.ilike(search_term),
                User.last_name.ilike(search_term)
            )
        )
    
    if status == 'active':
        query = query.filter_by(is_active=True)
    elif status == 'inactive':
        query = query.filter_by(is_active=False)
    
    # Order by creation date
    query = query.order_by(User.created_at.desc())
    
    # Paginate results
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    users = pagination.items
    
    return jsonify({
        'status': 'success',
        'data': [user.to_dict() for user in users],
        'pagination': {
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': pagination.page,
            'per_page': pagination.per_page,
            'has_next': pagination.has_next,
            'has_prev': pagination.has_prev
        }
    }), 200

@admin_bp.route('/users', methods=['POST'])
@jwt_required()
@roles_required('admin')
@validate_json_content_type
@handle_errors
def create_user():
    """Create a new user (admin only)"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['email', 'first_name', 'last_name', 'role']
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
    
    # Check if role exists
    role = Role.query.filter_by(name=data['role']).first()
    if not role:
        return jsonify({
            'status': 'error',
            'message': 'Invalid role.'
        }), 400
    
    try:
        # Create new user
        user = User(
            email=data['email'],
            first_name=data['first_name'],
            last_name=data['last_name'],
            phone=data.get('phone'),
            is_active=data.get('is_active', True)
        )
        
        # Generate a random password
        temp_password = auth_service.generate_api_key()[:10]  # First 10 chars of a random string
        user.set_password(temp_password)
        
        # Assign role
        user.roles.append(role)
        
        # Add to database
        db.session.add(user)
        
        # Create a default account for the user
        account = Account(
            account_number=auth_service.generate_account_number(),
            account_type='checking',
            balance=0.00,
            user_id=user.id
        )
        db.session.add(account)
        
        # Commit changes
        db.session.commit()
        
        # Send welcome email with temporary password (in production)
        # send_welcome_email(user, temp_password)
        
        return jsonify({
            'status': 'success',
            'message': 'User created successfully.',
            'data': {
                'user_id': user.id,
                'email': user.email,
                'temporary_password': temp_password  # Only returned in development
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        raise e

@admin_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
@roles_required('admin')
@handle_errors
def get_user(user_id):
    """Get user details (admin only)"""
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': 'User not found.'
        }), 404
    
    # Get user accounts
    accounts = Account.query.filter_by(user_id=user.id).all()
    
    user_data = user.to_dict()
    user_data['accounts'] = [account.to_dict() for account in accounts]
    
    return jsonify({
        'status': 'success',
        'data': user_data
    }), 200

@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
@roles_required('admin')
@validate_json_content_type
@handle_errors
def update_user(user_id):
    """Update user details (admin only)"""
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': 'User not found.'
        }), 404
    
    data = request.get_json()
    
    # Update user fields
    if 'email' in data and data['email'] != user.email:
        # Check if new email is already taken
        if User.query.filter(User.email == data['email'], User.id != user.id).first():
            return jsonify({
                'status': 'error',
                'message': 'Email already in use by another account.'
            }), 400
        user.email = data['email']
    
    if 'first_name' in data:
        user.first_name = data['first_name']
    if 'last_name' in data:
        user.last_name = data['last_name']
    if 'phone' in data:
        user.phone = data['phone']
    if 'is_active' in data:
        user.is_active = bool(data['is_active'])
    
    # Update role if provided
    if 'role' in data:
        role = Role.query.filter_by(name=data['role']).first()
        if not role:
            return jsonify({
                'status': 'error',
                'message': 'Invalid role.'
            }), 400
        
        # Remove all existing roles and add the new one
        user.roles = [role]
    
    # Update timestamps
    user.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'User updated successfully.',
            'data': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        raise e

@admin_bp.route('/users/<int:user_id>/reset-password', methods=['POST'])
@jwt_required()
@roles_required('admin')
@handle_errors
def reset_user_password(user_id):
    """Reset a user's password (admin only)"""
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': 'User not found.'
        }), 404
    
    # Generate a new random password
    new_password = auth_service.generate_api_key()[:10]  # First 10 chars of a random string
    user.set_password(new_password)
    
    try:
        db.session.commit()
        
        # In production, send an email with the new password
        # send_password_reset_email(user, new_password)
        
        return jsonify({
            'status': 'success',
            'message': 'Password reset successfully.',
            'data': {
                'user_id': user.id,
                'new_password': new_password  # Only returned in development
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        raise e

@admin_bp.route('/users/<int:user_id>/accounts', methods=['GET'])
@jwt_required()
@roles_required('admin')
@handle_errors
def list_user_accounts(user_id):
    """List all accounts for a specific user (admin only)"""
    # Verify user exists
    user = User.query.get(user_id)
    if not user:
        return jsonify({
            'status': 'error',
            'message': 'User not found.'
        }), 404
    
    # Get accounts
    accounts = Account.query.filter_by(user_id=user_id).all()
    
    return jsonify({
        'status': 'success',
        'data': [account.to_dict() for account in accounts]
    }), 200

@admin_bp.route('/transactions', methods=['GET'])
@jwt_required()
@roles_required('admin')
@handle_errors
def list_transactions():
    """List all transactions (admin only)"""
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    transaction_type = request.args.get('type')
    status = request.args.get('status')
    user_id = request.args.get('user_id', type=int)
    
    # Build query
    query = Transaction.query
    
    # Apply filters
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
            query = query.filter(Transaction.created_at >= start_date)
        except ValueError:
            return jsonify({
                'status': 'error',
                'message': 'Invalid start_date format. Use YYYY-MM-DD.'
            }), 400
    
    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
            # Add one day to include the entire end date
            end_date = end_date + timedelta(days=1)
            query = query.filter(Transaction.created_at <= end_date)
        except ValueError:
            return jsonify({
                'status': 'error',
                'message': 'Invalid end_date format. Use YYYY-MM-DD.'
            }), 400
    
    if transaction_type:
        query = query.filter_by(transaction_type=transaction_type)
    
    if status:
        query = query.filter_by(status=status)
    
    if user_id:
        # Filter transactions where the user is either sender or receiver
        query = query.join(
            Account,
            (Transaction.from_account_id == Account.id) | (Transaction.to_account_id == Account.id)
        ).filter(Account.user_id == user_id)
    
    # Order by most recent first
    query = query.order_by(Transaction.created_at.desc())
    
    # Paginate results
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    transactions = pagination.items
    
    return jsonify({
        'status': 'success',
        'data': [tx.to_dict() for tx in transactions],
        'pagination': {
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': pagination.page,
            'per_page': pagination.per_page,
            'has_next': pagination.has_next,
            'has_prev': pagination.has_prev
        }
    }), 200

@admin_bp.route('/transactions/<string:reference>', methods=['GET'])
@jwt_required()
@roles_required('admin')
@handle_errors
def get_transaction(reference):
    """Get transaction details by reference (admin only)"""
    transaction = Transaction.query.filter_by(reference=reference).first()
    
    if not transaction:
        return jsonify({
            'status': 'error',
            'message': 'Transaction not found.'
        }), 404
    
    return jsonify({
        'status': 'success',
        'data': transaction.to_dict()
    }), 200

@admin_bp.route('/dashboard/stats', methods=['GET'])
@jwt_required()
@roles_required('admin')
@handle_errors
def dashboard_stats():
    """Get dashboard statistics (admin only)"""
    # Get total number of users
    total_users = User.query.count()
    
    # Get total number of active users (last 30 days)
    active_users = User.query.filter(
        User.last_login >= (datetime.utcnow() - timedelta(days=30))
    ).count()
    
    # Get total number of accounts
    total_accounts = Account.query.count()
    
    # Get total balance across all accounts
    total_balance = db.session.query(db.func.sum(Account.balance)).scalar() or 0
    
    # Get transaction counts by type
    transaction_counts = db.session.query(
        Transaction.transaction_type,
        db.func.count(Transaction.id)
    ).group_by(Transaction.transaction_type).all()
    
    # Get transaction volume by day for the last 7 days
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    daily_volume = db.session.query(
        db.func.date(Transaction.created_at).label('date'),
        db.func.sum(Transaction.amount).label('total_amount'),
        db.func.count(Transaction.id).label('transaction_count')
    ).filter(
        Transaction.created_at >= seven_days_ago,
        Transaction.status == 'completed'
    ).group_by(
        db.func.date(Transaction.created_at)
    ).order_by(
        db.func.date(Transaction.created_at)
    ).all()
    
    return jsonify({
        'status': 'success',
        'data': {
            'users': {
                'total': total_users,
                'active': active_users,
                'new_today': User.query.filter(
                    db.func.date(User.created_at) == datetime.utcnow().date()
                ).count()
            },
            'accounts': {
                'total': total_accounts,
                'checking': Account.query.filter_by(account_type='checking').count(),
                'savings': Account.query.filter_by(account_type='savings').count()
            },
            'balance': {
                'total': float(total_balance),
                'currency': 'TND'  # Default currency
            },
            'transactions': {
                'total': Transaction.query.count(),
                'by_type': [
                    {'type': t[0], 'count': t[1]}
                    for t in transaction_counts
                ],
                'daily_volume': [
                    {
                        'date': row.date.isoformat(),
                        'total_amount': float(row.total_amount or 0),
                        'transaction_count': row.transaction_count
                    }
                    for row in daily_volume
                ]
            }
        }
    }), 200
