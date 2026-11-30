#!/usr/bin/env python3
"""feizaolibrary v2.0.0 · 私人书库运维工具（只用 Python 标准库，任何模型都能直接运行）

本文件由 feizaolibrary 建库时复制进库内：<导航目录>/系统运行手册/工具/vault_tool.py
目录名、阈值、照片收件夹等全部读上一级的 vault_config.json，不写死任何路径。

三个部分、两份文件：
  每日口述  <画像>/每日记录/YYYY-MM-DD.md   用户本人专门口述 / 手写的原话，AI 只读
  日记      <画像>/日记/YYYY-MM-DD_日记.md  「## 日记」AI 写成的日记（永久保留）
                                            「## AI 点评」单份当前点评，重评整体覆盖
运行字段（字数、SHA256、点评依据、沉淀追踪）只存在独立状态文件：工具/日记运行状态.json

口述与日记
  today                         建立今天的口述文件（仅在用户明确要建今日口述时用）
  diary-pending                 列出有新口述、需要写成日记的日子（只读）
  diary DATE                    建日记骨架，保存口述快照，打印要写的内容（新建 / 续写 / 全文重写）
  diary-done DATE [--rewritten] 核对快照后登记转写；需全文重写的必须加 --rewritten
  comment-status DATE           只读：判断要不要写点评，打印日记正文 SHA256
  comment-set DATE --expected-sha256=HASH [--force]   从标准输入读点评正文，整体覆盖点评区
沉淀
  pending                       列出待沉淀的日记（只读）
  show DATE                     打印某天日记、点评、口述、沉淀去向（只读）
  mark DATE                     标记某天日记为已沉淀
  trace-show DATE               打印当天的沉淀去向（只读，JSON 数组）
  trace-set DATE                从标准输入读 JSON 字符串数组，覆盖当天沉淀去向
口述清理（必须用户逐天确认）
  purge-list [天数]              列出可以清理的口述，只列不动
  purge DATE --confirm          把该天口述移入废纸篓并记台账
日记照片（vault_config.json 中 photos.enabled 为 true 时可用；--from 可临时指定目录）
  photo-import [--dry-run] [--from=目录]   从照片收件夹按日期归档图片，原件移入废纸篓
  photo-pending                 列出有照片还没插入日记的日期
  photo-diary DATE              列出当天照片与嵌入写法；没有口述时建立仅照片日记
  photo-done DATE               核对当天照片都已插入日记正文
  photo-assign 库内路径 DATE     按用户指定改照片日期
库维护
  check [文件 ...]               检查断链；带文件只查这些文件，不带查全库正常笔记区
  ledger                        重建 <导航>/文件总台账.csv
  find 关键词                    在沉淀层 .md 中搜索（排除口述与日记）
  scan 源目录 [输出.csv]          只读扫描外部目录，生成迁移计划表
  migrate 计划.csv [--apply]     按计划表移动文件；不加 --apply 只预演；同内容不重复入库
  add-module 名称 [--purpose=..] [--not-for=..] [--private]   新建一个业务模块目录与索引
  info                          打印本库配置与关键路径

本工具不会删除任何文件。需要「删除」时只移入系统废纸篓；废纸篓不可用时移入归档区隐藏目录。
"""
import csv
import datetime as dt
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RUNBOOK = os.path.dirname(HERE)
CONFIG_PATH = os.path.join(RUNBOOK, "vault_config.json")
VAULT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
STATE_PATH = os.path.join(HERE, "日记运行状态.json")
PHOTO_STATE_PATH = os.path.join(HERE, "日记照片状态.json")
WEEK = "一二三四五六日"
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".heif"}


def die(msg, code=1):
    print(msg)
    sys.exit(code)


def load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as e:  # 解析失败一律停止，禁止当空状态继续覆盖
        die(f"读取失败，已停止（不会当作空状态覆盖）：{path}\n{e}")


def save_json(path, data):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception as e:
        if os.path.exists(tmp):
            os.remove(tmp)
        die(f"保存失败，已停止：{path}\n{e}")


if not os.path.exists(CONFIG_PATH):
    die("找不到 vault_config.json：" + CONFIG_PATH + "\n本工具需要放在 <导航目录>/系统运行手册/工具/ 下。")
CFG = load_json(CONFIG_PATH, {})
DIRS = CFG.get("dirs", {})
NAV = DIRS.get("nav", "00_索引导航")
PORTRAIT = DIRS.get("portrait", "02_个人画像")
ARCHIVE = DIRS.get("archive", "99_归档")
BIGFILES = DIRS.get("bigfiles", "98_大文件区")
DIARY_CFG = CFG.get("diary", {})
DISTILL_CFG = CFG.get("distill", {})
PHOTO_CFG = CFG.get("photos", {})

DAILY_DIR = os.path.join(VAULT, PORTRAIT, "每日记录")
DIARY_DIR = os.path.join(VAULT, PORTRAIT, "日记")
PHOTO_DIR = os.path.join(VAULT, PORTRAIT, "日记照片")
TEMPLATE_DIR = os.path.join(VAULT, NAV, "模板")
LEDGER = os.path.join(VAULT, NAV, "文件总台账.csv")
PURGE_LOG = os.path.join(VAULT, NAV, "迁移台账_口述清理.csv")
PHOTO_LOG = os.path.join(VAULT, NAV, "迁移台账_日记照片.csv")
SKIP_DIRS = {".obsidian", ".workbuddy", ".git", ".trash"}


# ---------------------------------------------------------------- 基础

def rel(p):
    return os.path.relpath(p, VAULT)


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(s)


