from app.mini.models import MemberProfile, ProfileAuditLog


PROFILE_FIELDS = ("nickname", "avatar_url", "position", "bio")


def record_profile_changes(profile: MemberProfile, actor_id, changes: dict[str, tuple[str | None, str | None]]) -> list[ProfileAuditLog]:
    return [
        ProfileAuditLog(
            org_id=profile.org_id,
            site_id=profile.site_id,
            created_by=actor_id,
            actor_id=actor_id,
            field_name=field_name,
            old_value=old_value,
            new_value=new_value,
        )
        for field_name, (old_value, new_value) in changes.items()
    ]
