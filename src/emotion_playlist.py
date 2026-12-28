"""网易云音乐情绪播放列表生成器：读取带情绪分数的歌曲表，输出歌单、图表和报告。"""
import argparse
import html
import json
import logging
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

EMOTIONS = ["快乐", "悲伤", "怀旧", "激情", "平静", "爱情", "愤怒"]
SCORES = [e + "度" for e in EMOTIONS]
REQUIRED = ["歌曲ID", "歌曲名称", "所属歌单", "评论数", "歌词长度", "主要情绪", "置信度", *SCORES]
COLORS = ["#7EC8E3", "#4A6F8A", "#5F9EA0", "#4682B4", "#87CEEB", "#6A5ACD", "#2F4F4F"]
log = logging.getLogger("emotion_playlist")


def load(path):
    """读取 xlsx 或 csv，csv 依次尝试 UTF-8 和 GBK 编码。"""
    if path.suffix == ".xlsx":
        df = pd.read_excel(path, dtype={"歌曲ID": str})
    else:
        try:
            df = pd.read_csv(path, encoding="utf-8-sig", dtype={"歌曲ID": str})
        except UnicodeDecodeError:
            df = pd.read_csv(path, encoding="gb18030", dtype={"歌曲ID": str})
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"缺少列: {missing}")
    df["所属歌单"] = df["所属歌单"].astype(str).map(html.unescape)
    numeric = ["评论数", "歌词长度", "置信度", *SCORES]
    df[numeric] = df[numeric].apply(pd.to_numeric, errors="coerce")
    valid = df.dropna(subset=["歌曲ID", "主要情绪", *numeric])
    log.info("有效数据 %d 条，跳过 %d 条", len(valid), len(df) - len(valid))
    if valid.empty:
        raise ValueError("没有有效数据")
    return valid


def build_playlists(df, top, dedupe):
    """Rank within each mood and optionally keep the best row per track ID."""
    playlists = {}
    for emotion in EMOTIONS:
        part = df[df["主要情绪"] == emotion].sort_values("置信度", ascending=False, kind="stable")
        if dedupe:
            part = part.drop_duplicates("歌曲ID")
        playlists[emotion] = [
            {"name": str(r["歌曲名称"]), "id": r["歌曲ID"], "confidence": float(r["置信度"]),
             "playlist": str(r["所属歌单"]), "comment_count": int(r["评论数"]),
             "lyrics_length": int(r["歌词长度"])}
            for _, r in part.head(top).iterrows()
        ]
    return playlists


def plot(df, path):
    plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(2, 2, figsize=(15, 11))
    dist = df["主要情绪"].value_counts()
    ax[0, 0].pie(dist, labels=dist.index, autopct="%.1f%%", startangle=90)
    ax[0, 0].set_title("歌曲情绪分布")
    ax[0, 1].bar(EMOTIONS, [dist.get(e, 0) for e in EMOTIONS], color=COLORS)
    ax[0, 1].set_title("各情绪歌曲数量")
    ax[1, 0].bar(EMOTIONS, df[SCORES].mean(), color=COLORS)
    ax[1, 0].set_title("各情绪平均分数")
    ax[1, 1].hist(df["置信度"], bins=20, color="#87CEEB", edgecolor="#4A6F8A")
    ax[1, 1].axvline(df["置信度"].mean(), ls="--", color="salmon", label=f"平均值 {df['置信度'].mean():.3f}")
    ax[1, 1].set_title("置信度分布")
    ax[1, 1].legend()
    fig.suptitle("网易云音乐情绪分析结果", fontsize=18)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def report(df, playlists, path):
    cards = []
    for (emotion, songs), color in zip(playlists.items(), COLORS):
        items = "".join(
            f"<li>{html.escape(s['name'])}<small> {html.escape(s['playlist'])}</small></li>" for s in songs)
        count = int((df["主要情绪"] == emotion).sum())
        cards.append(f'<section style="border-top:6px solid {color}"><h2>{emotion} · {count} 首</h2><ol>{items}</ol></section>')
    path.write_text(
        '<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>情绪播放列表报告</title><style>"
        "body{font-family:sans-serif;background:#eef5fb;max-width:1100px;margin:auto;padding:20px}"
        "main{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}"
        "section{background:#fff;border-radius:10px;padding:0 16px}small{color:#708090}"
        f"</style><h1>网易云音乐情绪播放列表</h1><p>共 {len(df)} 条记录，平均置信度 {df['置信度'].mean():.1%}</p>"
        f"<main>{''.join(cards)}</main></html>", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path, help="带情绪分数的 xlsx 或 csv")
    p.add_argument("--out", type=Path, default=Path("output"))
    p.add_argument("--top", type=int, default=20, help="每类歌单的歌曲数")
    p.add_argument("--sample", type=int, help="随机抽样条数，默认使用全部")
    p.add_argument("--dedupe", action="store_true", help="歌单内按歌曲ID去重")
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    df = load(args.input)
    if args.sample:
        df = df.sample(min(args.sample, len(df)), random_state=42)
    args.out.mkdir(parents=True, exist_ok=True)
    playlists = build_playlists(df, args.top, args.dedupe)
    (args.out / "emotion_playlists.json").write_text(
        json.dumps(playlists, ensure_ascii=False, indent=2), encoding="utf-8")
    plot(df, args.out / "emotion_analysis_visualization.png")
    report(df, playlists, args.out / "playlist_report.html")
    log.info("结果已保存到 %s", args.out)


if __name__ == "__main__":
    main()