def sha_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def now():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def valid_day(day):
    try:
        dt.date.fromisoformat(day or "")
        return True
    except ValueError:
        print("日期格式应为 YYYY-MM-DD，收到：", day)
        return False


def split_fm(text):
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[: end + 4], text[end + 4:]
    return "", text


def fm_get(text, key):
    fm, _ = split_fm(text)
    m = re.search(rf"^{re.escape(key)}:[ \t]*(.*)$", fm, flags=re.M)
    return m.group(1).strip() if m else None


def fm_set(text, key, value):
    fm, body = split_fm(text)
    if not fm:
        return f"---\n{key}: {value}\n---\n" + text
    if re.search(rf"^{re.escape(key)}:", fm, flags=re.M):
        fm = re.sub(rf"^{re.escape(key)}:.*$", lambda _: f"{key}: {value}", fm, count=1, flags=re.M)
    else:
        fm = fm[:-4] + f"\n{key}: {value}\n---"
    return fm + body


def strip_comments(s):
    return re.sub(r"<!--.*?-->", "", s, flags=re.S)


def raw_of_daily(text):
    """口述原话：去掉 frontmatter、一级标题和注释。"""
    _, body = split_fm(text)
    body = strip_comments(body)
    body = re.sub(r"^# .*$", "", body, flags=re.M)
    return body.strip()


def diary_section(text):
    """「## 日记」到分割线（其后是「## AI 点评」）之间的正文。"""
    _, body = split_fm(text)
    m = re.search(r"^## 日记[ \t]*$(.*?)^---[ \t]*$\s*^## AI 点评", body, flags=re.S | re.M)
    if not m:
        m = re.search(r"^## 日记[ \t]*$(.*?)(?=^## AI 点评|\Z)", body, flags=re.S | re.M)
    s = m.group(1) if m else ""
    return strip_comments(s).strip()


def comment_section(text):
    parts = re.split(r"^## AI 点评[ \t]*$", text, maxsplit=1, flags=re.M)
    return strip_comments(parts[1]).strip() if len(parts) > 1 else ""


def daily_path(day):
    return os.path.join(DAILY_DIR, f"{day}.md")


def diary_path(day):
    return os.path.join(DIARY_DIR, f"{day}_日记.md")


def daily_days():
    if not os.path.isdir(DAILY_DIR):
        return []
    return sorted(f[:-3] for f in os.listdir(DAILY_DIR) if re.match(r"\d{4}-\d{2}-\d{2}\.md$", f))


def diary_days():
    if not os.path.isdir(DIARY_DIR):
        return []
    return sorted(f[:10] for f in os.listdir(DIARY_DIR) if re.match(r"\d{4}-\d{2}-\d{2}_日记\.md$", f))


def raw_of(day):
    p = daily_path(day)
    return raw_of_daily(read(p)) if os.path.exists(p) else None


# ---------------------------------------------------------------- 状态

def load_state():
    s = load_json(STATE_PATH, {"版本": 2, "日期": {}})
    if not isinstance(s, dict) or not isinstance(s.get("日期"), dict):
        die("日记运行状态.json 结构异常，已停止。")
    return s


def get_day(s, day):
    return s["日期"].get(day, {})


def put_day(s, day, d):
    s["日期"][day] = d
    save_json(STATE_PATH, s)


def transcription_complete(day, s=None):
    """口述已完整写进日记：口述不存在（已清理 / 仅照片）或已登记指纹等于当前口述。"""
    s = s or load_state()
    raw = raw_of(day)
    if not raw:
        return True
    return get_day(s, day).get("已转写SHA256") == sha_text(raw)


def ensure_diary(day, photo_only=False):
    p = diary_path(day)
    if os.path.exists(p):
        return p, False
    tpl = os.path.join(TEMPLATE_DIR, "模板_日记.md")
    w = "星期" + WEEK[dt.date.fromisoformat(day).weekday()]
    text = read(tpl).replace("{{date}}", day).replace("{{weekday}}", w)
    if photo_only:
        text = fm_set(text, "类型", "日记（仅照片）")
    write(p, text)
    return p, True


# ---------------------------------------------------------------- 口述与日记

def cmd_today():
    day = dt.date.today().isoformat()
    p = daily_path(day)
    if os.path.exists(p):
        print("已存在（不改动正文）：", rel(p))
        return
    write(p, read(os.path.join(TEMPLATE_DIR, "模板_每日记录.md")).replace("{{date}}", day))
    print("已新建：", rel(p))


def cmd_diary_pending():
    s = load_state()
    rows = []
    for d in daily_days():
        raw = raw_of(d)
        if not raw:
            continue
        st = get_day(s, d)
        if st.get("已转写SHA256") == sha_text(raw):
            continue
        if not os.path.exists(diary_path(d)):
            why = "未写日记"
        elif st.get("需全文重写"):
            why = "需全文重写"
        else:
            why = f"口述有变化（上次登记 {st.get('已转写字数', 0)} 字）"
        rows.append((d, len(raw), why))
    if not rows:
        print("没有需要写成日记的口述。")
        return
    print(f"需要转写 {len(rows)} 天（一次最多处理 {DIARY_CFG.get('batch_max', 7)} 天）：")
    for d, n, why in rows:
        print(f"  {d}  口述 {n} 字  {why}")


