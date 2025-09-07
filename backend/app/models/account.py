from datetime import datetime
from decimal import Decimal
from app import db
from sqlalchemy import CheckConstraint

class Account(db.Model):
    __tablename__ = 'accounts'
    
    id = db.Column(db.Integer, primary_key=True)
    account_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    account_type = db.Column(db.String(20), nullable=False)  # e.g., 'checking', 'savings'
    balance = db.Column(db.Numeric(15, 2), nullable=False, default=0.00)
    currency = db.Column(db.String(3), default='TND')  # TND for Tunisian Dinar
    status = db.Column(db.String(20), default='active')  # active, frozen, closed
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    cards = db.relationship('Card', backref='account', lazy=True, cascade='all, delete-orphan')
    sent_transactions = db.relationship('Transaction', 
                                      foreign_keys='Transaction.from_account_id',
                                      backref='sender_account',
                                      lazy=True)
    received_transactions = db.relationship('Transaction',
                                          foreign_keys='Transaction.to_account_id',
                                          backref='receiver_account',
                                          lazy=True)
    
    __table_args__ = (
        CheckConstraint('balance >= 0', name='check_balance_positive'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'account_number': self.account_number,
            'account_type': self.account_type,
            'balance': float(self.balance) if self.balance is not None else 0.00,
            'currency': self.currency,
            'status': self.status,
            'user_id': self.user_id
        }


class Card(db.Model):
    __tablename__ = 'cards'
    
    id = db.Column(db.Integer, primary_key=True)
    card_number = db.Column(db.String(16), unique=True, nullable=False, index=True)
    card_holder_name = db.Column(db.String(100), nullable=False)
    expiry_date = db.Column(db.Date, nullable=False)
    cvv = db.Column(db.String(4), nullable=False)
    card_type = db.Column(db.String(20))  # credit, debit
    status = db.Column(db.String(20), default='active')  # active, blocked, expired
    daily_limit = db.Column(db.Numeric(15, 2), default=5000.00)
    account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'last_four': f'**** **** **** {self.card_number[-4:]}' if self.card_number else None,
            'card_holder_name': self.card_holder_name,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'card_type': self.card_type,
            'status': self.status,
            'daily_limit': float(self.daily_limit) if self.daily_limit is not None else 0.00,
            'account_id': self.account_id
        }


class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(36), unique=True, nullable=False, index=True)
    amount = db.Column(db.Numeric(15, 2), nullable=False)
    currency = db.Column(db.String(3), default='TND')
    transaction_type = db.Column(db.String(20))  # transfer, deposit, withdrawal, payment
    status = db.Column(db.String(20), default='pending')  # pending, completed, failed, reversed
    description = db.Column(db.String(200))
    from_account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'))
    to_account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'))
    initiated_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    metadata = db.Column(db.JSON)  # Additional transaction data
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    
    # Relationships
    initiator = db.relationship('User', foreign_keys=[initiated_by])
    
    def to_dict(self):
        return {
            'id': self.id,
            'reference': self.reference,
            'amount': float(self.amount) if self.amount is not None else 0.00,
            'currency': self.currency,
            'transaction_type': self.transaction_type,
            'status': self.status,
            'description': self.description,
            'from_account': self.from_account_id,
            'to_account': self.to_account_id,
            'initiated_by': self.initiated_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }
