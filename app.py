"""KPI Monitoring & Alert System — Streamlit portfolio application."""
from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).resolve().parent / "data" / "Book.xlsx"
WINDOW = 7
THRESHOLD = 0.20
KPIS = {
    "Revenue": ("Daily_revenue_GBP", "#38BDF8"),
    "Active Users": ("Daily_active_users", "#2DD4BF"),
    "New Investors": ("New_investors", "#818CF8"),
    "Tokens Sold": ("tokens_sold", "#FBBF24"),
}
COLORS = {"Critical": "#F87171", "High": "#FBBF24", "Moderate": "#38BDF8",
          "Low": "#2DD4BF", "Insufficient Data": "#94A3B8"}


def load_data(path=DATA_PATH):
    """Validate the input: one complete observation per consecutive day."""
    data = pd.read_excel(path)
    required = ["Date"] + [item[0] for item in KPIS.values()]
    missing = set(required) - set(data.columns)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    data = data[required].copy()
    data["Date"] = pd.to_datetime(data["Date"], errors="raise").dt.normalize()
    for name in required[1:]:
        data[name] = pd.to_numeric(data[name], errors="raise")
    if data.empty or data.isna().any().any():
        raise ValueError("The dataset is empty or contains missing values.")
    if data["Date"].duplicated().any():
        raise ValueError("Each date must occur exactly once.")
    if (data[required[1:]] < 0).any().any():
        raise ValueError("All KPI values must be non-negative.")
    data = data.sort_values("Date").reset_index(drop=True)
    if len(data) > 1 and not data["Date"].diff().iloc[1:].eq(pd.Timedelta(days=1)).all():
        raise ValueError("The dataset must contain consecutive daily records.")
    return data


def calculate_history(data):
    """Match the Power BI baseline: current day plus previous six days."""
    parts = []
    for kpi, (column, _) in KPIS.items():
        actual = data[column].astype(float)
        baseline = actual.rolling(WINDOW, min_periods=WINDOW).mean()
        deviation = (actual - baseline).div(baseline.where(baseline.ne(0)))
        magnitude = deviation.abs()
        status = pd.Series("Normal", index=data.index)
        status.loc[magnitude.ge(THRESHOLD)] = "Anomaly"
        status.loc[deviation.isna()] = "Insufficient Data"
        severity = pd.Series("Low", index=data.index)
        severity.loc[magnitude.ge(0.10)] = "Moderate"
        severity.loc[magnitude.ge(THRESHOLD)] = "High"
        severity.loc[magnitude.ge(0.30)] = "Critical"
        severity.loc[deviation.isna()] = "Insufficient Data"
        direction = pd.Series("No Change", index=data.index)
        direction.loc[deviation.gt(0)] = "Increase"
        direction.loc[deviation.lt(0)] = "Decrease"
        direction.loc[deviation.isna()] = "Insufficient Data"
        part = pd.DataFrame({
            "Date": data["Date"], "KPI": kpi, "Actual": actual,
            "Baseline": baseline, "Deviation %": deviation,
            "Anomaly Status": status, "Anomaly Severity": severity,
            "Deviation Direction": direction,
        })
        part["Alert Message"] = ""
        for index, row in part.loc[status.eq("Anomaly")].iterrows():
            verb = "decreased" if row["Deviation %"] < 0 else "increased"
            part.loc[index, "Alert Message"] = (
                f"{row['Anomaly Severity']} alert: {kpi} {verb} by "
                f"{abs(row['Deviation %']):.2%} against the 7-day baseline "
                f"on {row['Date']:%d %b %Y}."
            )
        parts.append(part)
    return pd.concat(parts, ignore_index=True).sort_values(["Date", "KPI"])


def summarise(history):
    alerts = history[history["Anomaly Status"].eq("Anomaly")]
    return {
        "total": len(alerts),
        "latest": int(alerts["Date"].eq(history["Date"].max()).sum()),
        "negative": int(alerts["Deviation Direction"].eq("Decrease").sum()),
        "positive": int(alerts["Deviation Direction"].eq("Increase").sum()),
    }