def cmd_diary(day):
    if not valid_day(day):
        return
    raw = raw_of(day)
    if raw is None:
        print("这一天没有口述文件：", rel(daily_path(day)))
        return
    if not raw:
        print("口述为空，不需要写日记。")
        return
    s = load_state()
    d = dict(get_day(s, day))
    raw_sha = sha_text(raw)
    if d.get("已转写SHA256") == raw_sha:
        print("口述没有新内容，日记已是最新。")
        return
    p, new = ensure_diary(day)
    body = diary_section(read(p))
    done_len = d.get("已转写字数") or 0
    done_sha = d.get("已转写SHA256")
    if not body:
        mode = "新建"
    elif (done_sha and 0 < done_len < len(raw) and not d.get("需全文重写")
          and sha_text(raw[:done_len]) == done_sha):
        mode = "续写"
    else:
        mode = "全文重写"
    d.update({"待转写字数": len(raw), "待转写SHA256": raw_sha, "待转写方式": mode, "快照时间": now()})
    put_day(s, day, d)
    print(("已新建日记骨架：" if new else "日记已存在：") + rel(p))
    print(f"本次方式：{mode}（口述 {len(raw)} 字）")
    if mode == "续写":
        print(f"\n上次已登记 {done_len} 字。下面是新增口述，自然接在「## 日记」末尾，不改已有段落、不加「新增 / 补记」标记：\n")
        print(raw[done_len:].strip())
        print("\n--- 供参考的完整口述 ---")
        print(raw)
    elif mode == "全文重写":
        print("\n这一天需要按完整口述全文重写「## 日记」正文（保留已插入的照片嵌入）。完成后运行：")
        print(f"  diary-done {day} --rewritten")
        print("\n--- 口述全文 ---")
        print(raw)
    else:
        print("\n--- 口述全文 ---")
        print(raw)


def cmd_diary_done(day, rewritten):
    if not valid_day(day):
        return
    s = load_state()
    d = dict(get_day(s, day))
    if not d.get("待转写SHA256"):
        print("没有待登记的快照。先运行 diary", day)
        return
    raw = raw_of(day)
    if raw is None:
        print("口述文件不存在，无法登记。")
        return
    if sha_text(raw) != d["待转写SHA256"]:
        d["需全文重写"] = True
        put_day(s, day, d)
        print("拒绝登记：口述在转写期间变化了。重新运行 diary 取最新全文，按全文重写后用 --rewritten 登记。")
        return
    if (d.get("待转写方式") == "全文重写" or d.get("需全文重写")) and not rewritten:
        print("拒绝登记：这一天需要全文重写。确认已按完整口述全文重写后，加 --rewritten 再登记。")
        return
    p = diary_path(day)
    if not os.path.exists(p) or not diary_section(read(p)):
        print("「## 日记」正文是空的，没有登记。")
        return
    d.update({"已转写字数": d["待转写字数"], "已转写SHA256": d["待转写SHA256"],
              "转写日期": dt.date.today().isoformat()})
    for k in ("待转写字数", "待转写SHA256", "待转写方式", "快照时间", "需全文重写"):
        d.pop(k, None)
    put_day(s, day, d)
    write(p, fm_set(read(p), "沉淀状态", "未沉淀"))
    print(f"已登记：{day} 日记对应口述 {d['已转写字数']} 字；日记已重置为「未沉淀」。下一步：comment-status {day}")


def cmd_comment_status(day):
    if not valid_day(day):
        return
    p = diary_path(day)
    if not os.path.exists(p):
        print("日记不存在：", day)
        return
    s = load_state()
    if not transcription_complete(day, s):
        print("口述还没完整转写进日记，先完成 diary / diary-done，再写点评。")
        return
    text = read(p)
    body = diary_section(text)
    if not body:
        print("日记正文为空，不需要点评。")
        return
    h = sha_text(body)
    if comment_section(text) and get_day(s, day).get("点评依据SHA256") == h:
        print(f"已有当前点评，跳过。正文SHA256={h}")
        print("（用户明确要求重评时，用 comment-set 加 --force 整体覆盖。）")
        return
    print(f"需要点评。正文SHA256={h}")
    print(f"写好纯点评正文后：comment-set {day} --expected-sha256={h}   （点评正文从标准输入传入）")


def cmd_comment_set(day, expected, force):
    if not valid_day(day):
        return
    if not expected or expected is True:
        print("缺少 --expected-sha256=HASH（先运行 comment-status 取得）。")
        return
    p = diary_path(day)
    if not os.path.exists(p):
        print("日记不存在：", day)
        return
    s = load_state()
    if not transcription_complete(day, s):
        print("拒绝写入：口述还没完整转写。")
        return
    comment = sys.stdin.read().strip()
    if not comment:
        print("标准输入没有点评正文，未写入。")
        return
    text = read(p)
    h = sha_text(diary_section(text))
    if h != expected:
        print("拒绝写入：日记正文在生成点评期间变化了。重新运行 comment-status 取 hash 后重写点评。")
        return
    d = dict(get_day(s, day))
    if comment_section(text) and d.get("点评依据SHA256") == h and not force:
        print("已有当前点评，跳过（明确重评加 --force）。")
        return
    parts = re.split(r"^## AI 点评[ \t]*$", text, maxsplit=1, flags=re.M)
    if len(parts) > 1:
        new = parts[0] + "## AI 点评\n\n" + comment + "\n"
    else:
        new = text.rstrip() + "\n\n---\n\n## AI 点评\n\n" + comment + "\n"
    write(p, new)
    d.update({"点评依据SHA256": h, "点评内容SHA256": sha_text(comment), "点评更新时间": now()})
    put_day(s, day, d)
    print(f"已写入点评：{day}（整体覆盖，不留旧版）")


