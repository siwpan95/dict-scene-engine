"""内容规模统计 —— P7「内容翻倍」验收的唯一数字来源。

口径：
  - 场景 / 结局 / 可达性：直接复用 dse_core.graph.analyze，与 `dse check` 同源；
  - 字数：每个场景的 title + text + choices[].text + extraText[].text，
    去掉所有空白字符后计数（与规划文档一致）；
  - 可达字数：只统计从 engine.entry（默认 start）可达的场景。

用法：
  python scripts/stats_content.py
  python scripts/stats_content.py --json
  python scripts/stats_content.py --min-scenes 1174 --min-chars 228108
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from dse_core.graph import analyze
from dse_core.loader import load_pack_file, load_project

ROOT = Path(__file__).resolve().parent.parent
SPACE = re.compile(r"\s+")


def chars_of(scene: dict) -> int:
    """一个场景的正文字符数（去空白）。"""
    if not isinstance(scene, dict):
        return 0
    parts = [scene.get("title") or "", scene.get("text") or ""]
    parts += [c.get("text") or "" for c in (scene.get("choices") or []) if isinstance(c, dict)]
    parts += [e.get("text") or "" for e in (scene.get("extraText") or []) if isinstance(e, dict)]
    return len(SPACE.sub("", "".join(str(p) for p in parts)))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(ROOT), help="工程根目录（默认仓库根）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--min-scenes", type=int, default=0, help="可达场景数下限（用于验收）")
    ap.add_argument("--min-chars", type=int, default=0, help="可达字数下限（用于验收）")
    args = ap.parse_args()

    root = Path(args.root)
    project = load_project(root)
    report = analyze(project.dict, project.entry)
    reachable = set(report["reachable"])
    scenes = project.dict

    total_chars = sum(chars_of(s) for s in scenes.values())
    reach_chars = sum(chars_of(scenes[i]) for i in reachable)
    ending_ids = set(report["endings"])
    reach_endings = set(report["endingsReachable"])

    packs = []
    for rel in project.pack_files:
        meta, pack_scenes = load_pack_file(root / rel)
        ids = [i for i in pack_scenes if i in scenes]
        rids = [i for i in ids if i in reachable]
        packs.append({
            "file": Path(rel).name,
            "id": meta.get("id") or Path(rel).stem,
            "scenes": len(ids),
            "reachable": len(rids),
            "chars": sum(chars_of(scenes[i]) for i in ids),
            "reachableChars": sum(chars_of(scenes[i]) for i in rids),
        })
    packs.sort(key=lambda p: -p["reachable"])

    summary = {
        "entry": project.entry,
        "packs": len(project.pack_files),
        "reachablePacks": sum(1 for p in packs if p["reachable"]),
        "scenes": report["scenes"],
        "reachableScenes": report["reachableCount"],
        "unreachableScenes": len(report["unreachable"]),
        "unreachableIds": sorted(report["unreachable"]),
        "endings": len(ending_ids),
        "reachableEndings": len(reach_endings),
        "dangling": len(report["dangling"]),
        "chars": total_chars,
        "reachableChars": reach_chars,
        "avgCharsPerScene": round(reach_chars / report["reachableCount"], 1) if report["reachableCount"] else 0,
        "scenesPerEnding": round(report["reachableCount"] / len(reach_endings), 2) if reach_endings else 0,
    }

    if args.json:
        print(json.dumps({"summary": summary, "packs": packs}, ensure_ascii=False, indent=2))
    else:
        print("== 内容规模（可达口径）==")
        for key in ("packs", "reachablePacks", "scenes", "reachableScenes", "unreachableScenes",
                    "endings", "reachableEndings", "dangling", "chars", "reachableChars",
                    "avgCharsPerScene", "scenesPerEnding"):
            print(f"{key:20} {summary[key]}")
        if summary["unreachableIds"]:
            print("不可达场景: " + ", ".join(summary["unreachableIds"][:30]))
        print("\n== 各包（按可达场景数排序）==")
        print(f"{'包':<26}{'场景':>6}{'可达':>6}{'字数':>9}{'可达字数':>11}")
        for p in packs:
            print(f"{p['file']:<26}{p['scenes']:>6}{p['reachable']:>6}{p['chars']:>9}{p['reachableChars']:>11}")

    ok = (summary["reachableScenes"] >= args.min_scenes
          and summary["reachableChars"] >= args.min_chars
          and summary["unreachableScenes"] == 0
          and summary["dangling"] == 0)
    if args.min_scenes or args.min_chars:
        print(f"\n验收({'通过' if ok else '未通过'}): "
              f"场景 {summary['reachableScenes']}/{args.min_scenes} · "
              f"字数 {summary['reachableChars']}/{args.min_chars} · "
              f"不可达 {summary['unreachableScenes']} · 悬空 {summary['dangling']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
