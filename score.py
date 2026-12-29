import io, random, re
import pandas as pd

# Assumed, not measured: how much more or less likely each intent is to go to an AI
WEIGHTS = {"category": 1.0, "problem": 1.3, "comparison": 1.2, "budget": 1.1}

def to_number(value):
    """Turns 5000, '5,000' or '1K - 10K' into a number. Ranges use the geometric midpoint."""
    text = str(value).upper().replace(",", "")
    found = re.findall(r"(\d+(?:\.\d+)?)\s*([KM]?)", text)
    nums = [float(n) * {"": 1, "K": 1e3, "M": 1e6}[s] for n, s in found]
    if not nums:
        return 0.0
    return (nums[0] * nums[1]) ** 0.5 if len(nums) > 1 else nums[0]

def read_planner(raw: bytes):
    """Reads a Keyword Planner export (UTF-16, tab separated) or a plain CSV."""
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    lines = raw.decode(enc).splitlines()
    start = next((i for i, l in enumerate(lines) if "keyword" in l.lower() and "avg. monthly searches" in l.lower()), None)
    if start is None:
        raise ValueError("No 'Keyword' header row found in the file.")
    sep = "\t" if "\t" in lines[start] else ","
    df = pd.read_csv(io.StringIO("\n".join(lines[start:])), sep=sep)
    cols = {c.lower().strip(): c for c in df.columns}
    out = df[[cols["keyword"], cols["avg. monthly searches"]]].copy()
    out.columns = ["keyword", "volume"]
    out["keyword"] = out["keyword"].str.lower().str.strip()
    out["volume"] = out["volume"].map(to_number)
    return out.drop_duplicates("keyword")

def score(variants, volumes, weights=WEIGHTS, runs=1000):
    v = variants.copy()
    v["keyword"] = v["keyword"].str.lower().str.strip()
    v = v.drop_duplicates("keyword")  # one search counts for one question only
    m = v.merge(volumes, on="keyword", how="left").fillna({"volume": 0})
    t = m.groupby(["question", "intent"], as_index=False).agg(
        searches=("volume", "sum"), coverage=("volume", lambda s: (s > 0).mean()))
    t["score"] = t["searches"] * t["intent"].map(weights).fillna(1.0)
    top = t["score"].max()
    t["relative_demand"] = (100 * t["score"] / top) if top else 0.0
    t = t.sort_values("score", ascending=False).reset_index(drop=True)

    # Rank stability: vary every weight by up to 30% and count how often the rank holds
    rng, held = random.Random(42), [0] * len(t)
    for _ in range(runs):
        s = [sc * rng.uniform(0.7, 1.3) for sc in t["score"]]
        order = sorted(range(len(s)), key=lambda i: -s[i])
        for rank, i in enumerate(order):
            held[i] += rank == i
    t["rank_stability"] = [h / runs for h in held]
    return t
