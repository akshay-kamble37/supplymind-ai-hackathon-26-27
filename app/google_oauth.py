"""Google OpenID Connect authorization-code sign-in.

The callback validates the signed ID token (issuer, audience, expiry, nonce and
signature) before linking a verified Google email to a SupplyMind account.
No Google access or refresh token is persisted.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import time
import urllib.parse
import urllib.request

import jwt
from fastapi import Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from .db import AuthIdentity, User, now
from .main import app, db, PH, login_cookie, email, error, HOSTED, PROD

STATE_COOKIE = "supplymind_google_state"
GOOGLE_AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
GOOGLE_CERTS = "https://www.googleapis.com/oauth2/v3/certs"


def settings():
    if os.getenv("ENABLE_GOOGLE_OIDC", "false").lower() != "true":
        error(503, "Google sign-in is disabled")
    client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()
    redirect_uri = os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "").strip()
    if not client_id or not client_secret or not redirect_uri:
        error(503, "Google sign-in is not configured")
    parsed = urllib.parse.urlsplit(redirect_uri)
    if parsed.scheme not in ({"https"} if HOSTED or PROD else {"https", "http"}):
        error(503, "Google sign-in redirect URI must use HTTPS")
    if (not parsed.netloc or parsed.username or parsed.password or parsed.fragment
            or parsed.query or parsed.path != "/api/v1/auth/google/callback"):
        error(503, "Google sign-in redirect URI must target the registered callback path")
    return client_id, client_secret, redirect_uri


def secure_cookie():
    return HOSTED or PROD


@app.get("/api/v1/auth/google/start")
def google_start():
    try:
        client_id, _, redirect_uri = settings()
    except Exception:
        return RedirectResponse("/?auth_error=google_not_configured", status_code=303)
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "prompt": "select_account",
    }
    response = RedirectResponse(GOOGLE_AUTH + "?" + urllib.parse.urlencode(params), status_code=302)
    response.set_cookie(
        STATE_COOKIE, state + "." + nonce + "." + verifier, max_age=600, httponly=True,
        secure=secure_cookie(), samesite="lax", path="/api/v1/auth/google",
    )
    return response


def exchange_code(code: str, client_id: str, client_secret: str, redirect_uri: str, verifier: str):
    payload = urllib.parse.urlencode({
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
        "code_verifier": verifier,
    }).encode()
    request = urllib.request.Request(
        GOOGLE_TOKEN, data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=8) as response:
        data = json.loads(response.read(65536))
    token = data.get("id_token")
    if not isinstance(token, str) or len(token) > 20000:
        raise ValueError("Missing Google ID token")
    return token


def verified_claims(token: str, client_id: str, nonce: str):
    client = jwt.PyJWKClient(GOOGLE_CERTS, cache_jwk_set=True, lifespan=300, timeout=5)
    signing_key = client.get_signing_key_from_jwt(token)
    claims = jwt.decode(
        token, signing_key.key, algorithms=["RS256"], audience=client_id,
        issuer=["https://accounts.google.com", "accounts.google.com"],
        options={"require": ["exp", "iat", "sub", "aud", "iss"]},
        leeway=60,
    )
    if not secrets.compare_digest(str(claims.get("nonce", "")), nonce):
        raise ValueError("Invalid OpenID Connect nonce")
    verified = claims.get("email_verified") is True or claims.get("email_verified") == "true"
    if not verified:
        raise ValueError("Google email is not verified")
    subject = claims.get("sub")
    address = claims.get("email")
    name = claims.get("name") or (address.split("@", 1)[0] if isinstance(address, str) else "Google user")
    if not isinstance(subject, str) or not subject or len(subject) > 255:
        raise ValueError("Invalid Google subject")
    if not isinstance(address, str):
        raise ValueError("Missing verified Google email")
    return subject, email(address), str(name)[:120]


@app.get("/api/v1/auth/google/callback")
def google_callback(request: Request, code: str = "", state: str = "", error_code: str = "", s=Depends(db, scope="function")):
    response = RedirectResponse("/", status_code=303)
    cookie = request.cookies.get(STATE_COOKIE, "")
    response.delete_cookie(STATE_COOKIE, path="/api/v1/auth/google", secure=secure_cookie(), httponly=True, samesite="lax")
    try:
        if error_code or not code or len(code) > 4096 or not state or len(state) > 256 or cookie.count(".") != 2:
            raise ValueError("Google authorization was not completed")
        expected_state, nonce, verifier = cookie.split(".", 2)
        if not secrets.compare_digest(state, expected_state):
            raise ValueError("Invalid OAuth state")
        client_id, client_secret, redirect_uri = settings()
        token = exchange_code(code, client_id, client_secret, redirect_uri, verifier)
        subject, address, name = verified_claims(token, client_id, nonce)
    except Exception:
        # Do not leak OAuth codes, token claims, provider responses or account existence.
        response = RedirectResponse("/?auth_error=google_signin_failed", status_code=303)
        response.delete_cookie(STATE_COOKIE, path="/api/v1/auth/google", secure=secure_cookie(), httponly=True, samesite="lax")
        return response

    identity = s.scalar(select(AuthIdentity).where(
        AuthIdentity.provider == "google", AuthIdentity.subject == subject
    ))
    if identity:
        account = s.get(User, identity.user_id)
        if not account or account.email != address:
            response = RedirectResponse("/?auth_error=google_signin_failed", status_code=303)
            response.delete_cookie(STATE_COOKIE, path="/api/v1/auth/google", secure=secure_cookie(), httponly=True, samesite="lax")
            return response
    else:
        account = s.scalar(select(User).where(User.email == address))
        if account is None:
            account = User(
                email=address, name=name,
                password_hash=PH.hash(secrets.token_urlsafe(48)),
                email_verified_at=now(),
            )
            s.add(account)
            s.flush()
        else:
            # A verified Google mailbox is sufficient to link this exact address.
            account.email_verified_at = account.email_verified_at or now()
        s.add(AuthIdentity(user_id=account.id, provider="google", subject=subject))
        s.flush()

    login_cookie(s, account, response, same_site='lax')
    return response
