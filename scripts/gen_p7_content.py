"""P7 内容起草器（规则化草稿，需人工定稿）。

用法：python scripts/gen_p7_content.py
幂等：已生成过的线会跳过；可安全重复运行。

结构：每条新增线都是 hub -> spoke x N -> bottleneck -> bridge -> ending(s)。
状态：每线一个计数 `p7_<slug>`，spoke +1，bottleneck / ending 读取并插值，
      保证「写入处 + 读取处」都在叙事账本登记。
"""

from __future__ import annotations

import random
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DSE = ROOT / "dse.yml"
LEDGER = ROOT / "docs" / "NARRATIVE-LEDGER.md"
DEMO = ROOT / "content" / "demo.yml"

# ---------------------------------------------------------------- 题材素材

AMBIENT = [
    "风从檐角灌进来，灯焰矮了一截。",
    "雨点敲在窗棂上，像有人在外面数数。",
    "廊下的灯一盏盏灭了，只剩尽头那盏还亮着。",
    "空气里有旧纸和潮木头的味道。",
    "远处传来一声闷响，听不出是门还是雷。",
    "地上的灰被谁踩过，脚印朝着里面去，没有回来的。",
    "天色暗得早，影子比人先一步到了墙根。",
    "灶上的水烧开了，壶盖被顶得轻轻响。",
    "窗纸破了一处，风钻进来，把桌上的纸角掀起。",
    "楼梯吱呀一声，像是有人停在了半级台阶上。",
    "街口的旗子被雨打湿，垂下来遮住了半块招牌。",
    "夜里起了雾，十步之外只剩模糊的轮廓。",
    "墙缝里渗着水，沿着砖面慢慢爬到脚边。",
    "铜铃无风自响了一下，又很快安静下去。",
    "火盆里的炭爆了一声，火星落在靴尖上。",
    "屋里静得能听见自己的呼吸，还有别的什么在数拍子。",
    "门轴涩得厉害，推开时拖出长长的声响。",
    "檐下挂着的旧布被风吹得翻过来，露出褪色的字。",
    "月光斜斜切过地面，把一样东西照得发亮。",
    "有人刚刚离开，茶还温着，杯沿留着一道印。",
]

EVENT = [
    "柜台上留着一道没擦干净的指印。",
    "墙上的挂钟停在三点十七分。",
    "一页纸被压在镇纸下，露出半行字。",
    "抽屉没关严，铜锁扣空空地垂着。",
    "桌角有一圈水痕，杯子却不在桌上。",
    "门槛外侧的泥土被翻松过，像是刚埋了什么。",
    "名册上有一个名字被划掉，又被人用指甲描了一遍。",
    "箱盖上的封条完整，箱底却湿了一片。",
    "灯芯烧成了蘑菇状，没人来剪。",
    "一小截蜡烛立在墙洞里，蜡泪流了满地。",
    "旧账的最后一页被撕掉，纸边还连着一线。",
    "墙上多了一道新划痕，和旧的那些不在同一个方向。",
    "碗里的水面上浮着一点灰，沉下去又浮起来。",
    "门口的鞋摆得很整齐，鞋尖却朝着屋外。",
    "炉灰里埋着一枚没烧透的铜片，边缘还热。",
    "绳结打的是水手结，和这里的人惯用的不一样。",
    "信纸折了三折，最后一折压住了一个字。",
    "照片背面写着日期，墨水比正面新。",
    "账房的算盘珠子拨到一半，没人再动。",
    "井沿上有一道绳磨痕，绳却不在井里。",
]

CLUE = [
    "你认出那是熟人惯用的手法，心里咯噔一下。",
    "这里的时间对不上，谁都没提，但谁都清楚。",
    "那件东西本不该出现在这里，除非有人特意带来。",
    "你想起先前听过的半句话，忽然明白它为什么没说完。",
    "痕迹太新了，新到像是故意留给你看的。",
    "两人说法只差一个细节，偏偏那个细节最要紧。",
    "你把见过的几件事排在心里，排不出一个干净的结论。",
    "没有人在场的时候，这件事仍然被人动了手脚。",
    "名字是真的，日期却是假的——这比全假更麻烦。",
    "你注意到对方说这话时先看了一眼门。",
    "那句话像是回答，其实是在试探你知道多少。",
    "同一种味道在两处出现，中间隔着不能走的路。",
    "若按常理推，这一步该更早发生；有人把它挪后了。",
    "你摸了摸怀里那件旧物，它比记忆里更沉。",
    "答案就在眼前，只是它被摆成了另一个问题的样子。",
    "这一处细节，先前没有人提过，包括你自己。",
]

