import os
from collections.abc import Callable
from functools import lru_cache


class ContentSafetyUnavailable(Exception):
    pass


@lru_cache(maxsize=1)
def access_token_cache() -> str:
    """Local integration seam for the platform access-token control plane."""
    token = os.getenv("WECHAT_ACCESS_TOKEN", "local-stub-token")
    if not token:
        raise ContentSafetyUnavailable("Access-token cache returned no token")
    return token


def _local_msg_sec_check(text: str, token: str) -> bool:
    """Deterministic local stub; replace with the platform msgSecCheck adapter."""
    del token
    risky_markers = tuple(
        item.strip().casefold()
        for item in os.getenv("MSG_SEC_CHECK_RISK_MARKERS", "riskword,违规内容").split(",")
        if item.strip()
    )
    return not any(marker in text.casefold() for marker in risky_markers)


def check_text_safety(text: str, checker: Callable[[str, str], bool] = _local_msg_sec_check) -> bool:
    """Return True when safe; adapter errors fail closed at the route boundary."""
    token = access_token_cache()
    return checker(text, token)
