from functools import wraps
from flask import jsonify, request
from flask_jwt_extended import verify_jwt_in_request, get_jwt
from http import HTTPStatus


def roles_required(*required_roles):
    """
    Decorator to check if the user has any of the required roles.
    
    Args:
        *required_roles: List of role names that are allowed to access the endpoint
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Verify JWT is present in the request
            verify_jwt_in_request()
            
            # Get the JWT claims
            claims = get_jwt()
            
            # Check if user has any of the required roles
            user_roles = claims.get('roles', [])
            
            if not any(role in user_roles for role in required_roles):
                return jsonify({
                    'status': 'error',
                    'message': 'Insufficient permissions.'
                }), HTTPStatus.FORBIDDEN
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def validate_json_content_type(f):
    """
    Decorator to validate that the request has JSON content type.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not request.is_json:
            return jsonify({
                'status': 'error',
                'message': 'Content-Type must be application/json.'
            }), HTTPStatus.UNSUPPORTED_MEDIA_TYPE
        return f(*args, **kwargs)
    return decorated_function


def handle_errors(f):
    """
    Decorator to handle exceptions and return appropriate JSON responses.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except ValueError as e:
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), HTTPStatus.BAD_REQUEST
        except Exception as e:
            # Log the error for debugging
            from flask import current_app
            current_app.logger.error(f'Error in {f.__name__}: {str(e)}', exc_info=True)
            
            return jsonify({
                'status': 'error',
                'message': 'An unexpected error occurred.'
            }), HTTPStatus.INTERNAL_SERVER_ERROR
    return decorated_function


def rate_limited(max_requests, window_seconds, by="ip"):
    """
    Decorator to limit the rate of requests to an endpoint.
    
    Args:
        max_requests: Maximum number of requests allowed in the time window
        window_seconds: Time window in seconds
        by: What to rate limit by ('ip' or 'user')
    """
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address
    
    def get_limiter_key():
        if by == 'user':
            from flask_jwt_extended import get_jwt_identity
            user_id = get_jwt_identity()
            return str(user_id) if user_id else get_remote_address()
        return get_remote_address()
    
    limiter = Limiter(
        key_func=get_limiter_key,
        storage_uri="memory://"
    )
    
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            return f(*args, **kwargs)
        
        # Apply rate limiting to the decorated function
        return limiter.limit(f"{max_requests} per {window_seconds}seconds")(decorated_function)
    
    return decorator
