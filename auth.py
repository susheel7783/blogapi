from jose import jwt, JWTError
# jose (python-jose) -> a library for creating and verifying JWTs (JSON Web Tokens).
# jwt      -> module with encode()/decode() functions to create and read tokens.
# JWTError -> the exception raised when a token is invalid, expired, tampered
#             with, or signed with the wrong key — used to catch failures.

from datetime import datetime, timedelta, timezone
# datetime  -> used to get the current date/time
# timedelta -> used to add a duration (e.g. "30 minutes") to a datetime
# timezone  -> used to make the datetime "timezone-aware" (UTC), which is
#              best practice for tokens so expiry isn't ambiguous across
#              different server/client timezones

from fastapi import HTTPException, Depends
# HTTPException -> used to return a proper HTTP error (401 Unauthorized here)
#                  when token verification fails
# Depends       -> FastAPI's dependency injection system, used here to plug
#                  verify_token into protected routes in main.py

from fastapi.security import OAuth2PasswordBearer
# OAuth2PasswordBearer -> a helper class that tells FastAPI "this API uses
# OAuth2 Bearer token authentication". It doesn't do any auth logic itself —
# it just tells FastAPI how to LOOK for the token in the request (in the
# "Authorization: Bearer <token>" header), and powers the "Authorize" button
# in the auto-generated Swagger docs (/docs).


# ── Config Constants ─────────────────────────────────────────────────────
SECRET_KEY = "mysecret"
# The secret key used to SIGN and VERIFY tokens.
# Anyone with this key can forge valid tokens, so in a real app this should
# be a long random string stored in an environment variable — NOT hardcoded
# in source code (same reasoning as your DB password).

ALGORITH = "HS256"
# (Note: typo — should ideally be "ALGORITHM")
# HS256 = HMAC using SHA-256. This is the signing algorithm used to create
# the token's signature, ensuring the token wasn't tampered with.
# It's a "symmetric" algorithm — the same SECRET_KEY is used to both sign
# and verify the token.

ACCESS_TOKEN_EXPIRE_MINUTES = 30
# How long a token stays valid after being issued, in minutes.
# After 30 minutes, the token will fail verification even if otherwise valid.


# ── OAuth2 Scheme ─────────────────────────────────────────────────────────
oauth2_schema = OAuth2PasswordBearer(tokenUrl="login")
# Declares WHERE clients should go to get a token — here, "login" refers to
# your /login endpoint in main.py. This is mainly used for documentation
# purposes (so /docs knows which endpoint issues tokens) and to extract the
# token from the Authorization header automatically when used with Depends().


# ── Token Creation ────────────────────────────────────────────────────────
def create_token(data: dict):
    # Takes a dictionary of claims to embed in the token
    # (e.g. {"user": "admin"} from main.py's /login route).

    to_encode = data.copy()
    # Copy the input dict so we don't mutate the original dictionary
    # passed in by the caller (good practice — avoids side effects).

    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    # Calculate the exact expiry timestamp:
    # current UTC time + 30 minutes.

    to_encode.update({"exp": expire})
    # Add the expiry timestamp into the payload as the "exp" claim.
    # "exp" is a STANDARD JWT claim name — jwt.decode() automatically checks
    # this field and raises an error if the token has expired.

    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITH)
    # Encodes (signs) the payload into a JWT string using SECRET_KEY and
    # the HS256 algorithm. This returns the actual token string that gets
    # sent back to the client, e.g.:
    # "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."


# ── Token Verification ────────────────────────────────────────────────────
def verify_token(token: str = Depends(oauth2_schema)):
    # This function is used as a DEPENDENCY in protected routes
    # (e.g. Depends(verify_token) in main.py).
    # FastAPI automatically extracts the Bearer token from the incoming
    # request's Authorization header (via oauth2_schema) and passes it here
    # as the `token` argument — you don't manually parse headers yourself.

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=ALGORITH)
        # Decodes and verifies the token:
        #   - checks the signature matches (using SECRET_KEY + algorithm)
        #   - checks it hasn't expired (via the "exp" claim)
        # If either check fails, this raises a JWTError.

        return payload
        # Returns the decoded payload (e.g. {"user": "admin", "exp": ...}).
        # In main.py routes, this becomes the `user` variable
        # (e.g. user = Depends(verify_token)), though it's currently unused
        # beyond just confirming the token is valid.

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid Token")
        # If decoding/verification fails for ANY reason (expired, tampered,
        # wrong signature, malformed), return a 401 Unauthorized response
        # instead of letting the raw exception crash the request.