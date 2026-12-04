"""回答文本公共规则单测：转人工补客服热线、澄清判定。"""

from agent.utils.response_text import append_support_phone, is_clarification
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


def test_is_clarification_requires_insufficient_info():
    # 模型自认信息不足并且提了追问 -> 澄清
    assert is_clarification("请问您的购买渠道是？", insufficient_info=True)
    # 回答已经完整，follow_up 只是补充建议 -> 不算澄清（keg-AS-013/021 的场景）
    assert not is_clarification("如需进一步确认请联系门店。", insufficient_info=False)
    # 信息不足但没给追问 -> 走转人工而不是澄清
    assert not is_clarification("  ", insufficient_info=True)
    assert not is_clarification("", insufficient_info=False)
