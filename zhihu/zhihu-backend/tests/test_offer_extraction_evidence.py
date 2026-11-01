import json

from app.services.assistant_service import OFFER_EXTRACTION_PROMPT, _parse_extraction_result


def test_hallucinated_evidence_is_downgraded():
    source = "海岳科技 数据分析师 月薪 15000 元，13 薪。"
    out = json.dumps({
        "monthly_salary": {"value": 15000, "confidence": 0.9, "evidence_text": "月薪 15000 元"},
        "probation_salary_rate": {"value": 0.8, "confidence": 0.9, "evidence_text": "试用期工资 80%"},
    }, ensure_ascii=False)
    fields = _parse_extraction_result(out, source)
    assert fields.monthly_salary.confidence == 0.9 and fields.monthly_salary.evidence_text
    assert fields.probation_salary_rate.confidence <= 0.3 and not fields.probation_salary_rate.evidence_text


def test_prompt_no_longer_assumes_12_months():
    assert "monthly_salary=25000" not in OFFER_EXTRACTION_PROMPT
    assert "不要默认按 12 个月折算" in OFFER_EXTRACTION_PROMPT
