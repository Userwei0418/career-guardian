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
