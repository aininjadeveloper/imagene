# auth_verify.py
import os
import jwt
from functools import wraps
from flask import request, jsonify, g

SHARED_AUTH_SECRET = os.getenv("SHARED_AUTH_SECRET")
JWT_ALG = os.getenv("JWT_ALG", "HS256")

def require_auth(fn):
    """Decorator to require JWT authentication on routes"""
    @wraps(fn)
    def _wrap(*args, **kwargs):
        # Check for Authorization header
        bearer = request.headers.get("Authorization", "")
        if not bearer.startswith("Bearer "):
            return jsonify({
                "ok": False,
                "code": "NO_TOKEN",
                "message": "Missing Bearer token"
            }), 401
        
        # Extract token
        token = bearer.split(" ", 1)[1]
        
        try:
            # Verify JWT token
            claims = jwt.decode(
                token, 
                SHARED_AUTH_SECRET, 
                algorithms=[JWT_ALG],
                options={"require": ["sub", "exp"]},
                audience="imagegene",
                issuer="sukusuku"
            )
        except jwt.ExpiredSignatureError:
            return jsonify({
                "ok": False,
                "code": "EXPIRED",
                "message": "Login expired"
            }), 401
        except jwt.InvalidTokenError as e:
            return jsonify({
                "ok": False,
                "code": "BAD_TOKEN",
                "message": str(e)
            }), 401
        except Exception as e:
            return jsonify({
                "ok": False,
                "code": "AUTH_ERROR",
                "message": str(e)
            }), 401
        
        # Attach user info for downstream use (credits, etc.)
        g.user = {
            "id": claims["sub"],
            "email": claims.get("email"),
            "firstName": claims.get("firstName"),
            "lastName": claims.get("lastName"),
            "imagegeneCredits": claims.get("imagegeneCredits", 0)
        }
        
        return fn(*args, **kwargs)
    
    return _wrap

def get_user_from_token():
    """Extract user info from JWT token without requiring auth"""
    try:
        bearer = request.headers.get("Authorization", "")
        if not bearer.startswith("Bearer "):
            return None
            
        token = bearer.split(" ", 1)[1]
        claims = jwt.decode(
            token, 
            SHARED_AUTH_SECRET, 
            algorithms=[JWT_ALG],
            options={"require": ["sub", "exp"]},
            audience="imagegene",
            issuer="sukusuku"
        )
        
        return {
            "id": claims["sub"],
            "email": claims.get("email"),
            "firstName": claims.get("firstName"),
            "lastName": claims.get("lastName"),
            "imagegeneCredits": claims.get("imagegeneCredits", 0)
        }
    except:
        return None