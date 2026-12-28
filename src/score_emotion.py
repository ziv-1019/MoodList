"""用情绪词典给歌词打分。分数为各类情绪词命中次数的占比。"""
import argparse

import pandas as pd

from emotion_playlist import EMOTIONS

LEXICON = {
    "快乐": ["快乐", "开心", "微笑", "阳光", "happy", "smile", "joy"],
    "悲伤": ["难过", "眼泪", "哭", "孤单", "心碎", "sad", "cry", "tears"],
    "怀旧": ["回忆", "从前", "那年", "童年", "曾经", "remember", "yesterday"],
    "激情": ["燃烧", "疯狂", "热血", "沸腾", "fire", "wild"],
    "平静": ["安静", "晚风", "温柔", "慢慢", "calm", "quiet", "peace"],
    "爱情": ["爱你", "喜欢", "恋", "拥抱", "love", "kiss", "baby"],
    "愤怒": ["愤怒", "恨", "滚", "受够", "hate", "angry"],
}


def score(text):
    """Return keyword shares. Ties follow EMOTIONS order and zero hits yield 未知."""
    text = str(text).lower()
    hits = {e: sum(text.count(w) for w in LEXICON[e]) for e in EMOTIONS}
    total = sum(hits.values())
    shares = {e: (hits[e] / total if total else 0.0) for e in EMOTIONS}
    top = max(shares, key=shares.get)
    return {"主要情绪": top if total else "未知", "置信度": shares[top],
            **{e + "度": shares[e] for e in EMOTIONS}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", help="含歌词列的 csv")
    p.add_argument("--out", default="data/scored.csv")
    args = p.parse_args()

    df = pd.read_csv(args.input, dtype={"歌曲ID": str})
    df["歌词"] = df["歌词"].fillna("")
    df["歌词长度"] = df["歌词"].str.len()
    if "评论数" not in df:
        df["评论数"] = 0
    scores = pd.DataFrame([score(t) for t in df["歌词"]], index=df.index)
    df = df.drop(columns=["歌词", *scores.columns], errors="ignore").join(scores)
    df.to_csv(args.out, index=False, encoding="utf-8-sig")
    print(df["主要情绪"].value_counts().to_string())


if __name__ == "__main__":
    main()
