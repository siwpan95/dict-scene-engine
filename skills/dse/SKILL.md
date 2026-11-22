---
name: dse
description: 用字典场景引擎写内容包、查场景、跑线路。当需要新增场景字典、DLC、结局或调试剧情线时读取本技能。
---

# DSE 内容包技能

本入口只负责**选路**。按需再读下面的子技能，不要一次全读：

- [写内容包](content.md) —— 场景字典的字段、效果语义、可达性校验、新增内容包的清单同步点。
- [跑线路与门禁](../runbook.md) —— `dse play --input` / `lint:content` / `test:coverage` 的用法与判读。

## 硬约束

- 内容包是**可执行 ESM 模块**，只装可信来源；`validate()` 不是安全控制。
- 新增内容包要在 `cordis.yml` 的 `scenes.config.packs` 注册；新结局要有可达路径，否则 `test:coverage` 会红。
- 新增 `scene.mode` 要同步四处（插件、`lint-content`、`traverse`、`cordis.yml`），细节见主 README。
