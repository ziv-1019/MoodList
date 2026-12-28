# MoodList

Build seven mood playlists from NetEase Cloud Music track metadata. Start with [200 scored rows](data/sample_scored.csv) or score the [short text examples](data/demo_lyrics.csv) with a bilingual lexicon.

## Generate playlists

```sh
python -m pip install -r requirements.txt
python src/emotion_playlist.py data/sample_scored.csv --dedupe
```

Open `output/playlist_report.html` in a browser. The same run writes `emotion_playlists.json` and `emotion_analysis_visualization.png` to `output/`.

## How tracks are ranked

[The scorer](src/score_emotion.py) counts Chinese and English keyword matches for joy, sadness, nostalgia, passion, calm, love and anger. Each mood receives its share of all matches. The largest share determines the label and confidence. For example, three matches for joy and one for calm give joy a score of 0.75.

[The playlist builder](src/emotion_playlist.py) sorts tracks within each mood by confidence and keeps the top 20. Use `--top 10` for shorter lists. With `--dedupe`, each song ID appears at most once per list. Charts count all valid input rows, including tracks without a keyword match.

To try the scoring step locally, run both commands from the repository root.

```sh
python src/score_emotion.py data/demo_lyrics.csv
python src/emotion_playlist.py data/scored.csv --out output/demo
```

## Example collection

The [summary](results/processing_summary.txt) covers 6,827 playlist entries. Love accounts for 34.1%, followed by joy at 21.9% and sadness at 17.4%. A track can appear in several source playlists.

![Mood counts, mean scores and confidence across 6,827 playlist entries](results/emotion_analysis_visualization.png)

[Ranked playlists](results/emotion_playlists.json) · [HTML report](results/playlist_report.html) · [Scoring log](docs/scoring_run.jpg)
