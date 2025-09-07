from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import or_
from datetime import datetime

from app import db
from app.models.user import User
from app.models.account import Account, Card, Transaction
from app.utils.decorators import handle_errors, validate_json_content_type, rate_limited
from app.services.auth_service import AuthService

# Create the accounts blueprint
accounts_bp = Blueprint('accounts', __name__)

auth_service = AuthService()

@accounts_bp.route('', methods=['GET'])
@jwt_required()
@handle_errors
def get_accounts():
    """Get all accounts for the current user"""
    current_user_id = get_jwt_identity()
    
    # Get query parameters for filtering
    account_type = request.args.get('type')
    status = request.args.get('status')
    
    # Build query
    query = Account.query.filter_by(user_id=current_user_id)
    
    if account_type:
        query = query.filter_by(account_type=account_type)
    if status:
        query = query.filter_by(status=status)
    
    accounts = query.all()
    
    return jsonify({
        'status': 'success',
        'data': [account.to_dict() for account in accounts]
    }), 200

@accounts_bp.route('/<int:account_id>', methods=['GET'])
@jwt_required()
@handle_errors
def get_account(account_id):
    """Get details of a specific account"""
    current_user_id = get_jwt_identity()
    
    account = Account.query.filter_by(id=account_id, user_id=current_user_id).first()
    
    if not account:
        return jsonify({
            'status': 'error',
            'message': 'Account not found or access denied.'
        }), 404
    
    return jsonify({
        'status': 'success',
        'data': account.to_dict()
    }), 200

@accounts_bp.route('/<int:account_id>/transactions', methods=['GET'])
@jwt_required()
@handle_errors
def get_account_transactions(account_id):
    """Get transactions for a specific account"""
    current_user_id = get_jwt_identity()
    
    # Verify the account belongs to the user
    account = Account.query.filter_by(id=account_id, user_id=current_user_id).first()
    if not account:
        return jsonify({
            'status': 'error',
            'message': 'Account not found or access denied.'
        }), 404
    
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    transaction_type = request.args.get('type')
    
    # Build query
    query = Transaction.query.filter(
        or_(
            Transaction.from_account_id == account_id,
            Transaction.to_account_id == account_id
        )
    )
    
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
            query = query.filter(Transaction.created_at <= end_date)
        except ValueError:
            return jsonify({
                'status': 'error',
                'message': 'Invalid end_date format. Use YYYY-MM-DD.'
            }), 400
    
    if transaction_type:
        query = query.filter_by(transaction_type=transaction_type)
    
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

@accounts_bp.route('/transfer', methods=['POST'])
@jwt_required()
@validate_json_content_type
@handle_errors
@rate_limited(5, 60)  # 5 requests per minute
@rate_limited(100, 3600)  # 100 requests per hour
def transfer_funds():
    """Transfer funds between accounts"""
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['from_account_id', 'to_account_number', 'amount', 'description']
    for field in required_fields:
        if field not in data:
            return jsonify({
                'status': 'error',
                'message': f'{field} is required.'
            }), 400
    
    # Get accounts
    from_account = Account.query.filter_by(
        id=data['from_account_id'],
        user_id=current_user_id
    ).first()
    
    if not from_account:
        return jsonify({
            'status': 'error',
            'message': 'Source account not found or access denied.'
        }), 404
    
    to_account = Account.query.filter_by(
        account_number=data['to_account_number']
    ).first()
    
    if not to_account:
        return jsonify({
            'status': 'error',
            'message': 'Destination account not found.'
        }), 404
    
    # Validate amount
    try:
        amount = float(data['amount'])
        if amount <= 0:
            raise ValueError('Amount must be positive.')
    except (ValueError, TypeError):
        return jsonify({
            'status': 'error',
            'message': 'Invalid amount.'
        }), 400
    
    # Check sufficient balance
    if from_account.balance < amount:
        return jsonify({
            'status': 'error',
            'message': 'Insufficient funds.'
        }), 400
    
    # Start database transaction
    try:
        # Create transaction record
        transaction = Transaction(
            reference=auth_service.generate_api_key(),
            amount=amount,
            currency=from_account.currency,
            transaction_type='transfer',
            status='pending',
            description=data['description'],
            from_account_id=from_account.id,
            to_account_id=to_account.id,
            initiated_by=current_user_id,
            metadata={
                'ip_address': request.remote_addr,
                'user_agent': request.user_agent.string if request.user_agent else None
            }
        )
        
        # Update account balances
        from_account.balance -= amount
        to_account.balance += amount
        
        # Mark transaction as completed
        transaction.status = 'completed'
        transaction.completed_at = datetime.utcnow()
        
        # Save changes
        db.session.add(transaction)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Transfer completed successfully.',
            'data': {
                'transaction_id': transaction.id,
                'reference': transaction.reference,
                'from_account': from_account.account_number,
                'to_account': to_account.account_number,
                'amount': float(amount),
                'currency': from_account.currency,
                'new_balance': float(from_account.balance)
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        raise e

@accounts_bp.route('/cards', methods=['GET'])
@jwt_required()
@handle_errors
def get_cards():
    """Get all cards for the current user"""
    current_user_id = get_jwt_identity()
    
    # Get all accounts for the user
    accounts = Account.query.filter_by(user_id=current_user_id).all()
    account_ids = [account.id for account in accounts]
    
    # Get all cards for these accounts
    cards = Card.query.filter(Card.account_id.in_(account_ids)).all()
    
    return jsonify({
        'status': 'success',
        'data': [card.to_dict() for card in cards]
    }), 200

@accounts_bp.route('/cards/<int:card_id>', methods=['GET'])
@jwt_required()
@handle_errors
def get_card(card_id):
    """Get details of a specific card"""
    current_user_id = get_jwt_identity()
    
    # Get the card with account verification
    card = db.session.query(Card).join(Account).filter(
        Card.id == card_id,
        Account.user_id == current_user_id
    ).first()
    
    if not card:
        return jsonify({
            'status': 'error',
            'message': 'Card not found or access denied.'
        }), 404
    
    return jsonify({
        'status': 'success',
        'data': card.to_dict()
    }), 200

@accounts_bp.route('/cards/<int:card_id>/transactions', methods=['GET'])
@jwt_required()
@handle_errors
def get_card_transactions(card_id):
    """Get transactions for a specific card"""
    current_user_id = get_jwt_identity()
    
    # Verify the card belongs to the user
    card = db.session.query(Card).join(Account).filter(
        Card.id == card_id,
        Account.user_id == current_user_id
    ).first()
    
    if not card:
        return jsonify({
            'status': 'error',
            'message': 'Card not found or access denied.'
        }), 404
    
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    # Get transactions for this card
    transactions = Transaction.query.filter_by(
        metadata={'card_id': card_id}
    ).order_by(
        Transaction.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'status': 'success',
        'data': [tx.to_dict() for tx in transactions.items],
        'pagination': {
            'total': transactions.total,
            'pages': transactions.pages,
            'current_page': transactions.page,
            'per_page': transactions.per_page,
            'has_next': transactions.has_next,
            'has_prev': transactions.has_prev
        }
    }), 200
