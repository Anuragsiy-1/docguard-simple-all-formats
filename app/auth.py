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


def current_user_profile() -> dict[str, str]:
    """Return a stable issuer identity without exposing OAuth tokens.

    Google provides a verified email for the configured OIDC scope. The local
    development fallback is deliberately separate, so development documents
    never become visible under a real user's account after deployment.
    """
    user = _google_user()
    if not user:
        return {"id": "local-development", "name": "Local development user"}
    getter = getattr(user, "get", None)
    email = str(getter("email", "") if getter else getattr(user, "email", "")).strip().lower()
    subject = str(getter("sub", "") if getter else getattr(user, "sub", "")).strip()
    name = str(getter("name", "") if getter else getattr(user, "name", "")).strip()
    return {"id": email or subject or "google-user", "name": name or email or "Google user"}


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

    st.markdown("""<style>
    [data-testid="stAppViewContainer"]{background:#07172d;}
    [data-testid="stHeader"]{background:transparent;}
    [data-testid="stMain"]{background:radial-gradient(circle at 12% 8%,rgba(35,177,180,.35),transparent 24rem),radial-gradient(circle at 87% 88%,rgba(111,92,241,.34),transparent 28rem),radial-gradient(circle at 82% 18%,rgba(18,108,173,.32),transparent 22rem),linear-gradient(135deg,#07172d 0%,#0b3452 48%,#102d63 100%);min-height:100vh;}
    [data-testid="stMainBlockContainer"]{max-width:720px;padding-top:clamp(4rem,14vh,9rem);}
    .auth-shell{position:relative;overflow:hidden;max-width:500px;margin:0 auto 1rem;padding:3.1rem 3rem 2.35rem;border:1px solid rgba(218,249,255,.30);border-radius:30px;background:linear-gradient(135deg,rgba(255,255,255,.16),rgba(255,255,255,.055));box-shadow:0 28px 80px rgba(0,7,30,.36),inset 0 1px 0 rgba(255,255,255,.22);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);color:#f6feff;}
    .auth-shell:before{content:'';position:absolute;inset:auto -16% -32% auto;width:15rem;height:15rem;border-radius:50%;background:radial-gradient(circle,rgba(108,230,223,.38),transparent 67%);filter:blur(3px);pointer-events:none;}.auth-mark{display:grid;place-items:center;width:68px;height:68px;margin:0 auto 1.55rem;border:1px solid rgba(220,255,255,.42);border-radius:22px;background:rgba(238,255,255,.12);box-shadow:inset 0 1px 1px rgba(255,255,255,.28),0 12px 30px rgba(0,0,0,.13);font-size:1.75rem;color:#b8fffa}.auth-shell h1{position:relative;color:#fff;margin:.38rem 0 .6rem;text-align:center;font-size:2rem;letter-spacing:-.8px}.auth-shell p{position:relative;max-width:355px;margin:0 auto;text-align:center;color:rgba(235,250,255,.77);line-height:1.6;font-size:.91rem}.auth-kicker{position:relative;text-align:center;font-family:'DM Mono',monospace;color:#a8fff6;font-size:.7rem;letter-spacing:.13em;text-transform:uppercase}.auth-footnote{position:relative;margin-top:1.35rem!important;font-size:.73rem!important;color:rgba(218,242,249,.60)!important}
    div.stButton:has(button[kind="primary"]){max-width:500px;margin:0 auto;}div.stButton>button[kind="primary"]{position:relative;overflow:hidden;min-height:3.35rem;border:1px solid rgba(227,255,255,.42)!important;border-radius:14px!important;background:rgba(237,255,255,.12)!important;color:#fff!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.25),0 12px 26px rgba(2,12,35,.20)!important;backdrop-filter:blur(15px);font-size:.95rem!important;font-weight:750!important;letter-spacing:.01em;transition:transform .18s ease,background .18s ease,border-color .18s ease,box-shadow .18s ease!important;}div.stButton>button[kind="primary"]:before{content:'G';display:inline-grid;place-items:center;width:1.35rem;height:1.35rem;margin-right:.65rem;border-radius:50%;background:rgba(255,255,255,.90);color:#155179;font-family:Arial,sans-serif;font-size:.78rem;font-weight:800;vertical-align:middle;}div.stButton>button[kind="primary"]:hover{transform:translateY(-2px);background:rgba(220,255,252,.22)!important;border-color:#a5fff7!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.35),0 17px 34px rgba(2,12,35,.28)!important;}div.stButton>button[kind="primary"]:focus-visible{outline:3px solid rgba(164,255,247,.7)!important;outline-offset:3px;}
    @media(max-width:600px){[data-testid="stMainBlockContainer"]{padding-top:3.5rem;padding-left:1.1rem;padding-right:1.1rem}.auth-shell{padding:2.55rem 1.55rem 2rem;border-radius:25px}.auth-shell h1{font-size:1.76rem;}}
    </style>""", unsafe_allow_html=True)
    st.markdown("<main class='auth-shell'><div class='auth-mark' aria-hidden='true'>◈</div><div class='auth-kicker'>DocGuard secure access</div><h1>Trust starts here.</h1><p>Sign in securely with Google to open the document integrity workspace.</p><p class='auth-footnote'>Your Google password is never shared with or stored by DocGuard.</p></main>", unsafe_allow_html=True)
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
