# 技术环境与实体落点

## 实体落点
- GitHub: MonsterPPPP/project-memory
- 默认分支: main
- 开发机路径: 无（公开仓库，可检出到任意路径）

每个仓库都要有对应的 GitHub 仓库，它是权威版。开发机路径可选：轻量项目可以只在 GitHub 上，写“无”。

### 不进 git 的东西
无。

## 技术栈与依赖
Python 3.11 及以上（检查脚本读可选的 check.toml 用到 tomllib；更低版本也能跑，只是忽略 check.toml）、git。没有第三方依赖。

## 怎么搭环境、怎么跑测试
不用搭环境。自测：`python3 -m unittest discover tests`。
