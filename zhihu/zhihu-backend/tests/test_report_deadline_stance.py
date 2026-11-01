import unittest

from app.models.offer import Offer
from app.services.report_service import generate_offer_report


class DeadlineStanceTest(unittest.TestCase):
    def test_missing_deadline_does_not_claim_income_paused_and_is_not_duplicated(self):
        offer = Offer(
            id=9, offer_kind="written", company_name="海岳科技", job_title="数据分析师", city="上海",
            monthly_salary=15000, fixed_salary=13000, variable_salary=2000, salary_months=13,
            probation_months=3, probation_salary_rate=0.8, working_hours="标准工时", response_deadline=None,
        )
        report = generate_offer_report(offer)
        self.assertNotIn("测算已暂停", report["stance"]["summary"])
        self.assertIn("不影响收入测算", report["stance"]["summary"])
        titles = [item["title"] for item in report["findings"]]
        self.assertNotIn("回复期限待确认", titles)

    def test_missing_salary_still_says_paused(self):
        offer = Offer(id=10, offer_kind="written", company_name="A", job_title="B", city="上海", salary_months=12)
        report = generate_offer_report(offer)
        self.assertIn("收入测算已暂停", report["stance"]["summary"])


if __name__ == "__main__":
    unittest.main()
