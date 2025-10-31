"""
streamlit_bloomberg_demo.py

Streamlit demo app for Bloomberg-style news display.
Works even without Bloomberg access (demo mode).

Usage:
    pip install streamlit pandas requests
    streamlit run streamlit_bloomberg_demo.py
"""

import streamlit as st
import pandas as pd
import json
import io
import time

st.set_page_config(page_title="Bloomberg News Demo", layout="wide")
st.title("📰 Bloomberg News Demo — Streamlit")

st.write(
    """
    This demo simulates how a Bloomberg API news feed might look.
    - Use **Demo Mode** for fake/sample news.
    - Use **Bloomberg Mode** if you have Bloomberg `blpapi` access.
    """
)

# Try optional import
try:
    import blpapi  # type: ignore
    HAVE_BLPAPI = True
except Exception:
    HAVE_BLPAPI = False

# Sidebar
st.sidebar.header("Mode")
mode = st.sidebar.selectbox("Select mode", ["Demo Mode", "Bloomberg (blpapi)"])

# --- DEMO MODE ---
if mode == "Demo Mode":
    st.sidebar.info("Run this even without Bloomberg installed.")
    sample_news = [
        {
            "headline": "Global Markets Surge as Tech Leads Gains",
            "source": "Bloomberg",
            "time": "2025-10-31T09:30:00Z",
            "summary": "Technology stocks drove a global rally amid optimism over AI growth.",
            "url": "https://www.bloomberg.com/news/articles/tech-market-surge"
        },
        {
            "headline": "Oil Prices Slip as Supply Concerns Ease",
            "source": "Bloomberg Energy",
            "time": "2025-10-30T20:10:00Z",
            "summary": "Crude oil prices dropped after reports of increased OPEC output.",
            "url": "https://www.bloomberg.com/news/articles/oil-price-slide"
        }
    ]

    uploaded_file = st.sidebar.file_uploader("Upload your JSON news feed (optional)", type=["json"])
    if uploaded_file:
        try:
            sample_news = json.load(uploaded_file)
            st.success("Loaded uploaded JSON successfully.")
        except Exception as e:
            st.error(f"Invalid JSON file: {e}")
            st.stop()

    df = pd.DataFrame(sample_news)
    st.dataframe(df)

    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)
    st.download_button("📥 Download CSV", data=csv_buf.getvalue(), file_name="bloomberg_demo_news.csv", mime="text/csv")

    st.caption("Demo mode: showing sample or uploaded JSON data.")

# --- BLOOMBERG MODE ---
else:
    st.sidebar.info("Requires Bloomberg access and `blpapi` installed.")
    if not HAVE_BLPAPI:
        st.error(
            "❌ `blpapi` not installed. Install via Bloomberg's private repository if you have entitlements.\n\n"
            "Example:\n"
            "`python -m pip install --index-url=https://blpapi.bloomberg.com/repository/releases/python/simple/ blpapi`"
        )
        st.stop()

    host = st.sidebar.text_input("Host", "localhost")
    port = st.sidebar.number_input("Port", min_value=1, max_value=65535, value=8194)
    query = st.sidebar.text_input("Query (for example: EPI OR epidemiology)", "EPI OR epidemiology")

    if st.sidebar.button("Fetch Bloomberg News"):
        import blpapi

        options = blpapi.SessionOptions()
        options.setServerHost(host)
        options.setServerPort(int(port))

        session = blpapi.Session(options)
        if not session.start():
            st.error("Failed to start Bloomberg session.")
            st.stop()

        if not session.openService("//blp/news"):
            st.error("Cannot open //blp/news service.")
            st.stop()

        service = session.getService("//blp/news")
        request = service.createRequest("NewsSearchRequest")
        request.set("query", query)
        request.set("maxResults", 10)

        session.sendRequest(request)
        st.info("Waiting for Bloomberg response...")

        messages = []
        start_time = time.time()
        while True:
            ev = session.nextEvent(500)
            for msg in ev:
                messages.append(str(msg))
            if ev.eventType() == blpapi.Event.RESPONSE:
                break
            if time.time() - start_time > 10:
                break

        session.stop()
        st.success(f"Received {len(messages)} messages from Bloomberg.")

        df = pd.DataFrame({"raw_message": messages})
        st.dataframe(df)

        csv_buf = io.StringIO()
        df.to_csv(csv_buf, index=False)
        st.download_button("📥 Download Bloomberg Data", data=csv_buf.getvalue(), file_name="bloomberg_raw_data.csv")

st.caption("© Streamlit Bloomberg News Demo — for research and educational use.")
