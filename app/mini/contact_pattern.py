import re


_PATTERNS = (
    re.compile(r"(?<!\d)(?:\+?86[ -]?)?1[3-9](?:[ -]?\d){9}(?!\d)"),
    re.compile(r"(?<!\d)(?:\+?86[ -]?)?0\d{2,3}[ -]?\d{7,8}(?!\d)"),
    re.compile(r"(?i)(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+(?![\w.-])"),
    re.compile(r"(?i)(?<!\w)(?:wx|wechat|vx)[:：_-]?[a-z][a-z0-9_-]{5,19}(?!\w)"),
    re.compile(r"(?i)(?<!\w)(?=[a-z0-9_-]{6,20}(?!\w))(?=[a-z0-9_-]*[a-z])(?=[a-z0-9_-]*[0-9_-])[a-z][a-z0-9_-]{5,19}(?!\w)"),
)


def contains_contact_pattern(text: str) -> bool:
    return any(pattern.search(text) for pattern in _PATTERNS)
