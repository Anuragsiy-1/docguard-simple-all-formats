"""Authentication helpers for the DocGuard Streamlit applications.

Google sign-in uses Streamlit's OIDC integration. Phone sign-in uses Twilio
Verify, so one-time codes are issued and checked by Twilio rather than stored
by DocGuard. Provider credentials are read only from Streamlit secrets or
environment variables; they never belong in source control.
"""
from __future__ import annotations

import base64
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


import streamlit as st


PHONE_PATTERN = re.compile(r"^\+[1-9]\d{7,14}$")


def _setting(name: str, default: str = "") -> str:
    """Read a deployment setting without exposing it in the interface."""
    value = os.getenv(name, "")
    if value:
        return value.strip()
    try:
        secret = st.secrets.get(name, default)
        return str(secret).strip()
    except Exception:
        return default


def _google_configured() -> bool:
    try:
        auth = st.secrets.get("auth", {})
        return bool(auth.get("redirect_uri") and auth.get("cookie_secret") and auth.get("google", {}).get("client_id"))
    except Exception:
        return False


def _phone_configured() -> bool:
    return bool(_setting("TWILIO_ACCOUNT_SID") and _setting("TWILIO_AUTH_TOKEN") and _setting("TWILIO_VERIFY_SERVICE_SID"))


def _auth_required() -> bool:
    """Require Google sign-in in deployments, but keep an unconfigured local demo usable."""
    requested = _setting("DOCGUARD_REQUIRE_AUTH").lower()
    return requested in {"1", "true", "yes", "on"} or _google_configured()


def _google_user() -> object | None:
    user = getattr(st, "user", None)
    return user if user is not None and getattr(user, "is_logged_in", False) else None


def _twilio_verify(path: str, values: dict[str, str]) -> dict[str, object]:
    """Send a request to Twilio Verify. Phone numbers and OTPs are not logged."""
    account_sid = _setting("TWILIO_ACCOUNT_SID")
    auth_token = _setting("TWILIO_AUTH_TOKEN")
    service_sid = _setting("TWILIO_VERIFY_SERVICE_SID")
    url = f"https://verify.twilio.com/v2/Services/{service_sid}/{path}"
    token = base64.b64encode(f"{account_sid}:{auth_token}".encode()).decode()
    request = Request(
        url,
        data=urlencode(values).encode(),
        headers={"Authorization": f"Basic {token}", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=12) as response:
            return json.loads(response.read().decode())
    except HTTPError as error:
        try:
            detail = json.loads(error.read().decode()).get("message", "Phone verification was rejected.")
        except Exception:
            detail = "Phone verification was rejected."
        raise RuntimeError(str(detail)) from error
    except URLError as error:
        raise RuntimeError("Could not reach the phone verification service. Try again shortly.") from error


def _phone_login_panel() -> None:
    phone = st.text_input("Mobile number", placeholder="+919876543210", help="Use international E.164 format, beginning with +.")
    if st.button("Send verification code", type="primary", use_container_width=True):
        if not PHONE_PATTERN.fullmatch(phone.strip()):
            st.error("Enter a valid international phone number, for example +919876543210.")
        else:
            try:
                _twilio_verify("Verifications", {"To": phone.strip(), "Channel": "sms"})
                st.session_state["docguard_pending_phone"] = phone.strip()
                st.success("A one-time code was sent. It expires automatically.")
            except RuntimeError as error:
                st.error(str(error))

    pending_phone = st.session_state.get("docguard_pending_phone")
    if pending_phone:
        code = st.text_input("One-time code", type="password", max_chars=10)
        if st.button("Verify phone number", use_container_width=True):
            if not code.strip():
                st.error("Enter the code sent to your phone.")
            else:
                try:
                    result = _twilio_verify("VerificationCheck", {"To": pending_phone, "Code": code.strip()})
                    if result.get("status") == "approved":
                        st.session_state["docguard_phone_authenticated"] = True
                        st.session_state["docguard_phone_label"] = pending_phone[-4:].rjust(len(pending_phone), "•")
                        st.session_state.pop("docguard_pending_phone", None)
                        st.rerun()
                    else:
                        st.error("That code was not accepted. Request a new code and try again.")
                except RuntimeError as error:
                    st.error(str(error))


def require_authentication() -> None:
    """Stop the page unless a configured Google identity is present."""
    google_user = _google_user()
    if google_user or not _auth_required():
        return

    st.markdown("<style>.auth-shell{max-width:760px;margin:4rem auto;padding:2.25rem;border:1px solid #d9e8ec;border-radius:22px;background:linear-gradient(145deg,#fff,#f1fafb);box-shadow:0 16px 42px rgba(7,29,54,.09)}.auth-shell h1{color:#092c4a;margin:.3rem 0}.auth-shell p{color:#567080;line-height:1.6}.auth-kicker{font-family:monospace;color:#0a7e87;font-size:.75rem;letter-spacing:.08em;text-transform:uppercase}</style>", unsafe_allow_html=True)
    st.markdown("<main class='auth-shell'><div class='auth-kicker'>Protected DocGuard access</div><h1>Sign in to continue</h1><p>Sign in with your Google account. DocGuard never receives or stores your Google password.</p></main>", unsafe_allow_html=True)
    if _google_configured():
        if st.button("Continue with Google", type="primary", use_container_width=True):
            st.login("google")
    else:
        st.error("Google sign-in is not configured yet. Add the Google OAuth values to Streamlit Secrets.")
    st.stop()


def render_account_controls() -> None:
    """Show the signed-in identity and a logout option without exposing secrets."""
    google_user = _google_user()
    if not google_user:
        return
    label = getattr(google_user, "name", "Google user")
    left, right = st.columns([5, 1])
    left.caption(f"Signed in as {label}")
    with right:
        if st.button("Log out", key="docguard_logout", use_container_width=True):
            st.logout()
