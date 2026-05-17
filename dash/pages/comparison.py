from dash import html, register_page, dcc
import plotly.express as px
from pages.palette import df, color_map_global

register_page(__name__, path="/comparison")

# --- BAR CHART DF
counts = (
    df.groupby(["greater_metro", "genus"])
      .size()
      .reset_index(name="count")
      .sort_values(["greater_metro", "count"], ascending=[True, False])
)

# --- HISTOGRAM DF
GENUS_COL = "common_genus" if "common_genus" in df.columns else "genus"

cluster_sizes = (
    df.groupby(["greater_metro", GENUS_COL], as_index=False)
          .agg(
              size=("cluster", "size"),
              genus=("genus", lambda x: x.value_counts().idxmax())
          )
)

top3 = (
    cluster_sizes
    .sort_values(["greater_metro", "size"], ascending=[True, False])
    .groupby("greater_metro", as_index=False)
    .head(3)
    .reset_index(drop=True)
)

# --- BAR CHART
fig_bar = px.bar(
    counts,
    x="greater_metro",
    y="count",
    color="genus",
    title="Tree Counts by City and Genus",
    height=650,
    color_discrete_map=color_map_global,
)
fig_bar.update_traces(marker_line_width=0)
fig_bar.update_layout(
    plot_bgcolor='rgba(0, 0, 0, 0)',
)

fig_bar.update_layout(barmode="stack", barnorm="percent", xaxis_title="City", yaxis_title="Count", showlegend=False)

fig_hist = px.histogram(top3, x="greater_metro", y="size", nbins=40,
             color='common_genus', barmode='group',
             height=650,
             log_y=True,
             color_discrete_map=color_map_global,)
fig_hist.update_layout(showlegend=False, bargap=0, bargroupgap=0)

layout = html.Div([
    dcc.Graph(figure=fig_bar),
    dcc.Graph(figure=fig_hist),
    ], style={
    "border": "1px solid gray",
    "borderRadius": "12px",
    "padding": "16px",
    "margin": "16px",
}
)

