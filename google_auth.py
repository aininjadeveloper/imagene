import json
import os
import uuid

import requests
from flask import Blueprint, redirect, request, url_for, flash, current_app
from flask_login import login_user, logout_user, current_user
from oauthlib.oauth2 import WebApplicationClient
from werkzeug.security import generate_password_hash

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_OAUTH_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET")
GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"

# Dynamic redirect URL based on environment
def get_redirect_url():
    if os.environ.get('REPLIT_DEV_DOMAIN'):
        return f'https://{os.environ["REPLIT_DEV_DOMAIN"]}/auth/google/callback'
    elif os.environ.get('REPLIT_DOMAINS'):
        domain = os.environ['REPLIT_DOMAINS'].split(',')[0]
        return f'https://{domain}/auth/google/callback'
    else:
        return 'http://localhost:5000/auth/google/callback'

# ALWAYS display setup instructions to the user:
redirect_url = get_redirect_url()
print(f"""To make Google authentication work:
1. Go to https://console.cloud.google.com/apis/credentials
2. Create a new OAuth 2.0 Client ID
3. Add {redirect_url} to Authorized redirect URIs

For detailed instructions, see:
https://docs.replit.com/additional-resources/google-auth-in-flask#set-up-your-oauth-app--client
""")

client = WebApplicationClient(GOOGLE_CLIENT_ID) if GOOGLE_CLIENT_ID else None

google_auth = Blueprint("google_auth", __name__)


@google_auth.route("/google")
def login():
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        flash('Google authentication is not configured', 'error')
        return redirect(url_for('auth_page'))
    
    google_provider_cfg = requests.get(GOOGLE_DISCOVERY_URL).json()
    authorization_endpoint = google_provider_cfg["authorization_endpoint"]

    request_uri = client.prepare_request_uri(
        authorization_endpoint,
        redirect_uri=get_redirect_url(),
        scope=["openid", "email", "profile"],
    )
    return redirect(request_uri)


@google_auth.route("/google/callback")
def callback():
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        flash('Google authentication is not configured', 'error')
        return redirect(url_for('auth_page'))
    
    try:
        code = request.args.get("code")
        google_provider_cfg = requests.get(GOOGLE_DISCOVERY_URL).json()
        token_endpoint = google_provider_cfg["token_endpoint"]

        token_url, headers, body = client.prepare_token_request(
            token_endpoint,
            authorization_response=request.url,
            redirect_url=get_redirect_url(),
            code=code,
        )
        token_response = requests.post(
            token_url,
            headers=headers,
            data=body,
            auth=(GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET),
        )

        client.parse_request_body_response(json.dumps(token_response.json()))

        userinfo_endpoint = google_provider_cfg["userinfo_endpoint"]
        uri, headers, body = client.add_token(userinfo_endpoint)
        userinfo_response = requests.get(uri, headers=headers, data=body)

        userinfo = userinfo_response.json()
        
        if not userinfo.get("email_verified"):
            flash('Google account email not verified', 'error')
            return redirect(url_for('auth_page'))

        users_email = userinfo["email"]
        users_name = userinfo.get("name", "")
        users_picture = userinfo.get("picture", "")
        
        # Split name into first and last
        name_parts = users_name.split(" ", 1) if users_name else ["", ""]
        first_name = name_parts[0] if len(name_parts) > 0 else ""
        last_name = name_parts[1] if len(name_parts) > 1 else ""

        User = current_app.models['User']
        db = current_app.extensions['sqlalchemy']

        # Check if user exists by email
        user = User.query.filter_by(email=users_email).first()
        
        if not user:
            # Create new user with Google info
            user = User()
            user.id = str(uuid.uuid4())  # Generate UUID for traditional users
            user.email = users_email
            user.first_name = first_name
            user.last_name = last_name
            user.profile_image_url = users_picture
            user.auth_provider = 'google'
            
            db.session.add(user)
            db.session.commit()
            
            flash(f'Welcome to ImageGene, {first_name}! You have 100 free credits to start creating.', 'success')
        else:
            # Update existing user's info if they signed up differently
            if not user.profile_image_url and users_picture:
                user.profile_image_url = users_picture
            if not user.first_name and first_name:
                user.first_name = first_name
            if not user.last_name and last_name:
                user.last_name = last_name
            user.auth_provider = 'google'
            db.session.commit()
            
            flash(f'Welcome back, {user.get_display_name()}!', 'success')

        login_user(user)
        return redirect(url_for("dashboard"))
        
    except Exception as e:
        current_app.logger.error(f"Google OAuth error: {str(e)}")
        flash('Authentication failed. Please try again.', 'error')
        return redirect(url_for('auth_page'))