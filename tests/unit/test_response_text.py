"""回答文本公共规则单测：转人工补客服热线。"""

from agent.utils.response_text import append_support_phone
from settings import get_settings


def test_append_support_phone_adds_hotline():
    phone = get_settings().SUPPORT_PHONE

    result = append_support_phone("抱歉，暂时无法确认这项政策。")

    assert phone in result
    assert result.startswith("抱歉，暂时无法确认这项政策。")


def test_append_support_phone_does_not_duplicate_hotline():
    phone = get_settings().SUPPORT_PHONE
    text = f"请拨打客服热线 {phone} 咨询。"

    assert append_support_phone(text) == text
