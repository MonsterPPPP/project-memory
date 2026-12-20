# project-memory：项目记忆标准

让项目的目标、规矩、决策和进度留在仓库文件里，而不是留在某个 coding agent 的会话里。换账号、换 agent，项目照原样往下走。

## 人只需要做一件事

对负责某个项目的 agent 说一句：

> 克隆 https://github.com/MonsterPPPP/project-memory，读里面的 SKILL.md 并照做。

如果 agent 所在的机器上已经有本仓库的检出（例如 `/srv/project-memory`），直接说“读 /srv/project-memory/SKILL.md 并照做”也行。

新项目和已经在做的项目都是这一句。之后正常和 agent 干活就行，记录由 agent 自己维护，推送时有检查把关。

## 仓库里有什么

- `SKILL.md`：给 agent 的接入步骤
- `references/规范.md`：规范全文，以及每一部分采用了哪个社区做法
- `scripts/init.py`：把骨架装进目标仓库，可重复运行，不覆盖已有内容
- `scripts/check.py`：检查脚本，会被复制到目标仓库的 `memory-bank/check.py`
- `assets/template/`：骨架文件
- `tests/`：自测，`python3 -m unittest discover tests`

本仓库自己也按这套规范管理，可以把根目录的 `AGENTS.md`、`memory-bank/`、`docs/decisions/` 当样例看。

## 接入后目标仓库长什么样

```
AGENTS.md                 入口：开工读什么、什么时候写什么
CLAUDE.md                 一行 @AGENTS.md
memory-bank/
  projectbrief.md         目标、范围、路线
  productContext.md       为什么做
  activeContext.md        一页纸现状，每次收工重写
  systemPatterns.md       架构与开发约定
  techContext.md          环境与实体落点
  progress.md             已完成、未完成、已知问题
  rules.md                人类定的常设规矩
  inbox.md                人类口述的待办原话
  check.py                检查脚本
docs/decisions/           决策记录（MADR）
.github/workflows/project-memory.yml
```
