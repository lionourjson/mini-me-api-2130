import pytest

from app.mini.contact_pattern import contains_contact_pattern


CASES = [
    ("联系电话 13800138000", True),
    ("数字 139-1234-5678", True),
    ("座机 010-12345678", True),
    ("工作邮箱 user@example.test", True),
    ("邮箱 sample.name+tag@demo.test", True),
    ("微信 wx:sample_82", True),
    ("微信 wechat-example9", True),
    ("vx:sample_user7", True),
    ("微信号 sample1234", True),
    ("备用号码 +86 137 5555 2222", True),
    ("喜欢阅读和散步", False),
    ("本周计划整理会议记录", False),
    ("擅长产品设计与协作", False),
    ("希望认识更多行业伙伴", False),
    ("周末常去公园徒步", False),
    ("正在学习新的技能", False),
    ("关注可持续发展话题", False),
    ("喜欢探索城市建筑", False),
    ("保持好奇并乐于分享", False),
    ("期待参加社区活动", False),
]


@pytest.mark.parametrize("text, expected", CASES)
def test_contact_pattern_fictional_examples(text, expected):
    assert contains_contact_pattern(text) is expected