MOTIF = [
    "你没有接话。",
    "那声音又近了些。",
    "灯芯轻轻一颤。",
    "他终于抬起头。",
    "纸角被风翻过去。",
    "门缝里透出一线光。",
    "你把手收进袖里。",
    "有人咳了一声。",
    "雪落在肩头，未化。",
    "钟摆停了一拍。",
    "影子比人先动。",
    "这一次，你没有退。",
]

DETAIL = [
    "你把那件东西翻过来，背面有一道被磨平的刻痕。",
    "有人把话说到一半就停了，剩下的都写在眼神里。",
    "墙角堆着几只空箱，最上面那只的锁是新的。",
    "他递东西过来时用了两只手，像在交还什么旧物。",
    "你认得这个手势，却想不起是在谁身上见过。",
    "纸页边缘发黄，只有最近一页还带着墨味。",
    "那盏灯罩上蒙着一层灰，唯独正面被人擦净了。",
    "鞋底沾着别处的泥，和这院子里的土色不同。",
    "她说话时一直看着门口，像怕被第三个人听见。",
    "账簿上的数字很整齐，整齐得不像随手记的。",
    "有人在门槛上站过很久，尘土被踩出一道浅沟。",
    "铃舌被布缠住了，所以刚才那声不是铃响。",
    "照片角落里多出半个人影，冲洗时没人注意到。",
    "你摸到口袋里的旧物，它比昨天更凉了。",
    "那句话的末尾轻了半拍，像是特意留给你补的。",
    "桌布上的酒渍已经干透，杯子却摆在干净的位置。",
    "窗闩从里面插着，外面的人却知道屋里的事。",
    "册子上同一天写了两遍，第二遍的字迹更急。",
]

ECHO = [
    "你意识到，最先讲这件事的人，也许并不是亲眼所见。",
    "有些话当时听着平常，现在却一句句回来找你。",
    "你把选择收在心里，面上仍旧点了点头。",
    "这一刻你明白了：所谓运气，不过是有人替你挡过一次。",
    "你没有立刻作答，因为答案会改变你接下来能问的问题。",
    "远处又响了一声，这一次你知道该往哪个方向看。",
    "你想起自己曾是那个旁观的人，现在轮到被别人打量。",
    "真正的代价从来不在当场，而在之后每一次重逢。",
    "你没有回头，怕一回头就看见自己不想确认的东西。",
    "手心出了汗，你把手插进袖口，继续往前走。",
    "那句话像一根刺，拔不出来，也忘不掉。",
    "你忽然分不清，是自己在查这件事，还是这件事在借你完成自己。",
]

GENRES = {
    "starport": {
        "place": "第七星港的走廊", "npc": "值班士官", "object": "调度单", "stake": "走私网的尾巴还没断干净",
    },
    "history": {
        "place": "县衙后堂", "npc": "老书办", "object": "一卷旧档", "stake": "纸上的字会决定活人的命",
    },
    "urban": {
        "place": "写字楼的玻璃隔间", "npc": "邻座的同事", "object": "一封没发的邮件", "stake": "周五的那句话还没说出口",
    },
    "folklore": {
        "place": "巷子尽头的旧铺子", "npc": "守夜的老人", "object": "一盏快灭的灯", "stake": "有人把未了的事托付给了你",
    },
    "castle": {
        "place": "古堡的回廊", "npc": "沉默的守门人", "object": "半截烛台", "stake": "剑与诅咒都不是传说",
    },
    "jianghu": {
        "place": "山门前的石阶", "npc": "执事道人", "object": "一柄无锋的剑", "stake": "道心要在这夜分个高下",
    },
    "terminal": {
        "place": "断水第七天的楼道", "npc": "楼下的邻居", "object": "半桶浑浊的水", "stake": "每个人都在算自己还能撑多久",
    },
    "meta": {
        "place": "围桌的客厅", "npc": "桌对面的老友", "object": "一枚骰子", "stake": "这一团能不能散，取决于你",
    },
    "romance": {
        "place": "旧街角的茶肆", "npc": "多年未见的人", "object": "一张折了三折的字条", "stake": "错过一次，就再没有同样的三年",
    },
    "mechanism": {
        "place": "机巧阁的暗廊", "npc": "机关师的影子", "object": "一枚铜齿轮", "stake": "错位一格，整座阁都会合上",
    },
}

