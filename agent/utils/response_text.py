"""回答文本的公共加工规则。

两个子图共用：
转人工必须给出客服热线。热线是固定事实（来源
`raw_data/policy_docs/售后服务政策.md`：全国客户服务热线 400-8866-191），
不能靠检索是否召回那一小段来决定用户能不能拿到联系方式。
"""

from settings import get_settings


def append_support_phone(text: str) -> str:
    """在转人工话术末尾补充客服热线；文本里已有该号码时不重复追加。"""

    phone = get_settings().SUPPORT_PHONE.strip()
    if not phone or phone in text:
        return text
    return f"{text.rstrip()}（客服热线：{phone}）"
