"""自测：python3 -m unittest discover tests"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
INIT = SKILL / "scripts" / "init.py"


def sh(cwd, *args, stdin=None):
    p = subprocess.run(list(args), cwd=cwd, capture_output=True, text=True, input=stdin)
    return p.returncode, p.stdout + p.stderr


def git(cwd, *args):
    rc, out = sh(cwd, "git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args)
    assert rc == 0, out
    return out.strip()


def fill(root):
    for f in (root / "memory-bank").glob("*.md"):
        f.write_text(f.read_text(encoding="utf-8").replace("（待填）", "已写"), encoding="utf-8")


def check(root, *args, stdin=None):
    return sh(root, sys.executable, "memory-bank/check.py", *args, stdin=stdin)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "demo"
        self.root.mkdir()
        rc, out = sh(self.root, sys.executable, str(INIT), ".")
        self.assertEqual(rc, 0, out)
        self.root = self.root.resolve()

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, msg):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", msg)
        return git(self.root, "rev-parse", "HEAD")


class TestSelf(unittest.TestCase):
    def test_own_copy_of_check_is_current(self):
        self.assertEqual((SKILL / "memory-bank/check.py").read_bytes(), (SKILL / "scripts/check.py").read_bytes())

    def test_own_repo_passes(self):
        rc, out = sh(SKILL, sys.executable, "memory-bank/check.py", "--no-hook")
        self.assertEqual(rc, 0, out)


class TestInit(Base):
    def test_fresh_needs_filling_then_passes(self):
        rc, out = check(self.root)
        self.assertEqual(rc, 1)
        self.assertIn("待填", out)
        fill(self.root)
        rc, out = check(self.root)
        self.assertEqual(rc, 0, out)
        self.assertIn("还没有对应的 GitHub", out)  # 没有 GitHub 仓库只是警告

    def test_hook_installed_by_check(self):
        fill(self.root)
        check(self.root)
        self.assertIn("memory-bank/check.py", (self.root / ".git/hooks/pre-push").read_text())

    def test_rerun_keeps_content_and_refreshes_tooling(self):
        brief = self.root / "memory-bank/projectbrief.md"
        brief.write_text("# 我的简报\n", encoding="utf-8")
        (self.root / "memory-bank/check.py").write_text("旧版", encoding="utf-8")
        agents = self.root / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8") + "\n自己加的一行\n", encoding="utf-8")
        rc, out = sh(self.root, sys.executable, str(INIT), ".")
        self.assertEqual(rc, 0, out)
        self.assertEqual(brief.read_text(encoding="utf-8"), "# 我的简报\n")
        self.assertIn("VERSION", (self.root / "memory-bank/check.py").read_text(encoding="utf-8"))
        text = agents.read_text(encoding="utf-8")
        self.assertIn("自己加的一行", text)
        self.assertEqual(text.count("project-memory:begin"), 1)

    def test_existing_agents_and_claude_are_kept(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            git(root, "init", "-q", "-b", "main")
            git(root, "remote", "add", "origin", "git@github.com:acme/Widget.git")
            (root / "AGENTS.md").write_text("# 老项目\n原有说明\n", encoding="utf-8")
            (root / "CLAUDE.md").write_text("原有 Claude 说明\n", encoding="utf-8")
            rc, out = sh(root, sys.executable, str(INIT), ".")
            self.assertEqual(rc, 0, out)
            a = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertTrue(a.startswith("# 老项目\n原有说明"))
            self.assertIn("project-memory:begin", a)
            c = (root / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertIn("原有 Claude 说明", c)
            self.assertIn("@AGENTS.md", c)
            self.assertIn("- GitHub: acme/Widget", (root / "memory-bank/techContext.md").read_text(encoding="utf-8"))
            fill(root)
            rc, out = check(root)
            self.assertEqual(rc, 0, out)
            self.assertNotIn("警告", out)


class TestCheck(Base):
    def setUp(self):
        super().setUp()
        fill(self.root)

    def test_code_change_requires_memory_update(self):
        base = self.commit("接入")
        (self.root / "app.py").write_text("print(1)\n")
        head = self.commit("只改代码")
        rc, out = check(self.root, "--range", f"{base}..{head}")
        self.assertEqual(rc, 1)
        self.assertIn("没有更新项目记忆", out)
        with (self.root / "memory-bank/progress.md").open("a", encoding="utf-8") as f:
            f.write("- 加了 app.py\n")
        head = self.commit("补记忆")
        rc, out = check(self.root, "--range", f"{base}..{head}")
        self.assertEqual(rc, 0, out)

    def test_stream_file_counts_as_memory_update(self):
        base = self.commit("接入")
        (self.root / "app.py").write_text("print(1)\n")
        d = self.root / "memory-bank/active"
        d.mkdir()
        (d / "线A.md").write_text("# 线A\n- 更新: 2026-12-20\n", encoding="utf-8")
        head = self.commit("线A")
        rc, out = check(self.root, "--range", f"{base}..{head}")
        self.assertEqual(rc, 0, out)

    def test_pre_push_new_branch_without_base_is_skipped(self):
        head = self.commit("接入")
        rc, out = check(self.root, "--pre-push", stdin=f"refs/heads/main {head} refs/heads/main {'0'*40}\n")
        self.assertEqual(rc, 0, out)

    def test_pre_push_blocks_code_only_push(self):
        base = self.commit("接入")
        (self.root / "app.py").write_text("print(1)\n")
        head = self.commit("只改代码")
        rc, out = check(self.root, "--pre-push", stdin=f"refs/heads/main {head} refs/heads/main {base}\n")
        self.assertEqual(rc, 1, out)

    def test_stale_active_context(self):
        f = self.root / "memory-bank/activeContext.md"
        import re
        f.write_text(re.sub(r"更新: \S+", "更新: 2020-01-01", f.read_text(encoding="utf-8")), encoding="utf-8")
        (self.root / "app.py").write_text("print(1)\n")
        self.commit("代码")
        rc, out = check(self.root)
        self.assertEqual(rc, 1)
        self.assertIn("现状比代码旧", out)

    def test_decisions(self):
        d = self.root / "docs/decisions"
        ok = "---\nstatus: accepted\ndate: 2026-12-20\n---\n# 标题\n"
        (d / "0001-甲.md").write_text(ok, encoding="utf-8")
        self.assertEqual(check(self.root)[0], 0)
        (d / "0001-乙.md").write_text(ok, encoding="utf-8")
        rc, out = check(self.root)
        self.assertEqual(rc, 1)
        self.assertIn("重复", out)
        (d / "0001-乙.md").rename(d / "0002-乙.md")
        (d / "0001-甲.md").write_text(ok.replace("accepted", "superseded by ADR-0009"), encoding="utf-8")
        rc, out = check(self.root)
        self.assertIn("没有这份决策", out)
        (d / "0001-甲.md").write_text(ok.replace("accepted", "superseded by ADR-0002"), encoding="utf-8")
        self.assertEqual(check(self.root)[0], 0)
        (d / "0002-乙.md").write_text(ok.replace("accepted", "随便"), encoding="utf-8")
        self.assertEqual(check(self.root)[0], 1)

    def test_rules_need_status(self):
        f = self.root / "memory-bank/rules.md"
        f.write_text(f.read_text(encoding="utf-8") + "\n## R1 全程中文\n- 日期: 2026-12-20\n\n内容\n", encoding="utf-8")
        rc, out = check(self.root)
        self.assertEqual(rc, 1)
        self.assertIn("R1 全程中文", out)
        f.write_text(f.read_text(encoding="utf-8").replace("- 日期: 2026-12-20", "- 状态: 生效\n- 日期: 2026-12-20"), encoding="utf-8")
        self.assertEqual(check(self.root)[0], 0)

    def test_secret_blocked(self):
        with (self.root / "memory-bank/techContext.md").open("a", encoding="utf-8") as f:
            f.write("令牌 ghp_" + "a" * 36 + "\n")
        rc, out = check(self.root)
        self.assertEqual(rc, 1)
        self.assertIn("密钥", out)

    def test_github_mismatch(self):
        git(self.root, "remote", "add", "origin", "https://github.com/acme/other.git")
        f = self.root / "memory-bank/techContext.md"
        f.write_text(f.read_text(encoding="utf-8").replace("- GitHub: 待建", "- GitHub: acme/widget"), encoding="utf-8")
        rc, out = check(self.root)
        self.assertEqual(rc, 1)
        self.assertIn("origin 指向", out)


if __name__ == "__main__":
    unittest.main()
