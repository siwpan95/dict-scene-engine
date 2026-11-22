# 子技能：跑线路与门禁

- `npm run lint:content` —— 结构层：悬空跳转、不可达场景、结局可达、叙事账本一致性。
- `npm run test:traverse` —— 状态层：真跑引擎 DFS 全图，执行每条 goto 边/效果/条件。
- `npm test` —— 路径层：真实进程逐条断言剧情线文本。
- `npm run test:coverage` —— 总门：每个结局必须有 `T`（traverse）或 `E`（e2e）来源，双缺退出码 1。
- `dse play --input "1,2,a"` —— 非交互跑一条线路；输入用尽自动 `quit`，CI 友好。
- `dse scenes --json` —— 只读列场景，stdout 干净可管道消费。

> 门禁失败先看是「新内容没注册」还是「新结局没补 e2e」，不要直接改 coverage 表凑数。
