"""人工标注的简历×岗位评分回归集（resume-job-fit-v4）。

每条用例写明人工判断的分数区间 / 档位，防止评分口径再出现“硬门槛不满足反而最高分”这类反转。
"""

import unittest

from app.services.opportunity_analysis_service import (
    conclusion_matches_band,
    directions_of,
    score_resume_against_job,
)

JAVA_RESUME = """李晓雯 2026届应届生
求职意向：Java 后端开发工程师
2022.09-2026.06 浙江工业大学 计算机科学与技术 本科
实习：后端开发实习生，使用 Spring Boot + MyBatis 开发订单查询接口，引入 Redis 缓存，参与 MySQL 慢查询优化
项目：校园二手交易平台，Spring Boot、MySQL、Redis、Vue3、Docker、RabbitMQ
课程设计：基于 Netty 和 ZooKeeper 的简易 RPC 框架
专业技能：Java、Spring Boot、MyBatis、MySQL、Redis、Linux、Git、Docker；主修数据结构、操作系统"""

DATA_RESUME = """王一 2026届 统计学 本科
求职意向：数据分析师
实习：数据分析实习生，使用 Python、SQL、Excel 完成用户留存分析，用 Tableau 制作看板
技能：Python、SQL、Excel、Tableau、统计分析"""

DESIGN_RESUME = """赵敏 2026届 视觉传达设计 本科
求职意向：UI 设计师
作品：App 界面改版，使用 Figma、Photoshop 完成交互稿与视觉稿
技能：Figma、Photoshop、Illustrator"""

MASTER_RESUME = """陈一 2026届 计算机科学与技术 硕士
求职意向：算法工程师
研究方向：推荐系统，熟悉 Python、PyTorch、机器学习、深度学习"""

# (名称, 简历, 岗位, 期望最低分, 期望最高分, 期望档位)
CASES = [
    ("Java简历×盒马研发工程师JAVA（JD未写门槛）", JAVA_RESUME,
     {"title": "研发工程师JAVA", "job_family": "软件研发", "job_category": "技术类", "skills": ["Java", "MySQL", "SQL", "数据结构", "算法"]},
     75, 95, "high"),
    ("Java简历×Java开发工程师（本科、计算机）", JAVA_RESUME,
     {"title": "JAVA开发工程师", "skills": ["Java", "MySQL", "Redis", "Spring"], "education_requirement": "本科及以上", "major_requirement": "计算机相关专业"},
     85, 100, "high"),
    ("Java简历×要求硕士的Java岗：必须被封顶", JAVA_RESUME,
     {"title": "校招-JAVA开发工程师（B端）", "skills": ["Java", "Kafka", "MySQL", "Redis"], "education_requirement": "硕士及以上", "major_requirement": "计算机相关专业"},
     0, 40, "gate"),
    ("Java简历×要求5年经验的Java岗：必须被封顶", JAVA_RESUME,
     {"title": "高级Java开发工程师", "skills": ["Java", "MySQL"], "experience_requirement": "5年以上开发经验"},
     0, 40, "gate"),
    ("Java简历×后端开发（Golang为主）", JAVA_RESUME,
     {"title": "后端开发工程师", "skills": ["Golang", "Kubernetes", "gRPC", "MySQL"]},
     50, 74, "medium"),
    ("Java简历×数据分析师：方向不符", JAVA_RESUME,
     {"title": "数据分析师", "job_family": "数据", "skills": ["Python", "Tableau", "统计分析", "SQL"]},
     0, 49, "low"),
    ("Java简历×销售代表：方向与技能都不符", JAVA_RESUME,
     {"title": "销售代表", "job_family": "销售与商务", "skills": ["客户开发", "谈判"]},
     0, 20, "low"),
    ("Java简历×Android开发：同属软件研发，技能部分重合", JAVA_RESUME,
     {"title": "Android开发工程师", "skills": ["Android开发", "Kotlin", "Java"]},
     50, 85, None),
    ("数据简历×数据分析师（本科、统计）", DATA_RESUME,
     {"title": "数据分析师", "skills": ["Python", "SQL", "Excel", "Tableau"], "education_requirement": "本科", "major_requirement": "统计学、数学相关专业"},
     90, 100, "high"),
    ("数据简历×数据分析实习生（JD只写技能）", DATA_RESUME,
     {"title": "数据分析实习生", "skills": ["Python", "SQL", "Power BI"]},
     75, 100, "high"),
    ("数据简历×Java后端：方向不符", DATA_RESUME,
     {"title": "Java后端开发", "skills": ["Java", "Spring", "MySQL"]},
     0, 49, "low"),
    ("数据简历×要求计算机专业的数据开发：专业门槛封顶", DATA_RESUME,
     {"title": "数据开发工程师", "skills": ["SQL", "Python", "Hive"], "major_requirement": "计算机、软件工程专业"},
     0, 40, "gate"),
    ("设计简历×UI设计师", DESIGN_RESUME,
     {"title": "UI设计师", "skills": ["Figma", "Photoshop"], "education_requirement": "本科"},
     90, 100, "high"),
    ("设计简历×前端开发：方向不符", DESIGN_RESUME,
     {"title": "前端开发工程师", "skills": ["JavaScript", "React", "TypeScript"]},
     0, 30, "low"),
    ("硕士简历×算法工程师（硕士要求）", MASTER_RESUME,
     {"title": "推荐算法工程师", "skills": ["Python", "PyTorch", "机器学习"], "education_requirement": "硕士及以上"},
     90, 100, "high"),
    ("硕士简历×要求博士的研究员：学历门槛封顶", MASTER_RESUME,
     {"title": "算法研究员", "skills": ["Python", "深度学习"], "education_requirement": "博士"},
     0, 40, "gate"),
    ("JD什么都没写：不应给出高分也不应崩溃", JAVA_RESUME,
     {"title": "储备干部"},
     0, 0, None),
    ("JD只写方向：同方向应得满分区间而非 35", JAVA_RESUME,
     {"title": "Java开发工程师"},
     90, 100, "high"),
    ("技能隐含：写了MySQL视为具备SQL证据", JAVA_RESUME,
     {"title": "Java开发", "skills": ["SQL"]},
     90, 100, "high"),
    ("硬门槛封顶后仍低于同岗位无门槛版本", JAVA_RESUME,
     {"title": "JAVA开发工程师", "skills": ["Java", "MySQL", "Redis"], "education_requirement": "硕士"},
     0, 40, "gate"),
]


