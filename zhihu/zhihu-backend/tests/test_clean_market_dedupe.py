import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("clean", Path(__file__).resolve().parents[1] / "scripts" / "clean_market_jobs.py")
clean = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clean)


def test_posting_key_unifies_channels_not_tenants():
    a = clean.posting_key("https://faw-zhaopin.hotjob.cn/SU1/pb/posDetail.html?postId=x&postType=intern")
    assert a == clean.posting_key("https://faw-zhaopin.hotjob.cn/SU1/pb/posDetail.html?postType=campus&postId=x")
    assert a != clean.posting_key("https://sc.hotjob.cn/wt/konka/p?postId=x")


def test_cross_channel_rows_with_different_city_join_one_group():
    rows = [
        {"id": 1, "_key": (295, "实习生", "长春"), "_title_key": "实习生"},
        {"id": 2, "_key": (295, "实习生", "天津"), "_title_key": "实习生"},
        {"id": 3, "_key": (295, "工程师", "长春"), "_title_key": "工程师"},
    ]
    keys = {1: {"h#postid=x"}, 2: {"h#postid=x"}, 3: {"h#postid=x"}}  # 3 shares URL but not title
    roots = clean.dedupe_groups(rows, keys)
    assert roots[1] == roots[2] and roots[3] != roots[1]


def test_reviewed_title_variants_merge_but_distinct_duties_stay_apart():
    rows = [
        {"id": 133857, "_key": (1, "研发-内饰设计师", "长春"), "_title_key": "研发-内饰设计师"},
        {"id": 16157, "_key": (1, "研发-内装设计师", "长春"), "_title_key": "研发-内装设计师"},
        {"id": 29170, "_key": (1, "财务管理担当", "长春"), "_title_key": "财务管理担当"},
        {"id": 133787, "_key": (1, "业财融合专员", "长春"), "_title_key": "业财融合专员"},
    ]
    roots = clean.dedupe_groups(rows, {})
    assert roots[133857] == roots[16157]
    assert roots[29170] != roots[133787]
    assert (29170, 133787) not in clean.MANUAL_SAME_POSTING
