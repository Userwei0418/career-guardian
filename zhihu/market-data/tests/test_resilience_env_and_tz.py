from datetime import datetime

from market_data.services.resilience import FAILURE_POLICIES, classify_failure, format_beijing_time


def test_playwright_missing_is_environment_without_cooldown():
    cat = classify_failure("RuntimeError", "Playwright 未安装，请安装 requirements-playwright.txt")
    assert cat == "environment"
    assert FAILURE_POLICIES[cat].base_delay_minutes == 0
    assert FAILURE_POLICIES[cat].health_status != "cooldown"


def test_playwright_timeout_still_network():
    assert classify_failure("TimeoutError", "page.goto: Timeout 30000ms exceeded") == "transient_network"


def test_rate_limit_still_cooldown():
    assert classify_failure(None, "上游疑似限流 rate limit：detail_failure_streak:5") == "rate_limited"


def test_beijing_time_label():
    assert format_beijing_time(datetime(2026, 11, 1, 8, 57)) == "2026-11-01 16:57（北京时间）"
