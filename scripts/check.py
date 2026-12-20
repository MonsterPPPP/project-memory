#!/usr/bin/env python3
"""项目记忆检查（project-memory v1）。只用 Python 标准库，放在目标仓库的 memory-bank/check.py。

用法：
  python3 memory-bank/check.py                 检查结构、时效、引用；顺手装好 pre-push 钩子
  python3 memory-bank/check.py --range A..B    另外检查这段提交：动了代码就必须同时更新项目记忆
  python3 memory-bank/check.py --pre-push      给 git pre-push 钩子用（从标准输入读推送范围）
退出码 0 通过，1 有错误。警告不影响退出码。
"""
import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

VERSION = "1"
ROOT = Path(__file__).resolve().parent.parent
MB = ROOT / "memory-bank"
ADR = ROOT / "docs" / "decisions"

CORE = ["projectbrief.md", "productContext.md", "activeContext.md",
        "systemPatterns.md", "techContext.md", "progress.md", "rules.md", "inbox.md"]
MUST_FILL = ["projectbrief.md", "activeContext.md", "techContext.md"]
PLACEHOLDER = "（待填）"
CONF = {"active_max_age_days": 7, "active_max_lines": 150,
        "require_memory_update": True, "ignore_paths": []}
MEMORY_PREFIXES = ("memory-bank/", "docs/decisions/")
NOT_CODE = MEMORY_PREFIXES + ("AGENTS.md", "CLAUDE.md")
ADR_STATUS = re.compile(r"^(proposed|accepted|rejected|deprecated|superseded by ADR-(\d{4}))$")
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\bsk-[A-Za-z0-9_-]{24,}|\bghp_[A-Za-z0-9]{30,}"
                    r"|\bgithub_pat_[A-Za-z0-9_]{30,}|\bAKIA[0-9A-Z]{16}\b|\bhf_[A-Za-z0-9]{30,}")
STAMP = re.compile(r"^-\s*更新[:：]\s*(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2}))?", re.M)
HOOK = ('#!/bin/sh\n# project-memory\n'
        'python3 "$(git rev-parse --show-toplevel)/memory-bank/check.py" --pre-push || exit 1\n')


def git(*args):
    try:
        p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
        return p.returncode, p.stdout.strip()
    except OSError:
        return 1, ""


def load_conf(errors):
    f = MB / "check.toml"
    if f.exists() and tomllib:
        try:
            CONF.update(tomllib.loads(f.read_text(encoding="utf-8")))
        except Exception as e:  # noqa: BLE001
            errors.append(f"memory-bank/check.toml 解析失败：{e}")


def stamp_of(path):
    m = STAMP.search(path.read_text(encoding="utf-8"))
    if not m:
        return None
    return dt.datetime.fromisoformat(f"{m.group(1)}T{m.group(2) or '00:00'}+00:00")


def check_structure(errors, warns):
    for name in CORE:
        if not (MB / name).is_file():
            errors.append(f"缺文件 memory-bank/{name}")
    for name in MUST_FILL:
        f = MB / name
        if f.is_file() and PLACEHOLDER in f.read_text(encoding="utf-8"):
            errors.append(f"memory-bank/{name} 里还有“{PLACEHOLDER}”，要按项目实情写上")
    agents = ROOT / "AGENTS.md"
    if not agents.is_file() or "project-memory:begin" not in agents.read_text(encoding="utf-8"):
        errors.append("AGENTS.md 缺少 project-memory 段落（重新运行接入脚本可补上）")
    claude = ROOT / "CLAUDE.md"
    if not claude.is_file() or "@AGENTS.md" not in claude.read_text(encoding="utf-8"):
        errors.append("CLAUDE.md 要有一行 @AGENTS.md，保证 Claude Code 读到同一份入口")


def check_active(errors, warns):
    files = [MB / "activeContext.md"] + sorted((MB / "active").glob("*.md"))
    stamps = []
    for f in files:
        if not f.is_file():
            continue
        rel = f.relative_to(ROOT)
        n = len(f.read_text(encoding="utf-8").splitlines())
        if n > CONF["active_max_lines"]:
            errors.append(f"{rel} 有 {n} 行，超过 {CONF['active_max_lines']} 行；它是一页纸现状，旧内容挪去 progress.md")
        s = stamp_of(f)
        if s is None:
            errors.append(f"{rel} 缺一行“- 更新: YYYY-MM-DD”")
        else:
            stamps.append(s)
    rc, out = git("log", "-1", "--format=%ct", "--", ".", *[f":(exclude){p}" for p in NOT_CODE])
    if stamps and rc == 0 and out:
        code = dt.datetime.fromtimestamp(int(out), dt.timezone.utc)
        lag = (code - max(stamps)).days
        if lag > CONF["active_max_age_days"]:
            errors.append(f"现状比代码旧 {lag} 天（上限 {CONF['active_max_age_days']} 天）：重写 memory-bank/activeContext.md")