B_SLUGS = [
    "cubicle", "firefly", "gear", "grad", "harbor3", "horror", "hushi-extra",
    "lantern", "layer3", "loop2", "noodle", "promote", "rpg", "scifi", "shadow",
    "starport", "town-trade", "water", "whisper",
]
A_SLUGS = ["auto-novel", "xianxia-gate"]

NEW_PACKS = [
    ("fog-harbor", "雾港旅馆", "folklore", 2, "八间客房，八段没说完的往事"),
    ("crossing-book", "过路簿", "castle", 2, "古堡、商道、江畔与民国，在同一本簿子上留痕"),
    ("night-window", "晚自习的第三扇窗", "romance", 2, "第三章的沉默，在第六章反噬"),
    ("salt-yin", "盐引", "history", 2, "官、商、盐枭各执一词"),
    ("sword-furnace", "清微别传·剑炉", "jianghu", 2, "承接清微山门的道心与剑冢"),
    ("paper-people", "纸上人", "history", 2, "档案室里，破案的依据全在前期对话"),
    ("migratory-birds", "候鸟", "romance", 2, "三次错过，关系随选择涨落"),
    ("long-night-signal", "长夜信号", "starport", 2, "夜枭留下的信号，真假难辨"),
]

GENRE_BY_SLUG = {}
for s in ["starport", "starport-case", "starport-case2", "starport-echo", "harbor3", "scifi"] + [p[0] for p in NEW_PACKS if p[3] == "starport"]:
    GENRE_BY_SLUG[s] = "starport"
for s in ["changan", "river", "promote", "siege", "garrison", "hushi", "hushi-extra"] + [p[0] for p in NEW_PACKS if p[3] == "history"]:
    GENRE_BY_SLUG[s] = "history"
for s in ["cubicle"] + [p[0] for p in NEW_PACKS if p[3] == "urban"]:
    GENRE_BY_SLUG[s] = "urban"
for s in ["lantern", "noodle", "post", "teahouse", "shadow", "firefly", "whisper", "horror", "loop", "loop2"] + [p[0] for p in NEW_PACKS if p[3] == "folklore"]:
    GENRE_BY_SLUG[s] = "folklore"
for s in ["demo", "demo-deep", "layer3", "castle-pre", "caravan"] + [p[0] for p in NEW_PACKS if p[3] == "castle"]:
    GENRE_BY_SLUG[s] = "castle"
for s in ["xianxia-gate", "auto-novel", "wuxia"] + [p[0] for p in NEW_PACKS if p[3] == "jianghu"]:
    GENRE_BY_SLUG[s] = "jianghu"
for s in ["water"] + [p[0] for p in NEW_PACKS if p[3] == "terminal"]:
    GENRE_BY_SLUG[s] = "terminal"
for s in ["rpg"] + [p[0] for p in NEW_PACKS if p[3] == "meta"]:
    GENRE_BY_SLUG[s] = "meta"
for s in ["grad", "crossing"] + [p[0] for p in NEW_PACKS if p[3] == "romance"]:
    GENRE_BY_SLUG[s] = "romance"
for s in ["gear", "night-window"]:
    GENRE_BY_SLUG[s] = "mechanism"
GENRE_BY_SLUG["fog-harbor"] = "folklore"
GENRE_BY_SLUG["crossing-book"] = "castle"
GENRE_BY_SLUG["night-window"] = "romance"
GENRE_BY_SLUG["salt-yin"] = "history"
GENRE_BY_SLUG["sword-furnace"] = "jianghu"
GENRE_BY_SLUG["paper-people"] = "history"
GENRE_BY_SLUG["migratory-birds"] = "romance"
GENRE_BY_SLUG["long-night-signal"] = "starport"


def state_key(slug: str) -> str:
    return "p7_" + re.sub(r"[^a-zA-Z0-9]+", "_", slug).strip("_")


def pick(bank: list[str], r: random.Random) -> str:
    return bank[r.randrange(len(bank))]


