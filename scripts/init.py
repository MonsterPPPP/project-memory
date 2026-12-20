#!/usr/bin/env python3
"""把项目记忆骨架装进一个仓库（project-memory v1）。只用标准库，可重复运行。

用法：python3 init.py [目标仓库路径，默认当前目录] [--who 名字]

规则：已有的内容文件一律不覆盖；只有 memory-bank/check.py 和 AGENTS.md 里的
project-memory 段落会被刷新到本版本（这就是升级方式）。
"""
import argparse
import datetime as dt
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
TPL = SKILL / "assets" / "template"
BEGIN, END = "<!-- project-memory:begin", "<!-- project-memory:end -->"


def git(root, *args):
    p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def main():
    ap = argparse.ArgumentParser(description="安装或升级项目记忆骨架")
    ap.add_argument("target", nargs="?", default=".")
    ap.add_argument("--who", default="")
    a = ap.parse_args()
    root = Path(a.target).resolve()
    root.mkdir(parents=True, exist_ok=True)
    done = []

    if git(root, "rev-parse", "--git-dir")[0] != 0:
        git(root, "init", "-q", "-b", "main")
        done.append("这里原来不是 git 仓库，已 git init")
    else:
        root = Path(git(root, "rev-parse", "--show-toplevel")[1])

    rc, url = git(root, "remote", "get-url", "origin")
    m = re.search(r"github[^:/]*[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url) if rc == 0 else None
    github = m.group(1) if m else "待建"
    branch = git(root, "branch", "--show-current")[1] or "main"
    who = a.who or git(root, "config", "user.name")[1] or "agent"
    fills = {"__DATE__": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
             "__WHO__": who, "__GITHUB__": github, "__BRANCH__": branch,
             "__PATH__": str(root)}

    # 1. 内容文件：只补缺的
    for src in sorted(TPL.rglob("*.md")):
        rel = src.relative_to(TPL)
        if rel.parts[0] not in ("memory-bank", "docs"):
            continue
        dst = root / rel
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        text = src.read_text(encoding="utf-8")
        for k, v in fills.items():
            text = text.replace(k, v)
        dst.write_text(text, encoding="utf-8")
        done.append(f"新建 {rel}")

    # 2. 检查脚本：总是刷新
    dst = root / "memory-bank" / "check.py"
    shutil.copyfile(HERE / "check.py", dst)
    dst.chmod(0o755)
    done.append("刷新 memory-bank/check.py")

    # 3. AGENTS.md 段落：没有就加，有就换成本版本
    block = (TPL / "AGENTS.block.md").read_text(encoding="utf-8").strip() + "\n"
    agents = root / "AGENTS.md"
    if not agents.exists():
        agents.write_text(f"# {root.name}\n\n{block}\n## 本项目自己的说明\n\n构建、测试命令和其它给 agent 的说明写在这里。\n", encoding="utf-8")
        done.append("新建 AGENTS.md")
    else:
        text = agents.read_text(encoding="utf-8")
        if BEGIN in text and END in text:
            s, e = text.index(BEGIN), text.index(END) + len(END)
            new = text[:s] + block.strip() + text[e:]
            what = "刷新 AGENTS.md 里的 project-memory 段落"
        else:
            new = text.rstrip() + "\n\n" + block
            what = "在 AGENTS.md 末尾加上 project-memory 段落"
        if new != text:
            agents.write_text(new, encoding="utf-8")
            done.append(what)

    # 4. CLAUDE.md：保证引入 AGENTS.md
    claude = root / "CLAUDE.md"
    if not claude.exists():
        claude.write_text("@AGENTS.md\n", encoding="utf-8")
        done.append("新建 CLAUDE.md（只有一行 @AGENTS.md）")
    elif "@AGENTS.md" not in claude.read_text(encoding="utf-8"):
        claude.write_text(claude.read_text(encoding="utf-8").rstrip() + "\n\n@AGENTS.md\n", encoding="utf-8")
        done.append("在 CLAUDE.md 末尾加一行 @AGENTS.md")

    # 5. CI 和 Claude Code 开工钩子：只补缺的
    wf = root / ".github" / "workflows" / "project-memory.yml"
    if not wf.exists():
        wf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(TPL / "github-workflow.yml", wf)
        done.append("新建 .github/workflows/project-memory.yml")
    cs = root / ".claude" / "settings.json"
    if not cs.exists():
        cs.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(TPL / "claude-settings.json", cs)
        done.append("新建 .claude/settings.json（开工自动读项目记忆）")
    elif "memory-bank" not in cs.read_text(encoding="utf-8"):
        done.append("注意：.claude/settings.json 已存在，没动它。可照 assets/template/claude-settings.json 手工并入 SessionStart 钩子（可选）")

    for line in done:
        print(line)
    print(f"\n骨架已就位：{root}")
    print("下一步见 SKILL.md 的“装好之后”：把内容填实，运行 python3 memory-bank/check.py，提交并推送。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
