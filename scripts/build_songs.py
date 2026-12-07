"""iTunesの公開検索から曲リスト(songs.json)を作る。GitHub Actionsで毎日実行。"""
import json, random, time, urllib.parse, urllib.request, datetime

API = "https://itunes.apple.com/search"
JA = "恋 夜 空 君 花 夢 星 雨 風 海 夏 春 冬 光 涙 笑顔 青春 さよなら ありがとう 約束 未来 奇跡 魔法 永遠 明日 月 桜 手紙 世界 ヒーロー ラブソング メロディ ダンス 東京 銀河 虹 嘘 秘密 少年 少女 ドライブ ミッドナイト シンデレラ ロマンス ハート グッバイ ナイト ブルー タイム ライフ".split()
EN = "love night dream fire heart summer dance light baby home gold rain star stay wild forever alive runaway sky moon ocean city ghost paradise fever magic closer sunset electric midnight young tears heaven diamond shadow blue feel girl boy free".split()
GENRES = {  # id: (genreIndexで使う名前, 検索語の言語)
    "jpop": ("J-Pop", "ja"), "rock": ("Rock", "mix"), "alt": ("Alternative", "mix"),
    "anime": ("Anime", "ja"), "hiphop": ("Hip-Hop/Rap", "mix"), "rnb": ("R&B/Soul", "mix"),
    "dance": ("Dance", "en"), "pop": ("Pop", "en"), "kpop": ("K-Pop", "en"),
    "jazz": ("Jazz", "en"), "ssw": ("Singer/Songwriter", "ja"),
}
EXTRA = {"anime": ["アニメ", "主題歌", "オープニング"], "kpop": ["K-POP", "kpop", "Korean"], "jazz": ["jazz", "ジャズ"],
         "hiphop": ["rap", "ラップ"], "dance": ["edm", "house"], "rnb": ["soul", "r&b"]}

def classify(s):
    t = (s or "").lower()
    has = lambda *k: any(w in t for w in k)
    if has("j-pop", "歌謡"): return "jpop"
    if has("k-pop"): return "kpop"
    if has("アニメ", "anime"): return "anime"
    if has("ヒップホップ", "hip-hop", "hip hop", "rap", "ラップ"): return "hiphop"
    if has("r&b", "ソウル", "soul"): return "rnb"
    if has("ダンス", "dance", "エレクトロ", "electronic", "ハウス", "house", "テクノ", "techno"): return "dance"
    if has("オルタナ", "alternative", "インディ", "indie"): return "alt"
    if has("ロック", "rock", "メタル", "metal", "パンク", "punk"): return "rock"
    if has("ジャズ", "jazz"): return "jazz"
    if has("シンガー", "singer"): return "ssw"
    if t in ("ポップ", "pop"): return "pop"
    return "other"

def search(params):
    q = dict(media="music", entity="song", country="JP", limit=200, **params)
    url = API + "?" + urllib.parse.urlencode(q)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 hitokiki"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r).get("results", [])
        except Exception as e:
            print("retry", attempt, e, url)
            time.sleep(10 * (attempt + 1))
    return []

def main():
    songs, per_g, per_a = {}, {}, {}
    for gid, (gname, lang) in GENRES.items():
        terms = [("genre", gname)]
        pool = JA if lang == "ja" else EN if lang == "en" else JA + EN
        terms += [("word", w) for w in random.sample(pool, 7)] + [("word", w) for w in EXTRA.get(gid, [])]
        for kind, term in terms:
            params = {"term": term}
            if kind == "genre": params["attribute"] = "genreIndex"
            for r in search(params):
                if r.get("kind") != "song" or not r.get("previewUrl"): continue
                g = classify(r.get("primaryGenreName"))
                if g == "other" or r["trackId"] in songs: continue
                if per_g.get(g, 0) >= 400 or per_a.get(r["artistId"], 0) >= 6: continue
                art = r.get("artworkUrl100", "")
                songs[r["trackId"]] = {
                    "id": r["trackId"], "t": r.get("trackName"), "a": r.get("artistName"), "aid": r["artistId"],
                    "gn": r.get("primaryGenreName"), "g": g, "y": int((r.get("releaseDate") or "0")[:4] or 0),
                    "art": art.replace("100x100bb", "600x600bb"), "th": art.replace("100x100bb", "120x120bb"),
                    "p": r["previewUrl"], "u": (r.get("trackViewUrl") or "").replace("&uo=4", "").replace("?uo=4", ""),
                }
                per_g[g] = per_g.get(g, 0) + 1
                per_a[r["artistId"]] = per_a.get(r["artistId"], 0) + 1
            time.sleep(3.5)  # Appleの目安(1分20回程度)を守る
    out = {"updated": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec="minutes"),
           "songs": list(songs.values())}
    with open("songs.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(len(songs), "songs", per_g)
    if len(songs) < 50: raise SystemExit("曲が少なすぎます")

if __name__ == "__main__":
    main()
