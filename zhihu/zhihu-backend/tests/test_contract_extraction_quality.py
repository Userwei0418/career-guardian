from app.services.contract_review_service import _merge_findings, extract_contract_fields

TEXT = "脱敏合同：合同期三年，试用期三个月，试用期工资为转正工资的百分之八十。固定工资 13000 元，绩效工资最高 2000 元。公司可根据岗位需要要求员工履行竞业限制，具体范围另行通知。"


def test_short_contract_fields():
    f = extract_contract_fields(TEXT)
    assert f["contract_term"]["value"] == "三年"
    assert f["salary_terms"]["value"].startswith("13000 元")
    assert f["non_compete"]["value"].startswith("公司可根据岗位需要")


def test_rule_and_ai_non_compete_merge():
    rule = [{"code": "non_compete_compensation", "clause_id": "c1", "category": "竞业限制", "attention": "important"}]
    ai = [{"code": "ai-1", "clause_id": "c1", "category": "保密与竞业", "attention": "review"}]
    out = _merge_findings(rule, ai)
    assert len(out) == 1 and out[0]["source"] == "ai_model_and_rule" and out[0]["attention"] == "important"


from app.services.contract_review_service import review_contract  # noqa: E402

BAD = "甲方：某科技公司\n乙方：张三\n第一条 劳动合同期限为一年，自2026年1月1日起至2026年12月31日止。\n第二条 试用期为六个月，试用期工资为转正工资的70%。\n第三条 乙方月工资为10000元。"


def test_statutory_probation_rules():
    codes = {f["code"]: f for f in review_contract(BAD)}
    assert "上限 2 个月" in codes["probation_exceeds_statutory_limit"]["title"]
    assert "70%" in codes["probation_pay_below_statutory"]["title"]


def test_legal_probation_not_flagged():
    codes = {f["code"] for f in review_contract(TEXT)}
    assert "probation_exceeds_statutory_limit" not in codes  # 3 年合同 / 3 个月
    assert "probation_pay_below_statutory" not in codes  # 百分之八十


def test_short_pasted_contract_is_labor_contract():
    from app.services.contract_review_service import classify_labor_document

    assert classify_labor_document(TEXT) == "labor_contract"
    assert extract_contract_fields(TEXT)["contract_term"]["status"] == "extracted"
    assert classify_labor_document("请于周五前提交报销单。") == "other_employment_document"


def test_consistency_rules_accept_month_label():
    from app.services.consistency_service import check_consistency

    diffs = check_consistency({"probation_months": "3 个月"}, {"probation": "三个月，试用期工资为转正工资的百分之八十"})
    assert any(d["field"] == "试用期" for d in diffs)
