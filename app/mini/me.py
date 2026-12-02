from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.mini.audit import PROFILE_FIELDS, record_profile_changes
from app.mini.contact_pattern import contains_contact_pattern
from app.mini.models import MemberProfile, UploadedFile
from app.mini.security import ContentSafetyUnavailable, check_text_safety

router = APIRouter(prefix="/api/mini/me", tags=["mini-profile"])


class ProfilePatch(BaseModel):
    model_config = ConfigDict(extra="allow")

    nickname: str | None = Field(default=None, min_length=1, max_length=20)
    avatar_url: str | None = None
    position: str | None = Field(default=None, max_length=20)
    bio: str | None = Field(default=None, max_length=200)


def current_member_id(x_member_id: str | None = Header(default=None)) -> UUID:
    if not x_member_id:
        raise HTTPException(status_code=401, detail={"code": "AUTH_REQUIRED"})
    try:
        return UUID(x_member_id)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail={"code": "INVALID_MEMBER"}) from exc


def _get_profile(db: Session, member_id: UUID) -> MemberProfile:
    profile = db.scalar(
        select(MemberProfile)
        .options(joinedload(MemberProfile.enterprise))
        .where(MemberProfile.id == member_id, MemberProfile.deleted_at.is_(None))
    )
    if profile is None:
        raise HTTPException(status_code=404, detail={"code": "PROFILE_NOT_FOUND"})
    return profile


def _enterprise_card(profile: MemberProfile) -> dict[str, Any] | None:
    enterprise = profile.enterprise
    if profile.auth_status != "verified" or enterprise is None or enterprise.deleted_at is not None:
        return None
    return {
        "id": str(enterprise.id),
        "name": enterprise.name,
        "short_name": enterprise.short_name,
        "logo_url": enterprise.logo_url,
        "industry_tags": enterprise.industry_tags,
        "street_name": enterprise.street_name,
        "member_level": enterprise.member_level,
    }


def serialize_profile(profile: MemberProfile, ignored_fields: list[str] | None = None) -> dict[str, Any]:
    return {
        "nickname": profile.nickname,
        "avatar_url": profile.avatar_url,
        "position": profile.position,
        "bio": profile.bio,
        "auth_status": profile.auth_status,
        "enterprise_role": profile.enterprise_role,
        "phone_bound": bool(profile.phone_bound),
        "enterprise": _enterprise_card(profile),
        "has_pending_enterprise_change": bool(profile.has_pending_enterprise_change),
        **({"ignored_fields": ignored_fields} if ignored_fields is not None else {}),
    }


@router.get("")
def get_me(member_id: UUID = Depends(current_member_id), db: Session = Depends(get_db)):
    return serialize_profile(_get_profile(db, member_id))


@router.patch("")
def patch_me(payload: ProfilePatch, member_id: UUID = Depends(current_member_id), db: Session = Depends(get_db)):
    profile = _get_profile(db, member_id)
    supplied = payload.model_fields_set
    ignored_fields = sorted(supplied.difference(PROFILE_FIELDS))
    values = payload.model_dump(include=PROFILE_FIELDS, exclude_unset=True)

    for field_name, value in values.items():
        if value is None:
            continue
        if field_name in {"nickname", "position", "bio"}:
            if contains_contact_pattern(value):
                raise HTTPException(status_code=422, detail={"code": "CONTACT_NOT_ALLOWED", "field": field_name})
            try:
                safe = check_text_safety(value)
            except ContentSafetyUnavailable as exc:
                raise HTTPException(status_code=503, detail={"code": "CONTENT_SAFETY_UNAVAILABLE"}) from exc
            except Exception as exc:
                raise HTTPException(status_code=503, detail={"code": "CONTENT_SAFETY_UNAVAILABLE"}) from exc
            if not safe:
                raise HTTPException(status_code=422, detail={"code": "CONTENT_RISKY", "field": field_name})
        if field_name == "avatar_url":
            owned_file = db.scalar(
                select(UploadedFile).where(
                    UploadedFile.url == value,
                    UploadedFile.owner_id == member_id,
                    UploadedFile.deleted_at.is_(None),
                )
            )
            if owned_file is None:
                raise HTTPException(status_code=422, detail={"code": "AVATAR_NOT_OWNED"})

    changes: dict[str, tuple[str | None, str | None]] = {}
    for field_name, value in values.items():
        old_value = getattr(profile, field_name)
        if old_value != value:
            changes[field_name] = (old_value, value)
            setattr(profile, field_name, value)

    if changes:
        db.add_all(record_profile_changes(profile, member_id, changes))
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
        db.refresh(profile)
    return serialize_profile(profile, ignored_fields)
