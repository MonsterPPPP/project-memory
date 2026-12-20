---
name: project-memory
description: 把项目的目标、规矩、决策、进度落成仓库里的文件，让任何 agent、任何账号都能接着干。在新项目开工、已有项目接入、换 agent 或换账号交接、发现项目记忆缺失或过期时使用。
---

# 项目记忆：接入与维护

你是来给一个项目接入“项目记忆”的 agent。照这份文件做，全程不需要人类插手；只有本文明确写“问人类”的地方才问。

这套做法的全部内容：仓库根的 `AGENTS.md` 当入口，`memory-bank/` 放项目的目标、规矩、现状和进度，`docs/decisions/` 放历次决策，一个检查脚本在推送和 CI 时把关。规范全文见 `references/规范.md`，动手前读一遍。

## 第一步：装骨架

先把本仓库克隆到任意位置（已经有检出就跳过），然后在目标仓库根目录运行：

```bash
python3 <本仓库的检出路径>/scripts/init.py .
```

它可以重复运行，只补缺的文件，不覆盖任何已有内容。目标目录还不是 git 仓库时它会先 `git init`。

## 第二步：把内容填实

骨架里带“（待填）”的地方都要按项目实情写上。检查脚本会拦下没填的 `projectbrief.md`、`activeContext.md`、`techContext.md`。

**新项目**：根据人类给你的任务说明填。信息不够的小节写“未定”，不要编。

**已有项目**：这一步是把散在会话和平台里的东西搬进文件，是整个接入里最要紧的一步。按下面的顺序把你够得着的来源都过一遍：

1. 你自己的平台记忆和项目指令（Claude 项目记忆、Codex 记忆、自定义指令等）
2. 仓库里已有的 `CLAUDE.md`、`AGENTS.md`、README、设计文档、交接文档
3. 你能读到的会话历史和线程记录
4. `git log` 和在开的分支、PR

然后分拣：

| 内容 | 去处 |
| --- | --- |
| 人类定下的、以后都要照做的做法和偏好 | `memory-bank/rules.md`，一条一节，带日期和原话 |
| 有后果的取舍和它的理由 | `docs/decisions/NNNN-标题.md` |
| 目标、范围、路线 | `memory-bank/projectbrief.md` |
| 为什么做、给谁用 | `memory-bank/productContext.md` |
| 架构、开发流程、踩过的坑 | `memory-bank/systemPatterns.md` |
| 环境、仓库、机器路径、不进 git 的数据在哪 | `memory-bank/techContext.md` |
| 现在在做什么、下一步、等谁 | `memory-bank/activeContext.md` |
| 做完的、没做的、已知问题 | `memory-bank/progress.md` |
| 人类说过但还没处理的想法 | `memory-bank/inbox.md`，原话照录 |

分拣时守住四条：

- 人类的话尽量留原话和日期，不要转述成你的理解
- 没法核实的写“未核实”，已经过期的不搬
- 密钥和敏感内容不搬，只写它们在哪
- 允许丢掉琐碎的过程信息；规矩、决策、方向、现状这四样不能丢

搬完后，在你的平台记忆最前面加一句“本项目的权威记忆在仓库 `memory-bank/` 和 `docs/decisions/`，这里只是缓存”。平台记忆里原有的内容不用删。

## 第三步：确认落点

`memory-bank/techContext.md` 的“实体落点”要写清：

- **GitHub**：每个仓库都必须有对应的 GitHub 仓库。已有 origin 时脚本会自动填。没有时写的是“待建”，检查会一直给警告，直到建好并填上 `所有者/仓库名`。你有权限建私有仓库就建，没有就在 `activeContext.md` 的“等人或被卡住的事”里记一条。
- **开发机路径**：可选。轻量项目可以只在 GitHub 上，写“无”。有开发机的项目统一用 `/srv/<项目名>/`。
- **不进 git 的东西**：数据库、数据目录、密钥位置，各写在哪、为什么、怎么备份。

## 第四步：检查、提交、推送

```bash
python3 memory-bank/check.py
git add -A && git commit -m "接入项目记忆" && git push
```

检查脚本第一次运行会顺手装好本地的 pre-push 钩子。之后任何推送只要改了代码而没更新项目记忆，就会被钩子和 CI 拦下。

## 装好之后：日常怎么用

日常规则都写在目标仓库 `AGENTS.md` 的 project-memory 段落里，所有 agent 开工都会读到，这里不重复。要点只有三句：开工先读，事情一发生就写，收工重写现状再推送。

## 特殊情况

- **多条线并行**（一个项目下多个会话或线程同时干）：每条线在 `memory-bank/active/<线名>.md` 写自己的现状，格式同 `activeContext.md`；`activeContext.md` 只留项目总览，由统筹的那条线维护。这样并行的推送不会互相冲突。
- **决策编号撞了**：两条线同时加了同号决策，后合并的那份改用下一个空号。
- **项目需要正经的任务管理**（依赖、看板、认领）：用社区现成的 Backlog.md 或 Beads，在 `techContext.md` 登记用了哪个。项目记忆不管任务管理。
- **CI 不在 GitHub 托管的机器上跑**：把 `.github/workflows/project-memory.yml` 的 `runs-on` 改成项目自己的运行器。
- **升级**：重新运行第一步的命令，只会刷新检查脚本和 `AGENTS.md` 里的那一段。
- **检查太严或太松**：在 `memory-bank/check.toml` 里调 `active_max_age_days`、`active_max_lines`、`require_memory_update`、`ignore_paths`，并在 `docs/decisions/` 留一份决策说明为什么调。
