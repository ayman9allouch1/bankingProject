""
Initial database migration for the Online Banking Application.
This script creates all necessary tables and seeds initial data.
"""
from app import create_app, db
from app.models.user import User, Role, UserRole
from app.models.account import Account, Card, Transaction
from datetime import datetime, timedelta
import random
import string

def create_roles():
    """Create default user roles"""
    roles = [
        {'name': 'admin', 'description': 'Administrator with full access'},
        {'name': 'manager', 'description': 'Bank manager with elevated privileges'},
        {'name': 'teller', 'description': 'Bank teller with limited access'},
        {'name': 'user', 'description': 'Regular bank customer'}
    ]
    
    for role_data in roles:
        role = Role.query.filter_by(name=role_data['name']).first()
        if not role:
            role = Role(**role_data)
            db.session.add(role)
    
    db.session.commit()

def create_admin_user():
    """Create the default admin user"""
    from werkzeug.security import generate_password_hash
    
    # Check if admin already exists
    admin = User.query.filter_by(email='admin@bank.com').first()
    if admin:
        return admin
    
    # Create admin user
    admin = User(
        email='admin@bank.com',
        first_name='Admin',
        last_name='User',
        phone='+21620000000',
        is_active=True,
        password_hash=generate_password_hash('admin123')
    )
    
    # Assign admin role
    admin_role = Role.query.filter_by(name='admin').first()
    if admin_role:
        admin.roles.append(admin_role)
    
    db.session.add(admin)
    db.session.commit()
    
    return admin

def create_demo_user():
    """Create a demo user for testing"""
    from werkzeug.security import generate_password_hash
    
    # Check if demo user already exists
    demo_user = User.query.filter_by(email='client@bank.com').first()
    if demo_user:
        return demo_user
    
    # Create demo user
    demo_user = User(
        email='client@bank.com',
        first_name='John',
        last_name='Doe',
        phone='+21650000000',
        is_active=True,
        password_hash=generate_password_hash('client123')
    )
    
    # Assign user role
    user_role = Role.query.filter_by(name='user').first()
    if user_role:
        demo_user.roles.append(user_role)
    
    db.session.add(demo_user)
    db.session.commit()
    
    return demo_user

def create_sample_accounts(user):
    """Create sample accounts for a user"""
    from app.utils.helpers import generate_account_number
    
    # Create checking account
    checking_account = Account(
        account_number=generate_account_number(),
        account_type='checking',
        balance=5000.00,
        currency='TND',
        status='active',
        user_id=user.id
    )
    
    # Create savings account
    savings_account = Account(
        account_number=generate_account_number(),
        account_type='savings',
        balance=15000.00,
        currency='TND',
        status='active',
        user_id=user.id
    )
    
    db.session.add(checking_account)
    db.session.add(savings_account)
    db.session.commit()
    
    return checking_account, savings_account

def create_sample_cards(account):
    """Create sample cards for an account"""
    from app.utils.helpers import generate_card_number
    
    # Generate expiry date 3 years from now
    expiry_date = datetime.utcnow() + timedelta(days=365*3)
    
    # Create debit card
    debit_card = Card(
        card_number=generate_card_number('4532'),
        card_holder_name=f"{account.owner.first_name} {account.owner.last_name}",
        expiry_date=expiry_date,
        cvv='123',
        card_type='debit',
        status='active',
        daily_limit=5000.00,
        account_id=account.id
    )
    
    db.session.add(debit_card)
    db.session.commit()
    
    return debit_card

def create_sample_transactions(account, count=20):
    """Create sample transactions for an account"""
    from app.utils.helpers import generate_reference
    
    transaction_types = ['transfer', 'deposit', 'withdrawal', 'payment']
    statuses = ['completed', 'pending', 'failed']
    descriptions = [
        'Grocery store', 'Restaurant', 'Online shopping', 'Utility bill',
        'Salary', 'ATM withdrawal', 'Bank transfer', 'Mobile recharge'
    ]
    
    transactions = []
    
    for i in range(count):
        # Random date within the last 30 days
        days_ago = random.randint(0, 30)
        created_at = datetime.utcnow() - timedelta(days=days_ago)
        
        # Random amount between 10 and 2000
        amount = round(random.uniform(10, 2000), 2)
        
        # Random transaction type and status
        transaction_type = random.choice(transaction_types)
        status = random.choice(statuses)
        
        # Create transaction
        transaction = Transaction(
            reference=generate_reference(),
            amount=amount,
            currency='TND',
            transaction_type=transaction_type,
            status=status,
            description=f"{random.choice(descriptions)} - {created_at.strftime('%Y-%m-%d')}",
            from_account_id=account.id if transaction_type in ['transfer', 'withdrawal'] else None,
            to_account_id=account.id if transaction_type in ['transfer', 'deposit'] else None,
            initiated_by=account.user_id,
            created_at=created_at,
            completed_at=created_at + timedelta(minutes=5) if status == 'completed' else None,
            metadata={
                'ip_address': f"192.168.1.{random.randint(1, 255)}",
                'location': 'Tunis, Tunisia',
                'device': random.choice(['Web', 'Mobile App', 'ATM'])
            }
        )
        
        transactions.append(transaction)
    
    db.session.add_all(transactions)
    db.session.commit()
    
    return transactions

def create_sample_data():
    """Create sample data for development and testing"""
    # Create admin user
    admin = create_admin_user()
    
    # Create demo user
    demo_user = create_demo_user()
    
    # Create sample accounts for demo user
    checking_account, savings_account = create_sample_accounts(demo_user)
    
    # Create sample cards
    debit_card = create_sample_cards(checking_account)
    
    # Create sample transactions
    create_sample_transactions(checking_account, count=30)
    create_sample_transactions(savings_account, count=15)
    
    print("Sample data created successfully!")

def init_db():
    """Initialize the database"""
    app = create_app()
    
    with app.app_context():
        # Drop all tables and recreate them
        db.drop_all()
        db.create_all()
        
        # Create default roles
        create_roles()
        
        # Create sample data
        create_sample_data()
        
        print("Database initialized successfully!")

if __name__ == '__main__':
    init_db()