class OpportunityScoringRegressionTest(unittest.TestCase):
    def test_labeled_cases(self):
        for name, resume, job, low, high, band in CASES:
            with self.subTest(name):
                score, breakdown = score_resume_against_job(resume, [], job, {})
                self.assertGreaterEqual(score, low, f"{name}: {score} {breakdown}")
                self.assertLessEqual(score, high, f"{name}: {score} {breakdown}")
                if band:
                    self.assertEqual(band, breakdown["band"], f"{name}: {score} {breakdown}")

    def test_hard_gate_never_outranks_ungated_twin(self):
        base = {"title": "JAVA开发工程师", "skills": ["Java", "MySQL", "Redis"]}
        open_score, _ = score_resume_against_job(JAVA_RESUME, [], base, {})
        gated_score, gated = score_resume_against_job(JAVA_RESUME, [], {**base, "education_requirement": "硕士"}, {})
        self.assertGreater(open_score, gated_score)
        self.assertTrue(gated["hard_gate_failed"])
        self.assertLessEqual(gated_score, 40)

    def test_unstated_requirements_are_labeled_not_penalised(self):
        score, breakdown = score_resume_against_job(JAVA_RESUME, [], {"title": "研发工程师JAVA", "skills": ["Java"]}, {})
        self.assertEqual(["学历", "专业", "经验年限"], breakdown["unstated_gates"])
        self.assertEqual("JD未写，需确认", breakdown["unstated_label"])
        self.assertIn("background", breakdown["excluded"])
        self.assertEqual(100, score)

    def test_direction_synonyms(self):
        self.assertIn("软件研发", directions_of("研发工程师JAVA"))
        self.assertIn("软件研发", directions_of("求职意向：Java 后端开发工程师"))
        self.assertNotIn("软件研发", directions_of("数据分析师"))
        self.assertEqual(set(), directions_of("图书馆志愿者"))

    def test_conclusion_band_check(self):
        self.assertTrue(conclusion_matches_band("匹配度较高：你有 Java 实习证据。", "high"))
        self.assertFalse(conclusion_matches_band("值得尝试，岗位和你高度对口。", "gate"))
        self.assertTrue(conclusion_matches_band("先确认门槛：岗位要求硕士，你是本科。", "gate"))
        self.assertFalse(conclusion_matches_band("值得尝试，核心技能证据是齐的。", "low"))
        self.assertTrue(conclusion_matches_band("可以尝试，但需先补强多线程证据。", "medium"))
        self.assertFalse(conclusion_matches_band("可以尝试，但需先补强，你与岗位高度相关。", "medium"))


if __name__ == "__main__":
    unittest.main()
