from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.db import SessionLocal
from app.main import app
from app.mini.models import Enterprise, MemberProfile, ProfileAuditLog, UploadedFile


@pytest.fixture
def member():
    member_id, org_id, site_id = uuid4(), uuid4(), uuid4()
    with SessionLocal() as session:
        profile = MemberProfile(
            id=member_id, org_id=org_id, site_id=site_id, created_by=member_id,
            nickname="Sample Member", position="Analyst", bio="Enjoys reading",
            auth_status="unverified", enterprise_role=None, phone_bound=True,
            has_pending_enterprise_change=False,
        )
        session.add(profile)
        session.commit()
    yield {"id": member_id, "org_id": org_id, "site_id": site_id}
    with SessionLocal() as session:
        session.execute(delete(ProfileAuditLog).where(ProfileAuditLog.actor_id == member_id))
        session.execute(delete(UploadedFile).where(UploadedFile.owner_id == member_id))
        session.execute(delete(MemberProfile).where(MemberProfile.id == member_id))
        session.commit()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(member):
    return {"X-Member-Id": str(member["id"])}
