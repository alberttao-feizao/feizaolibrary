# 安全与隐私 / Security & Privacy

## 这个 Skill 会接触什么 / What this Skill touches

建库之后，你的私人书库里可能会有：

Once built, your private library may contain:

| 位置 / Location | 内容 / Content | 敏感级别 / Sensitivity |
|:---|:---|:---|
| `01_个人档案/敏感信息_勿外传.md` | 证件号、住址、银行卡、账号密码 / IDs, addresses, bank cards, passwords | **最高 / Highest** |
| `01_个人档案/证件材料/` | 证件扫描件 / ID scans | **最高 / Highest** |
| `02_个人画像/` | 日记、口述、画像、关系网络、心理测评 / diaries, notes, portrait, people, self-assessment | **私密 / Private** |
| `第三方_*` | 替别人保管的材料 / materials kept for others | **他人隐私 / Others' privacy** |
| `00_索引导航/系统运行手册/工具/*.json` | 运行状态（指纹、进度）/ run state (hashes, progress) | 低 / Low |

**这些都只在你自己的电脑上。** 这个仓库本身只包含模板、脚本和虚构示例，不含任何人的数据。

**All of this lives only on your own machine.** This repository contains only templates, scripts and fictional examples — no one's data.

---

## 数据流向 / Where data goes

| 中文 | English |
|:---|:---|
| 脚本只读写你指定的本地文件夹，**没有任何网络请求**。 | The scripts only read and write the local folder you choose. **They make no network requests.** |
| 你的书库内容会被你所用的 AI Agent 读取，最终去向取决于那个 Agent 和它背后的模型服务。请按你对它的信任程度来决定放什么进库。 | Your vault is read by the AI agent you use; where that content ends up depends on that agent and its model provider. Decide what goes in based on how much you trust it. |
| 建库时可以选择 **A 集中存放**：证件号、住址、密码只放一份文件，Agent 日常任务读不到；或 **B 写在卡片里**：提取和浏览更方便，但 Agent 读卡片时会一并看到。 | During setup you choose **A — central**: IDs, addresses and passwords sit in one file the agent doesn't read for everyday tasks; or **B — inline**: easier to use and browse, but the agent sees them whenever it reads those cards. |
| 工具**不删除文件**，需要清理时只移入系统废纸篓，并且必须由你逐项确认。 | The tool **never deletes files**; anything removed goes to the system trash, and only after you confirm each item. |

---

## 给使用者的建议 / Recommendations

| 中文 | English |
|:---|:---|
| **不要把你的书库推到公开仓库。** 用 Git 同步的话，至少把敏感信息文件、`02_个人画像/`、证件材料和第三方目录写进 `.gitignore`。 | **Never push your vault to a public repository.** If you sync with Git, at least ignore the sensitive-data file, `02_个人画像/`, ID scans and third-party folders. |
| 云同步（iCloud、坚果云、Obsidian Sync）请确认是私有空间。 | For cloud sync (iCloud, Nutstore, Obsidian Sync), make sure it's a private space. |
| 密码优先放在专门的密码管理器里，书库里只记「用的哪个账号」。 | Prefer a dedicated password manager; keep only "which account" notes in the vault. |
| 第三方的资料只在本地使用，分享任何内容前先问过本人。 | Keep others' information local, and ask them before sharing anything. |

---

## 报告问题 / Reporting

| 中文 | English |
|:---|:---|
| 可能导致**数据外泄、误删、隐私暴露**的问题，请通过仓库的 [Security 标签页](https://github.com/alberttao-feizao/feizaolibrary/security/advisories/new) 私密报告，或发邮件到 1368396387@qq.com。 | For issues that could **leak data, delete files or expose private content**, please report privately via the repo's [Security tab](https://github.com/alberttao-feizao/feizaolibrary/security/advisories/new) or email 1368396387@qq.com. |
| 普通的 bug、模板问题、SOP 不清楚，走 [Issues](https://github.com/alberttao-feizao/feizaolibrary/issues) 就好。 | Ordinary bugs, template issues and unclear SOPs are welcome in [Issues](https://github.com/alberttao-feizao/feizaolibrary/issues). |
| 报告里需要贴内容时，请先换成假数据或打码。 | If a report needs content, please replace it with dummy data or redact it first. |
