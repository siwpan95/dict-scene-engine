"""dse 的 AI 生成接口（第三方插件，2026-12-07）。

用户点拨：没有插件就自己造；要的不是插件形态，是**能调 LLM 的接口**。

**为什么是命令式而不是 mode 式**：
dse-core 的 `scene.schema.json` 随包发布且只读，`mode` 只允许
`normal/battle/trade/diary/dialogue`，自定义字段也会被 `additionalProperties: false` 拒。
改第三方包的 schema 不可接受，所以接口做成**命令**：
在任何 `mode: normal` 场景下输入

    ai <提示词>      → 调 OpenAI 兼容端点生成，输出并存入 state['ai.last']
    ai               → 用上一条提示重生成（等同 reroll）
    reroll / 重写    → 同上

这样：
- 不碰 schema、不改引擎、不依赖 mode；
- 脚本模式可批量喂提示（`--input "ai 写一段雾景,ai 写一段雨夜,quit"`），
  天然适合产数据；
- 结果落 `{ai.last}`，后续场景可插值读取。

加载方式（模块不在安装包里，靠 PYTHONPATH）：
    PYTHONPATH=<dict-scene-engine> dse play --root .
dse.yml 声明：`- id: plugins.ai_gen.AiGenService`
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request

from dse_core.runtime import Service


class AiGenService(Service):
    """AI 生成服务（ctx.ai，第三方插件，命令式接口）。"""

    name = "ai"
    inject = ("state", "io")

    def setup(self) -> None:
        self.endpoint = str(self.config.get("endpoint") or "http://127.0.0.1:8010/v1").rstrip("/")
        self.model = str(self.config.get("model") or "hf-local-4b")
        self.timeout = float(self.config.get("timeout") or 90)
        self.system = str(self.config.get("system")
                          or "你是中文互动小说的叙述者，写 2-4 句，不加解释、不列选项。")
        self.last_prompt = ""
        self.on("engine/command", self._on_command)
        self.ctx.info("ai", f"接口就绪（endpoint={self.endpoint} model={self.model}）")

    # ------------------------------------------------------------ 命令

    def _on_command(self, line, choices):
        text = (line or "").strip()
        if not text:
            return None
        low = text.lower()
        if low.startswith("ai") and (len(text) == 2 or text[2].isspace()):
            prompt = text[2:].strip() or self.last_prompt
            if not prompt:
                self.ctx.io.print("  用法: ai <提示词>")
                return {"type": "noop"}
            self.generate(prompt)
            return {"type": "noop"}
        if low in ("reroll", "r", "重写"):
            if not self.last_prompt:
                self.ctx.io.print("  还没有可重写的提示，先用 ai <提示词>。")
                return {"type": "noop"}
            self.generate(self.last_prompt)
            return {"type": "noop"}
        return None

    # ------------------------------------------------------------ 生成

    def _interpolate(self, text: str) -> str:
        state = self.ctx.state

        def repl(match):
            path = match.group(1).strip()
            try:
                value = state.get(path)
            except Exception:
                return match.group(0)
            return str(value) if value is not None else match.group(0)

        return re.sub(r"\{([A-Za-z0-9_.]+)\}", repl, text)

    def _call(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": self.system},
                         {"role": "user", "content": prompt}],
            "temperature": float(self.config.get("temperature") or 0.9),
            "max_tokens": int(self.config.get("max_tokens") or 200),
            "stream": False,
        }
        req = urllib.request.Request(
            f"{self.endpoint}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return (data["choices"][0]["message"]["content"] or "").strip()
        except (urllib.error.URLError, KeyError, IndexError, ValueError) as exc:
            self.ctx.info("ai", f"调用失败：{type(exc).__name__} {exc}")
            return ""

    def generate(self, prompt: str) -> None:
        self.last_prompt = prompt
        resolved = self._interpolate(prompt)
        text = self._call(resolved)
        if not text:
            self.ctx.io.print("  （AI 端点无响应；检查 dse.yml 的 ai.endpoint 与服务是否在跑）")
            return
        self.ctx.state.set("ai.last", text)
        self.ctx.io.print("")
        for row in text.splitlines():
            if row.strip():
                self.ctx.io.print(f"  {row.strip()}")
        self.ctx.io.print("")
