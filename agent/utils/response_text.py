"""回答文本的公共加工规则。

两个规则都在政策 / 说明书两个子图里各用一次，放在这里保证口径一致：

1. 转人工必须给出客服热线。热线是固定事实（来源
   `raw_data/policy_docs/售后服务政策.md`：全国客户服务热线 400-8866-191），
   不能靠检索是否召回那一小段来决定用户能不能拿到联系方式。
2. 澄清不能只看 `follow_up_question` 是否非空。模型经常在给出完整结论后
   再补一句"如需进一步确认请…"，非空即判澄清会把本来能回答的问题降级成追问
   （golden set keg-AS-013 / keg-AS-021 实测如此），必须同时要求模型自认信息不足。
"""

from settings import get_settings


def append_support_phone(text: str) -> str:
    """在转人工话术末尾补充客服热线；文本里已有该号码时不重复追加。"""

    phone = get_settings().SUPPORT_PHONE.strip()
    if not phone or phone in text:
        return text
    return f"{text.rstrip()}（客服热线：{phone}）"


def is_clarification(follow_up_question: str, insufficient_info: bool) -> bool:
    """是否需要先向用户澄清。

    只有「模型自认信息不足」且确实提出了追问时才算澄清；
    回答已经能自圆其说时的补充建议不改变行为类型。
    """

    return bool(follow_up_question.strip()) and insufficient_info