# ---------------------------------------------------------------- 沉淀

def cmd_pending():
    s = load_state()
    lag = [d for d in daily_days() if raw_of(d) and not transcription_complete(d, s)]
    if lag:
        print("先转写：以下口述还没写进日记，沉淀前先执行 SOP-07 →", " ".join(lag))
    rows = []
    for d in diary_days():
        if d in lag:
            continue
        t = read(diary_path(d))
        if fm_get(t, "沉淀状态") == "已沉淀":
            continue
        n = len(diary_section(t))
        if n:
            rows.append((d, n))
    if not rows:
        print("没有待沉淀的日记。")
        return
    print(f"待沉淀 {len(rows)} 篇（一次最多处理 {DISTILL_CFG.get('batch_max', 14)} 篇）：")
    for d, n in rows:
        print(f"  {d}  日记 {n} 字")
    print(f"触发建议：≥{DISTILL_CFG.get('min_pending', 5)} 篇 或 距上次沉淀 ≥{DISTILL_CFG.get('max_days', 7)} 天。")


def cmd_show(day):
    if not valid_day(day):
        return
    p = diary_path(day)
    if os.path.exists(p):
        t = read(p)
        print("=== 日记 ===")
        print(diary_section(t) or "（日记为空）")
        c = comment_section(t)
        if c:
            print("\n=== 当前点评（仅供参考，不从点评里沉淀）===")
            print(c)
    else:
        print("（这一天还没有日记）")
    raw = raw_of(day)
    print("\n=== 口述原文 ===")
    print(raw if raw else "（口述不存在、为空或已清理）")
    tr = get_day(load_state(), day).get("沉淀追踪", [])
    if tr:
        print("\n=== 当前沉淀去向 ===")
        for x in tr:
            print("  -", x)


def cmd_mark(day):
    if not valid_day(day):
        return
    p = diary_path(day)
    if not os.path.exists(p):
        print("日记不存在：", day)
        return
    if not transcription_complete(day):
        print("不能标记：口述还没完整转写进日记。")
        return
    t = read(p)
    if fm_get(t, "沉淀状态") == "已沉淀":
        print("已经是已沉淀，未改动")
        return
    t = fm_set(t, "沉淀状态", "已沉淀")
    t = fm_set(t, "沉淀日期", dt.date.today().isoformat())
    write(p, t)
    print(f"已标记：{day} → 已沉淀")


def cmd_trace_show(day):
    if valid_day(day):
        print(json.dumps(get_day(load_state(), day).get("沉淀追踪", []), ensure_ascii=False, indent=2))


def cmd_trace_set(day):
    if not valid_day(day):
        return
    try:
        arr = json.loads(sys.stdin.read() or "null")
    except json.JSONDecodeError as e:
        print("标准输入不是合法 JSON，未写入：", e)
        return
    if not isinstance(arr, list) or not all(isinstance(x, str) for x in arr):
        print("需要 JSON 字符串数组，例如 [\"小林下个月去成都面试 → 小林的人物卡\"]，未写入。")
        return
    seen, out = set(), []
    for x in arr:
        x = x.strip()
        if x and x not in seen:
            seen.add(x)
            out.append(x)
    s = load_state()
    d = dict(get_day(s, day))
    d["沉淀追踪"] = out
    put_day(s, day, d)
    print(f"已更新 {day} 的沉淀去向：{len(out)} 条")


# ---------------------------------------------------------------- 废纸篓与清理

def to_trash(path):
    """移入系统废纸篓；都不可用时移入归档区隐藏目录。返回去向描述，失败返回 None。"""
    path = os.path.abspath(path)
    sysname = platform.system()
    try:
        if sysname == "Darwin":
            js = ("ObjC.import('Foundation');function run(a){"
                  "var ok=$.NSFileManager.defaultManager.trashItemAtURLResultingItemURLError("
                  "$.NSURL.fileURLWithPath(a[0]),null,null);return ok?'ok':'fail';}")
            subprocess.run(["osascript", "-l", "JavaScript", "-e", js, path], capture_output=True, text=True)
            if not os.path.exists(path):
                return "系统废纸篓"
            subprocess.run(["osascript", "-e", "on run argv", "-e",
                            'tell application "Finder" to delete (POSIX file (item 1 of argv))',
                            "-e", "end run", path], capture_output=True, text=True)
            if not os.path.exists(path):
                return "系统废纸篓"
        elif sysname == "Windows":
            ps = ("Add-Type -AssemblyName Microsoft.VisualBasic;"
                  "[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($args[0],'OnlyErrorDialogs','SendToRecycleBin')")
            subprocess.run(["powershell", "-NoProfile", "-Command", ps, path], capture_output=True, text=True)
            if not os.path.exists(path):
                return "回收站"
        elif shutil.which("gio"):
            subprocess.run(["gio", "trash", path], capture_output=True, text=True)
            if not os.path.exists(path):
                return "回收站"
    except Exception:
        pass
    dst_dir = os.path.join(VAULT, ARCHIVE, ".待清理")
    os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, dt.datetime.now().strftime("%Y%m%d%H%M%S_") + os.path.basename(path))
    try:
        shutil.move(path, dst)
        return rel(dst)
    except Exception:
        return None


def append_csv(path, header, rows):
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8-sig" if new else "utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(header)
        w.writerows(rows)


