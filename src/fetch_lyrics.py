"""Look up lyrics by track ID and join them to the input rows."""
import argparse
import json
import re
import time
import urllib.request

import pandas as pd

URL = "https://music.163.com/api/song/lyric?id={}&lv=1"


def fetch(song_id):
    req = urllib.request.Request(URL.format(song_id), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        text = json.load(resp).get("lrc", {}).get("lyric", "")
    return re.sub(r"\[[^\]]*\]", "", text).strip()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", help="含歌曲ID、歌曲名称、所属歌单的 csv")
    p.add_argument("--out", default="data/lyrics.csv")
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--delay", type=float, default=2.0, help="请求间隔秒数")
    args = p.parse_args()

    df = pd.read_csv(args.input, dtype={"歌曲ID": str}).head(args.limit)
    cache = {}
    for song_id in df["歌曲ID"].unique():
        try:
            cache[song_id] = fetch(song_id)
        except (OSError, ValueError) as err:
            print(f"{song_id} 获取失败: {err}")
        time.sleep(args.delay)
    df["歌词"] = df["歌曲ID"].map(cache).fillna("")
    df.to_csv(args.out, index=False, encoding="utf-8-sig")
    print(f"获取到 {(df['歌词'] != '').sum()} / {len(df)} 条歌词")


if __name__ == "__main__":
    main()