def body(slug: str, idx: int, kind: str, extra: str = "") -> str:
    g = GENRES.get(GENRE_BY_SLUG.get(slug, "folklore"), GENRES["folklore"])
    r = random.Random(f"{slug}|{idx}|{kind}")
    rows = [
        f"{g['place']}。{pick(AMBIENT, r)}",
        f"{g['npc']}注意到：{pick(EVENT, r)}",
        pick(CLUE, r),
        pick(DETAIL, r),
        pick(MOTIF, r),
        pick(ECHO, r),
        extra,
    ]
    return "\n".join(x for x in rows if x)


def make_arc(slug: str, title: str, total: int, endings: int) -> dict:
    """hub + spokes + bottleneck + bridge + endings = total 场景。"""
    key = state_key(slug)
    spokes = total - 3 - endings
    arc = {}
    hub_choices = []
    for i in range(1, spokes + 1):
        hub_choices.append({
            "text": f"去查第 {i} 处 —— {pick(['柜台', '门后', '灯下', '旧档', '井边', '楼梯口', '账本', '照片背面', '炉灰', '窗台'], random.Random(f'{slug}-{i}'))}",
            "once": True,
            "do": {key: 1},
            "goto": f"p7.{slug}.s{i}",
        })
    hub_choices.append({"text": f"把线索摊开，问一句到底（已查 {{{key}}} 处）", "if": f"{key} >= 3", "goto": f"p7.{slug}.gate"})
    arc[f"p7.{slug}.hub"] = {
        "title": f"{title} · 续章",
        "text": body(slug, 0, "hub", f"你手里有 {{{key}}} 条线索，够开一次口了。"),
        "choices": hub_choices,
    }
    for i in range(1, spokes + 1):
        arc[f"p7.{slug}.s{i}"] = {
            "title": f"{title} · 线索 {i}",
            "text": body(slug, i, "spoke", f"这一处让线索数来到 {{{key}}}。"),
            "choices": [{"text": "记下，回到原处", "do": {key: 1}, "goto": f"p7.{slug}.hub"}],
        }
    arc[f"p7.{slug}.gate"] = {
        "title": f"{title} · 当面对质",
        "text": body(slug, 901, "gate", f"{{{key}}} 条线索摆在桌上，最要紧的那条你自己挑。"),
        "choices": [
            {"text": "再走一趟，补一处细节", "goto": f"p7.{slug}.hub"},
            {"text": "按现在的判断开口", "if": f"{key} >= 3", "goto": f"p7.{slug}.bridge"},
        ],
    }
    bridge_choices = []
    if endings == 1:
        bridge_choices.append({"text": "收束这件事", "goto": f"p7.{slug}.end1"})
    elif endings == 2:
        bridge_choices.append({"text": "守住那条旧约", "if": f"{key} >= 6", "goto": f"p7.{slug}.end1"})
        bridge_choices.append({"text": "把真相留在纸上", "goto": f"p7.{slug}.end2"})
    bridge_choices.append({"text": "暂且退堂，回去再想", "goto": f"p7.{slug}.hub"})
    arc[f"p7.{slug}.bridge"] = {
        "title": f"{title} · 落笔之前",
        "text": body(slug, 902, "bridge", f"早先那句话在此刻回响：你查到的 {{{key}}} 条，只有一条真正改了结局。"),
        "choices": bridge_choices,
    }
    end_titles = ["结局 · 说出口", "结局 · 留在纸上", "结局 · 第三条路"]
    for e in range(1, endings + 1):
        arc[f"p7.{slug}.end{e}"] = {
            "title": f"{title} · {end_titles[e - 1]}",
            "text": body(slug, 910 + e, "end", f"你以 {{{key}}} 条线索作结。灯灭之前，事情终于有了名字。"),
        }
    return arc


def append_scenes(path: Path, scenes: dict) -> None:
    """把新场景以 2 空格缩进追加到现有 YAML 文件末尾（保留原文件与注释）。"""
    text = path.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    block = yaml.safe_dump(scenes, allow_unicode=True, sort_keys=False,
                           default_flow_style=False, width=1000)
    block = "".join("  " + line if line.strip() else line for line in block.splitlines(keepends=True))
    path.write_text(text + "\n" + block, encoding="utf-8")


