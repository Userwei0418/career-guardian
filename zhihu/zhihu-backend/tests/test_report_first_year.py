import unittest

from app.models.offer import Offer
from app.services.report_service import generate_offer_report


def _offer(**kw):
    base = dict(id=1, offer_kind="written", company_name="A", job_title="数据分析师", city="上海",
                monthly_salary=15000, fixed_salary=13000, variable_salary=2000, allowance=500, salary_months=13,
                probation_months=3, probation_salary_rate=0.8, working_hours="标准", response_deadline=None)
    base.update(kw)
    return Offer(**base)


class FirstYearIncomeTest(unittest.TestCase):
    def fy(self, report, i=2):
        return report["scenarios"][i]["first_year"]

    def test_stated_probation_rate_and_full_year(self):
        r = generate_offer_report(_offer(start_date="2026-01-05"))
        fy = self.fy(r)
        self.assertEqual(fy["months_worked"], 12)
        self.assertEqual(fy["probation_rate_source"], "offer")
        # 条件兑现: (13000+2000)*0.2*3 = 9000 probation reduction
        self.assertEqual(fy["probation_reduction"], 9000)
        # gross = 199000 full-year - 9000
        self.assertEqual(fy["gross"], 199000 - 9000)
        self.assertEqual(r["assumptions"]["probation_rate_source"], "offer")

    def test_unknown_rate_is_same_pay_assumption_and_editable(self):
        r = generate_offer_report(_offer(probation_salary_rate=None, start_date="2026-01-01"))
        fy = self.fy(r)
        self.assertEqual(fy["probation_rate_source"], "assumption")
        self.assertEqual(fy["probation_rate"], 1.0)
        self.assertEqual(fy["probation_reduction"], 0)
        self.assertIn("假设", r["assumptions"]["probation_rate_label"])
        r2 = generate_offer_report(_offer(probation_salary_rate=None, start_date="2026-01-01"), probation_rate_assumption=0.9)
        self.assertEqual(self.fy(r2)["probation_reduction"], 4500)

    def test_thirteenth_month_prorated_by_start_month(self):
        r = generate_offer_report(_offer(start_date="2026-07-01", probation_months=0))
        fy = self.fy(r)
        self.assertEqual(fy["months_worked"], 6)
        self.assertAlmostEqual(fy["extra_months_paid"], 0.5)
        # 6 months * 15500 + 0.5 * 13000
        self.assertEqual(fy["gross"], 6 * 15500 + 6500)

    def test_conservative_has_no_extra_month(self):
        fy = self.fy(generate_offer_report(_offer(start_date="2026-07-01")), 0)
        self.assertEqual(fy["extra_months_paid"], 0)


if __name__ == "__main__":
    unittest.main()


class NegotiationReadinessTest(unittest.TestCase):
    def test_zero_confirmed_is_not_ready(self):
        from app.services.report_service import generate_negotiation_brief
        offer = _offer(start_date="2026-07-01")
        report = generate_offer_report(offer, confirmed_fact_keys=set())
        self.assertEqual(generate_negotiation_brief(offer, report)["readiness"], "needs_facts")
        report = generate_offer_report(offer, confirmed_fact_keys={"monthly_salary", "salary_months", "city"})
        brief = generate_negotiation_brief(offer, report)
        self.assertIn(brief["readiness"], {"ready", "needs_facts"})
