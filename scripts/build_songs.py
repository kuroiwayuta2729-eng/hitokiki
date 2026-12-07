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

CHART_GENRES = {"jpop": 27, "anime": 29, "rock": 21, "alt": 20, "hiphop": 18, "rnb": 15,
                "dance": 17, "pop": 14, "kpop": 51, "jazz": 11, "ssw": 10}

def get_json(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 hitokiki"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            print("retry", attempt, e, url)
            time.sleep(10 * (attempt + 1))
    return {}

def chart_ids():
    """ランキング上位の曲ID（順位つき）。人気の曲を最初に出すために使う。"""
    ids = []
    d = get_json("https://rss.applemarketingtools.com/api/v2/jp/music/most-played/100/songs.json")
    ids.append([x["id"] for x in d.get("feed", {}).get("results", [])])
    time.sleep(3.5)
    for gid, num in CHART_GENRES.items():
        d = get_json(f"https://itunes.apple.com/jp/rss/topsongs/limit=100/genre={num}/json")
        ent = d.get("feed", {}).get("entry", [])
        if isinstance(ent, dict): ent = [ent]
        ids.append([e.get("id", {}).get("attributes", {}).get("im:id") for e in ent])
        time.sleep(3.5)
    rank = {}
    for lst in ids:
        lst = [i for i in lst if i]
        for k, i in enumerate(lst):
            rank[i] = max(rank.get(i, 0), 1 - 0.5 * k / max(1, len(lst)))
    return rank

def main():
    songs, per_g, per_a = {}, {}, {}

    def add(r, pop):
        if r.get("kind") != "song" or not r.get("previewUrl"): return
        g = classify(r.get("primaryGenreName"))
        if g == "other": return
        if r["trackId"] in songs:
            songs[r["trackId"]]["r"] = max(songs[r["trackId"]]["r"], pop); return
        if per_g.get(g, 0) >= 450 or per_a.get(r["artistId"], 0) >= 6: return
        art = r.get("artworkUrl100", "")
        songs[r["trackId"]] = {
            "id": r["trackId"], "t": r.get("trackName"), "a": r.get("artistName"), "aid": r["artistId"],
            "gn": r.get("primaryGenreName"), "g": g, "y": int((r.get("releaseDate") or "0")[:4] or 0),
            "art": art.replace("100x100bb", "600x600bb"), "th": art.replace("100x100bb", "120x120bb"),
            "p": r["previewUrl"], "u": (r.get("trackViewUrl") or "").replace("&uo=4", "").replace("?uo=4", ""),
            "r": round(pop, 3),
        }
        per_g[g] = per_g.get(g, 0) + 1
        per_a[r["artistId"]] = per_a.get(r["artistId"], 0) + 1

    rank = chart_ids()
    print("chart ids", len(rank))
    keys = list(rank)
    for i in range(0, len(keys), 150):
        d = get_json("https://itunes.apple.com/lookup?country=JP&id=" + ",".join(keys[i:i + 150]))
        for r in d.get("results", []):
            add(r, rank.get(str(r.get("trackId")), 0.5))
        time.sleep(3.5)
    print("after charts", len(songs))
    for gid, (gname, lang) in GENRES.items():
        terms = [("genre", gname)]
        pool = JA if lang == "ja" else EN if lang == "en" else JA + EN
        terms += [("word", w) for w in random.sample(pool, 7)] + [("word", w) for w in EXTRA.get(gid, [])]
        for kind, term in terms:
            params = {"term": term}
            if kind == "genre": params["attribute"] = "genreIndex"
            res = search(params)
            for k, r in enumerate(res):
                add(r, 0.45 * (1 - k / max(1, len(res))))
            time.sleep(3.5)  # Appleの目安(1分20回程度)を守る
    out = {"updated": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec="minutes"),
           "songs": list(songs.values())}
    with open("songs.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(len(songs), "songs", per_g)
    if len(songs) < 50: raise SystemExit("曲が少なすぎます")

if __name__ == "__main__":
    main()
