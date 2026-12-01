#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成中文冥想引导语音（一句一个文件）+ 前端用的 cues.js 时间轴清单。"""
import asyncio
import json
import os
import re
import sys

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOICE_DIR = os.path.join(ROOT, "audio", "out", "voice")
ASSETS = os.path.join(ROOT, "app", "assets")

VOICE = "zh-CN-XiaoxiaoNeural"
RATE = "-22%"
PITCH = "-6Hz"
VOLUME = "-5%"

CUES = {
    "breath": [
        (0.000, "找个舒服的位置坐好。让坐垫稳稳地托住身体的重量。"),
        (0.045, "脊背自然直立，不用刻意挺。肩膀松下来，下巴微微收。"),
        (0.095, "双手轻轻放在腿上。如果愿意，可以慢慢闭上眼睛。"),
        (0.155, "先做三次长长的呼吸。吸气，慢慢呼出去。"),
        (0.215, "不用数，也不用刻意控制。只是感觉空气从鼻端进来，再离开。"),
        (0.300, "把注意力放到腹部。吸气时轻轻鼓起，呼气时慢慢落回。"),
        (0.390, "跟着这个节奏。吸气，二，三，四。呼气，二，三，四，五，六。"),
        (0.485, "念头来了，不用赶它。看见它，再回到这一口气。"),
        (0.575, "如果肩膀又紧了，就在下一次呼气里，让它松一点。"),
        (0.665, "现在什么都不用做。进来，出去。其余的先放一放。"),
        (0.755, "胸口、腹部、鼻端，哪里最清楚，就把注意力留在哪里。"),
        (0.845, "还有一小段。不用做得更好，只是继续在这里。"),
        (0.925, "慢慢把觉察扩到整个身体，也听见周围的声音。"),
        (0.972, "等一下磬声响起，再慢慢睁开眼睛。"),
    ],
    "body": [
        (0.000, "坐稳，先感觉坐垫托住身体的重量。"),
        (0.060, "把觉察带到头顶。感觉头皮、额头，让它们松下来。"),
        (0.140, "松开眼睛周围，松开下颌，牙齿不必咬紧。"),
        (0.230, "注意力来到脖子与肩膀。呼气时，让肩膀往下沉一点。"),
        (0.320, "感觉两只手臂，手心，还有每一根手指。"),
        (0.410, "把觉察放到胸口。感觉呼吸一起一落，不用改变它。"),
        (0.500, "来到腹部与后腰。这里常常藏着用力，允许它软下来。"),
        (0.590, "感觉臀部与坐垫接触的地方，把身体的重量交给地面。"),
        (0.680, "大腿，膝盖，小腿。只是知道它们在那里。"),
        (0.760, "脚踝，脚背，脚底。让觉察一直流到脚趾。"),
        (0.840, "现在感觉整个身体一起呼吸，像一片安静的水。"),
        (0.915, "慢慢带回房间里的声音，带回身体的重量。"),
        (0.972, "等一下磬声响起，再慢慢睁开眼睛。"),
    ],
    "loving": [
        (0.000, "坐稳，先允许自己就在这里，什么都不用完成。"),
        (0.060, "把一只手轻轻放在胸口，感觉掌心的温度。"),
        (0.140, "在心里慢慢对自己说：愿我安稳。"),
        (0.225, "愿我不被念头为难，愿我对自己多一点耐心。"),
        (0.310, "如果今天很累，就允许自己只是坐着，不用变好。"),
        (0.400, "想起一个让你觉得轻松的人，让他的样子浮出来。"),
        (0.490, "把这句话轻轻送给他：愿你安稳，愿你自在。"),
        (0.580, "再想起一个寻常的人，一个今天擦肩而过的人。"),
        (0.670, "也把同样的祝愿送给他。不必用力，只是想着。"),
        (0.760, "让这份祝愿散开一些，像水面慢慢扩开的圈。"),
        (0.845, "最后回到自己，回到这一口气。"),
        (0.915, "把这份温和留在身上，带回接下来的事里。"),
        (0.972, "等一下磬声响起，再慢慢睁开眼睛。"),
    ],
}

PREFIX = {"breath": "b", "body": "s", "loving": "l"}

COMPANIONS = [
    "不用着急，就这样坐着就好。",
    "感觉一下，身体正在慢慢变松。",
    "吸气的时候，知道自己正在吸气。",
    "呼气的时候，允许自己慢一点。",
    "走神了，没关系。回来就好。",
    "坐在垫子上的感觉，很踏实。",
    "让肩膀再沉一点点。",
    "听见周围的声音，也不用去分辨。",
    "这一刻，什么都不用做。",
    "呼吸一直在，不用去找它。",
    "把注意力放在胸口，感觉它起伏。",
    "念头来了又走，你不用跟着走。",
    "下巴放松，牙齿轻轻放开。",
    "感觉空气凉凉地进来，又暖暖地出去。",
    "不用坐得很直，舒服就好。",
    "这一次呼气，比上一次更长一点。",
    "安静下来，是慢慢发生的。",
    "如果眼睛闭着不舒服，可以睁开一点。",
    "你做得很好，继续就好。",
    "再待一会儿，这里很安静。",
]

