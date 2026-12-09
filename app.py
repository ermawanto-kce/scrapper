import streamlit as st
import pandas as pd
from gnews import GNews
from datetime import datetime, timedelta
from io import BytesIO
import plotly.express as px
import matplotlib.pyplot as plt

# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="Google News Scraper",
    page_icon="📰",
    layout="wide"
)

st.title("📰 Google News Scraper")
st.caption("Search Google News by keyword, language and date range")

# =====================================================
# LANGUAGE OPTIONS
# =====================================================

LANGUAGES = {
    "English": "en",
    "Indonesian": "id",
    "Japanese": "ja",
    "Chinese": "zh-CN",
    "German": "de",
    "French": "fr",
    "Spanish": "es"
}

# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.header("Search Settings")

keyword = st.sidebar.text_input(
    "Keyword",
    placeholder="e.g. Komatsu, Caterpillar, Mining"
)

language_name = st.sidebar.selectbox(
    "Language",
    list(LANGUAGES.keys())
)

date_range = st.sidebar.selectbox(
    "Date Range",
    [
        "Last 24 Hours",
        "Last 7 Days",
        "Last 30 Days",
        "Last 90 Days"
    ]
)

max_results = st.sidebar.slider(
    "Maximum Results",
    min_value=10,
    max_value=100,
    value=50,
    step=10
)

search_button = st.sidebar.button("🔎 Search News")

# =====================================================
# HELPERS
# =====================================================

def get_start_date(option):
    now = datetime.now()

    if option == "Last 24 Hours":
        return now - timedelta(days=1)

    elif option == "Last 7 Days":
        return now - timedelta(days=7)

    elif option == "Last 30 Days":
        return now - timedelta(days=30)

    elif option == "Last 90 Days":
        return now - timedelta(days=90)

    return now - timedelta(days=30)


def parse_date(date_str):
    if not date_str:
        return None

    formats = [
        "%a, %d %b %Y %H:%M:%S GMT",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d"
    ]

    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except:
            pass

    return None


def convert_df_to_excel(df):
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="News")

    return output.getvalue()


# =====================================================
# SEARCH PROCESS
# =====================================================

if search_button:

    if keyword.strip() == "":
        st.warning("Please enter a keyword.")
        st.stop()

    language_code = LANGUAGES[language_name]
    start_date = get_start_date(date_range)

    try:
        google_news = GNews(
            language=language_code,
            max_results=max_results
        )

        news = google_news.get_news(keyword)

        data = []

        for item in news:

            title = item.get("title", "")
            publisher = ""

            if isinstance(item.get("publisher"), dict):
                publisher = item["publisher"].get("title", "")
            else:
                publisher = str(item.get("publisher", ""))

            published_date = item.get("published date", "")
            url = item.get("url", "")

            parsed_date = parse_date(published_date)

            if parsed_date:
                if parsed_date < start_date:
                    continue

            data.append(
                {
                    "Title": title,
                    "Publisher": publisher,
                    "Published": parsed_date,
                    "Link": url
                }
            )

        if len(data) == 0:
            st.warning("No news found.")
            st.stop()

        df = pd.DataFrame(data)

        # =================================================
        # FILTERS
        # =================================================

        st.success(f"Found {len(df)} news articles")

        all_publishers = sorted(
            df["Publisher"].dropna().unique().tolist()
        )

        selected_publishers = st.multiselect(
            "Filter Publisher",
            all_publishers,
            default=all_publishers
        )

        if selected_publishers:
            df = df[df["Publisher"].isin(selected_publishers)]

        sort_option = st.radio(
            "Sort",
            ["Newest", "Oldest"],
            horizontal=True
        )

        ascending = True if sort_option == "Oldest" else False

        df = df.sort_values(
            by="Published",
            ascending=ascending
        )

        # =================================================
        # DOWNLOADS
        # =================================================

        col1, col2 = st.columns(2)

        with col1:
            csv = df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "⬇ Download CSV",
                csv,
                file_name="news_results.csv",
                mime="text/csv"
            )

        with col2:
            excel_data = convert_df_to_excel(df)

            st.download_button(
                "⬇ Download Excel",
                excel_data,
                file_name="news_results.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        # =================================================
        # DISPLAY TABLE
        # =================================================

        st.subheader("News Results")

        display_df = df.copy()

        display_df["Published"] = display_df["Published"].astype(str)

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        # =================================================
        # PUBLISHER STATISTICS
        # =================================================

        st.subheader("Publisher Statistics")

        pub_count = (
            df["Publisher"]
            .value_counts()
            .reset_index()
        )

        pub_count.columns = ["Publisher", "Count"]

        fig_pub = px.bar(
            pub_count,
            x="Publisher",
            y="Count",
            title="News by Publisher"
        )

        st.plotly_chart(
            fig_pub,
            use_container_width=True
        )

        # =================================================
        # DAILY TREND
        # =================================================

        st.subheader("Daily News Trend")

        trend_df = df.copy()

        trend_df["Date"] = trend_df["Published"].dt.date

        trend = (
            trend_df
            .groupby("Date")
            .size()
            .reset_index(name="Count")
        )

        if len(trend) > 0:

            fig_trend = px.line(
                trend,
                x="Date",
                y="Count",
                markers=True,
                title="News Trend"
            )

            st.plotly_chart(
                fig_trend,
                use_container_width=True
            )

        # =================================================
        # WORD CLOUD
        # =================================================

        st.subheader("Word Cloud")

        all_titles = " ".join(
            df["Title"]
            .fillna("")
            .astype(str)
            .tolist()
        )

        if all_titles.strip():

            wordcloud = WordCloud(
                width=1200,
                height=600,
                background_color="white"
            ).generate(all_titles)

            fig, ax = plt.subplots(figsize=(12, 6))

            ax.imshow(
                wordcloud,
                interpolation="bilinear"
            )

            ax.axis("off")

            st.pyplot(fig)

        # =================================================
        # RAW DATA
        # =================================================

        with st.expander("Show Raw Data"):
            st.dataframe(df)

    except Exception as e:
        st.error(f"Error: {e}")