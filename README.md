# ai-demand-estimator-
# AI question demand estimator

Estimates the relative demand in India for questions people may ask AI platforms.

Live app: https://9dnct7zfougummmf2tr9qbw.streamlit.app

Run locally:

    pip install -r requirements.txt
    python -m streamlit run app_auto.py

For new questions, upload a CSV with the columns question, intent, keyword.
The prompt in app.py can be used to generate the phrases with an AI assistant.

These are estimates based on Google autocomplete and stated assumptions, not measured AI prompt counts.