DENSE_SLOTS = 24
COMP_OFFSET = {"breath": 0, "body": 7, "loving": 14}


def make_dense(mode, original):
    slots = [i / float(DENSE_SLOTS) for i in range(DENSE_SLOTS)]
    used = set()
    assigned = {}
    for i, item in enumerate(original):
        p = item[0]
        best = min((j for j in range(DENSE_SLOTS) if j not in used),
                   key=lambda j: abs(slots[j] - p))
        used.add(best)
        assigned[best] = (item[1], "%s%02d.mp3" % (PREFIX[mode], i))
    offset = COMP_OFFSET[mode]
    rows = []
    k = 0
    for j in range(DENSE_SLOTS):
        if j in assigned:
            text, fn = assigned[j]
        else:
            ci = (offset + k) % len(COMPANIONS)
            text = COMPANIONS[ci]
            fn = "c%02d.mp3" % ci
            k += 1
        rows.append({"p": round(slots[j], 4), "s": fn, "t": text})
    return rows

# 情境音：真实录音（Mixkit Free License），文件名 -> 中文名
SOUNDS = [
    {"id": "rain", "name": "雨夜", "desc": "屋外的长雨，最稳妥的底色", "file": "bg/rain.mp3"},
    {"id": "softrain", "name": "窗前轻雨", "desc": "细而轻，适合清晨", "file": "bg/softrain.mp3"},
    {"id": "forest", "name": "林间晨鸟", "desc": "远处鸟鸣与树叶", "file": "bg/forest.mp3"},
    {"id": "stream", "name": "溪畔流水", "desc": "水声与偶尔的鸟", "file": "bg/stream.mp3"},
    {"id": "sea", "name": "海边潮声", "desc": "一进一退，天然的呼吸节奏", "file": "bg/sea.mp3"},
    {"id": "night", "name": "夏夜虫鸣", "desc": "安静的夜里，草丛的声音", "file": "bg/night.mp3"},
]


async def one(text, path, sem):
    async with sem:
        for attempt in range(3):
            try:
                com = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH, volume=VOLUME)
                await com.save(path)
                if os.path.getsize(path) > 2000:
                    return True
            except Exception as e:
                if attempt == 2:
                    print("FAIL", os.path.basename(path), e, file=sys.stderr)
            await asyncio.sleep(1.2 * (attempt + 1))
        return False


async def main():
    os.makedirs(VOICE_DIR, exist_ok=True)
    jobs, manifest, dense = [], {}, {}
    for mode, items in CUES.items():
        rows = []
        for i, (p, text) in enumerate(items):
            fn = "%s%02d.mp3" % (PREFIX[mode], i)
            jobs.append((text, os.path.join(VOICE_DIR, fn)))
            rows.append({"p": p, "s": fn, "t": text})
        manifest[mode] = rows
        dense[mode + "Dense"] = make_dense(mode, items)
    for i, text in enumerate(COMPANIONS):
        jobs.append((text, os.path.join(VOICE_DIR, "c%02d.mp3" % i)))
    sem = asyncio.Semaphore(5)
    results = await asyncio.gather(*[one(t, p, sem) for t, p in jobs])
    ok = sum(1 for r in results if r)
    print("语音生成: %d/%d 成功" % (ok, len(jobs)))

    js = [
        "/* 由 tools/make_voice.py 生成，勿手改 */",
        "window.JZ_VERSION = '1.2.0';",
        "window.JZ_SOUNDS = " + json.dumps(SOUNDS, ensure_ascii=False) + ";",
        "window.JZ_CUES = " + json.dumps(manifest, ensure_ascii=False) + ";",
        "window.JZ_CUES_DENSE = " + json.dumps(dense, ensure_ascii=False) + ";",
        "window.JZ_BELL = 'audio/bell.mp3';",
        "",
    ]
    with open(os.path.join(ASSETS, "cues.js"), "w", encoding="utf-8") as f:
        f.write("\n".join(js))
    with open(os.path.join(ROOT, "audio", "out", "cues.json"), "w", encoding="utf-8") as f:
        json.dump({"sounds": SOUNDS, "cues": manifest, "dense": dense}, f, ensure_ascii=False, indent=2)
    print("cues.js 已写出，共 %d 句引导" % len(jobs))
    if ok != len(jobs):
        sys.exit(2)


if __name__ == "__main__":
    asyncio.run(main())