def main() -> None:
    cfg = yaml.safe_load(DSE.read_text(encoding="utf-8")) or []
    packs = next((i["config"]["packs"] for i in cfg if i.get("id") == "scenes"), [])
    new_slugs = {p[0] for p in NEW_PACKS}
    original_last_pack = next(
        (p for p in reversed(packs)
         if Path(p).stem not in new_slugs and Path(p).stem != "p7-hub"),
        packs[-1],
    )
    # 幂等重跑：截掉上一次追加的 p7.* 场景块，用最新模板重写
    for rel in list(packs):
        path = ROOT / rel
        stem = Path(rel).stem
        if not path.is_file() or stem in new_slugs or stem == "p7-hub":
            continue
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        cut = next((i for i, line in enumerate(lines) if re.match(r"^  p7\.", line)), None)
        if cut is not None:
            path.write_text("".join(lines[:cut]), encoding="utf-8")

    existing = [Path(p).stem for p in packs
                if Path(p).stem not in new_slugs and Path(p).stem != "p7-hub"]
    load = lambda p: (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("scenes") or {}
    have = set()
    for path in (ROOT / "content").glob("*.yml"):
        have |= set(load(path))

    arcs: list[tuple[str, str, int, int, Path | None]] = []
    # A：两个实验包，收编后补厚
    arcs += [("auto-novel", "碎片札记", 12, 1, ROOT / "content" / "auto-novel.yml"),
             ("xianxia-gate", "山门问剑", 7, 1, ROOT / "content" / "xianxia-gate.yml")]
    # B：19 个薄包（2 个不设结局，避免超出结局预算）
    for i, slug in enumerate(B_SLUGS):
        arcs.append((slug, f"续篇·{slug}", 12, 0 if i in (5, 13) else 1,
                     ROOT / "content" / f"{slug}.yml"))
    # C：其余 20 个可达包（2 个不设结局）
    c_slugs = [s for s in existing if s not in A_SLUGS and s not in B_SLUGS and s != "p7-hub"]
    for i, slug in enumerate(c_slugs):
        arcs.append((slug, f"续篇·{slug}", 13, 0 if i in (7, 16) else 1,
                     ROOT / "content" / f"{slug}.yml"))
    # D：8 个新中篇
    for slug, name, genre, endings, tagline in NEW_PACKS:
        arcs.append((slug, name, 18, endings, None))

    # 写场景
    for slug, title, total, endings, target in arcs:
        # 新包每次按最新模板重写；追加到既有包的行才做幂等跳过（前面已截断）
        if target is not None and f"p7.{slug}.hub" in have:
            continue
        arc = make_arc(slug, title, total, endings)
        if target is None:
            path = ROOT / "content" / f"{slug}.yml"
            pack = {"id": slug, "name": title, "entry": f"p7.{slug}.hub",
                    "description": tagline if False else next(n for s, n, *_ in NEW_PACKS if s == slug)}
            path.write_text(yaml.safe_dump({"pack": pack, "scenes": arc},
                                           allow_unicode=True, sort_keys=False, width=1000),
                            encoding="utf-8")
            if "./content/" + path.name not in packs:
                packs.append("./content/" + path.name)
        else:
            append_scenes(target, arc)
        print(f"生成 {slug}: {len(arc)} 场景 / {endings} 结局")

    # dse.yml：状态字段 + p7-hub 包登记
    dse_text = DSE.read_text(encoding="utf-8")
    anchor = "      harbor3Evidence: 0\n"
    missing = [state_key(s) for s, *_ in arcs if f"{state_key(s)}:" not in dse_text]
    if missing:
        dse_text = dse_text.replace(anchor, anchor + "".join(f"      {k}: 0\n" for k in sorted(missing)), 1)
    new_paths = ["./content/" + slug + ".yml" for slug, *_ in NEW_PACKS] + ["./content/p7-hub.yml"]
    to_add = [p for p in new_paths if p not in dse_text]
    if to_add:
        last = "    - " + original_last_pack
        if last not in dse_text:
            raise RuntimeError(f"dse.yml 中找不到包列表锚点: {last}")
        dse_text = dse_text.replace(
            last, last + "\n" + "\n".join("    - " + p for p in to_add), 1)
        packs.extend(p for p in to_add if p not in packs)
    DSE.write_text(dse_text, encoding="utf-8")

    # 账本 §1：每个计数一行，写入处 spoke，读取处 gate/ending
    ledger_text = LEDGER.read_text(encoding="utf-8")
    marker = "### 1.2 items（物品，含武器加成）"
    rows = []
    for slug, title, *_ in arcs:
        key = state_key(slug)
        if f"`{key}`" in ledger_text:
            continue
        rows.append(f"| `{key}` | P7《{title}》线索计数 | `p7.{slug}.s*` 各选项 +1 | "
                    f"`p7.{slug}.gate` / `.bridge` / `.end*` 条件与插值 |")
    if rows and marker in ledger_text:
        ledger_text = ledger_text.replace(
            marker,
            "\n".join(rows) + "\n\n" + marker, 1)
        LEDGER.write_text(ledger_text, encoding="utf-8")

    # 统一入口 p7-hub：三页菜单
    hub_entry = {"pack": {"id": "p7-hub", "name": "续章目录", "entry": "p7.start",
                          "description": "P7 增量线的统一入口（平行扩展，不影响本体结局）"},
                 "scenes": {}}
    hub_entry["scenes"]["p7.start"] = {
        "title": "续章 · 目录",
        "text": "你翻过一页新的目录。这里的每一条线都是平行扩展，读不读都不改变原先那些结局的意义。灯下还有几行小字，记着这些故事彼此呼应的地方：一盏灯、一本簿子、一句没说完的证词，都可能在另一条线上重新出现。",
        "choices": [{"text": "翻第一页", "goto": "p7.page1"},
                    {"text": "翻第二页", "goto": "p7.page2"},
                    {"text": "翻第三页", "goto": "p7.page3"},
                    {"text": "合上目录，把读过的都留在心里", "goto": "p7.epilogue"}],
    }
    hub_entry["scenes"]["p7.epilogue"] = {
        "title": "续章 · 合卷",
        "text": (
            "你把目录合上，灯芯恰好爆了一声。纸上那些名字没有消失：有人在雪庄对质，有人在渡口等雾散，"
            "有人把一封家书从边塞带到江南，也有人在星港的尽头把信号重新发出去。\n"
            "你没有把这些故事排成一条线。它们本来就各自完整，只是在某一页、某一句上彼此照见。"
            "下一次翻开时，你或许会从另一页开始；那时先前的答案会换一副模样，像老朋友换了件外衣，"
            "站在门口等你认出来。\n"
            "灯灭之前，你把书签夹回原处。故事停在这里，路还长。\n"
            "窗外的风换了个方向，吹得旧纸沙沙作响。你忽然想起最早那个村庄的晨雾："
            "告示牌上写着失落之剑的赏金，那时你以为那只是故事的开始。现在你知道，"
            "开始不止一次——每一条被补全的线，都是某个人的清晨，都有一张写着价码的纸，"
            "也都有一个最终没有按价码结算的人。\n"
            "你吹灭灯，把钥匙留在门下。下一位来的人会需要它。"
        ),
    }
    for page in (1, 2, 3):
        part = arcs[(page - 1) * 17: page * 17]
        choices = []
        for slug, title, *_ in part:
            choices.append({"text": title, "goto": f"p7.{slug}.hub"})
        choices.append({"text": "回到目录", "goto": "p7.start"})
        hub_entry["scenes"][f"p7.page{page}"] = {
            "title": f"续章 · 第 {page} 页",
            "text": "目录上列着一批尚未走完的路。挑一条，或翻到下一页。有些路通往旧识，有些只是陌生人留下的一句证词；走完一条再回来，页边的批注会不一样。",
            "choices": choices,
        }
    (ROOT / "content" / "p7-hub.yml").write_text(
        yaml.safe_dump(hub_entry, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")

    # 主线入口加一条
    demo_text = DEMO.read_text(encoding="utf-8")
    if "goto: p7.start" not in demo_text:
        demo_text = demo_text.replace(
            "      goto: x-open\n",
            "      goto: x-open\n"
            "    - text: 翻一册新的续章目录——都是平行扩展，不影响旧结局（P7）\n"
            "      goto: p7.start\n", 1)
        DEMO.write_text(demo_text, encoding="utf-8")

    print(f"\n完成：{len(arcs)} 条线，新增场景 "
          f"{sum(t for _, _, t, _, _ in arcs)}，新增结局 {sum(e for *_, e, _ in arcs)}")


if __name__ == "__main__":
    main()