def purge_reasons(day, days, s):
    if not os.path.exists(daily_path(day)):
        return ["口述文件不存在"]
    why = []
    if (dt.date.today() - dt.date.fromisoformat(day)).days < days:
        why.append("TOO_NEW")
    if not raw_of(day):
        return why
    p = diary_path(day)
    if not os.path.exists(p):
        return why + ["还没有日记"]
    if not transcription_complete(day, s):
        why.append("日记没跟上最新口述")
    if fm_get(read(p), "沉淀状态") != "已沉淀":
        why.append("日记未沉淀")
    return why


def cmd_purge_list(days):
    s = load_state()
    ok, hold = [], []
    for d in daily_days():
        r = purge_reasons(d, days, s)
        if not r:
            ok.append(d)
        elif "TOO_NEW" not in r:
            hold.append((d, r))
    if ok:
        print(f"可清理 {len(ok)} 天（{days} 天前、日记已写全、已沉淀）。只列出，不执行；需用户逐天确认：")
        for d in ok:
            print(f"  {d}  → 日记保留在 {rel(diary_path(d))}")
    else:
        print(f"没有可清理的口述（条件：{days} 天前、日记已写全、已沉淀）。")
    if hold:
        print("\n已到期但暂不能清理：")
        for d, r in hold:
            print(f"  {d}  原因：{'、'.join(r)}")


def cmd_purge(day, confirmed):
    if not valid_day(day):
        return
    if not confirmed:
        print("没有执行。清理必须由用户在对话里明确确认这一天，然后加 --confirm 运行。")
        return
    r = purge_reasons(day, 0, load_state())
    if r:
        print("不能清理：", "、".join(r))
        return
    src = daily_path(day)
    where = to_trash(src)
    if not where:
        print("移入废纸篓失败，未做任何改动。")
        return
    append_csv(PURGE_LOG, ["原路径", "新路径", "说明"],
               [[rel(src), where, f"{dt.date.today()} 用户确认后清理口述；日记保留于 {rel(diary_path(day))}"]])
    p = diary_path(day)
    if os.path.exists(p):
        write(p, fm_set(read(p), "口述状态", f"已清理（{dt.date.today()}）"))
    print(f"已清理：{day} 口述 → {where}")


# ---------------------------------------------------------------- 日记照片

def load_photos():
    s = load_json(PHOTO_STATE_PATH, {"版本": 1, "照片": {}})
    if not isinstance(s, dict) or not isinstance(s.get("照片"), dict):
        die("日记照片状态.json 结构异常，已停止。")
    return s


def date_from_name(name):
    today = dt.date.today()
    for m in re.finditer(r"(?<!\d)(20\d{2})[-_.]?(\d{2})[-_.]?(\d{2})(?!\d{3})", name):
        try:
            d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if dt.date(2000, 1, 1) <= d <= today + dt.timedelta(days=1):
                return d.isoformat()
        except ValueError:
            continue
    m = re.search(r"(?<!\d)(1[4-9]\d{11})(?!\d)", name)
    if m:
        return dt.datetime.fromtimestamp(int(m.group(1)) / 1000).date().isoformat()
    return None


def date_from_exif(path):
    try:
        with open(path, "rb") as fh:
            head = fh.read(512 * 1024)
        m = re.search(rb"(20\d{2}):(\d{2}):(\d{2}) \d{2}:\d{2}:\d{2}", head)
        if m:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
    except Exception:
        pass
    return None


def heic_to_jpg(src, dst):
    if shutil.which("sips"):
        r = subprocess.run(["sips", "-s", "format", "jpeg", src, "--out", dst], capture_output=True, text=True)
        return r.returncode == 0 and os.path.exists(dst)
    return False


def cmd_photo_import(dry, src_override):
    if not src_override and not PHOTO_CFG.get("enabled"):
        print("本库没有开启日记照片（vault_config.json 的 photos.enabled 为 false）。")
        print("开启方法：把 photos.enabled 改为 true，并把 photos.inbox 设成照片收件文件夹；或临时用 --from=目录。")
        return
    src_dir = os.path.expanduser(src_override or PHOTO_CFG.get("inbox", ""))
    if not os.path.isdir(src_dir):
        print("照片收件文件夹不存在：", src_dir)
        return
    since = PHOTO_CFG.get("since") if not src_override else None
    ps = load_photos()
    known = {v["sha256"]: k for k, v in ps["照片"].items()}
    files = sorted(f for f in os.listdir(src_dir)
                   if not f.startswith(".") and os.path.splitext(f)[1].lower() in IMG_EXT
                   and "不入日记" not in f and os.path.isfile(os.path.join(src_dir, f)))
    imported, dup, unknown, logs = [], [], [], []
    for f in files:
        src = os.path.join(src_dir, f)
        if since and dt.date.fromtimestamp(os.path.getmtime(src)).isoformat() < since:
            continue
        day = date_from_name(f) or date_from_exif(src)
        if not day:
            unknown.append(f)
            continue
        h = sha_file(src)
        if h in known:
            dup.append(f)
            if not dry:
                where = to_trash(src)
                if not where:
                    print("移入废纸篓失败，已停止：", f)
                    break
                logs.append([src, known[h], "重复照片，库内已有，原件移入" + where])
            continue
        dst_dir = os.path.join(PHOTO_DIR, day[:4], day)
        dst = os.path.join(dst_dir, f)
        base, ext = os.path.splitext(dst)
        i = 2
        while os.path.exists(dst):
            dst = f"{base}_{i}{ext}"
            i += 1
        imported.append((f, day))
        if dry:
            continue
        os.makedirs(dst_dir, exist_ok=True)
        shutil.copy2(src, dst)
        if sha_file(dst) != h:
            print("复制核对失败，已停止：", f)
            break
        show = dst
        if ext.lower() in (".heic", ".heif"):
            jpg = os.path.splitext(dst)[0] + ".jpg"
            if heic_to_jpg(dst, jpg):
                show = jpg
        ps["照片"][rel(dst)] = {"日期": day, "sha256": h, "显示路径": rel(show), "导入时间": now()}
        known[h] = rel(dst)
        save_json(PHOTO_STATE_PATH, ps)
        where = to_trash(src)
        if not where:
            print("原件移入废纸篓失败，已停止（入库副本保留）：", f)
            break
        logs.append([src, rel(dst), "日记照片入库，原件移入" + where])
    if logs:
        append_csv(PHOTO_LOG, ["原路径", "新路径", "说明"], logs)
    tag = "预演：" if dry else ""
    days = sorted({d for _, d in imported})
    print(f"{tag}归档 {len(imported)} 张（{'、'.join(days) or '无'}），重复 {len(dup)} 张，未识别日期 {len(unknown)} 张")
    for f in unknown:
        print("  未识别日期，留在原处：", f)
    if imported and not dry:
        print("有新照片入库，记得运行 ledger。")


