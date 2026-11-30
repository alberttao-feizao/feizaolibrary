# 参与贡献 / Contributing

谢谢你愿意帮这个项目变得更好。下面几条约定照着来，你的改动会更容易被合入，也更容易被后来的人接着维护。

Thank you for helping make this project better. Following the conventions below makes your change easier to merge and easier for the next person to build on.

---

## 最需要的帮助 / Where help is needed most

| 中文 | English |
|:---|:---|
| **新的模块模板**：宠物、育儿、房产、副业、乐队……任何「很多人都有、预设里还没有」的领域。 | **New module templates**: pets, parenting, property, side gigs, bands — any area many people have but the presets don't cover yet. |
| **SOP 的清晰度**：让低消耗模型也能一步不错地照做，是这套系统能长期跑下去的关键。 | **Clearer SOPs**: making them followable step by step by low-cost models is what keeps the system running long term. |
| **跨平台**：Windows、Linux 上的废纸篓、照片日期识别、HEIC 转换。 | **Cross-platform**: trash handling, photo date detection and HEIC conversion on Windows and Linux. |
| **英文版模板**：目前模板以中文为主，欢迎补一套英文模板。 | **English templates**: the templates are mostly Chinese for now; an English set is welcome. |

---

## 提 Issue 之前 / Before opening an issue

| 中文 | English |
|:---|:---|
| 描述问题时，方便的话请带上：Agent 名称与模型、操作系统、Python 版本、`vault_tool.py` 的完整输出。 | For a bug report, it helps to include: agent and model, OS, Python version, and the full output of `vault_tool.py`. |
| **请不要把你自己库里的任何内容贴进 issue**：个人档案、敏感信息、日记、人物卡、`日记运行状态.json`。需要示例时请换成假数据。 | **Please don't paste anything from your own vault into an issue** — profile, sensitive data, diaries, people cards, or the run-state JSON. Use dummy data instead. |

---

## 代码与模板约定 / Conventions

| 中文 | English |
|:---|:---|
| 脚本**只用 Python 标准库**，保持任何电脑、任何 Agent 都能直接运行。 | Scripts use the **Python standard library only**, so they run anywhere, under any agent. |
| 工具**不删除任何文件**：需要「删除」时只移入系统废纸篓；新命令请保持这一点。 | The tool **never deletes files** — it only moves them to the system trash. New commands must keep this. |
| 状态写入保持原子性，读写出错就停止，不要当作空状态继续覆盖。 | Keep state writes atomic; stop on read/write errors instead of overwriting with an empty state. |
| 模板里 `{{大写}}` 由建库脚本替换，`{{date}}` 这类小写占位符留给 Obsidian 与工具；条件块用 `<!--IF:键-->…<!--ENDIF:键-->`。 | In templates, `{{UPPERCASE}}` is filled by the build script; lowercase like `{{date}}` is left for Obsidian and the tool. Conditional blocks use `<!--IF:key-->…<!--ENDIF:key-->`. |
| **所有示例必须是虚构人物**，不放任何真实姓名、学校、单位、证件号或联系方式。 | **All examples must use fictional people** — no real names, schools, employers, ID numbers or contacts. |

### 一条想守住的设计底线 / One line we try to hold

| 中文 | English |
|:---|:---|
| 每日口述只属于使用者本人，AI 一个字都不改；日记只写口述里有的事。让 AI「替用户补细节」「自动清理口述」这类方向不会采纳。 | The daily voice notes belong to the user alone; the AI never edits a word, and the diary only contains what was said. Directions like "let the AI fill in details" or "auto-purge notes" won't be adopted. |

---

## 提交前自检 / Before you commit

```bash
python3 -m py_compile scripts/*.py
python3 scripts/init_vault.py --config assets/example_config.json --root /tmp/fz-test --no-obsidian
python3 "/tmp/fz-test/00_索引导航/系统运行手册/工具/vault_tool.py" check
git status   # 确认没有把自己的书库或配置草稿暂存进来 / make sure no personal vault or config draft is staged
```

CI 会做同样的检查：脚本编译、用虚构配置完整建一次库、断链为 0、模板占位符全部替换。

CI runs the same checks: compile the scripts, build a full vault from the fictional config, zero broken links, and no leftover placeholders.
