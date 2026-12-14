# -*- coding: utf-8 -*-
"""
简易记账小程序 · 完整版 v5
功能：一句话记账 / 二级分类 / 支付渠道 / 月度预算 / 营养目标 / 三餐建议(可开关) / 运动数据 / 图表
运行：python 记账小程序_完整版.py
依赖：pip install matplotlib
"""

import os
import re
import json
import calendar
import platform
import subprocess
from datetime import datetime, timedelta
from collections import defaultdict

# ------------------------- 配置读写 -------------------------
DATA_DIR = "data"
def _ensure_dir():
    os.makedirs(DATA_DIR, exist_ok=True)

def load_json(name, default):
    _ensure_dir()
    path = os.path.join(DATA_DIR, name)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default

def save_json(name, data):
    _ensure_dir()
    path = os.path.join(DATA_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ------------------------- 关键词表 -------------------------
DEFAULT_CATEGORIES = {
    "餐饮": ["早餐", "午餐", "晚餐", "夜宵", "水果零食", "买菜食材", "饮品"],
    "交通": ["公交地铁", "打车网约车", "加油充电", "停车", "共享单车"],
    "购物": ["服饰鞋包", "日用百货", "数码电子", "美妆护肤"],
    "居住": ["房租", "水费电费", "燃气费", "物业费", "宽带"],
    "娱乐": ["电影", "游戏", "旅游", "运动健身"],
    "通讯": ["话费", "流量"],
    "人情": ["送礼请客", "红包"],
    "医疗": ["看病", "买药"],
    "学习": ["书籍", "课程"],
    "收入": ["工资", "奖金", "兼职", "理财收益", "其他收入"],
}

INCOME_WORDS = ["工资", "收入", "报销", "退款", "奖金", "红包收入", "理财", "兼职"]

# 分类关键词 -> 一级分类（部分二级可被覆盖，命中一级后由二级细分或默认）
KEYWORDS = {
    "早餐": "餐饮", "午饭": "餐饮", "晚餐": "餐饮", "午餐": "餐饮",
    "夜宵": "餐饮", "零食": "餐饮", "水果": "餐饮", "奶茶": "餐饮",
    "咖啡": "餐饮", "买菜": "餐饮", "外卖": "餐饮", "吃饭": "餐饮",
    "公交": "交通", "地铁": "交通", "打车": "交通", "滴滴": "交通",
    "加油": "交通", "停车": "交通", "单车": "交通",
    "衣服": "购物", "裤子": "购物", "鞋": "购物", "化妆品": "购物",
    "手机": "购物", "电脑": "购物",
    "房租": "居住", "电费": "居住", "水费": "居住", "燃气": "居住",
    "物业": "居住", "宽带": "居住",
    "电影": "娱乐", "游戏": "娱乐", "旅游": "娱乐", "健身": "娱乐",
    "话费": "通讯", "流量": "通讯",
    "送礼": "人情", "请客": "人情", "红包": "人情",
    "看病": "医疗", "买药": "医疗", "挂号": "医疗",
    "书": "学习", "课程": "学习", "学费": "学习",
    "工资": "收入", "奖金": "收入", "兼职": "收入", "理财": "收入",
}

DEFAULT_CHANNELS = ["微信", "支付宝", "银行卡", "现金", "信用卡"]

CHANNEL_WORDS = {
    "微信支付": "微信", "微信": "微信", "wechat": "微信", "wx": "微信", "零钱": "微信",
    "支付宝": "支付宝", "alipay": "支付宝", "蚂蚁": "支付宝", "花呗": "支付宝",
    "余额宝": "支付宝",
    "银行卡": "银行卡", "储蓄卡": "银行卡", "借记卡": "银行卡", "刷卡": "银行卡",
    "信用卡": "信用卡", "visa": "信用卡", "招行": "信用卡", "工行": "信用卡",
    "建行": "信用卡", "中行": "信用卡",
    "现金": "现金", "纸币": "现金", "硬币": "现金",
}

# ------------------------- 图表配置 -------------------------
PALETTE = ["#FF6BAA", "#12B5F0", "#4FC98A", "#F76B5A",
           "#F7A83B", "#9B8CFF", "#7FD8A0", "#FF9E6B",
           "#5BA8FF", "#E77BAE"]

def setup_cjk_font():
    candidates = {
        "Windows": ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"],
        "Darwin": ["/System/Library/Fonts/PingFang.ttc",
                   "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"],
        "Linux": ["/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                  "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"],
    }
    sysname = platform.system()
    paths = candidates.get(sysname, []) + candidates["Linux"] + candidates["Windows"]
    for p in paths:
        if os.path.exists(p):
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import matplotlib.font_manager as fm
            prop = fm.FontProperties(fname=p)
            matplotlib.rcParams["axes.unicode_minus"] = False
            return plt, prop
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt, None

# ------------------------- 营养 / 目标配置 -------------------------
ACTIVITY_TABLE = {
    "1": ("久坐不动", 1.2),
    "2": ("轻度活动", 1.375),
    "3": ("中度活动", 1.55),
    "4": ("高度活动", 1.725),
    "5": ("极高度活动", 1.9),
}
MEAL_RATIO = {"早餐": 0.3, "午餐": 0.4, "晚餐": 0.3}

# 食物库：每100克 [热量kcal, 蛋白g, 脂肪g, 碳水g]
FOOD_DB = {
    "米饭": [116, 2.6, 0.3, 25.9], "面条": [110, 3.4, 0.5, 22.0],
    "馒头": [223, 7.0, 1.1, 47.0], "面包": [280, 8.0, 4.0, 52.0],
    "鸡蛋": [144, 13.3, 8.8, 2.8], "鸡胸肉": [133, 31.0, 5.0, 0.0],
    "牛肉": [250, 20.0, 12.0, 0.0], "猪肉": [395, 13.0, 37.0, 0.0],
    "鱼肉": [110, 20.0, 3.0, 0.0], "虾": [93, 18.0, 1.0, 0.0],
    "豆腐": [80, 8.0, 3.5, 2.0], "牛奶": [54, 3.0, 3.2, 3.4],
    "酸奶": [72, 3.5, 3.0, 6.0], "燕麦": [380, 15.0, 6.7, 61.0],
    "青菜": [15, 1.5, 0.2, 2.7], "西兰花": [34, 4.1, 0.6, 4.3],
    "土豆": [77, 2.0, 0.1, 17.0], "红薯": [90, 1.6, 0.1, 20.0],
    "苹果": [52, 0.2, 0.1, 13.5], "香蕉": [93, 1.2, 0.3, 22.0],
    "牛油果": [171, 2.0, 15.0, 6.0], "坚果": [600, 20.0, 50.0, 20.0],
    "可乐": [43, 0.0, 0.0, 10.6], "奶茶": [60, 1.0, 2.5, 8.0],
    "油条": [388, 7.0, 20.0, 45.0], "猪肉包": [250, 10.0, 10.0, 30.0],
    "饺子": [240, 10.0, 9.0, 30.0], "沙拉": [40, 2.0, 1.5, 5.0],
}
# 常见份量估算（克）
PORTION = {
    "碗": 200, "个": 50, "杯": 250, "份": 150, "盘": 250,
    "根": 100, "片": 30, "盒": 250, "瓶": 500, "两": 100,
}

# ------------------------- 数据读写 -------------------------
def load_data():
    return load_json("records.json", [])
def save_data(records):
    save_json("records.json", records)
def load_categories():
    return load_json("categories.json", DEFAULT_CATEGORIES)
def load_channels():
    return load_json("channels.json", DEFAULT_CHANNELS)
def load_profile():
    default = {"gender": "", "age": 0, "height": 0, "weight": 0,
               "activity": 1.375, "goal": "维持", "meal_advice_on": True}
    return load_json("profile.json", default)
def save_profile(p):
    save_json("profile.json", p)
def load_budget():
    return load_json("budget.json", {"month": datetime.now().strftime("%Y-%m"), "amount": 0})
def save_budget(b):
    save_json("budget.json", b)
def load_exercise():
    return load_json("exercise.json", {})
def save_exercise(d):
    save_json("exercise.json", d)

# ------------------------- 分类 / 渠道选择 -------------------------
def choose_category(cats):
    mains = list(cats.keys())
    print("\n【一级分类】")
    for i, m in enumerate(mains):
        print(f"  {i+1}. {m}")
    mi = input("选择 > ").strip()
    if not mi.isdigit() or not (1 <= int(mi) <= len(mains)):
        return None, None
    main = mains[int(mi) - 1]
    subs = cats.get(main, [])
    if not subs:
        return main, main
    print(f"\n【{main} 二级分类】")
    for i, s in enumerate(subs):
        print(f"  {i+1}. {s}")
    print(f"  {len(subs)+1}. 其他")
    si = input("选择 > ").strip()
    if si.isdigit() and 1 <= int(si) <= len(subs):
        return main, subs[int(si) - 1]
    return main, "其他"

def choose_channel(channels, default="微信"):
    print("\n【支付渠道】")
    for i, c in enumerate(channels):
        mark = "（默认）" if c == default else ""
        print(f"  {i+1}. {c}{mark}")
    print(f"  {len(channels)+1}. 新增   0. 用默认（{default}）")
    c = input("选择 > ").strip()
    if c == "0" or not c:
        return default
    if c == str(len(channels) + 1):
        new_c = input("新渠道名称 > ").strip()
        if new_c and new_c not in channels:
            channels.append(new_c)
            save_json("channels.json", channels)
            print(f"已新增渠道：{new_c}")
            return new_c
        return default
    if c.isdigit() and 1 <= int(c) <= len(channels):
        return channels[int(c) - 1]
    return default

# ------------------------- 自动识别 -------------------------
def auto_classify(text):
    m = re.search(r'(\d+(?:\.\d{1,2})?)', text)
    if not m:
        return None
    amount = float(m.group(1))
    rest = text.replace(m.group(0), " ").strip()

    channel, ch_matched = None, None
    for kw in sorted(CHANNEL_WORDS, key=len, reverse=True):
        if kw in text:
            channel, ch_matched = CHANNEL_WORDS[kw], kw
            break
    if ch_matched:
        rest = rest.replace(ch_matched, " ").strip()

    rtype = "收入" if any(w in text for w in INCOME_WORDS) else "支出"

    category, matched = None, None
    for kw in sorted(KEYWORDS, key=len, reverse=True):
        if kw in text:
            category, matched = KEYWORDS[kw], kw
            break
    if category and category != "收入":
        category = f"{category}-默认"

    note = rest
    if matched:
        note = note.replace(matched, "").strip()
    return {"type": rtype, "category": category, "amount": amount,
            "note": note, "kw": matched, "channel": channel}

# ------------------------- 记账 -------------------------
def quick_add(records, cats, channels, default_channel="微信"):
    print("\n--- 快速记账（回车返回主菜单）---")
    print("示例：午饭20   微信奶茶15.5   支付宝电费120   工资8000")
    text = input("输入 > ").strip()
    if not text:
        return
    result = auto_classify(text)
    if not result:
        print("没识别到金额，请用「文字+数字」格式，如：午饭20")
        return
    channel = result["channel"] or default_channel
    if result["type"] == "收入" and (not result["category"] or not result["category"].startswith("收入")):
        result["category"] = "收入-其他"
    if not result["category"]:
        print("未能自动识别分类，转手动记账")
        add_record(records, cats, channels, preset_amount=result["amount"],
                   preset_note=text, preset_type=result["type"], preset_channel=channel)
        show_budget_reminder(records)
        return
    records.append({
        "id": len(records) + 1,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "type": result["type"],
        "category": result["category"],
        "channel": channel,
        "amount": round(result["amount"], 2),
        "note": result["note"],
    })
    save_data(records)
    print("已记录：" + f"{result['type']} {result['category']} {result['amount']:.2f} 元  渠道：{channel}")
    show_budget_reminder(records)

def add_record(records, cats, channels, preset_amount=None, preset_note="",
               preset_type=None, preset_channel=None):
    print("\n--- 手动记账 ---")
    if preset_type:
        rtype = preset_type
    else:
        t = input("类型：1 支出  2 收入 > ").strip()
        rtype = "支出" if t == "1" else "收入" if t == "2" else None
        if not rtype:
            print("输入无效，已取消")
            return
    if rtype == "支出":
        main, sub = choose_category(cats)
        if not main:
            return
        category = f"{main}-{sub}"
    else:
        category = "收入-其他"
    channel = preset_channel or choose_channel(channels)
    if preset_amount is not None:
        amount = preset_amount
    else:
        try:
            amount = float(input("金额（元）> ").strip())
            if amount <= 0:
                print("金额必须大于 0")
                return
        except ValueError:
            print("金额格式错误")
            return
    note = input(f"备注（回车默认「{preset_note}」）> ").strip() or preset_note
    date = input(f"日期（回车默认今天 {datetime.now():%Y-%m-%d}）> ").strip() or datetime.now().strftime("%Y-%m-%d")
    records.append({"id": len(records) + 1, "date": date, "type": rtype,
                    "category": category, "channel": channel,
                    "amount": round(amount, 2), "note": note})
    save_data(records)
    print("已记录：" + f"{date} {rtype} {category} {amount:.2f} 元  渠道：{channel}")
    show_budget_reminder(records)

def delete_record(records):
    show_records(records, limit=100)
    rid = input("输入要删除的记录ID（> ）> ").strip()
    if rid.isdigit():
        rid = int(rid)
        for i, r in enumerate(records):
            if r["id"] == rid:
                records.pop(i)
                for j, rr in enumerate(records):
                    rr["id"] = j + 1
                save_data(records)
                print("已删除")
                return
    print("未找到该ID")

# ------------------------- 查看与统计 -------------------------
def show_records(records, limit=15):
    if not records:
        print("还没有任何记录")
        return
    print(f"\n{'日期':<12}{'类型':<6}{'分类':<16}{'渠道':<8}{'金额':>10}  备注")
    print("-" * 70)
    for r in records[-limit:]:
        sign = "-" if r["type"] == "支出" else "+"
        ch = r.get("channel", "-")
        print(f"{r['date']:<12}{r['type']:<6}{r['category']:<16}{ch:<8}"
              f"{sign}{r['amount']:>9.2f}  {r.get('note','')}")

def summary(records):
    income = sum(r["amount"] for r in records if r["type"] == "收入")
    expense = sum(r["amount"] for r in records if r["type"] == "支出")
    print(f"\n总收支：收入 {income:.2f} 元   支出 {expense:.2f} 元   "
          f"结余 {income-expense:.2f} 元   共 {len(records)} 笔")

def category_stats(records, level=1):
    expenses = [r for r in records if r["type"] == "支出"]
    if not expenses:
        print("还没有支出记录")
        return
    stats = defaultdict(float)
    for r in expenses:
        parts = r["category"].split("-")
        key = parts[0] if level == 1 else (parts[1] if len(parts) > 1 else parts[0])
        stats[key] += r["amount"]
    total = sum(stats.values())
    print(f"\n分类统计（{'一级' if level==1 else '二级'}），共 {total:.2f} 元")
    for k, v in sorted(stats.items(), key=lambda x: x[1], reverse=True):
        bar = "*" * int(v / total * 20)
        print(f"{k:<12}{v:>9.2f}  {v/total:>6.1%}  {bar}")

def channel_stats(records):
    expenses = [r for r in records if r["type"] == "支出"]
    if not expenses:
        print("还没有支出记录")
        return
    stats = defaultdict(float)
    for r in expenses:
        stats[r.get("channel", "未指定")] += r["amount"]
    total = sum(stats.values())
    print(f"\n支付渠道支出统计（共 {total:.2f} 元）")
    for ch, amt in sorted(stats.items(), key=lambda x: x[1], reverse=True):
        bar = "*" * int(amt / total * 20)
        print(f"{ch:<10}{amt:>9.2f}  {amt/total:>6.1%}  {bar}")

def channel_category_stats(records):
    expenses = [r for r in records if r["type"] == "支出"]
    if not expenses:
        print("还没有支出记录")
        return
    stats = defaultdict(float)
    for r in expenses:
        stats[(r.get("channel", "未指定"), r["category"].split("-")[0])] += r["amount"]
    print("\n渠道 x 分类 交叉统计")
    print(f"{'渠道':<10}{'分类':<12}{'金额':>12}")
    print("-" * 34)
    for (ch, cat), amt in sorted(stats.items(), key=lambda x: x[1], reverse=True):
        print(f"{ch:<10}{cat:<12}{amt:>11.2f}")

def filter_records(records, start=None, end=None, kw=None):
    rows = []
    for r in records:
        if start and r["date"] < start:
            continue
        if end and r["date"] > end:
            continue
        if kw and kw not in r["category"] and kw not in (r.get("note") or ""):
            continue
        rows.append(r)
    return rows

def month_report(records):
    month = input(f"月份 YYYY-MM（默认{datetime.now():%Y-%m}）> ").strip() or datetime.now().strftime("%Y-%m")
    rows = [r for r in records if r["date"].startswith(month)]
    if not rows:
        print("该月无记录")
        return
    income = sum(r["amount"] for r in rows if r["type"] == "收入")
    expense = sum(r["amount"] for r in rows if r["type"] == "支出")
    print(f"\n{month}：收入 {income:.2f}   支出 {expense:.2f}   结余 {income-expense:.2f}")

def range_report(records, channels):
    print("\n--- 区间统计（直接回车表示不限）---")
    start = input("开始日期 YYYY-MM-DD > ").strip() or None
    end = input("结束日期 YYYY-MM-DD > ").strip() or None
    kw = input("分类或备注关键词 > ").strip() or None
    ch = input("支付渠道（回车不限）> ").strip() or None
    rows = filter_records(records, start, end, kw)
    if ch:
        rows = [r for r in rows if r.get("channel") == ch]
    if not rows:
        print("该条件下没有记录")
        return
    show_records(rows, limit=100)
    income = sum(r["amount"] for r in rows if r["type"] == "收入")
    expense = sum(r["amount"] for r in rows if r["type"] == "支出")
    print(f"\n共 {len(rows)} 笔   收入 {income:.2f}   支出 {expense:.2f}   结余 {income-expense:.2f}")

# ------------------------- 预算 -------------------------
def set_budget():
    budget = load_budget()
    cur = datetime.now().strftime("%Y-%m")
    print(f"\n--- 设置月度预算 ---\n当前月份：{cur}")
    if budget["month"] == cur and budget["amount"] > 0:
        print(f"当前预算：{budget['amount']:.2f} 元")
    try:
        amt = float(input("本月预算金额（元）> ").strip())
        if amt <= 0:
            print("金额必须大于0")
            return
    except ValueError:
        print("输入无效")
        return
    save_budget({"month": cur, "amount": amt})
    print(f"已设置 {cur} 月度预算：{amt:.2f} 元")

def check_budget(records):
    budget = load_budget()
    cur = datetime.now().strftime("%Y-%m")
    if budget["amount"] <= 0 or budget["month"] != cur:
        return None
    spent = sum(r["amount"] for r in records if r["type"] == "支出" and r["date"].startswith(cur))
    remaining = budget["amount"] - spent
    today = datetime.now().day
    _, last_day = calendar.monthrange(int(cur[:4]), int(cur[5:]))
    days_left = last_day - today + 1
    daily = remaining / days_left if days_left > 0 else remaining
    avg_daily = budget["amount"] / last_day
    return {"budget": budget["amount"], "spent": spent, "remaining": remaining,
            "days_left": days_left, "daily_limit": daily, "meal_limit": daily / 3,
            "is_warning": remaining < budget["amount"] * 0.3 or daily < avg_daily * 0.5,
            "is_over": remaining < 0}

def show_budget_reminder(records):
    info = check_budget(records)
    if not info:
        return
    cur = datetime.now().strftime("%Y-%m")
    print(f"\n--- {cur} 预算 ---")
    print(f"预算 {info['budget']:.2f} 元 | 已花 {info['spent']:.2f} | 剩余 {info['remaining']:.2f}")
    if info["is_over"]:
        print(f"已超支 {abs(info['remaining']):.2f} 元，本月需节省")
    elif info["is_warning"]:
        print(f"预算紧张！剩余 {info['days_left']} 天，每天最多 {info['daily_limit']:.2f} 元，每餐约 {info['meal_limit']:.2f} 元")
    else:
        print(f"预算健康，每天可花 {info['daily_limit']:.2f} 元")

# ------------------------- 身体档案与营养目标 -------------------------
def set_profile():
    p = load_profile()
    print("\n--- 设置身体档案（用于计算热量目标）---")
    if p["weight"] > 0:
        print(f"当前：{p['gender']} {p['age']}岁 {p['height']}cm {p['weight']}kg 目标:{p['goal']}")
    g = input("性别（男/女）> ").strip()
    if g not in ("男", "女"):
        print("请输入 男 或 女")
        return
    try:
        age = int(input("年龄 > ").strip())
        height = float(input("身高（cm）> ").strip())
        weight = float(input("体重（kg）> ").strip())
    except ValueError:
        print("请输入数字")
        return
    print("活动量：")
    for k, (name, v) in ACTIVITY_TABLE.items():
        print(f"  {k}. {name}（x{v}）")
    act = input("选择 1-5 > ").strip()
    if act not in ACTIVITY_TABLE:
        print("无效选项")
        return
    print("目标：1.减脂  2.增肌  3.维持")
    goal = input("选择 > ").strip()
    goal_map = {"1": "减脂", "2": "增肌", "3": "维持"}
    if goal not in goal_map:
        print("无效选项")
        return
    p.update({"gender": g, "age": age, "height": height, "weight": weight,
              "activity": ACTIVITY_TABLE[act][1], "goal": goal_map[goal]})
    save_profile(p)
    print("身体档案已保存")

def estimate_kcal_from_steps(steps, weight):
    distance_km = steps * 0.7 / 1000
    return distance_km * weight * 1.036

def calc_targets(p, date=None):
    if p["weight"] <= 0 or p["height"] <= 0 or p["age"] <= 0:
        return None
    base = 10 * p["weight"] + 6.25 * p["height"] - 5 * p["age"]
    bmr = base + 5 if p["gender"] == "男" else base - 161
    tdee = bmr * p["activity"]

    ex = load_exercise()
    today = date or datetime.now().strftime("%Y-%m-%d")
    rec = ex.get(today)
    extra, ex_src = 0, "无"
    if rec:
        if rec.get("active_kcal", 0) > 0:
            extra, ex_src = rec["active_kcal"], rec.get("source", "手环")
        elif rec.get("steps", 0) > 0:
            extra, ex_src = estimate_kcal_from_steps(rec["steps"], p["weight"]), "步数估算"

    dyn_tdee = tdee + extra
    if p["goal"] == "减脂":
        target = dyn_tdee - 400; pk = 1.8
    elif p["goal"] == "增肌":
        target = dyn_tdee + 250; pk = 1.8
    else:
        target = dyn_tdee; pk = 1.2
    floor = 1200 if p["gender"] == "女" else 1500
    target = max(target, bmr, floor)

    protein_g = p["weight"] * pk
    protein_kcal = protein_g * 4
    fat_kcal = target * 0.25
    carb_kcal = target - protein_kcal - fat_kcal
    return {"bmr": bmr, "tdee": tdee, "extra_kcal": extra, "dynamic_tdee": dyn_tdee,
            "ex_source": ex_src, "target_kcal": target, "protein_g": protein_g,
            "fat_g": fat_kcal / 9, "carb_g": carb_kcal / 4}

def show_targets():
    p = load_profile()
    t = calc_targets(p)
    if not t:
        print("尚未设置身体档案，请先在菜单设置")
        return
    print("\n==================== 每日营养目标（" + p["goal"] + "）====================")
    print(f"基础代谢 BMR：{t['bmr']:.0f} 千卡")
    print(f"静态消耗 TDEE：{t['tdee']:.0f} 千卡")
    if t["extra_kcal"] > 0:
        print(f"今日运动消耗：+{t['extra_kcal']:.0f} 千卡（{t['ex_source']}）")
    print(f"动态总消耗：{t['dynamic_tdee']:.0f} 千卡")
    print(f"每日摄入目标：{t['target_kcal']:.0f} 千卡")
    print(f"蛋白质 {t['protein_g']:.0f}g | 碳水 {t['carb_g']:.0f}g | 脂肪 {t['fat_g']:.0f}g")
    print("每餐建议：", " ".join(f"{m}{t['target_kcal']*r:.0f}千卡" for m, r in MEAL_RATIO.items()))

def toggle_meal_advice():
    p = load_profile()
    p["meal_advice_on"] = not p["meal_advice_on"]
    save_profile(p)
    print("三餐建议已" + ("开启" if p["meal_advice_on"] else "关闭"))

# ------------------------- 运动数据 -------------------------
def add_exercise():
    data = load_exercise()
    today = datetime.now().strftime("%Y-%m-%d")
    old = data.get(today, {})
    print(f"\n--- 录入 {today} 运动数据（回车沿用原值）---")
    if old:
        print(f"当前：{old.get('steps',0)}步 消耗{old.get('active_kcal',0)}千卡 运动{old.get('exercise_min',0)}分钟")
    def ask_num(label, default=0):
        v = input(f"{label}（默认{default}）> ").strip()
        if not v:
            return default
        try:
            return float(v)
        except ValueError:
            return default
    steps = ask_num("步数", old.get("steps", 0))
    kcal = ask_num("活动消耗（千卡）", old.get("active_kcal", 0))
    minutes = ask_num("运动时长（分钟）", old.get("exercise_min", 0))
    source = input("来源（手环型号，回车默认手动）> ").strip() or "手动"
    data[today] = {"steps": int(steps), "active_kcal": round(kcal, 1),
                   "exercise_min": int(minutes), "source": source}
    save_exercise(data)
    print("运动数据已保存")

def exercise_report(days=7):
    data = load_exercise()
    if not data:
        print("还没有运动记录")
        return
    print(f"\n最近 {days} 天运动记录")
    print(f"{'日期':<12}{'步数':>8}{'消耗':>10}{'时长':>8}  来源")
    print("-" * 48)
    dates = sorted(data.keys(), reverse=True)[:days]
    for d in dates:
        r = data[d]
        print(f"{d:<12}{r.get('steps',0):>8}{r.get('active_kcal',0):>10.0f}{r.get('exercise_min',0):>8}  {r.get('source','')}")

# ------------------------- 三餐记录与营养分析 -------------------------
def parse_food_item(text):
    """从一段文本估算热量与营养素。返回 (kcal, protein, fat, carb, 明细)"""
    kcal = protein = fat = carb = 0.0
    detail = []
    # 匹配 食物名 + 可选数字 + 可选单位/克
    pattern = re.compile(r'([\u4e00-\u9fa5A-Za-z]+)\s*(\d+(?:\.\d+)?)?\s*(克|g|斤|碗|个|杯|份|盘|根|片|盒|瓶|两)?')
    for name, num, unit in pattern.findall(text):
        for food, v in FOOD_DB.items():
            if food in name or name in food:
                grams = None
                if num:
                    if unit in ("克", "g"):
                        grams = float(num)
                    elif unit == "斤":
                        grams = float(num) * 500
                    elif unit == "两":
                        grams = float(num) * 50
                    elif unit in PORTION:
                        grams = float(num) * PORTION[unit]
                    else:
                        grams = float(num)
                elif unit in PORTION:
                    grams = PORTION[unit]
                else:
                    grams = 100  # 默认一份100g
                ratio = grams / 100
                kcal += v[0] * ratio; protein += v[1] * ratio
                fat += v[2] * ratio; carb += v[3] * ratio
                detail.append(f"{food}{grams:.0f}g")
                break
    return kcal, protein, fat, carb, " ".join(detail)

def record_meals(records):
    p = load_profile()
    t = calc_targets(p)
    if not t:
        print("请先在菜单设置身体档案（h）")
        return
    print(f"\n--- 记录三餐（目标 {p['goal']} {t['target_kcal']:.0f} 千卡/天）---")
    print("示例：鸡蛋1个 牛奶250克 燕麦50克")
    day_kcal = day_pro = day_fat = day_carb = 0.0
    for meal in ["早餐", "午餐", "晚餐"]:
        text = input(f"{meal}吃了什么（直接回车跳过）> ").strip()
        if not text:
            continue
        kcal, pro, fat, carb, detail = parse_food_item(text)
        if not detail:
            print("  （没识别到已收录食物，字典可扩充）")
            continue
        print(f"  识别：{detail} -> {kcal:.0f}千卡 蛋白{pro:.1f}g 脂肪{fat:.1f}g 碳水{carb:.1f}g")
        print(f"  本餐建议上限：约 {t['target_kcal']*MEAL_RATIO[meal]:.0f} 千卡")
        day_kcal += kcal; day_pro += pro; day_fat += fat; day_carb += carb
    print("\n===== 今日营养小结 =====")
    print(f"摄入：{day_kcal:.0f} 千卡 | 目标：{t['target_kcal']:.0f}")
    diff = day_kcal - t["target_kcal"]
    if diff > 100:
        print(f"超出 {diff:.0f} 千卡")
    elif diff < -100:
        print(f"不足 {abs(diff):.0f} 千卡")
    else:
        print("基本达标")
    print(f"蛋白质：{day_pro:.1f}g / 目标 {t['protein_g']:.0f}g")
    if p["meal_advice_on"]:
        _meal_advice(p, t, day_kcal, day_pro, day_fat, day_carb)
    else:
        print("（三餐建议已关闭，仅记录热量。菜单 j 可开启）")

def _meal_advice(p, t, kcal, pro, fat, carb):
    print("\n----- 建议（可开关）-----")
    goal = p["goal"]
    if goal == "减脂":
        if kcal > t["target_kcal"] + 100:
            print("减脂版：热量超标，晚餐主食减半、少油少糖，增加蔬菜体积")
        elif pro < t["protein_g"] * 0.8:
            print("减脂版：蛋白质不足，补鸡蛋/鸡胸/鱼/豆制品/奶，保住肌肉")
        else:
            print("减脂版：每餐一掌心蛋白 + 两捧蔬菜，主食一拳头，控制油糖")
    elif goal == "增肌":
        if kcal < t["target_kcal"] - 100:
            print("增肌版：热量不足，主食加到一拳头半以上，餐间加牛奶/酸奶/坚果")
        elif pro < t["protein_g"] * 0.8:
            print("增肌版：蛋白质偏低，每餐蛋白加到一掌心半到两掌心")
        else:
            print("增肌版：训练后补碳水+蛋白，保证总热量小幅盈余")
    else:
        print("维持：三餐均衡，主食粗细搭配，蛋白每餐一掌心")

# ------------------------- 图表 -------------------------
def donut_chart(records, month, rtype="支出"):
    plt, FONT = setup_cjk_font()
    if plt is None:
        print("未找到中文字体，跳过图表（请安装 matplotlib 及中文字体）")
        return
    rows = [r for r in records if r["type"] == rtype and r["date"].startswith(month)]
    if not rows:
        print(f"{month} 没有{rtype}记录")
        return
    stats = defaultdict(float)
    for r in rows:
        stats[r["category"].split("-")[0]] += r["amount"]
    items = sorted(stats.items(), key=lambda x: x[1], reverse=True)
    names = [k for k, v in items]
    values = [v for k, v in items]
    total = sum(values)
    colors = (PALETTE * ((len(names)//10)+1))[:len(names)]
    fig, ax = plt.subplots(figsize=(8, 7))
    wedges, _ = ax.pie(values, colors=colors, startangle=90, counterclock=False,
                       wedgeprops={"width": 0.42, "edgecolor": "white", "linewidth": 2})
    center = "分类支出" if rtype == "支出" else "分类收入"
    if FONT:
        ax.text(0, 0.08, center, ha="center", va="center", fontsize=16, fontproperties=FONT)
        ax.text(0, -0.12, f"¥{total:.0f}", ha="center", va="center", fontsize=13, color="#666", fontproperties=FONT)
        legend = [f"{n}  ¥{v:.0f}  {v/total:.1%}" for n, v in items]
        ax.legend(wedges, legend, loc="center left", bbox_to_anchor=(1.0, 0.5), prop=FONT, fontsize=11, frameon=False)
        ax.set_title(f"{month} 本月分类（{rtype}）", fontsize=16, fontproperties=FONT)
    plt.tight_layout()
    out = f"chart_donut_{month}_{rtype}.png"
    plt.savefig(out, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"环形图已生成：{out}")

def _aggregate(records, mode, rtype="支出"):
    agg = defaultdict(float)
    sign = -1 if rtype == "支出" else 1
    for r in records:
        if r["type"] != rtype:
            continue
        d = datetime.strptime(r["date"], "%Y-%m-%d")
        if mode == "day":
            key = (d.year, d.month, d.day)
        elif mode == "week":
            key = (d.year, d.isocalendar()[1])
        else:
            key = (d.year, d.month)
        agg[key] += r["amount"] * sign
    labels, vals = [], []
    for k in sorted(agg.keys()):
        if mode == "day":
            labels.append(f"{k[1]:02d}日")
        elif mode == "week":
            labels.append(f"{k[1]:02d}周")
        else:
            labels.append(f"{k[0]}-{k[1]:02d}")
        vals.append(agg[k])
    return labels, vals

def line_chart(records, mode="day", rtype="支出", title=""):
    plt, FONT = setup_cjk_font()
    if plt is None:
        return
    labels, vals = _aggregate(records, mode, rtype)
    if not labels:
        print("没有可绘图的数据")
        return
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(labels, vals, marker="o", color="#F76B5A", linewidth=2.2,
            markersize=6, markerfacecolor="white", markeredgewidth=2)
    for x, y in zip(labels, vals):
        ax.annotate(f"{y:.1f}", (x, y), textcoords="offset points", xytext=(0, 10),
                    ha="center", fontsize=9, color="#555",
                    fontproperties=FONT if FONT else None)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    if FONT:
        for t in ax.get_xticklabels():
            t.set_fontproperties(FONT)
        ax.set_title(title or {"day": "日趋势", "week": "周趋势", "month": "月趋势"}[mode],
                     fontsize=15, fontproperties=FONT, loc="left")
    plt.tight_layout()
    out = f"chart_line_{mode}.png"
    plt.savefig(out, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"趋势图已生成：{out}")

def chart_report(records):
    cur = datetime.now().strftime("%Y-%m")
    print("\n【图表类型】1. 仅支出  2. 仅收入  3. 两者都要")
    c = input("选择 > ").strip() or "1"
    types = ["支出"] if c == "1" else ["收入"] if c == "2" else ["支出", "收入"]
    for t in types:
        donut_chart(records, cur, t)
    line_chart(records, "day", "支出", "日趋势（支出）")
    line_chart(records, "week", "支出", "周趋势（支出）")
    line_chart(records, "month", "支出", "月趋势（支出）")
    print("提示：图表默认保存为当前目录下的 PNG 文件（Agg 后端，不弹窗）。")

# ------------------------- 主菜单 -------------------------
def main():
    records = load_data()
    cats = load_categories()
    channels = load_channels()
    default_channel = channels[0] if channels else "微信"

    while True:
        print("\n" + "=" * 48)
        print("          简易记账小程序 v5")
        print("=" * 48)
        print("1. 快速记账      2. 手动记账")
        print("3. 查看最近账单  4. 收支总览")
        print("5. 一级分类统计  6. 二级分类统计")
        print("7. 渠道统计      8. 渠道x分类交叉")
        print("9. 月度汇总      a. 区间统计")
        print("b. 预算设置      c. 预算看板")
        print("d. 删除记录      e. 生成图表")
        print("h. 身体档案      i. 营养目标")
        print("j. 三餐建议开关  k. 记录三餐")
        print("l. 录入运动数据  m. 运动记录")
        print("0. 退出")
        choice = input("请选择 > ").strip()
        if choice == "1":
            quick_add(records, cats, channels, default_channel)
        elif choice == "2":
            add_record(records, cats, channels)
        elif choice == "3":
            show_records(records)
        elif choice == "4":
            summary(records)
        elif choice == "5":
            category_stats(records, level=1)
        elif choice == "6":
            category_stats(records, level=2)
        elif choice == "7":
            channel_stats(records)
        elif choice == "8":
            channel_category_stats(records)
        elif choice == "9":
            month_report(records)
        elif choice == "a":
            range_report(records, channels)
        elif choice == "b":
            set_budget()
        elif choice == "c":
            show_budget_reminder(records)
        elif choice == "d":
            delete_record(records)
        elif choice == "e":
            chart_report(records)
        elif choice == "h":
            set_profile()
        elif choice == "i":
            show_targets()
        elif choice == "j":
            toggle_meal_advice()
        elif choice == "k":
            record_meals(records)
        elif choice == "l":
            add_exercise()
        elif choice == "m":
            exercise_report()
        elif choice == "0":
            save_data(records)
            print("数据已保存，再见！")
            break
        else:
            print("无效选项")

if __name__ == "__main__":
    main()
