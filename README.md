<div align="center">
  <img src="docs/banner.svg" alt="feizaolibrary" width="900">
</div>

<p align="center">
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/version-2.0.0-8B5CF6?style=flat-square" alt="Version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2EA043?style=flat-square" alt="License"></a>
  <a href="https://obsidian.md"><img src="https://img.shields.io/badge/Obsidian-ready-7C3AED?style=flat-square&logo=obsidian&logoColor=white" alt="Obsidian"></a>
  <img src="https://img.shields.io/badge/python-3.8%2B%20·%20stdlib%20only-3776AB?style=flat-square" alt="Python">
  <a href="https://github.com/alberttao-feizao/feizaolibrary/actions/workflows/ci.yml"><img src="https://github.com/alberttao-feizao/feizaolibrary/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-6E7781?style=flat-square" alt="Platform">
</p>

<p align="center">
  <b>适配 Obsidian 的 AI native 脑库</b> · 私人书库 · 个人信息库 · 资料库 · AI 日记 · 个人画像<br>
  <i>An AI-native second brain for Obsidian — your private library, personal profile and AI diary in one vault.</i>
</p>

## 简介 / Intro

| 中文 | English |
|:---|:---|
| 这个仓库是一个 **Skill**，给 AI Agent 用的。装进 WorkBuddy、Claude Code、Codex 这类支持 Skill 的 Agent 之后，它会先跟你聊几轮、认识你，再在 **Obsidian** 里为你搭一座**私人书库**：身份档案、经历、证件、作品、身边的人，各有固定的位置。 | This repo is a **Skill** for AI agents. Install it in WorkBuddy, Claude Code, Codex — anything that supports Skills — and it first chats with you to get to know you, then builds a **private library** for you in **Obsidian**: profile, experiences, documents, work and the people around you, each with a fixed place. |
| 建好之后，你每天只要对着今日笔记说几句话。AI 会把它写成 **AI 日记**、附上一份点评，再定期**沉淀**进你的**个人画像**。这个库会越用越懂你。 | Once it's built, you just speak a few sentences into today's note. The AI turns them into an **AI diary** with a short review, then regularly **distills** them into your **personal profile**. The vault understands you better the longer you use it. |
| 它同时是你所有工作的底座：任何任务开始前，让 Agent 先读一遍你的个人信息库，它的回答就会贴合你本人。 | It is also the foundation for all your other work: before any task, let your agent read your vault first, and its answers will fit you specifically. |

## 核心特点 / Highlights

