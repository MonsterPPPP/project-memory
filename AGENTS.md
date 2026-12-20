# project-memory

<!-- project-memory:begin v1 -->
## 项目记忆（所有 agent 必须遵守）

本项目的目标、规矩、决策和进度都写在仓库文件里，不在任何 agent 的会话或平台记忆里。会话会消失，文件留下。文件和你的平台记忆不一致时，以文件为准。

**开工先读**（按顺序，读完再动手）：
1. `memory-bank/projectbrief.md`：目标、范围、不做什么
2. `memory-bank/rules.md`：人类定下的常设规矩，状态为“生效”的都要遵守
3. `memory-bank/activeContext.md`：现在在做什么、下一步、等谁（多条线并行时再读 `memory-bank/active/` 下自己那条线的文件）
4. 按需读：`productContext.md`（为什么做）、`systemPatterns.md`（架构与开发约定）、`techContext.md`（环境与实体落点）、`progress.md`（已完成和未完成）、`docs/decisions/`（历次决策）

**干活中，事情一发生就写，不攒到最后：**
- 人类纠正了你，或定了一条以后都要照做的做法或偏好：在 `memory-bank/rules.md` 加一条，带日期、原话、状态
- 做了有后果的取舍（架构、路线、放弃某方案）：在 `docs/decisions/` 加一份决策，照 `adr-template.md` 写；推翻旧决策时把旧的 status 改成 `superseded by ADR-NNNN`，不删
- 人类说了暂时不处理的想法或待办：原话照录进 `memory-bank/inbox.md`
- 目标或范围变了：改 `projectbrief.md`，并配一份决策说明为什么

**收工，每次推送前：**
1. 重写 `memory-bank/activeContext.md`，一页以内，写给一个完全没见过本项目的接手者，并更新“更新”那一行的日期
2. 完成或新发现的事项记进 `memory-bank/progress.md`
3. 运行 `python3 memory-bank/check.py`，通过再推送。推送改了代码却没更新项目记忆会被拦下

**边界：**
- 平台记忆（Claude 项目记忆、Codex 记忆等）只当缓存，里面只放指向这些文件的指针
- 密钥、大文件、运行数据不进项目记忆，只在 `techContext.md` 的“实体落点”登记它们在哪、怎么备份
- 不为了过检查而编内容；不知道就写“未核实”
- 不删历史：规矩作废就标作废，决策被取代就标取代
<!-- project-memory:end -->

## 本项目自己的说明

这是“项目记忆标准”本身的仓库。要给别的项目接入，读 `SKILL.md`。

- 自测：`python3 -m unittest discover tests`
- 改了 `scripts/check.py` 或 `assets/template/` 之后：先 `python3 scripts/init.py .` 刷新本仓库自己，再跑自测
- 开发约定见 `memory-bank/systemPatterns.md`
