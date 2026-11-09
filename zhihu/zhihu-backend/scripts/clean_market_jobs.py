#!/usr/bin/env python3
"""Idempotent cleaning / normalisation of zhihu.market_jobs (职护 岗位库).

Writes ONLY the cleaning-layer columns added by market-data migration
20261101_0019 (clean_title, norm_*, is_announcement, is_stale, effective_status,
freshness_at, stale_days, dup_group_id, dup_group_size, is_canonical,
canonical_company_id, clean_version, cleaned_at) plus
market_companies.canonical_company_id / normalized_name (only when empty).
Source columns are never modified and no row is ever deleted.

Usage:
  .venv/bin/python scripts/clean_market_jobs.py [--dry-run] [--stale-posted-days 365]
      [--stale-seen-days 120] [--today 2026-11-01]
Re-running is safe; results are deterministic for the same input + parameters.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pymysql

CLEAN_VERSION = "clean-v1-20261101"

# ---------------------------------------------------------------- cities
CITY_PROVINCE = {
    "北京": "北京", "上海": "上海", "天津": "天津", "重庆": "重庆",
    "广州": "广东", "深圳": "广东", "珠海": "广东", "佛山": "广东", "东莞": "广东", "惠州": "广东", "中山": "广东",
    "江门": "广东", "汕头": "广东", "湛江": "广东", "肇庆": "广东", "清远": "广东", "韶关": "广东", "揭阳": "广东", "茂名": "广东", "梅州": "广东",
    "杭州": "浙江", "宁波": "浙江", "温州": "浙江", "嘉兴": "浙江", "湖州": "浙江", "绍兴": "浙江", "金华": "浙江", "台州": "浙江", "舟山": "浙江", "衢州": "浙江", "丽水": "浙江", "义乌": "浙江",
    "南京": "江苏", "苏州": "江苏", "无锡": "江苏", "常州": "江苏", "南通": "江苏", "扬州": "江苏", "镇江": "江苏", "徐州": "江苏", "盐城": "江苏", "泰州": "江苏", "淮安": "江苏", "连云港": "江苏", "宿迁": "江苏", "昆山": "江苏",
    "合肥": "安徽", "芜湖": "安徽", "滁州": "安徽", "蚌埠": "安徽", "马鞍山": "安徽", "安庆": "安徽", "阜阳": "安徽",
    "福州": "福建", "厦门": "福建", "泉州": "福建", "漳州": "福建", "莆田": "福建", "宁德": "福建", "龙岩": "福建",
    "南昌": "江西", "赣州": "江西", "九江": "江西", "上饶": "江西",
    "济南": "山东", "青岛": "山东", "烟台": "山东", "潍坊": "山东", "威海": "山东", "淄博": "山东", "临沂": "山东", "济宁": "山东", "日照": "山东", "泰安": "山东", "东营": "山东",
    "郑州": "河南", "洛阳": "河南", "新乡": "河南", "开封": "河南", "南阳": "河南",
    "武汉": "湖北", "宜昌": "湖北", "襄阳": "湖北", "鄂州": "湖北", "十堰": "湖北", "荆州": "湖北",
    "长沙": "湖南", "株洲": "湖南", "湘潭": "湖南", "岳阳": "湖南", "衡阳": "湖南", "常德": "湖南",
    "成都": "四川", "绵阳": "四川", "德阳": "四川", "宜宾": "四川", "泸州": "四川", "南充": "四川",
    "贵阳": "贵州", "遵义": "贵州", "昆明": "云南", "南宁": "广西", "柳州": "广西", "桂林": "广西", "北海": "广西",
    "海口": "海南", "三亚": "海南", "西安": "陕西", "咸阳": "陕西", "宝鸡": "陕西", "兰州": "甘肃", "西宁": "青海", "银川": "宁夏",
    "乌鲁木齐": "新疆", "拉萨": "西藏", "呼和浩特": "内蒙古", "包头": "内蒙古", "鄂尔多斯": "内蒙古",
    "太原": "山西", "大同": "山西", "石家庄": "河北", "保定": "河北", "唐山": "河北", "廊坊": "河北", "雄安": "河北", "秦皇岛": "河北", "邯郸": "河北",
    "沈阳": "辽宁", "大连": "辽宁", "鞍山": "辽宁", "长春": "吉林", "吉林": "吉林", "哈尔滨": "黑龙江", "大庆": "黑龙江",
    "香港": "香港", "澳门": "澳门", "台北": "台湾",
}
for _c in "营口 锦州 抚顺 本溪 丹东 盘锦 铁岭 葫芦岛 辽阳 阜新 朝阳".split():
    CITY_PROVINCE.setdefault(_c, "辽宁")
for _c in "承德 张家口 沧州 衡水 邢台".split():
    CITY_PROVINCE.setdefault(_c, "河北")
for _c in "黄石 荆门 孝感 黄冈 咸宁 随州 恩施".split():
    CITY_PROVINCE.setdefault(_c, "湖北")
for _c in "张家界 郴州 益阳 永州 怀化 娄底 邵阳".split():
    CITY_PROVINCE.setdefault(_c, "湖南")
for _c in "宜春 吉安 抚州 景德镇 萍乡 新余 鹰潭".split():
    CITY_PROVINCE.setdefault(_c, "江西")
for _c in "淮南 淮北 铜陵 六安 亳州 宿州 宣城 池州 黄山".split():
    CITY_PROVINCE.setdefault(_c, "安徽")
for _c in "德州 聊城 滨州 菏泽 枣庄".split():
    CITY_PROVINCE.setdefault(_c, "山东")
for _c in "许昌 平顶山 安阳 焦作 商丘 信阳 周口 驻马店 濮阳 漯河 三门峡 鹤壁".split():
    CITY_PROVINCE.setdefault(_c, "河南")
for _c in "乐山 眉山 自贡 遂宁 内江 达州 广安 攀枝花 雅安".split():
    CITY_PROVINCE.setdefault(_c, "四川")
for _c in "阳江 河源 汕尾 潮州 云浮".split():
    CITY_PROVINCE.setdefault(_c, "广东")
for _c in "梧州 钦州 防城港 玉林 贵港 百色".split():
    CITY_PROVINCE.setdefault(_c, "广西")
for _c in "曲靖 玉溪 大理 丽江 红河".split():
    CITY_PROVINCE.setdefault(_c, "云南")
for _c in "六盘水 安顺 毕节 铜仁".split():
    CITY_PROVINCE.setdefault(_c, "贵州")
for _c in "长治 晋中 运城 临汾 晋城 吕梁 忻州".split():
    CITY_PROVINCE.setdefault(_c, "山西")
for _c in "榆林 延安 渭南 汉中".split():
    CITY_PROVINCE.setdefault(_c, "陕西")
for _c in "天水 酒泉 嘉峪关".split():
    CITY_PROVINCE.setdefault(_c, "甘肃")
for _c in "赤峰 通辽 呼伦贝尔".split():
    CITY_PROVINCE.setdefault(_c, "内蒙古")
for _c in "齐齐哈尔 牡丹江 佳木斯".split():
    CITY_PROVINCE.setdefault(_c, "黑龙江")
for _c in "四平 延边 松原".split():
    CITY_PROVINCE.setdefault(_c, "吉林")
for _c in "克拉玛依 喀什 伊犁 昌吉".split():
    CITY_PROVINCE.setdefault(_c, "新疆")
for _c in "常熟 张家港 江阴".split():
    CITY_PROVINCE.setdefault(_c, "江苏")
for _c in "慈溪 余姚 海宁".split():
    CITY_PROVINCE.setdefault(_c, "浙江")
for _c in "三明 南平".split():
    CITY_PROVINCE.setdefault(_c, "福建")
for _c in "儋州".split():
    CITY_PROVINCE.setdefault(_c, "海南")
CITY_RE = re.compile("|".join(sorted(CITY_PROVINCE, key=len, reverse=True)))
NATIONWIDE_RE = re.compile(r"全国|不限地[区点]|全部地区|多地|各地|^中国$")
REMOTE_RE = re.compile(r"远程|remote|居家办公", re.I)
PROVINCES = {"广东", "浙江", "江苏", "安徽", "福建", "江西", "山东", "河南", "湖北", "湖南", "四川", "贵州", "云南", "广西",
             "海南", "陕西", "甘肃", "青海", "宁夏", "新疆", "西藏", "内蒙古", "山西", "河北", "辽宁", "吉林", "黑龙江", "台湾"}
PROVINCE_RE = re.compile("|".join(sorted(PROVINCES, key=len, reverse=True)))


def nfkc(s):
    if s is None:
        return ""
    s = unicodedata.normalize("NFKC", str(s)).replace("\u3000", " ")
    return re.sub(r"\s+", " ", s).strip()


def find_city(*texts):
    for t in texts:
        if not t:
            continue
        t = t[:600]
        m = CITY_RE.search(t)
        if m:
            c = m.group(0)
            # "吉林" alone is usually the province
            if c == "吉林" and "吉林市" not in t:
                continue
            return c, CITY_PROVINCE[c]
    return None, None


def extract_city(loc, province, title, desc):
    loc = nfkc(loc)
    c, p = find_city(loc)
    if c:
        return c, p
    if loc and REMOTE_RE.search(loc):
        return "远程", None
    if loc and NATIONWIDE_RE.search(loc):
        return "全国", None
    c, p = find_city(nfkc(title))
    if c:
        return c, p
    c, p = find_city(nfkc(province))
    if c:
        return c, p
    c, p = find_city(nfkc(desc))
    if c:
        return c, p
    pm = PROVINCE_RE.search(loc or nfkc(province) or "")
    return None, (pm.group(0) if pm else None)


# ---------------------------------------------------------------- salary
NUM = r"(\d+(?:\.\d+)?)"
RANGE_RE = re.compile(NUM + r"\s*([kK千wW万])?\s*(?:-|~|至|到|—|－)\s*" + NUM + r"\s*([kK千wW万])?")
SINGLE_RE = re.compile(NUM + r"\s*([kK千wW万])?\s*(?:元)?\s*/?\s*(?:每)?(天|日|时|小时|月|年)")
MONTHS_RE = re.compile(r"[·*xX×]\s*(\d{2})\s*薪|(\d{2})\s*薪")
DESC_SAL_RE = re.compile(r"(?:薪资|薪酬|月薪|工资|待遇|年薪)[^\n。；;]{0,6}?[:：]?\s*([^\n。；;]{2,40})")


def _unit_mult(u):
    if not u:
        return 1
    return 1000 if u in "kK千" else 10000


def parse_salary(text):
    """Return (monthly_min, monthly_max, months) or (None, None, months)."""
    t = nfkc(text).replace(",", "")
    if not t or re.fullmatch(r"(薪资)?面议|-|—|不限|保密", t):
        return None, None, None
    months = None
    m = MONTHS_RE.search(t)
    if m:
        v = int(m.group(1) or m.group(2))
        if 12 <= v <= 24:
            months = v
    period = "month"
    if re.search(r"年薪|/年|每年|万/年|W/年", t, re.I):
        period = "year"
    elif re.search(r"/天|元/天|每天|/日|日薪", t):
        period = "day"
    elif re.search(r"/时|/小时|时薪", t):
        period = "hour"
    lo = hi = None
    m = RANGE_RE.search(t)
    if m:
        u2 = m.group(4) or m.group(2)
        u1 = m.group(2) or u2
        lo = float(m.group(1)) * _unit_mult(u1)
        hi = float(m.group(3)) * _unit_mult(u2)
    else:
        m = SINGLE_RE.search(t) or re.search(NUM + r"\s*([kK千wW万])", t)
        if m:
            lo = hi = float(m.group(1)) * _unit_mult(m.group(2))
    if lo is None:
        return None, None, months
    # bare small numbers on a monthly basis are thousands ("10-15")
    if period == "month" and hi < 300:
        lo, hi = lo * 1000, hi * 1000
    if period == "year":
        if hi < 1000:  # "20-30" 年薪 => 万
            lo, hi = lo * 10000, hi * 10000
        lo, hi = lo / (months or 12), hi / (months or 12)
    elif period == "day":
        lo, hi = lo * 21.75, hi * 21.75
    elif period == "hour":
        lo, hi = lo * 8 * 21.75, hi * 8 * 21.75
    if lo > hi:
        lo, hi = hi, lo
    if lo < 800 or hi > 400000:
        return None, None, months
    return int(round(lo)), int(round(hi)), months


# ---------------------------------------------------------------- education / experience
EDU_ORDER = [("博士", r"博士"), ("硕士", r"硕士|研究生"), ("本科", r"本科|学士"), ("大专", r"大专|专科|高职"), ("中专/高中", r"中专|高中|中技|技校")]
EDU_RANK = {"不限": 0, "中专/高中": 1, "大专": 2, "本科": 3, "硕士": 4, "博士": 5}


def extract_education(req, text):
    req = nfkc(req)
    if req:
        found = [lvl for lvl, rx in EDU_ORDER if re.search(rx, req)]
        if found:
            return min(found, key=EDU_RANK.get)
        if "不限" in req:
            return "不限"
    t = nfkc(text)[:3000]
    m = re.search(r"(博士|硕士|研究生|本科|大专|专科)\s*(?:及|或)?以上", t)
    if m:
        v = m.group(1)
        return {"研究生": "硕士", "专科": "大专"}.get(v, v)
    if re.search(r"学历不限", t):
        return "不限"
    return None


def extract_experience(req, min_months, text):
    req = nfkc(req)
    if req:
        if re.search(r"不限|应届|无经验|在校", req):
            return 0
        m = re.search(r"(\d+)", req)
        if m:
            return int(m.group(1))
    if min_months is not None:
        return int(min_months) // 12
    t = nfkc(text)[:3000]
    m = re.search(r"(\d+)\s*(?:-|~|至)?\s*\d*\s*年(?:及|或)?以上[^。；\n]{0,12}经验", t) or re.search(r"(\d+)\s*年以上", t)
    if m and int(m.group(1)) <= 20:
        return int(m.group(1))
    if re.search(r"经验不限|应届生?可|接受应届", t):
        return 0
    return None


# ---------------------------------------------------------------- recruitment type
def recruit_type(title, existing, emp, text):
    t = nfkc(title)
    if re.search(r"实习|intern", t, re.I):
        return "实习"
    if re.search(r"校招|校园|应届|管培|毕业生|\d{2,4}届|campus|graduate", t, re.I):
        return "校招"
    if re.search(r"社招|社会招聘", t):
        return "社招"
    if existing in ("校招", "实习", "社招"):
        return existing
    e = nfkc(emp)
    if "实习" in e:
        return "实习"
    return "社招"


# ---------------------------------------------------------------- category taxonomy (ordered)
# (category, direction, title keyword regex). Synonym table — first match wins.
TAXONOMY = [
    ("算法与人工智能", "大模型/NLP", r"大模型|语言模型|llm|nlp|自然语言|aigc|对话系统|多模态|智能体|agent算法"),
    ("算法与人工智能", "计算机视觉", r"视觉算法|图像算法|\bcv\b|计算机视觉|感知算法|slam"),
    ("算法与人工智能", "推荐/搜索/广告", r"推荐算法|搜索算法|广告算法|推荐系统"),
    ("算法与人工智能", "自动驾驶/机器人", r"自动驾驶|辅助驾驶|智驾|规划控制|决策规划|机器人算法|具身"),
    ("算法与人工智能", "通用算法", r"算法|机器学习|深度学习|人工智能|\bai\b|ai框架|图编译|ai工程师|ai研究|machine learning|scientist.*(ml|ai)"),
    ("数据", "数据开发/数仓", r"数据开发|大数据|数仓|数据仓库|etl|hadoop|spark|flink|数据平台|数据工程|data engineer"),
    ("数据", "数据分析/BI", r"数据分析|商业分析|\bbi\b|数据运营|数据挖掘|数据科学|data analy|data scien"),
    ("软件研发", "测试", r"测试|\bqa\b|质量保障"),
    ("软件研发", "前端", r"前端|web\s*开发|h5|react|vue|小程序开发"),
    ("软件研发", "移动端", r"android|安卓|ios|移动端|客户端|鸿蒙|harmony|flutter"),
    ("软件研发", "运维/SRE", r"运维|devops|\bsre\b|系统管理员|网络工程师|云平台工程师"),
    ("软件研发", "安全", r"安全工程师|渗透|网络安全|信息安全|安全研发|安全开发"),
    ("软件研发", "游戏开发", r"游戏开发|unity|ue4|ue5|游戏客户端|游戏服务端"),
    ("硬件与电子", "嵌入式", r"嵌入式|单片机|mcu|驱动开发|bsp|固件|rtos"),
    ("硬件与电子", "芯片/IC", r"芯片|\bic\b|数字ic|模拟ic|验证工程师|版图|fpga|asic|半导体"),
    ("硬件与电子", "硬件/电子", r"硬件|电子工程|电路|pcb|射频|电源工程师"),
    ("软件研发", "后端", r"后端|后台开发|服务端|java|golang|\bgo\b|go开发|c\+\+|c/c\+\+|python开发|php|\.net|c#|node\.?js|server|rust|架构师"),
    ("软件研发", "全栈", r"全栈"),
    ("销售与商务", "销售/商务", r"渠道开发|市场开发|客户开发|业务开发|商务开发|市场拓展|业务拓展"),
    ("人力与行政", "人力资源", r"(?<![a-z])hr(?![a-z])|hrbp|人力资源"),
    ("设计", "用户研究", r"用户研究|用研"),
    ("软件研发", "通用研发", r"研发工程师|软件开发|软件工程师|开发工程师|程序员|软件研发|研发|开发|software|developer|\bsde\b|\bit\b工程师|it工程师"),
    ("产品", "产品经理", r"产品经理|产品专员|产品助理|产品运营|产品策划|产品负责人|\bpm\b|product manager|product owner"),
    ("产品", "项目管理", r"项目经理|项目管理|\bpmo\b|项目助理|project manager|项目专员"),
    ("咨询与战略", "咨询/战略", r"咨询|consult|advisory|strategy|战略|transaction|审计师|\bdeals?\b"),
    ("综合管理", "管培生", r"管培|管理培训生|management trainee"),
    ("设计", "UI/交互", r"\bui\b|ui设计|\bux\b|交互|用户体验"),
    ("设计", "视觉/平面", r"视觉设计|平面|美工|插画|原画|3d|建模|设计师|designer|设计"),
    ("运营", "电商运营", r"电商|店铺运营|天猫|淘宝|京东运营|亚马逊|跨境"),
    ("运营", "内容/新媒体", r"新媒体|内容运营|编辑|文案|短视频|直播|主播|自媒体"),
    ("运营", "用户/活动运营", r"用户运营|社群|活动运营|会员运营|运营"),
    ("市场与品牌", "市场/品牌", r"市场|品牌|公关|推广|企划|营销策划|投放|广告|增长|marketing|brand"),
    ("客户服务", "客服/售后", r"客服|售后|客户成功|呼叫中心"),
    ("销售与商务", "销售/商务", r"销售|商务|\bbd\b|客户经理|大客户|渠道|招商|置业顾问|业务员|业务代表|导购|店员|经销商|sales|account manager"),
    ("财务与金融", "财务/会计", r"会计|财务|出纳|审计|税务|成本|\btax\b|finance|accountant|\baudit"),
    ("财务与金融", "金融/投资", r"投资|投行|风控|信贷|理财|证券|基金|保险|精算|银行|柜员|量化|金融"),
    ("法务合规", "法务/合规", r"法务|律师|合规|法律|知识产权"),
    ("人力与行政", "人力资源", r"人力|\bhr\b|hrbp|招聘|薪酬|培训专员|员工关系|talent|recruit"),
    ("人力与行政", "行政/助理", r"行政|前台|文员|助理|秘书|档案|后勤|综合文秘|保安|保洁"),
    ("教育培训", "教师/培训", r"教师|老师|讲师|培训师|教练|助教|辅导员|教研|课程顾问"),
    ("医疗健康", "医疗/医药", r"医生|医师|护士|护理|药师|医药|临床|医学|药物|cra"),
    ("科研与实验", "研究/实验", r"研究员|研究岗|实验室|实验员|化学|生物|材料研发|检测|分析员|scientist|research"),
    ("供应链与制造", "供应链/采购/物流", r"采购|供应链|物流|仓储|仓库|仓管|计划员|物控|关务|进出口|purchas|procure|logistic|supply chain"),
    ("供应链与制造", "生产/工艺/质量", r"工艺|生产|制造|质量|品质|设备|机械|电气|自动化|维修|机修|技工|操作员|建造师|土建|施工|工程师|技术员|普工|操作工|engineer"),
]


def _ascii_bounds(rx):
    """\\b next to CJK never matches in Python ("AI框架"), so use ASCII-only boundaries."""
    rx = re.sub(r"\\b([^|\\]*?)\\b", r"(?<![a-z0-9])\1(?![a-z0-9])", rx)
    return rx.replace("\\b", "(?<![a-z0-9])")


TAXONOMY_RE = [(c, d, re.compile(_ascii_bounds(rx), re.I)) for c, d, rx in TAXONOMY]


def classify(title, category, department, family):
    t = nfkc(title)
    core = re.sub(r"[【\[（(].*?[】\]）)]", " ", t).strip()  # bracket = dept/city noise
    for text in (core, t, nfkc(f"{category or ''} {department or ''}")):
        if not text:
            continue
        for c, d, rx in TAXONOMY_RE:
            if rx.search(text):
                return c, d
    if family and family != "其他":
        return family, "通用"
    return "其他", "其他"


# ---------------------------------------------------------------- announcements
ANNOUNCE_RE = re.compile(
    r"公告|简章|公示|招聘启事|启事|招聘会|宣讲会|双选会|招聘计划|招聘信息汇总|名单|启动|"
    r"招聘\s*\d+\s*(人|名)|\d+\s*(人|名)公告|事业单位|机关|教师招聘\||^企业招聘\||^教师招聘|公开招聘|统一招聘|选调|遴选|人才引进"
)
JOB_HINT_RE = re.compile(r"工程师|经理|专员|主管|助理|顾问|设计师|分析师|开发|运营|销售|会计|实习生$")


def is_announcement(title, desc):
    t = nfkc(title)
    if ANNOUNCE_RE.search(t):
        # "XX公司 法务岗招聘公告(J31313)" is a single-post announcement; still flagged
        return True
    if len(t) > 45 and not JOB_HINT_RE.search(t) and not re.search(r"[A-Za-z]{3,}", t):
        return True
    return False


# ---------------------------------------------------------------- titles / companies
TITLE_PREFIX_RE = re.compile(r"^(企业招聘|教师招聘|事业单位招聘|国企招聘|社会招聘|校园招聘)\s*[|｜:：]\s*")
TITLE_CODE_RE = re.compile(r"\s*[（(]\s*[A-Z]{0,3}\d{3,}\s*[)）]\s*$")
TITLE_NOISE_RE = re.compile(r"^[【\[]?(急聘|急招|热招|高薪|直招|诚聘)[】\]]?\s*")


def clean_title(t):
    t = nfkc(t)
    t = TITLE_PREFIX_RE.sub("", t)
    t = TITLE_NOISE_RE.sub("", t)
    t = TITLE_CODE_RE.sub("", t)
    t = re.sub(r"\s*([/／|｜\-—_])\s*", r"\1", t)
    return t.strip(" -_|·")[:255] or nfkc(t)[:255]


def title_key(t):
    t = clean_title(t).lower()
    return re.sub(r"[\s\-_/|·,，。.、:：()（）\[\]【】]+", "", t)


COMPANY_SUFFIX_RE = re.compile(r"(股份有限公司|有限责任公司|有限公司|集团公司|集团|公司|股份|总部|分公司|科技|技术)+$")


def company_key(name):
    n = nfkc(name).lower()
    n = re.sub(r"[（(](中国|china|上海|北京|深圳|杭州|广州)[)）]", "", n)
    n = re.sub(r"[\s·.,，()（）]", "", n)
    n2 = COMPANY_SUFFIX_RE.sub("", n)
    return n2 or n


POSTING_ID_PARAMS = ("postid", "jobid", "positionid", "job_id", "position_id", "jid", "pid")


def posting_key(url):
    """Stable identity of one posting across channels: host + path + posting-id param.

    The same hotjob posting is listed by several campus/project channels with
    different list URLs and extra query params (postType, columnId...). postId is
    only unique inside one tenant path, so the path is part of the key. Mirrors
    market_data.fingerprints.posting_key.
    """
    if not url:
        return None
    from urllib.parse import parse_qsl, urlsplit

    parts = urlsplit(url.strip())
    if not parts.netloc:
        return None
    base = f"{parts.netloc.lower()}{parts.path.rstrip('/')}"
    params = {k.lower(): v for k, v in parse_qsl(parts.query) if v}
    for name in POSTING_ID_PARAMS:
        if name in params:
            return f"{base}#{name}={params[name]}"
    kept = sorted((k, v) for k, v in params.items() if not k.startswith("utm_"))
    return base + ("?" + "&".join(f"{k}={v}" for k, v in kept) if kept else "")


class _UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


# Reviewed 2026-11-09: same hotjob postId, title reworded (试验员→试验工程师, 内装→内饰 ...).
# Clearly the same posting, so union them even though title keys differ. Pairs whose
# duty differs (29170/133787, 80335/133936) are intentionally NOT listed. See
# pm-review/crawler/faw-dup-merges-20261109.md.
MANUAL_SAME_POSTING = (
    (133857, 16157),
    (133767, 16158),
    (133724, 83069),
    (133725, 83082),
    (133723, 83091),
    (133987, 83160),
    (133986, 83164),
    (133985, 83167),
    (133993, 83176),
    (134439, 133629),
    (60207, 133888),
    (133584, 58711),
    (133684, 134443),
)


def dedupe_groups(rows, posting_keys):
    """rows: dicts with id, _key, _title_key. posting_keys: job_id -> set of posting keys.

    Two rows are the same job when they share the (company, title, city) key, or
    when they share a posting key *and* the same title key (cross-channel copies
    whose city parse differs). Returns id -> group root.
    """
    uf = _UnionFind()
    first_by_key, first_by_posting = {}, {}
    for r in rows:
        uf.find(r["id"])
        other = first_by_key.setdefault(r["_key"], r["id"])
        uf.union(other, r["id"])
        for pk in posting_keys.get(r["id"], ()):
            other = first_by_posting.setdefault((pk, r["_title_key"]), r["id"])
            uf.union(other, r["id"])
    ids = {r["id"] for r in rows}
    for a, b in MANUAL_SAME_POSTING:
        if a in ids and b in ids:
            uf.union(a, b)
    return {r["id"]: uf.find(r["id"]) for r in rows}


# ---------------------------------------------------------------- main
def db_connect():
    url = os.getenv("DATABASE_URL")
    if not url:
        env = Path(__file__).resolve().parents[1] / ".env"
        for line in env.read_text().splitlines():
            if line.startswith("DATABASE_URL="):
                url = line.split("=", 1)[1].strip()
    m = re.match(r"mysql\+pymysql://([^:]+):([^@]*)@([^:/]+):?(\d+)?/(\w+)", url)
    user, pw, host, port, db = m.groups()
    return pymysql.connect(host=host, port=int(port or 3306), user=user, password=pw, database=db,
                           charset="utf8mb4", autocommit=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--stale-posted-days", type=int, default=365)
    ap.add_argument("--stale-seen-days", type=int, default=120)
    ap.add_argument("--today", default=None, help="reference date YYYY-MM-DD (default: now)")
    a = ap.parse_args()
    now = datetime.strptime(a.today, "%Y-%m-%d") if a.today else datetime.now().replace(microsecond=0)

    conn = db_connect()
    cur = conn.cursor(pymysql.cursors.SSDictCursor)

    # companies -------------------------------------------------------------
    c2 = conn.cursor(pymysql.cursors.DictCursor)
    c2.execute("select c.id,c.name,c.normalized_name,(select count(*) from market_jobs j where j.company_id=c.id) n from market_companies c")
    companies = c2.fetchall()
    groups = defaultdict(list)
    for c in companies:
        groups[company_key(c["name"])].append(c)
    company_canon, company_norm = {}, {}
    for key, members in groups.items():
        canon = max(members, key=lambda c: (c["n"], -c["id"]))
        for c in members:
            company_canon[c["id"]] = canon["id"]
            company_norm[c["id"]] = c["normalized_name"] or nfkc(c["name"])
    merged_companies = sum(1 for k, v in company_canon.items() if k != v)

    # jobs ------------------------------------------------------------------
    cur.execute("""
        select j.id,j.company_id,j.title,j.location_text,j.province,j.salary_text,j.salary_min,j.salary_max,
               j.salary_period,j.salary_months,j.education_requirement,j.experience_requirement,j.experience_min_months,
               j.job_category,j.department,j.employment_type,j.published_at,j.first_seen_at,j.last_seen_at,j.deadline_at,
               j.status,left(concat_ws('\n',j.description,j.requirements,j.responsibilities),4000) jd,
               length(coalesce(j.description,''))+length(coalesce(j.requirements,'')) jd_len,
               f.name family, r.name rtype, c.name city_name_old
        from market_jobs j
        left join market_job_families f on f.id=j.job_family_id
        left join market_recruitment_types r on r.id=j.recruitment_type_id
        left join market_cities c on c.id=j.city_id
    """)
    out = []
    for r in cur:
        title_c = clean_title(r["title"])
        city, prov = extract_city(r["location_text"], r["province"], r["title"], r["jd"])
        if not city and r["city_name_old"]:
            city, prov = find_city(r["city_name_old"])
        smin, smax, smonths = parse_salary(r["salary_text"])
        if smin is None and r["salary_min"] and r["salary_period"] == "month" and 800 <= r["salary_min"] <= 400000:
            smin, smax = r["salary_min"], r["salary_max"] or r["salary_min"]
        if smin is None and not nfkc(r["salary_text"]).strip("-面议薪资 "):
            for m in DESC_SAL_RE.finditer(r["jd"] or ""):
                cand = m.group(1)
                if re.search(r"\d", cand) and re.search(r"[kK千万元]|薪", cand):
                    smin, smax, sm2 = parse_salary(cand)
                    smonths = smonths or sm2
                    if smin:
                        break
        smonths = smonths or r["salary_months"]
        edu = extract_education(r["education_requirement"], r["jd"])
        exp = extract_experience(r["experience_requirement"], r["experience_min_months"], r["jd"])
        cat, direction = classify(title_c, r["job_category"], r["department"], r["family"])
        rt = recruit_type(r["title"], r["rtype"], r["employment_type"], r["jd"])
        ann = is_announcement(r["title"], r["jd"])
        posted = r["published_at"] or r["first_seen_at"]
        fresh = posted
        age = (now - posted).days if posted else None
        seen_age = (now - r["last_seen_at"]).days if r["last_seen_at"] else None
        if r["status"] in ("closed", "deleted", "expired") or (r["deadline_at"] and r["deadline_at"] < now):
            eff, stale = "closed", True
        # legacy rows (status unknown) carry the import time in last_seen_at, so "not seen" only
        # counts for rows a crawler actually tracked as open.
        elif (age is not None and age > a.stale_posted_days) or (
            r["status"] == "open" and seen_age is not None and seen_age > a.stale_seen_days
        ):
            eff, stale = "stale", True
        elif r["status"] == "open":
            eff, stale = "open", False
        else:
            eff, stale = "unverified", False
        richness = (
            (smin is not None) * 3 + (city not in (None, "全国")) * 2 + (edu is not None) + (exp is not None)
            + min(r["jd_len"] or 0, 3000) / 1000 + (r["status"] == "open") * 2
        )
        ccid = company_canon.get(r["company_id"], r["company_id"])
        out.append(dict(
            id=r["id"], clean_title=title_c, norm_city=city, norm_province=prov, norm_salary_min=smin,
            norm_salary_max=smax, norm_salary_months=smonths, norm_education=edu, norm_experience_min_years=exp,
            norm_category=cat, norm_direction=direction, norm_category_path=f"{cat}-{direction}",
            norm_recruit_type=rt, is_announcement=int(ann), is_stale=int(stale), effective_status=eff,
            freshness_at=fresh, stale_days=age, canonical_company_id=ccid,
            _key=(ccid, title_key(r["title"]), city or ""), _title_key=title_key(r["title"]), _rank=(richness, fresh or datetime.min, r["last_seen_at"], r["id"]),
        ))
    cur.close()

    # dedupe ----------------------------------------------------------------
    posting_keys = defaultdict(set)
    c3 = conn.cursor()
    c3.execute("select job_id, source_url from market_job_sources where source_url is not null and source_url<>''")
    for job_id, url in c3.fetchall():
        pk = posting_key(url)
        if pk:
            posting_keys[job_id].add(pk)
    c3.close()
    roots = dedupe_groups(out, posting_keys)
    by_key = defaultdict(list)
    for o in out:
        by_key[roots[o["id"]]].append(o)
    for members in by_key.values():
        gid = min(m["id"] for m in members)
        best = max(members, key=lambda m: m["_rank"])
        for m in members:
            m["dup_group_id"] = gid if len(members) > 1 else None
            m["dup_group_size"] = len(members)
            m["is_canonical"] = int(m is best)

    cols = ["clean_title", "norm_city", "norm_province", "norm_salary_min", "norm_salary_max", "norm_salary_months",
            "norm_education", "norm_experience_min_years", "norm_category", "norm_direction", "norm_category_path",
            "norm_recruit_type", "is_announcement", "is_stale", "effective_status", "freshness_at", "stale_days",
            "dup_group_id", "dup_group_size", "is_canonical", "canonical_company_id"]
    stats = Counter()
    for o in out:
        stats["rows"] += 1
        stats["salary"] += o["norm_salary_min"] is not None
        stats["city"] += o["norm_city"] is not None
        stats["announcement"] += o["is_announcement"]
        stats["stale"] += o["is_stale"]
        stats["dup_rows"] += o["dup_group_id"] is not None
        stats["canonical_active"] += o["is_canonical"] and not o["is_announcement"] and not o["is_stale"]
    stats["dup_groups"] = sum(1 for v in by_key.values() if len(v) > 1)
    stats["company_merged"] = merged_companies
    print(dict(stats))
    if a.dry_run:
        print("dry-run: nothing written")
        return

    w = conn.cursor()
    w.execute("drop temporary table if exists tmp_market_clean")
    w.execute("create temporary table tmp_market_clean like market_jobs")
    w.execute("alter table tmp_market_clean modify company_id int null, modify identity_key varchar(64) null, modify title varchar(255) null,"
              " modify salary_period varchar(20) null, modify salary_currency varchar(20) null, modify first_seen_at datetime null,"
              " modify last_seen_at datetime null, modify status varchar(20) null, modify quality_score int null,"
              " modify quality_grade varchar(20) null, modify quality_reasons json null, modify gate_policy_version varchar(80) null,"
              " modify gate_evaluated_at datetime null, drop index ix_market_jobs_identity_key")
    sql = f"insert into tmp_market_clean (id,{','.join(cols)}) values ({','.join(['%s'] * (len(cols) + 1))})"
    batch = [[o["id"]] + [o[c] for c in cols] for o in out]
    for i in range(0, len(batch), 5000):
        w.executemany(sql, batch[i:i + 5000])
    sets = ",".join(f"j.{c}=t.{c}" for c in cols)
    # keep updated_at untouched: cleaning is a derived layer, not a source change
    w.execute(f"update market_jobs j join tmp_market_clean t on t.id=j.id set {sets}, j.clean_version=%s, j.cleaned_at=%s,"
              f" j.updated_at=j.updated_at", (CLEAN_VERSION, now))
    for cid, canon in company_canon.items():
        w.execute("update market_companies set canonical_company_id=%s, normalized_name=coalesce(nullif(normalized_name,''),%s),"
                  " updated_at=updated_at where id=%s", (canon, company_norm[cid], cid))
    conn.commit()
    print("written", len(out), "jobs,", len(company_canon), "companies; version", CLEAN_VERSION)


if __name__ == "__main__":
    sys.exit(main())
