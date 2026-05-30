#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import datetime

DATA_FILE = os.path.expanduser("~/.boardgame_dev.json")


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"versions": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def cmd_add_version(args):
    data = load_data()
    version = args.version
    for v in data["versions"]:
        if v["version"] == version:
            print(f"Error: 版本 {version} 已存在")
            sys.exit(1)
    new_version = {
        "version": version,
        "changes": args.changes,
        "date": args.date,
        "feedbacks": []
    }
    data["versions"].append(new_version)
    save_data(data)
    print(f"已添加版本 {version}")
    print(f"  日期: {args.date}")
    print(f"  变更: {args.changes}")


def cmd_feedback(args):
    data = load_data()
    version = args.version
    target = None
    for v in data["versions"]:
        if v["version"] == version:
            target = v
            break
    if target is None:
        print(f"版本 {version} 不存在，请先用add-version添加")
        sys.exit(1)
    rating = args.rating
    if rating < 1 or rating > 10:
        print("Error: 评分必须是 1 到 10 之间的整数")
        sys.exit(1)
    feedback = {
        "tester": args.tester,
        "session_count": args.session_count,
        "rating": rating,
        "comment": args.comment,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    target["feedbacks"].append(feedback)
    save_data(data)
    print(f"已为版本 {version} 添加反馈")
    print(f"  测试员: {args.tester}")
    print(f"  对局数: {args.session_count}")
    print(f"  评分: {rating}/10")
    print(f"  评价: {args.comment}")


def get_avg_rating(version_data):
    if not version_data["feedbacks"]:
        return None
    return sum(f["rating"] for f in version_data["feedbacks"]) / len(version_data["feedbacks"])


def version_key(v):
    parts = v["version"].split(".")
    return tuple(int(p) for p in parts)


def cmd_compare(args):
    data = load_data()
    v1, v2 = args.version1, args.version2
    data1, data2 = None, None
    for v in data["versions"]:
        if v["version"] == v1:
            data1 = v
        if v["version"] == v2:
            data2 = v
    if data1 is None:
        print(f"Error: 版本 {v1} 不存在")
        sys.exit(1)
    if data2 is None:
        print(f"Error: 版本 {v2} 不存在")
        sys.exit(1)
    avg1 = get_avg_rating(data1)
    avg2 = get_avg_rating(data2)
    count1 = len(data1["feedbacks"])
    count2 = len(data2["feedbacks"])
    print(f"{'':<10} | {v1:<12} | {v2:<12}")
    print(f"{'-'*10}-|-{'-'*12}-|-{'-'*12}")
    avg1_str = f"{avg1:.2f}" if avg1 is not None else "N/A"
    avg2_str = f"{avg2:.2f}" if avg2 is not None else "N/A"
    print(f"{'平均评分':<10} | {avg1_str:<12} | {avg2_str:<12}")
    print(f"{'反馈数':<10} | {count1:<12} | {count2:<12}")


def cmd_latest(args):
    data = load_data()
    if not data["versions"]:
        print("没有版本数据")
        return
    sorted_versions = sorted(data["versions"], key=version_key)
    latest = sorted_versions[-1]
    print(f"最新版本: {latest['version']}")
    print(f"日期: {latest['date']}")
    print(f"变更: {latest['changes']}")
    avg = get_avg_rating(latest)
    count = len(latest["feedbacks"])
    avg_str = f"{avg:.2f}" if avg is not None else "N/A"
    print(f"反馈数: {count}, 平均评分: {avg_str}")
    if latest["feedbacks"]:
        print("\n反馈列表:")
        for i, fb in enumerate(latest["feedbacks"], 1):
            print(f"\n  #{i}")
            print(f"    测试员: {fb['tester']}")
            print(f"    对局数: {fb['session_count']}")
            print(f"    评分: {fb['rating']}/10")
            print(f"    评价: {fb['comment']}")
            print(f"    时间: {fb['date']}")


def cmd_trend(args):
    data = load_data()
    if not data["versions"]:
        print("没有版本数据")
        return
    sorted_versions = sorted(data["versions"], key=version_key)
    total = len(sorted_versions)
    recent = sorted_versions[-5:]
    show_count = len(recent)
    ratings = []
    labels = []
    for v in recent:
        avg = get_avg_rating(v)
        ratings.append(avg)
        labels.append(v["version"])
    width = 50
    height = 10
    max_val = 10
    min_val = 1
    valid_ratings = [r for r in ratings if r is not None]
    if valid_ratings:
        max_val = min(10, max(valid_ratings) + 1)
        min_val = max(1, min(valid_ratings) - 1)
    grid = [[" " for _ in range(width)] for _ in range(height)]
    n = len(ratings)
    if n > 1:
        step_x = (width - 2) / (n - 1)
    else:
        step_x = 0
    points = []
    for i, r in enumerate(ratings):
        if r is None:
            points.append(None)
            continue
        x = int(i * step_x) + 1
        y = height - 1 - int((r - min_val) / (max_val - min_val) * (height - 1))
        y = max(0, min(height - 1, y))
        points.append((x, y))
        grid[y][x] = "*"
    for i in range(len(points) - 1):
        p1, p2 = points[i], points[i + 1]
        if p1 is None or p2 is None:
            continue
        x1, y1 = p1
        x2, y2 = p2
        dx = x2 - x1
        dy = y2 - y1
        steps = max(abs(dx), abs(dy))
        if steps == 0:
            continue
        for s in range(1, steps):
            x = x1 + int(dx * s / steps)
            y = y1 + int(dy * s / steps)
            if 0 <= x < width and 0 <= y < height:
                if grid[y][x] == " ":
                    grid[y][x] = "·"
    if show_count < total:
        title = f"最近 {show_count} 个版本平均评分趋势"
    else:
        title = f"全部 {show_count} 个版本平均评分趋势"
    print(title)
    print()
    for y in range(height):
        val = max_val - (max_val - min_val) * y / (height - 1)
        print(f"{val:5.1f} | {''.join(grid[y])}")
    print(f"      +{'-' * width}")
    label_line = "       "
    for i, label in enumerate(labels):
        x = int(i * step_x) + 1
        pos = len(label_line)
        if x > pos:
            label_line += " " * (x - pos)
        label_line += label
    print(label_line)
    print()
    for label, r in zip(labels, ratings):
        r_str = f"{r:.2f}" if r is not None else "N/A"
        print(f"  {label}: {r_str}")


def main():
    parser = argparse.ArgumentParser(description="桌游开发版本追踪工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_add = subparsers.add_parser("add-version", help="添加新版本")
    p_add.add_argument("version", help="版本号")
    p_add.add_argument("--changes", required=True, help="变更说明")
    p_add.add_argument("--date", required=True, help="日期 (YYYY-MM-DD)")
    p_add.set_defaults(func=cmd_add_version)

    p_fb = subparsers.add_parser("feedback", help="添加测试反馈")
    p_fb.add_argument("version", help="版本号")
    p_fb.add_argument("--tester", required=True, help="测试员姓名")
    p_fb.add_argument("--session-count", type=int, required=True, help="对局次数")
    p_fb.add_argument("--rating", type=int, required=True, help="评分 (1-10)")
    p_fb.add_argument("--comment", required=True, help="评价内容")
    p_fb.set_defaults(func=cmd_feedback)

    p_cmp = subparsers.add_parser("compare", help="对比两个版本")
    p_cmp.add_argument("version1", help="第一个版本号")
    p_cmp.add_argument("version2", help="第二个版本号")
    p_cmp.set_defaults(func=cmd_compare)

    p_latest = subparsers.add_parser("latest", help="查看最新版本")
    p_latest.set_defaults(func=cmd_latest)

    p_trend = subparsers.add_parser("trend", help="查看评分趋势")
    p_trend.set_defaults(func=cmd_trend)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
