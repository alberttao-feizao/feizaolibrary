#!/usr/bin/env python3
"""feizaolibrary v2.0.0 · 建库脚本

根据一份 JSON 配置，在目标目录生成一套 Obsidian 私人书库：
固定模块（索引导航、个人档案、个人画像〔含口述、日记、沉淀、关系网络〕、大文件区、归档）
+ 按用户情况选择的业务模块 + 系统运行手册（SOP-01～08）+ 运维工具 + 自动化任务提示词
+ AGENTS.md / CLAUDE.md + Obsidian 设置。

用法：
  python3 init_vault.py --config 配置.json --root 库根目录 [--dry-run] [--no-obsidian] [--print-tables]

安全：已存在的同名文件一律跳过，不覆盖、不删除。检测到已有库时自动进入增量模式（已有目录不重新编号）。
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys

VERSION = "2.0.0"
SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TPL_DIR = os.path.join(SKILL_DIR, "assets", "vault_template")
TOOL_SRC = os.path.join(SKILL_DIR, "scripts", "vault_tool.py")

A, B, C, D = "正文智能更新（格式 A）", "事实字段更新（格式 B）", "表格加一行（格式 C）", "列表加一行（格式 D）"

# ---------------------------------------------------------------------------
# 可选业务模块。固定模块（nav / profile / portrait / bigfiles / archive）不在这里。
#   routing: (排序键, 信息类型, 关键词, 目标, 写法)
# ---------------------------------------------------------------------------
MODULES = {
    "experience": dict(
        name="经历素材库", idx="00_经历索引",
        purpose="一段经历一张卡片（EXP- 实习/工作，PRJ- 项目）+ 技能矩阵", not_for="原始附件（放各业务目录）",
        intake=[], routing=[("r05", "经历 / 项目成果", "新数字、新项目、获奖结果、被表扬、上线", "`{dir}/` 对应卡片（用 find 找）", A)],
        home=[("查某段经历、取简历 bullet", "[[00_经历索引|经历索引]] → 对应卡片 → [[技能矩阵]]")],
        read=[("查某段经历的细节", "`{dir}/00_经历索引.md` → `EXP-*.md`、`PRJ-*.md`")]),
    "resume": dict(
        name="简历库", idx="简历版本台账",
        purpose="现役简历成品（按语言 / 方向分子目录）", not_for="简历素材（放经历素材库）、面试稿",
        intake=[("是简历成品吗？", "`{dir}/` 对应语言子目录")], routing=[],
        home=[("写 / 改简历", "[[简历版本台账]] → [[简历素材速查表]]")],
        read=[("写简历、自我介绍", "`{nav}/简历素材速查表.md` → 经历索引 → 对应卡片")]),
    "certs": dict(
        name="证书资质", idx="证书台账",
        purpose="证书、成绩单、获奖证明的扫描件 + 台账", not_for="竞赛过程材料",
        intake=[("是证书、成绩单、获奖证明吗？", "`{dir}/扫描件/`")],
        routing=[("r16", "证书", "新证书、新成绩、续期", "[[证书台账]]", C)],
        home=[("找证书", "[[证书台账]]")], read=[("找证书", "`{dir}/证书台账.md`")]),
    "portfolio": dict(
        name="作品集", idx="作品集索引",
        purpose="可展示的作品、源码、文章、设计稿", not_for="课程作业（放学业）",
        intake=[("是可以展示的作品、代码、文章吗？", "`{dir}/`")], routing=[],
        home=[("找作品", "[[作品集索引]]")], read=[("找作品", "`{dir}/作品集索引.md`")]),
    "jobhunt": dict(
        name="求职进程", idx="00_求职索引",
        purpose="投递、笔试、面试、自我介绍、录用通知", not_for="简历成品（放简历库）",
        intake=[("是投递、面试、offer 相关吗？", "`{dir}/`")],
        routing=[("r06", "求职动作", "投递、笔试、面试、谈薪、内推", "[[投递追踪]]", C),
                 ("r07", "面试题 / 好的回答", "「面试官问了……」", "[[面试话术库]]", A),
                 ("r08", "职业方向与规划", "想做什么工作、转方向、换城市的打算", "[[职业发展地图]]", A)],
        home=[("准备面试", "[[面试话术库]] → [[投递追踪]]"), ("想职业方向", "[[职业发展地图]]")],
        read=[("职业规划、谈薪、换方向", "`{nav}/职业发展地图.md`"), ("准备面试", "`{dir}/面试话术库.md`")]),
    "study": dict(
        name="学业与课程", idx="00_学业索引",
        purpose="课程、作业、实验、论文、导师事务", not_for="竞赛（放竞赛与活动）",
        intake=[("是课程、作业、论文、导师事务吗？", "`{dir}/`")],
        routing=[("r15", "学业", "课程、作业、截止日期、老师、论文进展", "[[00_学业索引]]", A)],
        home=[("找课程作业 / 论文", "[[00_学业索引|学业索引]]")], read=[("课程、论文", "`{dir}/00_学业索引.md`")]),
    "work": dict(
        name="工作与述职", idx="00_工作索引",
        purpose="可以个人留存的工作材料：述职、答辩、绩效、个人复盘", not_for="公司保密数据、客户资料",
        intake=[("是述职、答辩、绩效、个人工作复盘吗？", "`{dir}/`")],
        routing=[("r05b", "工作安排与复盘", "述职、答辩、绩效、换组、周报要点", "[[00_工作索引]]", A)],
        home=[("找述职 / 答辩 / 绩效材料", "[[00_工作索引|工作索引]]")], read=[("述职、答辩、绩效", "`{dir}/00_工作索引.md`")],
        private=True),
    "competition": dict(
        name="竞赛与活动", idx="00_竞赛索引",
        purpose="赛事材料、活动记录、报销票据", not_for="作品源码（放作品集）",
        intake=[("是竞赛材料或报销票据吗？", "`{dir}/`")], routing=[],
        home=[("竞赛材料 / 报销", "[[00_竞赛索引|竞赛索引]]")], read=[("竞赛与报销", "`{dir}/00_竞赛索引.md`")]),
    "reading": dict(
        name="阅读与学习", idx="00_阅读索引",
        purpose="读书笔记、网课笔记、文章摘录、书单", not_for="学校课程（放学业）",
        intake=[("是读书笔记、电子书、网课资料吗？", "`{dir}/`")],
        routing=[("r14b", "阅读与学习", "书、文章、网课、摘抄、读后感", "[[00_阅读索引]]", A)],
        home=[("看书单 / 读书笔记", "[[00_阅读索引|阅读索引]]")], read=[("读过什么、书单", "`{dir}/00_阅读索引.md`")]),
    "life": dict(
        name="生活与杂项", idx="00_生活索引",
        purpose="生活照片、票据、维权、创作", not_for="任何工作材料",
        intake=[("是生活照片、票据、维权材料吗？", "`{dir}/`")], routing=[],
        home=[("照片 / 生活材料", "[[00_生活索引|生活索引]]")], read=[("生活材料", "`{dir}/00_生活索引.md`")]),
    "finance": dict(
        name="财务与合同", idx="00_财务索引",
        purpose="合同、租房、保险、税务、大额账单", not_for="账号密码（放敏感信息）",
        intake=[("是合同、保险、税务、账单吗？", "`{dir}/`")],
        routing=[("r14c", "钱与合同", "签合同、租房、保险、报税、大额支出", "[[00_财务索引]]", A)],
        home=[("找合同 / 保险 / 账单", "[[00_财务索引|财务索引]]")], read=[("合同、保险、账单", "`{dir}/00_财务索引.md`")],
        private=True),
    "health": dict(
        name="健康档案", idx="00_健康索引",
        purpose="体检报告、病历、处方、疫苗记录", not_for="日常作息感受（放个人画像）",
        intake=[("是体检报告、病历、处方吗？", "`{dir}/`")],
        routing=[("r13b", "就医与体检", "体检结果、看病、用药、过敏", "[[00_健康索引]]", A)],
        home=[("查体检 / 病历", "[[00_健康索引|健康索引]]")], read=[("体检、病历、用药", "`{dir}/00_健康索引.md`")],
        private=True),
}
ORDER = ["experience", "resume", "certs", "portfolio", "jobhunt", "study", "work",
         "competition", "reading", "life", "finance", "health"]
INTAKE_ORDER = ["certs", "resume", "jobhunt", "study", "work", "competition", "portfolio",
                "reading", "finance", "health", "life"]

SUBDIRS = {
    "nav": ["收件箱", "附件", "模板", "系统运行手册/工具", "系统运行手册/示例"],
    "profile": [],
    "portrait": ["每日记录", "日记", "沉淀记录", "关系网络"],
    "resume": ["中文版", "英文版", "定向投递版"],
    "certs": ["扫描件"],
    "jobhunt": ["面试记录", "录用通知", "自我介绍"],
    "study": ["课程", "论文"],
    "work": ["述职与答辩", "绩效与复盘"],
    "competition": ["竞赛报销"],
    "reading": ["读书笔记", "电子书"],
    "life": ["照片/未分类", "票据与维权"],
    "finance": ["合同", "保险", "税务与账单"],
    "health": ["体检报告", "病历与处方"],
    "bigfiles": [],
    "archive": ["历史版本", "待确认", "重复文件", "AI生成草稿", "空文件"],
}

# 只有满足条件时才生成的模板文件（相对各模块模板目录）
CONDITIONAL = {
    "nav/职业发展地图.md": ["jobhunt"],
    "nav/简历素材速查表.md": ["resume", "experience"],
    "nav/模板/模板_经历卡片.md": ["experience"],
    "nav/模板/模板_面试复盘.md": ["jobhunt"],
    "profile/证件材料/00_证件清单.md": ["id_docs"],
}

WEEKDAY = {"MO": "周一", "TU": "周二", "WE": "周三", "TH": "周四", "FR": "周五", "SA": "周六", "SU": "周日"}


def cell(c):
    """表格单元格里 [[链接|别名]] 的竖线要转义，否则 Obsidian 会把表格拆坏。"""
    return re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"[[\1\\|\2]]", str(c))


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def hm(s, default):
    try:
        h, m = (s or default).split(":")
        return int(h), int(m)
    except ValueError:
        h, m = default.split(":")
        return int(h), int(m)


class Vault:
    def __init__(self, cfg, root, fixed_dirs=None):
        self.cfg = cfg
        self.root = os.path.abspath(root)
        self.today = cfg.get("created") or dt.date.today().isoformat()
        self.fixed = {k: v for k, v in (fixed_dirs or {}).items() if v}
        sel = [m for m in cfg.get("modules", []) if m in MODULES]
        unknown = [m for m in cfg.get("modules", []) if m not in MODULES
                   and m not in ("nav", "profile", "portrait", "bigfiles", "archive")]
        if unknown:
            print("提示：未知模块已忽略 →", unknown, "（自定义模块请写在 custom_modules 里）")
        self.selected = set(sel)
        mode = cfg.get("sensitive_mode", "central")
        self.flags = {"sens_inline" if mode == "inline" else "sens_central"}
        if cfg.get("photos", {}).get("enabled"):
            self.flags.add("photos")
        if cfg.get("id_docs"):
            self.flags.add("id_docs")
        if cfg.get("psych", {}).get("start_now"):
            self.flags.add("psych_now")
        names = cfg.get("custom_names", {})
        self.mods, self.order = {}, []
        used = [int(v[:2]) for v in self.fixed.values() if v[:2].isdigit() and int(v[:2]) < 98]
        self._next = max(used) + 1 if used else None
        self._add("nav", dict(name=names.get("nav", "索引导航"), idx="首页"), "00")
        self._add("profile", dict(name=names.get("profile", "个人档案"), idx="个人核心档案",
                                  purpose="身份事实、教育背景、证件材料（事实唯一真源）",
                                  not_for="简历成品、性格偏好（放个人画像）"), "01")
        self._add("portrait", dict(name=names.get("portrait", "个人画像"), idx="00_个人画像索引",
                                   purpose="每日口述、日记、沉淀报告、关系网络、价值观、决策、协作方式、情绪、作息、爱好、时间线",
                                   not_for="可对外的事实（放个人档案）", private=True), "02")
        n = 3
        for k in ORDER:
            if k in self.selected:
                self._add(k, dict(MODULES[k], name=names.get(k, MODULES[k]["name"])), f"{n:02d}")
                n += 1
        for cm in cfg.get("custom_modules", []):
            key = "custom_" + cm["key"]
            idx = cm.get("index") or f"00_{cm['name']}索引"
            self._add(key, dict(
                name=cm["name"], idx=idx, purpose=cm.get("purpose", ""), not_for=cm.get("not_for", ""),
                intake=[(cm["intake"], "`{dir}/`")] if cm.get("intake") else [],
                routing=[("r14d", cm["name"], cm.get("keywords", cm["name"]), f"[[{idx}]]", A)] if cm.get("keywords") else [],
                home=[(f"找{cm['name']}材料", f"[[{idx}]]")], read=[(cm["name"], f"`{{dir}}/{idx}.md`")],
                private=cm.get("private", False), custom=True), f"{n:02d}")
            n += 1
        for tp in cfg.get("third_parties", []):
            nm = tp["name"]
            idx = f"00_{nm}材料索引"
            scope = tp.get("scope", "代办材料")
            self._add("tp_" + nm, dict(
                name=f"第三方_{nm}", idx=idx, purpose=f"{nm}（{tp.get('relation', '')}）相关 · {scope}",
                not_for="自己的材料", intake=[(f"是{nm}的材料吗？（{scope}）", "`{dir}/`")],
                routing=[("r04", f"{nm}的代办事务", f"{nm}、{scope}", f"[[{idx}]]", A)],
                home=[(f"{nm}相关材料", f"[[{idx}]]")], read=[(f"帮{nm}办事", f"`{{dir}}/{idx}.md`")],
                private=True, third_party=tp), f"{n:02d}")
            n += 1
        self._add("bigfiles", dict(name="大文件区", idx="00_大文件区说明",
                                   purpose=">100 MB 的文件、依赖目录、构建缓存", not_for="任何需要日常查看的文件",
                                   intake=[("超过 100 MB，或是缓存 / 依赖目录？", "`{dir}/项目名/`")]), "98")
        self._add("archive", dict(name="归档", idx="_待确认清单",
                                  purpose="历史版本、重复件、空文件、待确认、AI 生成草稿", not_for="现役文件"), "99")

    def _add(self, key, meta, num):
        meta = dict(meta)
        for f in ("intake", "routing", "home", "read"):
            meta.setdefault(f, [])
        if key in self.fixed:
            meta["dir"] = self.fixed[key]
        elif self._next is not None and num not in ("00", "01", "02", "98", "99"):
            meta["dir"] = f"{self._next:02d}_{meta['name']}"
            self._next += 1
        else:
            meta["dir"] = f"{num}_{meta['name']}"
        self.mods[key] = meta
        self.order.append(key)
        self.order.sort(key=lambda k: self.mods[k]["dir"])

    def has(self, key):
        return key in self.mods or key in self.flags

    def fmt(self, s, m=None):
        s = (s.replace("{nav}", self.mods["nav"]["dir"]).replace("{TA}", self.cfg.get("pronoun", "TA"))
             .replace("{portrait}", self.mods["portrait"]["dir"]).replace("{profile}", self.mods["profile"]["dir"]))
        return s.replace("{dir}", m["dir"]) if m else s

    # ---------- 核心路由（固定模块） ----------
    def core_routing(self):
        P = self.mods["portrait"]["dir"]
        if self.has("sens_central"):
            sens = ("r01", "敏感信息", "证件号、住址、银行卡、账号密码、新手机号", "[[敏感信息_勿外传]]", B + "；其他卡片只写「见敏感信息」")
        else:
            sens = ("r01", "敏感信息", "证件号、住址、银行卡、新手机号（密码与密钥除外）",
                    "所属主卡：本人 [[个人核心档案]]，他人写各自人物卡；密码与密钥只写 [[敏感信息_勿外传]]", B)
        return [sens,
                ("r02", "关键事实变化", "毕业、入职、离职、offer、结婚、搬家、换城市", "[[个人核心档案]]", B),
                ("r03", "感情", "恋人、约会、争吵、分手、婚姻", "[[关系与亲密关系偏好]]；对方的事实写其人物卡", A + "，最高私密"),
                ("r09", "决定", "「我决定……」「最后还是选了……」", "[[决策偏好]] 的「决策记录」表", C),
                ("r10", "人", "新认识的人、某人的近况、和某人的互动", f"人物卡 `{P}/关系网络/分类/姓名.md`（先查 [[00_人物目录]]）", A),
                ("r11", "价值观 / 目标 / 想要的生活", "「我最在意……」「我以后想……」", "[[价值观与内在驱动]]", A),
                ("r12", "情绪与自我认识", "焦虑、开心、对自己的评价、反思", "[[情绪模式与自我觉察]]", A),
                ("r13", "作息、身体、精力", "睡觉时间、熬夜、饿、疼、运动", "[[作息与精力]]", A),
                ("r14", "爱好与生活", "吃、做饭、旅行、书影音、游戏、收藏", "[[兴趣爱好与生活方式]]", A),
                ("r17", "待办、点子、想做的事", "「要……」「想做个……」「记得……」", "[[待办与想法]]", D),
                ("r99", "人生大事件", "以上任一类中特别重要的（毕业、入职、获奖、结婚、搬家）",
                 "先按上面写，**另外**在 [[成长时间线]] 加一行", "时间线加一行")]

    def routing_rows(self):
        rows = list(self.core_routing())
        for k in self.order:
            for r in self.mods[k]["routing"]:
                rows.append((r[0], r[1], r[2], self.fmt(r[3], self.mods[k]), r[4]))
        rows.sort(key=lambda r: r[0])
        return rows

    def routing_table(self):
        return md_table(["#", "信息类型", "判断关键词 / 例子", "目标文件", "写法"],
                        [(i + 1, f"**{r[1]}**", r[2], r[3], r[4]) for i, r in enumerate(self.routing_rows())])

    def keyword_table(self):
        rows = [(r[2], r[3]) for r in self.routing_rows() if r[0] not in ("r01", "r99")]
        rows.append(("具体人名、项目名、地名", "第一次出现时查 [[00_人物目录]] 或对应索引；常出现的就在本表加一行"))
        return md_table(["用户提到", "读哪里"], rows)

    def intake_table(self):
        rows = []
        conf = self.cfg.get("confidential_work")
        if conf:
            rows.append((f"是{conf}吗？", "**不入库**，告诉用户留在原处"))
        for k in self.order:
            if k.startswith("tp_"):
                rows += [(q, self.fmt(t, self.mods[k])) for q, t in self.mods[k]["intake"]]
        if self.has("id_docs"):
            rows.append(("是本人的证件（身份证、护照、户口簿、驾照、学生证）吗？",
                         f"`{self.mods['profile']['dir']}/证件材料/原件/`，并更新 [[00_证件清单]]"))
        else:
            rows.append(("是本人的证件（身份证、护照、户口簿、驾照、学生证）吗？",
                         f"先运行 SOP-06 第三节建立 `{self.mods['profile']['dir']}/证件材料/`"))
        rows.append(("是毕业证、学位证、录取通知书、成绩单吗？", f"`{self.mods['profile']['dir']}/学历材料/`"))
        for k in INTAKE_ORDER + [k for k in self.order if k.startswith("custom_")]:
            if k in self.mods:
                rows += [(q, self.fmt(t, self.mods[k])) for q, t in self.mods[k]["intake"]]
        rows += [(q, self.fmt(t, self.mods["bigfiles"])) for q, t in self.mods["bigfiles"]["intake"]]
        rows.append(("是一类全新的材料，现有模块都放不下，且以后还会有？", "按 SOP-06 第三节新建模块（`add-module`）"))
        rows.append(("判断不了", f"`{self.mods['archive']['dir']}/待确认/`，并更新 [[_待确认清单]]"))
        return md_table(["#", "问题", "是 → 放到"], [(i + 1, q, t) for i, (q, t) in enumerate(rows)])

    def dir_table(self):
        rows = [("`" + self.mods["nav"]["dir"] + "`", "首页、规则、台账、模板、收件箱、系统运行手册", "业务文件")]
        rows += [("`" + self.mods[k]["dir"] + "`", self.mods[k].get("purpose", ""), self.mods[k].get("not_for", ""))
                 for k in self.order[1:]]
        return md_table(["目录", "只放什么", "不放什么"], rows)

    def tree(self):
        lines = []
        for k in self.order:
            m = self.mods[k]
            p = "首页、规则、台账、模板、收件箱、运行手册" if k == "nav" else m.get("purpose", "")
            lines.append(f"{m['dir'] + '/':<16}{p}{'（私密）' if m.get('private') else ''}")
        return "```\n" + "\n".join(lines) + "\n```"

    def home_table(self):
        P = self.mods["portrait"]["dir"]
        rows = [("**了解我是怎样的人 / 让 AI 懂我**", "[[00_个人画像索引|个人画像]]"),
                ("**随手记点什么**", "左侧栏日历图标 → 今日笔记 → 按语音键说话（只放自己专门说的话）"),
                ("**把口述写成日记**", f"每天 {self.cfg.get('diary', {}).get('time', '22:00')} 自动；想立刻要就说「写日记」"),
                ("**让 AI 整理最近的记录**", "对 AI 说「沉淀一下」"),
                ("**把一件事记进档案**", "对 AI 说「记一下：……」，它会直接写进对应卡片"),
                ("**做心理测评**", "在对话框输入「开始心理测评」（[[SOP-08_心理测评]]）"),
                ("身边的人", "[[00_人物目录|人物目录]]"),
                ("填表单（学历 / 联系方式 / 证件号）", "[[个人核心档案]] → [[教育背景]]" +
                 (" → [[敏感信息_勿外传]]" if self.has("sens_central") else ""))]
        for k in self.order:
            rows += [(a, self.fmt(b, self.mods[k])) for a, b in self.mods[k]["home"]]
        return md_table(["我要…", "打开"], rows)

    def read_table(self):
        P, F, N = self.mods["portrait"]["dir"], self.mods["profile"]["dir"], self.mods["nav"]["dir"]
        TA = self.cfg.get("pronoun", "TA")
        rows = [(f"了解{TA} / 给人生或职业建议", f"`{P}/00_个人画像索引.md` → 价值观、决策偏好"),
                (f"怎么和{TA}协作", f"`{P}/工作方式与协作偏好.md`"),
                ("身边的人", f"`{P}/关系网络/00_人物目录.md` → 对应人物卡"),
                ("最近发生了什么", f"`{P}/日记/`（最近 7 篇）+ `{P}/沉淀记录/` 最新报告"),
                ("心理测评结果", f"`{P}/心理测评_*.md`（做过才有）")]
        if self.has("sens_central"):
            rows.append(("填表、查证件号 / 地址", f"`{F}/个人核心档案.md` → 需要时才读 `{F}/敏感信息_勿外传.md`"))
        else:
            rows.append(("填表、查证件号 / 地址", f"`{F}/个人核心档案.md`（本人）或对应人物卡（他人）"))
        for k in self.order:
            rows += [(self.fmt(a, self.mods[k]), self.fmt(b, self.mods[k])) for a, b in self.mods[k]["read"]]
        rows += [("新文件该放哪", f"`{N}/系统运行手册/SOP-06_文件入库与库维护.md`"),
                 ("待办、点子", f"`{N}/待办与想法.md`"), ("全库文件清单", f"`{N}/文件总台账.csv`")]
        return md_table(["任务", "先读"], rows)

    def domain_links(self):
        return " · ".join(f"[[{self.mods[k]['idx']}|{self.mods[k]['name']}]]" for k in self.order[1:] if k != "archive")

    def privacy_list(self):
        items = []
        if self.has("sens_central"):
            items.append("`" + self.mods["profile"]["dir"] + "/敏感信息_勿外传.md`")
        items += ["`" + self.mods[k]["dir"] + "/`" for k in self.order if self.mods[k].get("private")]
        return "、".join(items)

    def numbered(self, items, empty):
        items = [i for i in items if i]
        return "\n".join(f"{i + 1}. {t}" for i, t in enumerate(items)) if items else empty

    def asr_table(self):
        fx = self.cfg.get("asr_fixes", {})
        if not fx:
            return "（暂无。第一次遇到反复出现的识别错误时，在这里加一行。）"
        return md_table(["语音识别常写成", "实际是"], list(fx.items()))

    def sens_rule(self):
        F = self.mods["profile"]["dir"]
        if self.has("sens_central"):
            return (f"**集中存放**：证件号、详细住址、银行卡、账号密码只写在 `{F}/敏感信息_勿外传.md`；"
                    "其他卡片（包括人物卡）只写「见敏感信息」。AI 只在当前任务确实需要时才打开这份文件，"
                    "不把其中内容复制到任何别的文件、日志或报告。")
        return (f"**写在卡片里**：证件号、住址等按用途明文写在所属主卡（本人写 [[个人核心档案]]，他人写各自人物卡），"
                f"方便使用时直接提取、浏览时一目了然。密码、API 密钥等账户凭据仍只集中在 `{F}/敏感信息_勿外传.md`。"
                "这些内容只在本地使用，对外材料按用途筛选，外发前确认。")

    # ---------- 自动化 ----------
    def automations(self):
        a = self.cfg.get("automations", {})
        dh, dm = hm(self.cfg.get("diary", {}).get("time"), "22:00")
        wd = a.get("weekly_day", "SU")
        wh, wm = hm(a.get("weekly_time"), "21:00")
        md = int(a.get("monthly_day", 1))
        mh, mm = hm(a.get("monthly_time"), "10:00")
        return {
            "AUTO_DIARY_WHEN": f"每天 {dh:02d}:{dm:02d}",
            "AUTO_DIARY_RRULE": f"FREQ=DAILY;BYHOUR={dh};BYMINUTE={dm}",
            "AUTO_WEEKLY_WHEN": f"每{WEEKDAY.get(wd, '周日')} {wh:02d}:{wm:02d}",
            "AUTO_WEEKLY_RRULE": f"FREQ=WEEKLY;BYDAY={wd};BYHOUR={wh};BYMINUTE={wm}",
            "AUTO_MONTHLY_WHEN": f"每月 {md} 日 {mh:02d}:{mm:02d}",
            "AUTO_MONTHLY_RRULE": f"FREQ=MONTHLY;BYMONTHDAY={md};BYHOUR={mh};BYMINUTE={mm}",
            "AUTO_WEEKLY_DAY": WEEKDAY.get(wd, "周日"),
        }

    def ctx(self):
        c = self.cfg
        d, s, ph = c.get("diary", {}), c.get("distill", {}), c.get("photos", {})
        nav = self.mods["nav"]["dir"]
        tool_abs = os.path.join(self.root, nav, "系统运行手册", "工具", "vault_tool.py")
        v = {
            "OWNER": c["owner"], "CALL": c.get("call", c["owner"]), "TA": c.get("pronoun", "TA"),
            "VAULT_NAME": c.get("vault_name", c["owner"] + "的私人书库"), "TODAY": self.today, "VERSION": VERSION,
            "IDENTITY": c.get("identity", "（一句话身份，建库后补）"), "LIFE_STAGE": c.get("life_stage", "[待确认]"),
            "DIARY_TIME": d.get("time", "22:00"), "PURGE_DAYS": str(d.get("purge_days", 30)),
            "DIARY_BATCH": str(d.get("batch_max", 7)),
            "MIN_PENDING": str(s.get("min_pending", 5)), "MAX_DAYS": str(s.get("max_days", 7)),
            "DISTILL_BATCH": str(s.get("batch_max", 14)),
            "TOOL": f"python3 \"{nav}/系统运行手册/工具/vault_tool.py\"", "TOOL_ABS": tool_abs,
            "VAULT_ABS": self.root, "PHOTO_INBOX": ph.get("inbox", "（未设置）"),
            "TREE": self.tree(), "DIR_TABLE": self.dir_table(), "INTAKE_TABLE": self.intake_table(),
            "ROUTING_TABLE": self.routing_table(), "KEYWORD_TABLE": self.keyword_table(),
            "HOME_TABLE": self.home_table(), "READMAP_TABLE": self.read_table(),
            "DOMAIN_LINKS": self.domain_links(), "PRIVACY_LIST": self.privacy_list(),
            "ASR_TABLE": self.asr_table(), "SENS_RULE": self.sens_rule(),
            "HARD_RULES": self.numbered(c.get("hard_rules", []), "（建库访谈时未提出个人硬性规则。以后提出时加在这里，并同步 AGENTS.md 与 CLAUDE.md。）"),
            "COLLAB_PREFS": "\n".join(f"- {p}" for p in c.get("collab_prefs", [])) or "- （待补充）",
            "CONFIDENTIAL": c.get("confidential_work") or "（建库时未设置）",
        }
        v.update(self.automations())
        for k, m in self.mods.items():
            v[f"DIR:{k}"] = m["dir"]
            v[f"IDX:{k}"] = m["idx"]
        return v

    def render(self, text, extra=None):
        v = self.ctx()
        if extra:
            v.update(extra)

        def cond(mt):
            keys = mt.group(1).split("|")
            neg = [k[1:] for k in keys if k.startswith("!")]
            pos = [k for k in keys if not k.startswith("!")]
            ok = (not pos or any(self.has(k) for k in pos)) and all(not self.has(k) for k in neg)
            return mt.group(2) if ok else ""
        for _ in range(3):
            text = re.sub(r"<!--IF:([^>]+?)-->(.*?)<!--ENDIF:\1-->", cond, text, flags=re.S)
        text = re.sub(r"\{\{([A-Z_]+(?::[a-z_\u4e00-\u9fff0-9]+)?)\}\}", lambda mt: v.get(mt.group(1), mt.group(0)), text)
        return re.sub(r"\n{3,}", "\n\n", text)


def plan_files(vault):
    out, R = [], vault.root

    def add_tree(tpl_sub, dst_dir, extra=None):
        src_root = os.path.join(TPL_DIR, tpl_sub)
        if not os.path.isdir(src_root):
            return
        for dp, dn, fn in os.walk(src_root):
            for f in fn:
                if f == ".DS_Store":
                    continue
                src = os.path.join(dp, f)
                relp = os.path.relpath(src, src_root)
                need = CONDITIONAL.get(tpl_sub + "/" + relp.replace(os.sep, "/"))
                if need and not any(vault.has(k) for k in need):
                    continue
                text = open(src, encoding="utf-8").read()
                out.append((os.path.join(dst_dir, vault.render(relp, extra)), vault.render(text, extra), tpl_sub))

    for k in vault.order:
        m = vault.mods[k]
        d = os.path.join(R, m["dir"])
        out.append((d, None, k))
        subs = list(SUBDIRS.get(k, []))
        if k == "portrait" and vault.has("photos"):
            subs.append("日记照片")
        if k == "profile":
            subs.append("学历材料")
            if vault.has("id_docs"):
                subs += ["证件材料/原件", "证件材料/翻译件"]
        for sd in subs:
            out.append((os.path.join(d, sd), None, k))
        if k.startswith("tp_"):
            tp = m["third_party"]
            add_tree("_third_party", d, {"TP_NAME": tp["name"], "TP_REL": tp.get("relation", ""),
                                         "TP_SCOPE": tp.get("scope", "代办材料"), "TP_DIR": m["dir"], "TP_IDX": m["idx"]})
            for sd in tp.get("subdirs", []):
                out.append((os.path.join(d, sd), None, k))
        elif k.startswith("custom_"):
            add_tree("_custom", d, {"CM_NAME": m["name"], "CM_IDX": m["idx"], "CM_PURPOSE": m.get("purpose", ""),
                                    "CM_NOT_FOR": m.get("not_for", ""), "CM_DIR": m["dir"]})
        else:
            add_tree(k, d)
    add_tree("_root", R)
    for path, content, src in list(out):
        if src == "_root" and os.path.basename(path) == "AGENTS.md":
            claude = content.replace("# AGENTS.md · 给任何 AI 助手的入口",
                                     "# CLAUDE.md · 内容同 AGENTS.md（供 Claude 类工具自动读取；修改请改 AGENTS.md 后同步）", 1)
            out.append((os.path.join(R, "CLAUDE.md"), claude, "_root"))
    return out


def write_obsidian(vault, dry):
    od = os.path.join(vault.root, ".obsidian")
    nav, P = vault.mods["nav"]["dir"], vault.mods["portrait"]["dir"]
    want = {
        "app.json": {"alwaysUpdateLinks": True, "newFileLocation": "folder", "newFileFolderPath": f"{nav}/收件箱",
                     "attachmentFolderPath": f"{nav}/附件", "showUnsupportedFiles": True, "promptDelete": True},
        "templates.json": {"folder": f"{nav}/模板", "dateFormat": "YYYY-MM-DD", "timeFormat": "HH:mm"},
        "daily-notes.json": {"folder": f"{P}/每日记录", "template": f"{nav}/模板/模板_每日记录",
                             "format": "YYYY-MM-DD", "autorun": False},
    }
    plugins_on = ["file-explorer", "global-search", "switcher", "graph", "backlink", "outgoing-link", "tag-pane",
                  "properties", "page-preview", "daily-notes", "templates", "command-palette", "bookmarks",
                  "outline", "word-count", "audio-recorder", "file-recovery", "canvas", "bases"]
    changes = []
    if not dry:
        os.makedirs(od, exist_ok=True)

    def load(p):
        try:
            return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
        except Exception:
            return {}
    for fname, kv in want.items():
        p = os.path.join(od, fname)
        cur = load(p)
        new = dict(cur)
        new.update(kv)
        if new != cur:
            changes.append(f".obsidian/{fname}")
            if not dry:
                json.dump(new, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    p = os.path.join(od, "core-plugins.json")
    cur = load(p)
    if isinstance(cur, list):
        cur = {k: True for k in cur}
    new = dict(cur)
    new.update({k: True for k in plugins_on})
    if new != cur:
        changes.append(".obsidian/core-plugins.json")
        if not dry:
            json.dump(new, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return changes


def find_existing_config(root):
    if not os.path.isdir(root):
        return None
    for d in sorted(os.listdir(root)):
        p = os.path.join(root, d, "系统运行手册", "vault_config.json")
        if os.path.isfile(p):
            return p
    return None


def print_tables(vault):
    v = vault.ctx()
    print("\n" + "=" * 60)
    print("以下动态表按最新配置生成。已存在的系统文件不会被覆盖，请 AI 把新增的行手动合并进对应文件：")
    for key, where in [("TREE", "AGENTS.md / CLAUDE.md「目录」、首页「目录结构」"),
                       ("DIR_TABLE", "整理规则「一」"), ("INTAKE_TABLE", "整理规则「二」、SOP-06「第 2 步」"),
                       ("ROUTING_TABLE", "SOP-04「一、路由表」"), ("KEYWORD_TABLE", "SOP-02「第 3 步」（保留已手动补的行）"),
                       ("HOME_TABLE", "首页「我现在要做什么」"), ("READMAP_TABLE", "AGENTS.md / CLAUDE.md「按需读取」"),
                       ("PRIVACY_LIST", "AGENTS.md 硬性规则、运行手册第四节")]:
        print(f"\n----- {key} → {where} -----")
        print(v[key])


def main():
    ap = argparse.ArgumentParser(description="feizaolibrary 建库脚本 v" + VERSION)
    ap.add_argument("--config", required=True)
    ap.add_argument("--root", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-obsidian", action="store_true")
    ap.add_argument("--print-tables", action="store_true")
    a = ap.parse_args()

    cfg = json.load(open(a.config, encoding="utf-8"))
    if not cfg.get("owner"):
        print("错误：配置缺少 owner（库主人的名字或昵称）")
        sys.exit(1)
    root = os.path.abspath(os.path.expanduser(a.root))
    existing = find_existing_config(root)
    fixed = None
    if existing:
        old = json.load(open(existing, encoding="utf-8"))
        fixed = old.get("dirs", {})
        cfg.setdefault("created", old.get("created"))
        print(f"检测到已有库配置：{existing}\n→ 增量模式：已有目录沿用原名，只补建新模块；已存在的文件不覆盖。")
    vault = Vault(cfg, root, fixed)

    created, skipped = [], []
    for path, content, _ in plan_files(vault):
        if content is None:
            if not os.path.isdir(path):
                created.append(path + "/")
                if not a.dry_run:
                    os.makedirs(path, exist_ok=True)
            continue
        if os.path.exists(path):
            skipped.append(path)
            continue
        created.append(path)
        if not a.dry_run:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w", encoding="utf-8").write(content)

    runbook = os.path.join(root, vault.mods["nav"]["dir"], "系统运行手册")
    tool_dst = os.path.join(runbook, "工具", "vault_tool.py")
    if os.path.exists(tool_dst):
        skipped.append(tool_dst)
    else:
        created.append(tool_dst)
        if not a.dry_run:
            os.makedirs(os.path.dirname(tool_dst), exist_ok=True)
            shutil.copy2(TOOL_SRC, tool_dst)

    resolved = dict(cfg)
    resolved.update({"version": VERSION, "skill": "feizaolibrary", "created": vault.today,
                     "sensitive_mode": cfg.get("sensitive_mode", "central"),
                     "dirs": {k: vault.mods[k]["dir"] for k in vault.order}})
    resolved.setdefault("diary", {}).setdefault("time", "22:00")
    resolved.setdefault("photos", {"enabled": False, "inbox": ""})
    cfg_dst = os.path.join(runbook, "vault_config.json")
    if existing:
        if not a.dry_run:
            shutil.copy2(existing, existing + f".bak_{dt.date.today().strftime('%Y%m%d')}")
            json.dump(resolved, open(existing, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        created.append(existing + "（已更新，旧版备份为 .bak_日期）")
    else:
        created.append(cfg_dst)
        if not a.dry_run:
            json.dump(resolved, open(cfg_dst, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    ob = [] if a.no_obsidian else write_obsidian(vault, a.dry_run)
    tag = "【预演，未写入】" if a.dry_run else ""
    print(f"{tag}库根目录：{root}")
    print("目录：")
    for k in vault.order:
        print("  ", vault.mods[k]["dir"])
    print(f"{tag}新建 {len(created)} 项；跳过已存在 {len(skipped)} 项")
    for s in skipped:
        print("   跳过（已存在，未覆盖）：", os.path.relpath(s, root))
    if ob:
        print("   Obsidian 设置：", "、".join(ob))
    if existing or a.print_tables:
        print_tables(vault)
    if not a.dry_run:
        print("\n下一步：")
        print(f"  python3 \"{tool_dst}\" check")
        print(f"  python3 \"{tool_dst}\" ledger")
        print(f"  自动化提示词：{os.path.join(runbook, '自动化任务.md')}")


if __name__ == "__main__":
    main()
