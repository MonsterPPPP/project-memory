# 架构与开发约定

## 架构
本仓库本身是一个 Agent Skill 目录：
- `SKILL.md`：给 agent 的接入步骤
- `references/规范.md`：规范全文和依据
- `scripts/init.py`：安装与升级；`scripts/check.py`：检查脚本的唯一源头
- `assets/template/`：装进目标仓库的骨架
- `tests/`：自测

`memory-bank/check.py` 是 `scripts/check.py` 的副本，由 `init.py` 刷新，自测会核对两者一致。

## 开发约定
- 文档、注释、提交说明用中文
- 只用 Python 3 标准库
- 改了 `scripts/check.py` 或模板后，运行 `python3 scripts/init.py .` 把本仓库自己刷新一遍，再跑 `python3 -m unittest discover tests`
- 规范有实质变化时，同时更新 `references/规范.md`、`SKILL.md`、模板里的 AGENTS 段落，并加一份决策

## 关键模式
- 安装脚本对内容文件只补不改，只刷新工具和 AGENTS 段落；这是能在已有项目上安全重复运行的前提
- git 输出路径一律用 `-z`，否则中文文件名会被转义
