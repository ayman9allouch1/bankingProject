#!/usr/bin/env python3
"""
Initialize the database with the required tables and sample data.

This script will:
1. Drop all existing tables
2. Create all tables based on the models
3. Create default roles and admin user
4. Create sample data for testing

WARNING: This will delete all existing data in the database!
"""
import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Now import the app and models
from app import create_app, db
from app.models.user import User, Role, UserRole
from app.models.account import Account, Card, Transaction
from migrations.initial_migration import init_db

def main():
    """Main function to initialize the database"""
    print("=== Online Banking Application - Database Initialization ===")
    print("WARNING: This will delete all existing data in the database!")
    
    # Ask for confirmation
    confirm = input("Are you sure you want to continue? (yes/no): ")
    if confirm.lower() != 'yes':
        print("Database initialization cancelled.")
        return
    
    # Initialize the database
    init_db()
    
    print("\nDatabase initialization complete!")
    print("\nDefault login credentials:")
    print("Admin: admin@bank.com / admin123")
    print("User: client@bank.com / client123")

if __name__ == '__main__':
    main()
