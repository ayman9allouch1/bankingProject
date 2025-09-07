# Online Banking Web Application

A secure, full-stack online banking application with admin and client portals.

## Features

### Client Portal
- View account balances and transaction history
- Manage debit/credit cards
- Make internal transfers
- Secure 2FA authentication

### Admin Portal
- User management (create, update, delete users)
- Transaction monitoring
- Role-based access control
- System configuration

## Tech Stack
- **Frontend**: React.js, Bootstrap 5
- **Backend**: Python Flask
- **Database**: PostgreSQL
- **Authentication**: JWT + 2FA (Email OTP)
- **Containerization**: Docker (optional)

## Prerequisites
- Python 3.8+
- Node.js 16+
- PostgreSQL 13+
- pip (Python package manager)
- npm (Node.js package manager)

## Getting Started

### Backend Setup
1. Navigate to the backend directory
2. Create a virtual environment:
   ```
   python -m venv venv
   ```
3. Activate the virtual environment:
   - Windows: `venv\Scripts\activate`
   - Unix/MacOS: `source venv/bin/activate`
4. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
5. Set up environment variables (copy .env.example to .env and update values)
6. Run database migrations:
   ```
   flask db upgrade
   ```
7. Start the development server:
   ```
   flask run
   ```

### Frontend Setup
1. Navigate to the frontend directory
2. Install dependencies:
   ```
   npm install
   ```
3. Start the development server:
   ```
   npm start
   ```

## Demo Accounts
- **Admin**: admin@bank.com / admin123
- **Client**: client@bank.com / client123

## Security Features
- JWT-based authentication
- 2FA via Email OTP
- CSRF protection
- Input sanitization
- Rate limiting
- Secure password hashing

## License
This project is licensed under the MIT License.
