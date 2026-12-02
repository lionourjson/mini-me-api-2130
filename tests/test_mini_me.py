import json

from uuid import uuid4

from sqlalchemy import delete, select

from app.db import SessionLocal
from app.mini.contact_pattern import contains_contact_pattern
from app.mini.models import ProfileAuditLog, UploadedFile


def test_get_profile_exposes_only_phone_bound_boolean(client, auth_headers):
    response = client.get("/api/mini/me", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "nickname", "avatar_url", "position", "bio", "auth_status", "enterprise_role",
        "phone_bound", "enterprise", "has_pending_enterprise_change",
    }
    assert isinstance(body["phone_bound"], bool) and body["phone_bound"] is True
    assert "phone" not in body and "phone_number" not in body
    public_values = [value for key, value in body.items() if key != "phone_bound"]
    assert not contains_contact_pattern(json.dumps(public_values, ensure_ascii=False))


def test_patch_updates_personal_fields_and_audits_old_and_new_values(client, auth_headers, member):
    changes = {"nickname": "Fictional Person", "position": "Designer", "bio": "Likes gardens"}
    response = client.patch("/api/mini/me", headers=auth_headers, json=changes)
    assert response.status_code == 200
    assert all(response.json()[field] == value for field, value in changes.items())
    with SessionLocal() as session:
        rows = session.scalars(select(ProfileAuditLog).where(ProfileAuditLog.actor_id == member["id"])).all()
    assert {row.field_name for row in rows} == set(changes)
    by_field = {row.field_name: row for row in rows}
    assert (by_field["nickname"].old_value, by_field["nickname"].new_value) == ("Sample Member", "Fictional Person")
    assert (by_field["position"].old_value, by_field["position"].new_value) == ("Analyst", "Designer")
    assert (by_field["bio"].old_value, by_field["bio"].new_value) == ("Enjoys reading", "Likes gardens")


def test_non_personal_fields_are_ignored(client, auth_headers, member):
    response = client.patch(
        "/api/mini/me", headers=auth_headers,
        json={"nickname": "Updated Member", "enterprise_role": "owner", "phone_bound": False},
    )
    assert response.status_code == 200
    assert response.json()["ignored_fields"] == ["enterprise_role", "phone_bound"]
    assert response.json()["enterprise_role"] is None
    assert response.json()["phone_bound"] is True
    with SessionLocal() as session:
        rows = session.scalars(select(ProfileAuditLog).where(ProfileAuditLog.actor_id == member["id"])).all()
    assert [row.field_name for row in rows] == ["nickname"]


def test_avatar_must_belong_to_current_member(client, auth_headers, member):
    own_url = "https://files.invalid/member-avatar.png"
    other_url = "https://files.invalid/other-avatar.png"
    with SessionLocal() as session:
        session.add_all([
            UploadedFile(org_id=member["org_id"], site_id=member["site_id"], created_by=member["id"], owner_id=member["id"], url=own_url),
            UploadedFile(org_id=member["org_id"], site_id=member["site_id"], created_by=member["id"], owner_id=uuid4(), url=other_url),
        ])
        session.commit()
    accepted = client.patch("/api/mini/me", headers=auth_headers, json={"avatar_url": own_url})
    rejected = client.patch("/api/mini/me", headers=auth_headers, json={"avatar_url": other_url})
    with SessionLocal() as session:
        session.execute(delete(UploadedFile).where(UploadedFile.url.in_([own_url, other_url])))
        session.commit()
    assert accepted.status_code == 200
    assert accepted.json()["avatar_url"] == own_url
    assert rejected.status_code == 422
    assert rejected.json()["detail"]["code"] == "AVATAR_NOT_OWNED"


def test_contact_pattern_returns_422(client, auth_headers):
    response = client.patch("/api/mini/me", headers=auth_headers, json={"bio": "Call 13800138000"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "CONTACT_NOT_ALLOWED"


def test_content_risk_returns_422(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.mini.me.check_text_safety", lambda text: False)
    response = client.patch("/api/mini/me", headers=auth_headers, json={"bio": "fictional risky text"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "CONTENT_RISKY"


def test_text_field_limits_are_enforced(client, auth_headers):
    response = client.patch("/api/mini/me", headers=auth_headers, json={"nickname": "N" * 21})
    assert response.status_code == 422