def check_tech(errors, warns):
    f = MB / "techContext.md"
    if not f.is_file():
        return
    m = re.search(r"^-\s*GitHub[:：]\s*(\S+)", f.read_text(encoding="utf-8"), re.M)
    if not m:
        errors.append("memory-bank/techContext.md 的“实体落点”要有一行“- GitHub: 所有者/仓库名”")
        return
    declared = m.group(1).strip("`")
    if declared == "待建":
        warns.append("本仓库还没有对应的 GitHub 仓库。规范要求每个仓库都有；建好后把 techContext.md 的 GitHub 一行改成 所有者/仓库名")
        return
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", declared):
        errors.append(f"techContext.md 的 GitHub 一行写法不对：{declared}（应为 所有者/仓库名 或 待建）")
        return
    rc, url = git("remote", "get-url", "origin")
    if rc == 0 and url:
        m2 = re.search(r"[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
        if "github" in url and m2 and m2.group(1).lower() != declared.lower():
            errors.append(f"techContext.md 写的 GitHub 仓库是 {declared}，但 origin 指向 {m2.group(1)}")


def front_matter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    meta = {}
    for line in text[3:end if end > 0 else 0].splitlines():
        if ":" in line and not line.startswith((" ", "-", "#")):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip("\"'")
    return meta


def check_decisions(errors, warns):
    if not ADR.is_dir():
        return
    seen = {}
    refs = []
    for f in sorted(ADR.glob("*.md")):
        m = re.match(r"(\d{4})-.+\.md$", f.name)
        if not m:
            continue  # 模板、说明等
        num = m.group(1)
        if num in seen:
            errors.append(f"决策编号 {num} 重复：{seen[num]} 和 {f.name}（后合并的那份改用下一个空号）")
        seen[num] = f.name
        status = front_matter(f.read_text(encoding="utf-8")).get("status", "")
        sm = ADR_STATUS.match(status)
        if not sm:
            errors.append(f"docs/decisions/{f.name} 的 status 是“{status}”，应为 proposed、accepted、rejected、deprecated 或 superseded by ADR-NNNN")
        elif sm.group(2):
            refs.append((f.name, sm.group(2)))
    for name, ref in refs:
        if ref not in seen:
            errors.append(f"docs/decisions/{name} 说被 ADR-{ref} 取代，但没有这份决策")


def check_rules(errors, warns):
    f = MB / "rules.md"
    if not f.is_file():
        return
    blocks = re.split(r"^## ", f.read_text(encoding="utf-8"), flags=re.M)[1:]
    for b in blocks:
        title = b.splitlines()[0].strip()
        if not re.search(r"^-\s*状态[:：]\s*(生效|作废)", b, re.M):
            errors.append(f"rules.md 的“{title}”缺“- 状态: 生效”或“- 状态: 作废”")


def check_secrets(errors, warns):
    for base in (MB, ADR):
        if not base.is_dir():
            continue
        for f in base.rglob("*.md"):
            if SECRET.search(f.read_text(encoding="utf-8", errors="replace")):
                errors.append(f"{f.relative_to(ROOT)} 里像是有密钥。密钥不进项目记忆，只在 techContext.md 登记它放在哪")


def check_range(rng, errors, warns):
    if not CONF["require_memory_update"]:
        return
    if "0000000" in rng:
        return
    rc, out = git("diff", "--name-only", "-z", rng)
    if rc != 0:
        warns.append(f"读不到提交范围 {rng}，跳过“动代码要同时更新记忆”这一条")
        return
    paths = [p for p in out.split("\0") if p]
    ignore = tuple(CONF["ignore_paths"])
    code = [p for p in paths if not p.startswith(NOT_CODE) and not (ignore and p.startswith(ignore))]
    memory = [p for p in paths if p.startswith(MEMORY_PREFIXES)]
    if code and not memory:
        errors.append(f"这次推送改了 {len(code)} 个文件（如 {code[0]}），但没有更新项目记忆。"
                      "至少更新 memory-bank/activeContext.md（或 active/ 下自己那条线的文件）；有取舍就加一份 docs/decisions/")


def pre_push_ranges():
    out = []
    for line in sys.stdin.read().splitlines():
        parts = line.split()
        if len(parts) != 4:
            continue
        _, local, _, remote = parts
        if set(local) == {"0"}:
            continue
        if set(remote) == {"0"}:
            base = ""
            for ref in ("origin/HEAD", "origin/main", "origin/master"):
                rc, mb = git("merge-base", local, ref)
                if rc == 0 and mb:
                    base = mb
                    break
            if not base:
                continue
            remote = base
        out.append(f"{remote}..{local}")
    return out


def install_hook():
    rc, hooks = git("rev-parse", "--git-path", "hooks")
    if rc != 0:
        return
    d = (ROOT / hooks) if not Path(hooks).is_absolute() else Path(hooks)
    f = d / "pre-push"
    try:
        if not f.exists():
            d.mkdir(parents=True, exist_ok=True)
            f.write_text(HOOK, encoding="utf-8")
            f.chmod(0o755)
        elif "memory-bank/check.py" not in f.read_text(encoding="utf-8", errors="replace"):
            with f.open("a", encoding="utf-8") as h:
                h.write("\n" + HOOK.split("\n", 1)[1])
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser(description="项目记忆检查")
    ap.add_argument("--range", dest="rng")
    ap.add_argument("--pre-push", action="store_true")
    ap.add_argument("--no-hook", action="store_true", help="不自动安装 pre-push 钩子")
    a = ap.parse_args()
    errors, warns = [], []
    load_conf(errors)
    check_structure(errors, warns)
    check_active(errors, warns)
    check_tech(errors, warns)
    check_decisions(errors, warns)
    check_rules(errors, warns)
    check_secrets(errors, warns)
    ranges = pre_push_ranges() if a.pre_push else ([a.rng] if a.rng else [])
    for r in ranges:
        check_range(r, errors, warns)
    if not a.no_hook and not a.pre_push:
        install_hook()
    for w in warns:
        print(f"警告：{w}")
    for e in errors:
        print(f"错误：{e}")
    if errors:
        print(f"项目记忆检查没过，{len(errors)} 处要改。")
        return 1
    print("项目记忆检查通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