def photos_of(day, ps=None):
    ps = ps or load_photos()
    return sorted((k, v) for k, v in ps["照片"].items() if v.get("日期") == day)


def cmd_photo_pending():
    ps = load_photos()
    rows = []
    for d in sorted({v["日期"] for v in ps["照片"].values()}):
        p = diary_path(d)
        body = diary_section(read(p)) if os.path.exists(p) else ""
        miss = [k for k, v in photos_of(d, ps) if v["显示路径"] not in body]
        if miss:
            rows.append((d, len(miss)))
    if not rows:
        print("没有待插入日记的照片。")
        return
    for d, n in rows:
        print(f"  {d}  {n} 张未插入")


def cmd_photo_diary(day):
    if not valid_day(day):
        return
    items = photos_of(day)
    if not items:
        print("这一天没有入库照片。")
        return
    raw = raw_of(day)
    if raw and not transcription_complete(day):
        print("先完成这一天的口述转写（diary / diary-done），再插入照片。")
        return
    p, new = ensure_diary(day, photo_only=not raw)
    print(("已建立" + ("仅照片日记：" if not raw else "日记：")) if new else "日记：", rel(p))
    body = diary_section(read(p))
    print("逐张查看图片后插入「## 日记」正文。每张独占一行、前后空行，下一段写一行说明：")
    for _, v in items:
        mark = "（已插入）" if v["显示路径"] in body else ""
        print(f"  ![[{v['显示路径']}|600]]  {mark}\n    查看：{os.path.join(VAULT, v['显示路径'])}")
    print(f"插完运行：photo-done {day}")


def cmd_photo_done(day):
    if not valid_day(day):
        return
    p = diary_path(day)
    if not os.path.exists(p):
        print("日记不存在，先运行 photo-diary", day)
        return
    t = read(p)
    body = diary_section(t)
    miss = [v["显示路径"] for _, v in photos_of(day) if v["显示路径"] not in body]
    if miss:
        print("还有照片没插进「## 日记」正文：")
        for m in miss:
            print("  ", m)
        return
    write(p, fm_set(t, "沉淀状态", "未沉淀"))
    print(f"照片已全部插入：{day}；日记重置为「未沉淀」。下一步：comment-status {day}")


def cmd_photo_assign(path, day):
    if not path or not day or not valid_day(day):
        print("用法：photo-assign 库内照片路径 YYYY-MM-DD")
        return
    key = rel(os.path.abspath(path if os.path.isabs(path) else os.path.join(VAULT, path)))
    ps = load_photos()
    if key not in ps["照片"]:
        print("状态里没有这张照片：", key)
        return
    v = ps["照片"].pop(key)
    old_day = v["日期"]
    dst_dir = os.path.join(PHOTO_DIR, day[:4], day)
    os.makedirs(dst_dir, exist_ok=True)
    moved = {}
    for k in {key, v["显示路径"]}:
        src = os.path.join(VAULT, k)
        if os.path.exists(src):
            dst = os.path.join(dst_dir, os.path.basename(src))
            shutil.move(src, dst)
            moved[k] = rel(dst)
    v["日期"] = day
    v["显示路径"] = moved.get(v["显示路径"], v["显示路径"])
    ps["照片"][moved.get(key, key)] = v
    save_json(PHOTO_STATE_PATH, ps)
    append_csv(PHOTO_LOG, ["原路径", "新路径", "说明"], [[key, moved.get(key, key), f"按用户指定从 {old_day} 改到 {day}"]])
    print(f"已改归属：{old_day} → {day}。若旧日记已插入这张图，删掉旧嵌入后对两天分别运行 photo-done 与 comment-status。")


# ---------------------------------------------------------------- 库维护

def note_names():
    names = set()
    for dp, dn, fn in os.walk(VAULT):
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in fn:
            names.add(f)
            if f.endswith(".md"):
                names.add(f[:-3])
    return names


