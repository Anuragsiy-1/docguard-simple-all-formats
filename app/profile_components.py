"""Authenticated issuer profile view for the DocGuard Streamlit service."""
from __future__ import annotations

import html
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import streamlit as st


MAX_PROFILE_PHOTO_MB = 2


def _connection(registry: Any) -> sqlite3.Connection:
    """Open the service database directly for Cloud hot-reload compatibility."""
    path = Path(registry.path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE IF NOT EXISTS user_profiles (owner_id TEXT PRIMARY KEY, display_name TEXT NOT NULL, bio TEXT NOT NULL DEFAULT '', photo BLOB, photo_mime TEXT, updated_at TEXT NOT NULL)")
    columns = {row[1] for row in connection.execute("PRAGMA table_info(documents)")}
    if "owner_id" not in columns:
        connection.execute("ALTER TABLE documents ADD COLUMN owner_id TEXT")
    if "owner_name" not in columns:
        connection.execute("ALTER TABLE documents ADD COLUMN owner_name TEXT")
    connection.commit()
    return connection


def _profile_data(registry: Any, owner_id: str) -> tuple[dict[str, Any], list[dict[str, str]]]:
    with _connection(registry) as connection:
        row = connection.execute("SELECT display_name,bio,photo,photo_mime,updated_at FROM user_profiles WHERE owner_id=?", (owner_id,)).fetchone()
        documents = connection.execute("SELECT doc_id,original_name,created_at FROM documents WHERE owner_id=? ORDER BY created_at DESC LIMIT 100", (owner_id,)).fetchall()
    profile = {} if row is None else {"display_name": row[0], "bio": row[1], "photo": row[2], "photo_mime": row[3], "updated_at": row[4]}
    return profile, [{"document_id": item[0], "original_name": item[1], "sealed_at": item[2]} for item in documents]


def attach_document_owner(registry: Any, doc_id: str, owner_id: str, owner_name: str) -> None:
    """Backfill owner metadata when a running Cloud process has an older registry class."""
    with _connection(registry) as connection:
        connection.execute("UPDATE documents SET owner_id=?, owner_name=? WHERE doc_id=?", (owner_id, owner_name, doc_id))


def _save_profile(registry: Any, owner_id: str, display_name: str, bio: str, photo: bytes | None, photo_mime: str | None) -> None:
    with _connection(registry) as connection:
        previous = connection.execute("SELECT photo,photo_mime FROM user_profiles WHERE owner_id=?", (owner_id,)).fetchone()
        if photo is None and previous:
            photo, photo_mime = previous
        connection.execute(
            """INSERT INTO user_profiles (owner_id,display_name,bio,photo,photo_mime,updated_at) VALUES (?,?,?,?,?,?)
            ON CONFLICT(owner_id) DO UPDATE SET display_name=excluded.display_name,bio=excluded.bio,photo=excluded.photo,photo_mime=excluded.photo_mime,updated_at=excluded.updated_at""",
            (owner_id, display_name, bio, photo, photo_mime, datetime.now(timezone.utc).isoformat()),
        )


def render_profile_dashboard(registry: Any, user: dict[str, str]) -> None:
    """Show one issuer's profile and only documents issued by that identity."""
    owner_id = user["id"]
    profile, documents = _profile_data(registry, owner_id)

    st.markdown("""<style>
    .profile-hero{padding:2rem 2.2rem;border-radius:22px;background:linear-gradient(125deg,#09243d,#0e5368 58%,#29437d);color:#fff;box-shadow:0 16px 38px rgba(7,29,54,.16);margin:.3rem 0 1rem}.profile-hero h1{margin:.25rem 0;color:#fff;font-size:2rem}.profile-hero p{margin:.45rem 0 0;color:#dceff5;line-height:1.6}.profile-kicker{font-family:'DM Mono',monospace;font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;color:#9bf3ea}.profile-card{padding:1.25rem;border:1px solid #cde2e8;border-radius:18px;background:#fff;box-shadow:0 8px 22px rgba(9,44,74,.05)}.profile-name{color:#092c4a;margin:.2rem 0}.profile-bio{color:#47677c;line-height:1.55}.profile-doc{display:flex;justify-content:space-between;gap:1rem;padding:.8rem 0;border-bottom:1px solid #e5eef2}.profile-doc:last-child{border-bottom:0}.profile-doc b{color:#12384f;overflow-wrap:anywhere}.profile-doc span{color:#627d8e;font-size:.8rem;white-space:nowrap}@media(max-width:650px){.profile-hero{padding:1.45rem}.profile-doc{align-items:flex-start;flex-direction:column;gap:.25rem}.profile-doc span{white-space:normal}}
    </style>""", unsafe_allow_html=True)
    st.markdown("<nav aria-label='Profile navigation'><a class='creator-back' href='?view=home' target='_self'>← Back to Seal &amp; Verify</a></nav>", unsafe_allow_html=True)
    st.markdown(f"<section class='profile-hero'><div class='profile-kicker'>Issuer profile</div><h1>{html.escape(profile.get('display_name') or user['name'])}</h1><p>Manage your public profile and view documents issued under this signed-in account.</p></section>", unsafe_allow_html=True)

    left, right = st.columns([1, 1.35], gap="large")
    with left:
        with st.container(border=True):
            st.subheader("Your profile")
            if profile.get("photo"):
                st.image(profile["photo"], width=150, caption="Profile photo")
            else:
                st.caption("No profile photo yet. Uploading one is optional.")
            with st.form("profile_form"):
                display_name = st.text_input("Display name", value=profile.get("display_name") or user["name"], max_chars=80)
                bio = st.text_area("Bio", value=profile.get("bio", ""), max_chars=240, placeholder="Tell people a little about your work.")
                photo = st.file_uploader("Optional profile photo", type=["png", "jpg", "jpeg"], help="Maximum 2 MB.")
                saved = st.form_submit_button("Save profile", type="primary", use_container_width=True)
            if saved:
                if photo and photo.size > MAX_PROFILE_PHOTO_MB * 1024 * 1024:
                    st.error("Choose a profile photo smaller than 2 MB.")
                elif not display_name.strip():
                    st.error("Enter a display name.")
                else:
                    _save_profile(registry, owner_id, display_name.strip(), bio.strip(), photo.getvalue() if photo else None, photo.type if photo else None)
                    st.success("Profile saved.")
                    st.rerun()

    with right:
        with st.container(border=True):
            st.subheader("Your issued documents")
            st.metric("Documents issued", len(documents))
            if documents:
                for item in documents:
                    st.markdown(
                        f"<div class='profile-doc'><b>{html.escape(item['original_name'])}</b>"
                        f"<span>{html.escape(item['sealed_at'][:10])}</span></div>",
                        unsafe_allow_html=True,
                    )
            else:
                st.info("You have not issued a document from this account yet. Seal a file to add it here.")
            st.caption("Only original names and issue dates are shown here. Private manifests and document contents remain in the registry.")

    st.divider()
    logout_left, logout_right = st.columns([4, 1])
    logout_left.caption("You are signed in with Google. Logging out ends this DocGuard browser session.")
    with logout_right:
        if st.button("Log out", key="profile_logout", use_container_width=True):
            st.logout()
