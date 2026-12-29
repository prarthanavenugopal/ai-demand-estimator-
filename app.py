import pandas as pd
import streamlit as st
from score import WEIGHTS, read_planner, score

PROMPT = """For each question below, list 10 short Google search phrases people in India would type, including Hinglish.
Never reuse a phrase. Return only CSV with the header question,intent,keyword.
intent is one of category, problem, comparison, budget. Put quotes around any value containing a comma.

Questions:
"""

st.set_page_config(page_title="AI question demand estimator")
st.title("AI question demand estimator")
st.caption("Estimates from Google search volume and stated assumptions. AI platforms do not publish prompt counts.")

with st.expander("Using new questions? Get the keyword file first"):
    qs = st.text_area("Your questions, one per line")
    st.write("Paste this into any AI, save the reply as a .csv file and upload it below.")
    st.code(PROMPT + qs, language=None)

own = st.file_uploader("Keyword file (leave empty for the mattress questions)", type="csv")
variants = pd.read_csv(own or "variants.csv")
st.download_button("Download keywords for Keyword Planner",
                   "\n".join(variants["keyword"]), "keywords.txt")
planner = st.file_uploader("Keyword Planner export", type=["csv", "tsv"])

st.sidebar.header("Assumptions")
weights = {k: st.sidebar.slider(f"{k} weight", 0.5, 2.0, w, 0.1) for k, w in WEIGHTS.items()}
low, high = st.sidebar.slider("AI asks per Google search (%)", 0.5, 30.0, (2.0, 10.0), 0.5)

if planner is None:
    st.info("Upload the Keyword Planner export to see results.")
    st.stop()

try:
    t = score(variants, read_planner(planner.getvalue()), weights)
except (ValueError, KeyError) as e:
    st.error(f"Could not read the file: {e}")
    st.stop()

t["ai_asks_low"] = (t["score"] * low / 100).round()
t["ai_asks_high"] = (t["score"] * high / 100).round()
st.bar_chart(t, x="question", y="relative_demand", horizontal=True)
st.dataframe(t, hide_index=True)
st.download_button("Download results", t.to_csv(index=False), "results.csv")