def cmd_check(paths):
    names = note_names()
    if paths:
        targets = [os.path.abspath(p if os.path.isabs(p) else os.path.join(VAULT, p)) for p in paths]
    else:
        targets = []
        for dp, dn, fn in os.walk(VAULT):
            dn[:] = [d for d in dn if not d.startswith(".") and rel(os.path.join(dp, d)) != BIGFILES]
            targets += [os.path.join(dp, f) for f in fn if f.endswith(".md")]
    bad = []
    for p in targets:
        if not os.path.exists(p):
            bad.append((p, "（文件不存在）"))
            continue
        s = open(p, encoding="utf-8", errors="ignore").read()
        s = re.sub(r"```.*?```|~~~.*?~~~|<!--.*?-->", "", s, flags=re.S)
        s = re.sub(r"`[^`\n]*`", "", s)
        for m in re.findall(r"\[\[([^\]|#]+)", s):
            t = m.strip().rstrip("\\").strip()
            if t and t not in names and os.path.basename(t) not in names:
                bad.append((rel(p), t))
    scope = f"{len(targets)} 个文件" if paths else "全库正常笔记区"
    if not bad:
        print(f"双链检查通过（{scope}）：没有断链。")
    else:
        print(f"发现 {len(bad)} 处断链（{scope}）：")
        for p, t in bad:
            print(f"  {p}  →  [[{t}]]")


def cmd_ledger():
    rows = []
    for dp, dn, fn in os.walk(VAULT):
        for d in [d for d in dn if d.startswith(".") and d not in SKIP_DIRS]:
            full = os.path.join(dp, d)
            n = sz = 0
            for a, _, c in os.walk(full):
                for x in c:
                    try:
                        sz += os.path.getsize(os.path.join(a, x))
                        n += 1
                    except OSError:
                        pass
            r = rel(full)
            rows.append([r.split(os.sep)[0], "", d, r, f"隐藏目录({n}个文件)", round(sz / 1024, 1), ""])
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in fn:
            if f == ".DS_Store":
                continue
            p = os.path.join(dp, f)
            r = rel(p)
            parts = r.split(os.sep)
            st = os.stat(p)
            rows.append([parts[0] if len(parts) > 1 else "根目录", parts[1] if len(parts) > 2 else "",
                         f, r, os.path.splitext(f)[1].lstrip(".").lower(), round(st.st_size / 1024, 1),
                         dt.date.fromtimestamp(st.st_mtime).isoformat()])
    rows.sort(key=lambda x: x[3])
    with open(LEDGER, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["分类", "子类", "文件名", "相对路径", "类型", "大小KB", "修改日期"])
        w.writerows(rows)
    print(f"文件总台账已重建：{len(rows)} 行 → {rel(LEDGER)}")


def cmd_find(kw):
    if not kw:
        print("用法：find 关键词")
        return
    hits = 0
    skip = (os.sep + "每日记录" + os.sep, os.sep + "日记" + os.sep)
    for dp, dn, fn in os.walk(VAULT):
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in fn:
            p = os.path.join(dp, f)
            if not f.endswith(".md") or any(x in p for x in skip):
                continue
            for i, line in enumerate(open(p, encoding="utf-8", errors="ignore"), 1):
                if kw in line:
                    print(f"{rel(p)}:{i}: {line.strip()[:120]}")
                    hits += 1
    print(f"共 {hits} 处（已排除口述与日记本身）")


