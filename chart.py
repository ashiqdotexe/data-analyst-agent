import plotly.express as px

MAX_BARS = 30


def make_chart(result, title: str = ""):
    """Pick a sensible Plotly chart for a result table, or return None."""
    if result is None or result.empty or len(result) < 2:
        return None

    num_cols = list(result.select_dtypes(include="number").columns)
    date_cols = list(result.select_dtypes(include=["datetime", "datetimetz"]).columns)
    label_cols = [c for c in result.columns if c not in num_cols and c not in date_cols]

    if not num_cols:
        return None
    y = num_cols[0]

    # Trend over time: line chart
    if date_cols:
        x = date_cols[0]
        fig = px.line(result.sort_values(x), x=x, y=y, markers=True, title=title)

    # Comparison between categories: bar chart
    elif label_cols:
        x = label_cols[0]
        if len(result) > MAX_BARS:
            return None
        data = result.sort_values(y, ascending=False)
        if len(data) > 8:  # many bars: horizontal reads better
            fig = px.bar(data, x=y, y=x, orientation="h", title=title)
            fig.update_yaxes(autorange="reversed")
        else:
            fig = px.bar(data, x=x, y=y, title=title)
    else:
        return None

    fig.update_layout(template="plotly_white", title_x=0.5)
    return fig