| 中文 | English |
|:---|:---|
| **📔 AI 日记与沉淀**<br>语音随口说 → AI 写成有文采的第一人称日记 → 每周自动沉淀进档案、人物卡和画像。你只管说话。 | **📔 AI diary & distillation**<br>Speak freely → the AI writes a first-person diary → each week it distills the diary into your profile, people cards and portrait. You just talk. |
| **🧭 个人画像与个人探索**<br>价值观、决策习惯、情绪模式、作息、关系网络，一人一卡，随时间长出一个立体的你。 | **🧭 Personal portrait & self-exploration**<br>Values, decision habits, emotional patterns, routines and a relationship network grow into a full picture of you over time. |
| **🧠 心理测评**<br>性格、目标取向、职业价值、自我价值、心理需求五组小题，结果直接写进画像。随时输入「开始心理测评」。 | **🧠 Psychological self-assessment**<br>Five short sets — personality, motivation, career values, self-worth, basic needs — written straight into your portrait. Type "开始心理测评" anytime. |
| **🔄 自进化**<br>模块按你的文件生长：第一次发来体检报告，它就新建「健康档案」。规则、关键词表、人物卡都在使用中不断补全。 | **🔄 Self-evolving**<br>Modules grow from your files: send a medical report for the first time and it creates a Health module. Rules, keyword tables and people cards keep filling in as you use it. |
| **🤝 和你的任何工作协同**<br>写简历、填表、回消息、做决定、规划职业……让 Agent 先读库再动手，现在的工作和未来的工作都能接上。 | **🤝 Works with any task**<br>Resumes, forms, replies, decisions, career plans — have the agent read the vault first, for today's work and whatever comes next. |
| **🔒 本地、可控**<br>一切都在你电脑上的 Obsidian 文件夹里。敏感信息可选集中存放（模型日常读不到）或写在卡片里（提取更方便）。只移动不删除。 | **🔒 Local and in your control**<br>Everything lives in an Obsidian folder on your machine. Sensitive data can be kept in one file (out of the agent's everyday reach) or inline on cards (easier to use). Nothing is ever deleted. |

## 它能帮你做什么 / What you can ask

| 中文 | English |
|:---|:---|
| 「我那个网申账号是哪个邮箱注册的？密码多少？」 | *"Which email did I register that application portal with? What's the password?"* |
| 「把我的毕业证、护照扫描件找出来，护照什么时候过期？」 | *"Find my diploma and passport scans — when does my passport expire?"* |
| 「我表哥在哪家公司？他上次说的那件事是什么？」 | *"Where does my cousin work? What was that thing he mentioned last time?"* |
| 「下周要见导师聊转方向，结合我的情况帮我想想怎么开口。」 | *"I'm meeting my advisor next week about switching directions. Given who I am, how should I open?"* |
| 「按我最近的经历改一版简历。」「最近三个月我的状态有什么变化？」 | *"Update my resume with my recent experience." "How has my state changed over the last three months?"* |

## 如何使用 / How to use

### 前置条件 / Before you start

| 中文 | English |
|:---|:---|
| 一个支持 Skill 的 AI Agent（WorkBuddy、Claude Code、Codex 等） | An AI agent that supports Skills (WorkBuddy, Claude Code, Codex, etc.) |
| 电脑上装了 [Obsidian](https://obsidian.md)（免费） | [Obsidian](https://obsidian.md) installed (free) |
| Python 3.8 或更高版本（只用标准库，无需安装依赖） | Python 3.8 or newer (standard library only, nothing to install) |

### 方法一：把网址发给 Agent / Paste the link into an agent

1. 复制仓库地址：`https://github.com/alberttao-feizao/feizaolibrary`<br>*Copy the repo address.*
2. 打开任意支持 Skill 的 Agent，把地址粘进对话框，再说一句：<br>*Paste it into the chat box, then say:*<br>**请调用这个 Skill，在 Obsidian 上搭建我的个人书库。**<br>*"Please use this Skill to build my personal library in Obsidian."*

### 方法二：下载压缩包拖进对话 / Drag the ZIP into the chat

1. 点绿色的 **Code** 按钮，选 **Download ZIP**，把压缩包拖进 Agent 的对话框。<br>*Click the green **Code** button, choose **Download ZIP**, and drag it into the agent's chat.*
2. 同样说一句：**请调用这个 Skill，在 Obsidian 上搭建我的个人书库 / 信息库 / 资料库。**<br>*Then say the same thing.*

### 接下来会发生什么 / What happens next

<div align="center">
  <img src="docs/workflow.svg" alt="自我介绍 → 追问 → 发文件 → 确认方案 → 搭建 → 每天说话" width="900">
</div>

| 中文 | English |
|:---|:---|
| **1. 你先介绍自己**<br>用一段话随便说说：叫什么、在哪、读书还是工作、最近在忙什么。 | **1. You introduce yourself**<br>A paragraph in your own words: who you are, where, studying or working, what's on your plate. |
| **2. 它追问两三轮**<br>补齐学校、状态、家人、你希望 AI 怎么配合；顺便问你敏感信息怎么放、要不要日记照片、要不要做心理测评。 | **2. It asks a few follow-ups**<br>School, status, family, how you like to work with AI — plus where to keep sensitive data, whether to enable diary photos, and whether to take the self-assessment. |
| **3. 你把想入库的文件发给它**<br>简历、证书、证件、作品、合同、体检报告、旧日记……发来哪类，就建哪类模块。 | **3. You send the files you want in it**<br>Resumes, certificates, IDs, work, contracts, medical reports, old notes — each kind you send becomes a module. |
| **4. 你确认方案，它开始搭建**<br>目录、档案、人物卡、运行手册，以及三个自动任务：每天写日记、每周沉淀、每月体检。 | **4. You approve the plan, it builds**<br>Folders, profile, people cards, a runbook, and three automations: daily diary, weekly distillation, monthly health check. |

### 建好之后 / After it's built

| 中文 | English |
|:---|:---|
| **维护：每天只做一件事**<br>在 Obsidian 打开今日笔记，按语音键说话。其余交给自动任务。 | **Upkeep: one thing a day**<br>Open today's note in Obsidian and speak. The automations handle the rest. |
| **协同：任何工作先读库**<br>把库当作工作目录打开，Agent 会自动读取根目录的 `AGENTS.md`；或者直接说「先读我的个人信息库，再帮我……」。 | **Teamwork: read the vault first**<br>Open the vault as the agent's workspace and it picks up `AGENTS.md` automatically — or just say *"Read my personal vault first, then help me…"*. |

| 常用口令 / Say | 它会 / It will |
|:---|:---|
| `记一下：……` | 直接写进对应的卡片 · *write it into the right card* |
| `写日记` · `沉淀一下` | 把口述写成日记 · 把日记整理进画像 · *write the diary · distill into the profile* |
| `放进库里` · `检查一下库` | 文件入库（必要时新建模块）· 体检 · *file it (new module if needed) · run a check* |
| `开始心理测评` | 分组完成测评，写进画像 · *run the self-assessment* |

## 仓库结构 / Repo layout

```
SKILL.md              Agent 入口 / agent entry
references/           建库访谈、模块、迁移、自动化、Obsidian 设置 / onboarding & guides
scripts/init_vault.py 按配置生成整库 / builds the vault from a config
scripts/vault_tool.py 运维工具（复制进库内）/ maintenance tool copied into the vault
assets/vault_template 全部模板与 SOP / all templates and runbooks
```

隐私说明见 [SECURITY.md](SECURITY.md)，参与贡献见 [CONTRIBUTING.md](CONTRIBUTING.md)。<br>
*Privacy notes: [SECURITY.md](SECURITY.md). Contributing: [CONTRIBUTING.md](CONTRIBUTING.md).*

## 请作者买块肥皂 / Buy me a bar of soap 🧼

<div align="center">

| 中文 | English |
|:---|:---|
| 作者的名字叫「肥皂」，这个库也叫「肥皂书库」。<br>如果它帮你找回了一个忘掉的密码、记住了一个差点溜走的日子，或者让你更认识了自己一点——<br>欢迎扫码请我买块肥皂。肥皂会被用来洗干净下一个版本的 bug。 | The author goes by "Feizao" — literally *soap* — and so does this library.<br>If it ever found a password you forgot, kept a day from slipping away, or helped you know yourself a little better,<br>feel free to buy me a bar of soap. It goes straight into scrubbing the bugs out of the next release. |

<img src="docs/donate-wechat.jpg" alt="微信赞赏 / WeChat Pay" width="260">

<sub>可能不是肥皂，但一定是真心感谢。 · <i>Maybe not soap, but definitely real thanks.</i></sub>

</div>

---

<p align="center">MIT License · <a href="https://github.com/alberttao-feizao">alberttao</a> · 1368396387@qq.com</p>