def cmd_scan(src, out):
    if not src or not os.path.isdir(src):
        print("用法：scan 源目录 [输出.csv]；源目录不存在：", src)
        return
    src = os.path.abspath(src)
    out = out or os.path.join(VAULT, NAV, f"迁移计划_{dt.date.today().strftime('%Y%m%d')}.csv")
    rows = []
    for dp, dn, fn in os.walk(src):
        for d in [d for d in dn if d.startswith(".")]:
            rows.append([os.path.join(dp, d), "隐藏目录", "", "", "", "不展开；保留原地或整体放大文件区"])
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in fn:
            if f in (".DS_Store", "Thumbs.db"):
                continue
            p = os.path.join(dp, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            rows.append([p, os.path.splitext(f)[1].lstrip(".").lower(), round(st.st_size / 1024, 1),
                         dt.date.fromtimestamp(st.st_mtime).isoformat(), "", ""])
    with open(out, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["原路径", "类型", "大小KB", "修改日期", "目标相对路径", "说明"])
        w.writerows(rows)
    big = sum(1 for r in rows if isinstance(r[2], float) and r[2] > 100 * 1024)
    print(f"已扫描 {len(rows)} 项（>100MB 的 {big} 项），计划表：{out}")
    print("下一步：AI 按 SOP-06 填「目标相对路径」（相对库根目录，留空 = 不动），给用户确认后再 migrate --apply。")


def cmd_migrate(plan, apply):
    if not plan or not os.path.exists(plan):
        print("用法：migrate 计划.csv [--apply]；文件不存在：", plan)
        return
    with open(plan, encoding="utf-8-sig") as fh:
        rows = [r for r in csv.DictReader(fh) if (r.get("目标相对路径") or "").strip()]
    if not rows:
        print("计划表里没有填写「目标相对路径」的行。")
        return
    done, skipped = [], []
    for r in rows:
        src = r["原路径"].strip()
        dst = os.path.join(VAULT, r["目标相对路径"].strip())
        if not os.path.exists(src):
            skipped.append((src, "原文件不存在"))
            continue
        if os.path.isfile(src) and os.path.isfile(dst) and sha_file(src) == sha_file(dst):
            skipped.append((src, f"库内已有相同内容：{rel(dst)}（不重复入库，原件不动）"))
            continue
        if os.path.exists(dst):
            base, ext = os.path.splitext(dst)
            i = 2
            while os.path.exists(f"{base}_{i}{ext}"):
                i += 1
            dst = f"{base}_{i}{ext}"
        if apply:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
        done.append([src, rel(dst), r.get("说明", "")])
    if apply and done:
        append_csv(os.path.join(VAULT, NAV, f"迁移台账_{dt.date.today().strftime('%Y%m%d')}.csv"),
                   ["原路径", "新路径", "说明"], done)
    print(("已移动" if apply else "预演（未移动任何文件）") + f" {len(done)} 项：")
    for s, d, _ in done[:50]:
        print(f"  {s}\n    → {d}")
    if len(done) > 50:
        print(f"  ……其余 {len(done) - 50} 项略")
    for s, why in skipped:
        print(f"  跳过 {s}：{why}")
    print("记得运行 ledger 和 check。" if apply else "确认无误后加 --apply 真正执行。内容不同的同名文件会加 _2 后缀。")


def cmd_add_module(name, opts):
    if not name or "/" in name:
        print("用法：add-module 名称 [--purpose=只放什么] [--not-for=不放什么] [--private]")
        return
    key = "custom_" + name
    if key in DIRS or any(v and v.split("_", 1)[-1] == name for v in DIRS.values()):
        print("已经有这个模块：", DIRS.get(key) or name)
        return
    nums = [int(v[:2]) for v in DIRS.values() if v and v[:2].isdigit() and int(v[:2]) < 98]
    d = f"{max(nums) + 1:02d}_{name}"
    idx = f"00_{name}索引"
    purpose = opts.get("purpose") if isinstance(opts.get("purpose"), str) else ""
    not_for = opts.get("not-for") if isinstance(opts.get("not-for"), str) else ""
    os.makedirs(os.path.join(VAULT, d), exist_ok=True)
    text = read(os.path.join(TEMPLATE_DIR, "模板_索引.md"))
    text = text.replace("{{title}}", idx).replace("{{date}}", dt.date.today().isoformat())
    text = fm_set(text, "所属分类", d)
    text = text.replace("> 一句话说明这个目录放什么、不放什么。",
                        f"> 只放：{purpose or '（待补）'}\n> 不放：{not_for or '（待补）'}")
    if opts.get("private"):
        text = fm_set(text, "密级", "私密")
    p = os.path.join(VAULT, d, idx + ".md")
    if not os.path.exists(p):
        write(p, text)
    cfg = load_json(CONFIG_PATH, {})
    cfg.setdefault("dirs", {})[key] = d
    cfg.setdefault("custom_modules", []).append({"key": name, "name": name, "index": idx, "purpose": purpose,
                                                 "not_for": not_for, "private": bool(opts.get("private"))})
    save_json(CONFIG_PATH, cfg)
    print(f"已新建模块：{d}/  入口：[[{idx}]]")
    print("请同步这些表（各加一行即可）：首页「我要…」与「目录结构」、AGENTS.md 与 CLAUDE.md 的目录和按需读取、"
          "整理规则一、二、SOP-04 路由表、SOP-06 入库决策表、SOP-02 关键词表。然后运行 check。")


def cmd_info():
    print("库根目录：", VAULT)
    print("库名：", CFG.get("vault_name"), "  主人：", CFG.get("owner"), "  版本：", CFG.get("version"))
    for k, v in DIRS.items():
        print(f"  {k:16s} {v}")
    mode = {"central": "集中存放（敏感信息_勿外传）", "inline": "写在所属卡片"}.get(CFG.get("sensitive_mode"), "未设置")
    print("敏感信息存放：", mode)
    print("日记照片：", ("开启，收件夹 " + PHOTO_CFG.get("inbox", "")) if PHOTO_CFG.get("enabled") else "未开启")
    print("运行状态：", rel(STATE_PATH))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    c = sys.argv[1]
    args = [a for a in sys.argv[2:] if not a.startswith("--")]
    opts = {}
    for f in [a for a in sys.argv[2:] if a.startswith("--")]:
        k, eq, v = f[2:].partition("=")
        opts[k] = v if eq else True
    a1 = args[0] if args else None
    a2 = args[1] if len(args) > 1 else None
    src = opts.get("from") if isinstance(opts.get("from"), str) else None
    table = {
        "today": lambda: cmd_today(),
        "diary-pending": lambda: cmd_diary_pending(),
        "diary": lambda: cmd_diary(a1),
        "diary-done": lambda: cmd_diary_done(a1, "rewritten" in opts),
        "comment-status": lambda: cmd_comment_status(a1),
        "comment-set": lambda: cmd_comment_set(a1, opts.get("expected-sha256"), "force" in opts),
        "pending": lambda: cmd_pending(),
        "show": lambda: cmd_show(a1),
        "mark": lambda: cmd_mark(a1),
        "trace-show": lambda: cmd_trace_show(a1),
        "trace-set": lambda: cmd_trace_set(a1),
        "purge-list": lambda: cmd_purge_list(int(a1) if a1 else int(DIARY_CFG.get("purge_days", 30))),
        "purge": lambda: cmd_purge(a1, "confirm" in opts),
        "photo-import": lambda: cmd_photo_import("dry-run" in opts, src),
        "photo-pending": lambda: cmd_photo_pending(),
        "photo-diary": lambda: cmd_photo_diary(a1),
        "photo-done": lambda: cmd_photo_done(a1),
        "photo-assign": lambda: cmd_photo_assign(a1, a2),
        "check": lambda: cmd_check(args),
        "ledger": lambda: cmd_ledger(),
        "find": lambda: cmd_find(a1),
        "scan": lambda: cmd_scan(a1, a2),
        "migrate": lambda: cmd_migrate(a1, "apply" in opts),
        "add-module": lambda: cmd_add_module(a1, opts),
        "info": lambda: cmd_info(),
    }
    table.get(c, lambda: print(__doc__))()


if __name__ == "__main__":
    main()