def main():
    import streamlit as st
    import plotly.graph_objects as go

    st.set_page_config(page_title="KPI Monitoring & Alert System", page_icon="📊",
                       layout="wide")
    st.markdown("""
    <style>
    .stApp {background-color:#0B1120;color:#F1F5F9}
    [data-testid="stSidebar"] {background-color:#182235;color:#F1F5F9}
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] p, .stApp h1, .stApp h2, .stApp h3,
    .stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stMarkdownContainer"] p
    {color:#F1F5F9}
    .kpi-card {background:#182235;border:1px solid #334155;border-radius:12px;
      padding:16px;min-height:120px;margin-bottom:10px}
    .kpi-label {font-size:14px;color:#94A3B8}
    .kpi-value {font-size:32px;font-weight:700;color:#F1F5F9;margin:5px 0}
    .kpi-reference {font-size:13px}
    </style>
    """, unsafe_allow_html=True)
    st.title("KPI Monitoring & Alert System")
    st.caption("Executive performance · Rolling baseline monitoring · Anomaly history")
    try:
        data = load_data()
        history = calculate_history(data)
    except (OSError, ValueError, ImportError) as exc:
        st.error(f"Unable to load data: {exc}")
        st.info("Place Book.xlsx in the data folder next to this application.")
        st.stop()

    min_date, max_date = history["Date"].min().date(), history["Date"].max().date()
    selected = st.sidebar.date_input("Date range", value=(min_date, max_date),
                                     min_value=min_date, max_value=max_date)
    st.sidebar.caption("7-day baseline · 20% absolute deviation threshold")
    if not isinstance(selected, (tuple, list)) or len(selected) != 2:
        st.info("Choose both a start date and an end date.")
        st.stop()
    start, end = map(pd.Timestamp, selected)
    # Calculate the baseline before filtering so earlier history remains available.
    view = history[history["Date"].between(start, end)]
    if view.empty:
        st.warning("No data in the selected period.")
        st.stop()
    latest = view[view["Date"].eq(view["Date"].max())].set_index("KPI")

    def card(column, name, value, detail="", color="#F1F5F9"):
        column.markdown(
            f'<div class="kpi-card"><div class="kpi-label">{name}</div>'
            f'<div class="kpi-value" style="color:{color}">{value}</div>'
            f'<div class="kpi-reference">{detail}</div></div>',
            unsafe_allow_html=True,
        )

    def kpi_cards(compare=False):
        for col, kpi in zip(st.columns(4), KPIS):
            row = latest.loc[kpi]
            value = f"£{row['Actual']:,.0f}" if kpi == "Revenue" else f"{row['Actual']:,.0f}"
            detail = ""
            if compare:
                delta = row["Deviation %"]
                if pd.isna(delta):
                    detail = '<span style="color:#94A3B8">Insufficient baseline data</span>'
                else:
                    color = "#F87171" if abs(delta) >= THRESHOLD else "#2DD4BF"
                    status = row["Anomaly Status"]
                    detail = (f'<span style="color:{color}">{delta:+.2%} · {status}</span>'
                              '<br><span style="color:#94A3B8">vs 7-day baseline</span>')
            card(col, f"Latest {kpi}", value, detail)

    def layout(fig, title, height=310):
        fig.update_layout(
            title=title, template="plotly_dark", paper_bgcolor="#182235",
            plot_bgcolor="#182235", font=dict(color="#F1F5F9"),
            margin=dict(l=45,r=22,t=50,b=45), height=height,
            legend=dict(orientation="h", y=-0.24, x=0),
        )
        fig.update_xaxes(gridcolor="#334155")
        fig.update_yaxes(gridcolor="#334155")
        return fig

    def trend(kpi, compare=False):
        series = view[view["KPI"].eq(kpi)].sort_values("Date")
        color = KPIS[kpi][1]
        fig = go.Figure()
        if kpi == "New Investors":
            fig.add_bar(x=series["Date"], y=series["Actual"], name="Actual", marker_color=color)
        else:
            fig.add_scatter(x=series["Date"], y=series["Actual"], name="Actual", mode="lines",
                            line=dict(color=color, width=3))
        if compare:
            fig.add_scatter(x=series["Date"], y=series["Baseline"], name="7-day baseline",
                            mode="lines", line=dict(color="#F1F5F9", dash="dash", width=2),
                            connectgaps=False)
        title = f"{kpi} vs 7-day baseline" if compare else f"{kpi} trend"
        layout(fig, title)
        fig.update_yaxes(tickprefix="£" if kpi == "Revenue" else "")
        fig.update_xaxes(tickformat="%d %b", title=None)
        fig.update_layout(showlegend=compare)
        return fig

    overview, monitoring, centre = st.tabs(
        ["Executive Overview", "KPI Performance Monitoring", "Anomaly & Alert Centre"]
    )
    with overview:
        st.caption(f"Latest observation: {view['Date'].max():%d %b %Y}")
        kpi_cards()
        for i in range(0, 4, 2):
            for col, kpi in zip(st.columns(2), list(KPIS)[i:i+2]):
                col.plotly_chart(trend(kpi), use_container_width=True, key=f"overview_{kpi}")
    with monitoring:
        st.caption("Baseline includes the current day and the previous six days; the first six days have no baseline.")
        kpi_cards(compare=True)
        for i in range(0, 4, 2):
            for col, kpi in zip(st.columns(2), list(KPIS)[i:i+2]):
                col.plotly_chart(trend(kpi, True), use_container_width=True, key=f"monitor_{kpi}")
    with centre:
        stats = summarise(view)
        for col, (label, key, color) in zip(st.columns(4), [
            ("Total Anomalies", "total", "#F87171"),
            ("Latest Day Alerts", "latest", "#F87171"),
            ("Negative Anomalies", "negative", "#F87171"),
            ("Positive Anomalies", "positive", "#2DD4BF"),
        ]):
            card(col, label, stats[key], color=color)
        alerts = view[view["Anomaly Status"].eq("Anomaly")].copy()
        left, right = st.columns(2)
        counts = alerts["KPI"].value_counts().reindex(list(KPIS), fill_value=0).sort_values()
        fig = go.Figure(go.Bar(x=counts.values, y=counts.index, orientation="h",
                               marker_color="#F87171", text=counts.values, textposition="auto"))
        layout(fig, "Anomalies by KPI")
        fig.update_xaxes(dtick=1)
        left.plotly_chart(fig, use_container_width=True, key="anomaly_kpis")
        severity = alerts["Anomaly Severity"].value_counts().reindex(["High","Critical"], fill_value=0)
        fig = go.Figure(go.Pie(labels=severity.index, values=severity.values, hole=0.55,
                               marker_colors=[COLORS[x] for x in severity.index], textinfo="value+percent"))
        layout(fig, "Anomalies by Severity")
        if alerts.empty:
            fig.add_annotation(text="No anomalies", x=0.5, y=0.5, showarrow=False)
        right.plotly_chart(fig, use_container_width=True, key="anomaly_severity")
        st.subheader("Anomaly Alert History")
        one, two = st.columns(2)
        kpis = one.multiselect("KPI filter", list(KPIS), default=[], placeholder="All KPIs")
        severities = two.multiselect("Severity filter", ["High", "Critical"], default=[],
                                    placeholder="All severities")
        if kpis:
            alerts = alerts[alerts["KPI"].isin(kpis)]
        if severities:
            alerts = alerts[alerts["Anomaly Severity"].isin(severities)]
        alerts = alerts.sort_values(["Date", "KPI"], ascending=[False, True])
        columns = ["Date", "KPI", "Actual", "Baseline", "Deviation %", "Anomaly Severity", "Alert Message"]
        display = alerts[columns].copy()
        display["Date"] = display["Date"].dt.strftime("%d %b %Y")
        display["Actual"] = display["Actual"].map(lambda x: f"{x:,.0f}")
        display["Baseline"] = display["Baseline"].map(lambda x: f"{x:,.2f}")
        display["Deviation %"] = display["Deviation %"].map(lambda x: f"{x:+.2%}")
        styled = display.style.map(
            lambda s: f"color:{COLORS.get(s, '#F1F5F9')}", subset=["Anomaly Severity"]
        ).map(lambda s: f"color:{'#F87171' if s.startswith('-') else '#2DD4BF'}",
              subset=["Deviation %"])
        st.dataframe(styled, use_container_width=True, hide_index=True)
        st.download_button("Download filtered alerts (CSV)",
                           display.to_csv(index=False).encode("utf-8"),
                           "kpi_alerts.csv", "text/csv")
        st.caption("Alerts are generated in the report, not sent as live email or push notifications.")

if __name__ == "__main__":
    main()
