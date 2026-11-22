# 子技能：写内容包

> 由 `SKILL.md` 按需加载；读完即可动手，不需要回头重读入口。

## 一份内容包长什么样

```js
export default {
  start: {
    title: '村庄 · 晨雾',
    text: '{name}，你的 HP 是 {hp}。',
    onEnter: { gold: -5 },
    choices: [
      { text: '花 10 金币买剑', if: 'gold >= 10',
        do: { gold: -10, 'items.rusty_sword': +1 }, goto: 'castle' },
    ],
  },
}
```

- 数值效果是**加减**，非数值是赋值；点路径（`'flags.doorOpen'`）深层写入。
- `goto: '@restart'` 全量重置；`goto: '@loop:<场景ID>'` 保留 `state.config.loopKeep` 前缀。
- 无 `choices` 的场景即结局；结局必须能被 `traverse` 或 `e2e` 覆盖。

## 落地的四个同步点

1. `content/<名字>.js` 写字典；
2. `cordis.yml` 的 `scenes.config.packs` 追加路径；
3. `npm run lint:content` 查悬空 goto / 不可达 / 假选择 / 账本一致性；
4. 新增深链结局时补一条 `tests/e2e.mjs` 直达用例，再跑 `npm run test:coverage`。

## 借鉴记账

`SKILL.md` 的「入口 + 子技能按需读」与人工改动分离的做法，借鉴自 OpenFilm 的
`SKILL.md` / `overrides` 约定；内容字典、Cordis 插件与门禁仍完全由本仓自持。
