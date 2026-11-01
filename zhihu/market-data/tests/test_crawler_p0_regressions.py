"""Regression tests for the 2026-11-01 crawler P0 defects, using real pages
saved during the live run (tests/fixtures/real_pages)."""
from __future__ import annotations

import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from market_data.adapters.company_channel import (
    CompanyChannelAdapter,
    looks_like_city,
    stable_id_from_url,
)
from market_data.detail_content import html_to_detail_text, strip_detail_boilerplate
from market_data.quality_gate import (
    JobGateCandidate,
    JobQualityGate,
    deduplicated_text_length,
    resolve_city,
)
from market_data.schemas import SourceDefinition
from market_data.services.ingestion import IngestionService
from market_data.services.resilience import classify_failure, terminal_success_status

FIXTURES = Path(__file__).parent / "fixtures" / "real_pages"
# Exact detail text stored for raw_record 1598 (一汽 社招) in the live run.
FAW_BOILERPLATE = (
    "首页\n社会招聘\n校园招聘\nQ&A\n收藏\n分享\n关注公众号 招聘早知道\n隐私政策\n"
    "Copyright © 2025 中国一汽 | 吉ICP备17008829号-1    吉公网安备 22017102000237号 | Powered By Dayee"
)


def _source(matched_selector: str, host: str) -> SourceDefinition:
    """The strategies that were active (and wrong) during the live run."""

    return SourceDefinition(
        code="regression",
        name="regression",
        adapter_type="company_channel",
        base_url=f"https://{host}/list",
        allowed_hosts=[host],
        config={
            "_collection_strategy": {
                "matched_selector": matched_selector,
                "pagination": {"mode": "next_button"},
            }
        },
    )


class ContainerSelectorTests(unittest.TestCase):
    def test_faw_container_selector_yields_every_card_with_clean_fields(self) -> None:
        html = (FIXTURES / "faw_campus_list.html").read_text(encoding="utf-8")
        items, mode = CompanyChannelAdapter()._extract_items(
            _source("div.positionCon", "faw-zhaopin.hotjob.cn"), html
        )
        self.assertEqual("declarative_dom:div.positionCon", mode)
        self.assertEqual(10, len(items))  # was 1 per page before the fix
        first = items[0]
        self.assertEqual("整车试制开发工程师【2027双百计划】", first["announcement_name"])
        self.assertEqual("长春市", first["hd_loc"])
        self.assertEqual("一汽红旗(研发总院)", first["hd_dept"])
        self.assertTrue(first["publish_time"].startswith("2026-10-30"))
        self.assertEqual("6ae405e7fea5e04bdab4dd6b", first["job_id"])
        for item in items:
            self.assertNotIn("发布时间", item["announcement_name"])
            self.assertLessEqual(len(item["announcement_name"]), 80)

    def test_nio_container_selector_yields_every_card(self) -> None:
        html = (FIXTURES / "nio_intern_list.html").read_text(encoding="utf-8")
        items, _ = CompanyChannelAdapter()._extract_items(
            _source("div.listItems__fca8c0", "nio.jobs.feishu.cn"), html
        )
        self.assertEqual(10, len(items))
        first = items[0]
        self.assertEqual("新媒体运营实习生（AI内容创作方向）", first["announcement_name"])
        self.assertEqual("上海", first["hd_loc"])
        self.assertEqual("7702354203884996906", first["job_id"])
        self.assertEqual("用户与服务 - 市场与传播", first["hd_dept"])

    def test_stable_external_id_comes_from_url(self) -> None:
        self.assertEqual(
            "6aa35ce838cb5261fe5eff2f",
            stable_id_from_url("/SU60/pb/posDetail.html?postId=6aa35ce838cb5261fe5eff2f&postType=society"),
        )
        self.assertEqual(
            "7618853019144456511",
            stable_id_from_url("https://nio.jobs.feishu.cn/intern/position/7618853019144456511/detail"),
        )
        item = {"announcement_name": "x", "job_id": "", "link": "/intern/position/7618853019144456511/detail"}
        self.assertEqual("7618853019144456511", CompanyChannelAdapter._external_id_for_item(item))


