# Authentication

## Overview

Authentication in Open Incursion is handled by `src/security/auth.py` (`AuthManager`) and `src/security/session_security.py` (`SessionManager`), using Python 3.10+ stdlib (`hashlib`, `hmac`, `secrets`).

## Controls

- **Password / Secret Hashing:** Uses salted cryptographic hashing (PBKDF2-HMAC-SHA256) and constant-time comparison (`hmac.compare_digest`) to prevent timing side-channels.
- **Session Lifecycle (`SessionManager`):**
  - Generates high-entropy tokens via `secrets.token_urlsafe`.
  - Enforces absolute TTL and idle expiration.
  - Supports explicit session revocation and rotation on privilege changes.
- **OAuth / Redirect Safety (`src/open_incursion/config/urls.py`):**
  - `UrlConfig.is_safe_redirect` restricts redirects to relative paths (excluding `//`) or allowlisted hosts (`127.0.0.1`, `localhost`, or configured `base_url` host).
  - `UrlConfig.sanitize_callback_url` rejects callback URLs containing `token=`, `secret=`, `key=`, or `password=` in query parameters.
- **Zero Hardcoded Credentials:** All API keys and tokens are loaded from environment variables via `SecretManager` / `CredentialManager` and redacted in logs.
