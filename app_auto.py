import time
import pandas as pd
import requests
import streamlit as st
from score import WEIGHTS, score

URL = "https://suggestqueries.google.com/complete/search"  # unofficial endpoint

@st.cache_data(show_spinner=False)
def suggest(prefix):
    r = requests.get(URL, params={"client": "firefox", "hl": "en", "gl": "in", "q": prefix}, timeout=10)
    r.raise_for_status()
    time.sleep(0.2)
    return [s.lower() for s in r.json()[1]]

def signal(keyword):
    """0-100: higher when Google suggests the phrase after less typing and nearer the top."""
    words = keyword.split()
    for n in range(1, len(words) + 1):
        prefix = " ".join(words[:n])
        found = suggest(prefix)
        if keyword in found:
            saved = (len(keyword) - len(prefix) + 1) / len(keyword)
            return 100 * saved / (1 + 0.1 * found.index(keyword))
    return 0.0

st.title("AI question demand estimator")
st.caption("Popularity from Google autocomplete (India). People counts are assumption-based estimates.")
own = st.file_uploader("Keyword file (leave empty for the mattress questions)", type="csv")
variants = pd.read_csv(own or "variants.csv")

st.sidebar.header("Assumptions")
weights = {k: st.sidebar.slider(f"{k} weight", 0.5, 2.0, w, 0.1) for k, w in WEIGHTS.items()}
base = st.sidebar.number_input("AI users in India (millions)", 1, 1000, 180)
low, high = st.sidebar.slider("% asking about this topic monthly", 0.1, 5.0, (0.2, 1.0), 0.1)
cover = st.sidebar.slider("% of topic askers covered by these questions", 5, 100, 30)

if st.button("Estimate demand"):
    st.session_state.run = True
if not st.session_state.get("run"):
    st.stop()

keywords = variants["keyword"].str.lower().str.strip().drop_duplicates()
bar, rows = st.progress(0.0), []
try:
    for i, k in enumerate(keywords, 1):
        rows.append((k, signal(k)))
        bar.progress(i / len(keywords))
except (requests.RequestException, ValueError) as e:
    st.error(f"Autocomplete request failed: {e}. Wait a minute and try again.")
    st.stop()

volumes = pd.DataFrame(rows, columns=["keyword", "volume"])
t = score(variants, volumes, weights).rename(columns={"searches": "signal"})
if not t["score"].sum():
    st.warning("None of the phrases were suggested. Try shorter, more common phrases.")
    st.stop()

share = t["score"] / t["score"].sum()
for name, pct in (("people_low", low), ("people_high", high)):
    t[name] = (share * base * 1e6 * pct / 100 * cover / 100).round(-2)

st.bar_chart(t, x="question", y="relative_demand", horizontal=True)
st.dataframe(t, hide_index=True)
st.download_button("Download results", t.to_csv(index=False), "results.csv")
st.download_button("Download phrase signals", volumes.to_csv(index=False), "signals.csv")