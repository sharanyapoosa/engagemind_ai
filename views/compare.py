import pandas as pd
import plotly.express as px
import streamlit as st

METRICS = ["likes", "comments", "shares", "reach"]
st.title("Compare two businesses")
st.caption("Upload one CSV per business with the columns date, platform, likes, comments, shares, reach.")

frames = []
for col, side in zip(st.columns(2), ("A", "B")):
    name = col.text_input(f"Business {side} name", f"Business {side}")
    file = col.file_uploader(f"Business {side} posts", type="csv", key=side)
    if not file:
        continue
    df = pd.read_csv(file).rename(columns=str.lower)
    missing = [c for c in ["date", "platform", *METRICS] if c not in df]
    if missing:
        col.error("Missing columns: " + ", ".join(missing))
        continue
    df[METRICS] = df[METRICS].apply(pd.to_numeric, errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    frames.append(df.assign(business=f"{name} ({side})"))

if len(frames) == 2:
    data = pd.concat(frames)
    platform = st.selectbox("Platform", ["All", *sorted(data.platform.dropna().unique())])
    if platform != "All":
        data = data[data.platform == platform]
    data["interactions"] = data[["likes", "comments", "shares"]].sum(axis=1, min_count=1)
    data["rate"] = data.interactions / data.reach.where(data.reach > 0) * 100
    summary = data.groupby("business").agg(posts=("platform", "size"), avg_reach=("reach", "mean"),
                                           avg_interactions=("interactions", "mean"),
                                           engagement_rate=("rate", "mean")).round(2)
    st.dataframe(summary)
    for metric in ("engagement_rate", "avg_reach", "avg_interactions"):
        st.plotly_chart(px.bar(summary.reset_index(), x="business", y=metric, color="business",
                               title=metric.replace("_", " ").capitalize()))
    st.plotly_chart(px.line(data.sort_values("date"), x="date", y="rate", color="business",
                            title="Engagement rate per post (%)", markers=True))