class StrategyValidationTests(unittest.TestCase):
    def test_one_card_per_page_strategy_is_rejected(self) -> None:
        service = IngestionService.__new__(IngestionService)
        reason = service._strategy_rejection_reason(
            SimpleNamespace(id=1),
            SimpleNamespace(id=1, collection_mode="full"),
            {
                "records_discovered": 40,
                "batches_loaded": 40,
                "pagination_mode": "next_button",
                "pagination_stop_reason": "next_button_not_found",
            },
        )
        self.assertEqual("cards_per_page_below_minimum", reason["reason"])


class DetailBoilerplateTests(unittest.TestCase):
    def test_navigation_only_page_is_empty_after_filtering(self) -> None:
        self.assertEqual("", strip_detail_boilerplate(FAW_BOILERPLATE))

    def test_real_detail_page_keeps_body_and_drops_chrome(self) -> None:
        html = (FIXTURES / "faw_detail_social.html").read_text(encoding="utf-8")
        text = strip_detail_boilerplate(html_to_detail_text(html))
        self.assertIn("培训体系搭建与规划", text)
        self.assertIn("任职要求", text)
        for junk in ("ICP备", "温馨提示", "隐私政策", "\n首页\n"):
            self.assertNotIn(junk, text)

    def test_same_text_in_three_fields_is_counted_once(self) -> None:
        self.assertEqual(10, deduplicated_text_length("a" * 10, "a" * 10, "a" * 10))
        self.assertEqual(21, deduplicated_text_length("a" * 10, "b" * 10, "a" * 5))

    def test_boilerplate_description_is_quarantined(self) -> None:
        gate = JobQualityGate().evaluate(
            JobGateCandidate(
                payload={
                    "title": "渠道培训经理P8",
                    "city": "长春市",
                    "job_description": FAW_BOILERPLATE,
                    "job_requirements": FAW_BOILERPLATE,
                    "job_responsibilities": FAW_BOILERPLATE,
                    "published_at": "2026-09-11",
                },
                company_name="一汽集团",
                source_url="https://faw-zhaopin.hotjob.cn/pb/posDetail.html?postId=6aa35ce8",
                content_hash="a" * 64,
                observed_at=datetime(2026, 11, 1),
                provenance_type="live_raw",
                evaluated_at=datetime(2026, 11, 1),
            )
        )
        self.assertEqual("quarantined", gate.decision)
        self.assertIn("live_job_content_missing", gate.reason_codes)


class ThrottleAndFreshnessTests(unittest.TestCase):
    def test_detail_failure_streak_and_rate_trigger_throttle(self) -> None:
        source = _source("x", "nio.jobs.feishu.cn")
        reason = CompanyChannelAdapter._detail_throttle_reason
        self.assertIsNone(reason(source, 44, 0, 0))
        self.assertTrue(reason(source, 49, 5, 5).startswith("detail_failure_streak"))
        self.assertTrue(reason(source, 20, 9, 1).startswith("detail_failure_rate"))
        self.assertEqual("rate_limited", classify_failure("upstream_throttled", "上游疑似限流"))

    def test_throttled_task_is_partial(self) -> None:
        self.assertEqual("partial", terminal_success_status(SimpleNamespace(progress_snapshot={"throttled": {"reason": "x"}})))
        self.assertEqual("succeeded", terminal_success_status(SimpleNamespace(progress_snapshot={})))

    def test_city_dictionary_and_old_posting_status(self) -> None:
        self.assertEqual("长春", resolve_city({"city": "长春市"}))
        self.assertEqual("天津", resolve_city({"location_text": "天津市-滨海新区"}))
        self.assertEqual("柳州", resolve_city({"location_text": "柳州"}))
        self.assertTrue(looks_like_city("长春市"))
        gate = JobQualityGate().evaluate(
            JobGateCandidate(
                payload={
                    "title": "实习生（专业序列）-交通运输类【2025成都校招】",
                    "city": "成都",
                    "job_description": "负责交通运输相关的实习工作，参与项目调研与数据整理，" * 3,
                    "published_at": "2024-09-09",
                },
                company_name="一汽集团",
                source_url="https://faw-zhaopin.hotjob.cn/pb/posDetail.html?postId=old",
                content_hash="b" * 64,
                observed_at=datetime(2026, 11, 1),
                provenance_type="live_raw",
                evaluated_at=datetime(2026, 11, 1),
            )
        )
        self.assertNotEqual("open", gate.status)


if __name__ == "__main__":
    unittest.main()
