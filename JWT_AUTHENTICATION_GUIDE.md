# JWT Authentication Integration Guide for ImageGene

## Overview

ImageGene now supports secure JWT-based authentication using HS256 shared secrets. This enables seamless integration with your main sukusuku.ai application while maintaining backward compatibility with existing session-based authentication.

## Quick Setup

### 1. Generate Shared Secrets

Run these commands to generate cryptographically secure secrets:

```bash
# Generate SHARED_AUTH_SECRET (for JWT signing/verification)
python3 -c "import secrets; print('SHARED_AUTH_SECRET=' + secrets.token_hex(64))"

# Generate SECRET_KEY (for Flask sessions)
python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(64))"
```

### 2. Add to Environment

Add these secrets to your Replit environment or `.env` file:

```bash
SHARED_AUTH_SECRET=your-128-char-hex-secret-for-jwt-signing
SECRET_KEY=your-128-char-hex-secret-for-flask-sessions
JWT_ALG=HS256
```

### 3. Main Site Integration

#### Node.js/Express Example

```javascript
const jwt = require('jsonwebtoken');

// Generate JWT token for ImageGene
const generateImageGeneToken = (user) => {
  const payload = {
    sub: user.id,                      // User ID (required)
    email: user.email,                 // User email
    firstName: user.firstName,         // User first name
    lastName: user.lastName,           // User last name
    imagegeneCredits: user.credits,    // Available credits
    aud: 'imagegene',                 // Audience (required)
    iss: 'sukusuku',                  // Issuer (required)
    exp: Math.floor(Date.now()/1000) + 3600, // Expires in 1 hour
    iat: Math.floor(Date.now()/1000)  // Issued at
  };
  
  return jwt.sign(payload, process.env.SHARED_AUTH_SECRET, {algorithm: 'HS256'});
};

// Redirect to ImageGene with authentication
app.get('/open-imagegene', (req, res) => {
  const token = generateImageGeneToken(req.user);
  res.redirect(`https://your-imagegene-url.replit.app?token=${token}`);
});
```

#### Python/Django Example

```python
import jwt
import time
from django.conf import settings

def generate_imagegene_token(user):
    payload = {
        'sub': str(user.id),
        'email': user.email,
        'firstName': user.first_name,
        'lastName': user.last_name,
        'imagegeneCredits': user.imagegene_credits,
        'aud': 'imagegene',
        'iss': 'sukusuku',
        'exp': int(time.time()) + 3600,
        'iat': int(time.time())
    }
    
    return jwt.encode(payload, settings.SHARED_AUTH_SECRET, algorithm='HS256')

def open_imagegene(request):
    token = generate_imagegene_token(request.user)
    return redirect(f'https://your-imagegene-url.replit.app?token={token}')
```

## API Endpoints

### Protected Endpoints

#### GET /api/auth/status
Test endpoint to verify JWT authentication.

**Headers:**
```
Authorization: Bearer <jwt_token>
```

**Response (200):**
```json
{
  "ok": true,
  "message": "Authentication successful",
  "user": {
    "id": "user_123",
    "email": "user@sukusuku.ai",
    "firstName": "John",
    "lastName": "Doe",
    "imagegeneCredits": 100
  }
}
```

#### GET /api/auth/user
Get authenticated user details.

**Headers:**
```
Authorization: Bearer <jwt_token>
```

**Response (200):**
```json
{
  "ok": true,
  "user": {
    "id": "user_123",
    "email": "user@sukusuku.ai",
    "firstName": "John",
    "lastName": "Doe",
    "imagegeneCredits": 100
  }
}
```

### Error Responses

#### 401 - Missing Token
```json
{
  "ok": false,
  "code": "NO_TOKEN",
  "message": "Missing Bearer token"
}
```

#### 401 - Expired Token
```json
{
  "ok": false,
  "code": "EXPIRED",
  "message": "Login expired"
}
```

#### 401 - Invalid Token
```json
{
  "ok": false,
  "code": "BAD_TOKEN",
  "message": "Invalid token format or signature"
}
```

## JWT Token Requirements

### Required Claims

- `sub`: User ID (string)
- `exp`: Expiration timestamp (integer, Unix timestamp)
- `aud`: Must be "imagegene" (string)
- `iss`: Must be "sukusuku" (string)

### Optional Claims

- `email`: User email address
- `firstName`: User first name
- `lastName`: User last name
- `imagegeneCredits`: Available credits (integer)
- `iat`: Issued at timestamp

### Example Token Payload

```json
{
  "sub": "user_abc123",
  "email": "john.doe@sukusuku.ai",
  "firstName": "John",
  "lastName": "Doe",
  "imagegeneCredits": 75,
  "aud": "imagegene",
  "iss": "sukusuku",
  "exp": 1692345600,
  "iat": 1692342000
}
```

## Testing

Use the included test scripts to verify your integration:

```bash
# Simple JWT authentication test
python test_jwt_simple.py

# Comprehensive JWT test suite
python test_jwt_auth.py

# Demo integration examples
python demo_integration.py
```

### Example Test Output (Success)
```
🔐 JWT Authentication Test
========================================
✅ Secret loaded: 128 characters
✅ Generated JWT token: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

🔒 Testing /api/auth/status
   Status: 200
   ✅ Success: Authentication successful
   👤 User: Test User
   💰 Credits: 100

🔒 Testing /api/auth/user
   Status: 200
   ✅ Success: Authenticated
   👤 User: Test User
   💰 Credits: 100
```

## Security Considerations

1. **Secret Management**: Store `SHARED_AUTH_SECRET` securely in both applications
2. **Token Expiration**: Set reasonable expiration times (recommended: 1 hour)
3. **HTTPS Only**: Always use HTTPS in production for token transmission
4. **Audience Validation**: Ensure tokens are intended for ImageGene (`aud: "imagegene"`)
5. **Issuer Validation**: Verify tokens come from sukusuku.ai (`iss: "sukusuku"`)

## Backward Compatibility

The JWT authentication system maintains full backward compatibility with existing session-based authentication. Users can continue to authenticate using the manual login form while new JWT-based authentication is available for main site integration.

## Common Issues

### Token Not Working
- Verify `SHARED_AUTH_SECRET` is identical in both applications
- Check token expiration time
- Ensure `aud` and `iss` claims are correct

### 404 Errors
- Confirm ImageGene is running and accessible
- Verify API endpoint URLs are correct

### 500 Errors
- Check server logs for JWT validation errors
- Ensure PyJWT package is installed