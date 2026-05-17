from dash import html, dcc, Input, Output, callback, register_page, State, ctx, no_update
import plotly.express as px
from pages.palette import df, mapbox_token, color_map_global
import plotly.graph_objects as go
import requests

register_page(__name__, path="/")

df = df.dropna(subset=["latitude", "longitude"])

## THIS IS A PATCH FOR FRIDAY, RENAME CITIES
city_rename_map = {
    "NewYork": "New York",
    "DesMoines": "Des Moines",
    "AuroraCO": "Aurora",
    "CapeCoral": "Cape Coral",
    "ColoradoSprings": "Colorado Springs",
    "GardenGrove": "Garden Grove",
    "HuntingtonBeach": "Huntington Beach",
    "LasVegas": "Las Vegas",
    "LosAngeles": "Los Angeles",
    "OklahomaCity": "Oklahoma City",
    "OverlandPark": "Overland Park",
    "RanchoCucamonga": "Rancho Cucamonga",
    "SanDiego": "San Diego",
    "SanFrancisco": "San Francisco",
    "SanJose": "San Jose",
    "SantaRosa": "Santa Rosa",
    "SiouxFalls": "Sioux Falls",
    "StLouis": "St. Louis",
    "WashingtonDC": "Washington DC",
}

df["greater_metro"] = df["greater_metro"].replace(city_rename_map)

# GLOBAL VAR
COLOR_BY_MAP = {
    "Genus": "genus",
    "Tree Condition": "tree_condition",
    "Native/Introduced": "native",
}

GENUS_COL = "common_genus" if "common_genus" in df.columns else "genus"

city_options = sorted([c for c in df["greater_metro"].dropna().unique()])
default_city = "Albuquerque"

# LAYOUT
layout = html.Div(
    [
        dcc.Store(id="view-state"),
        html.Div([
            html.P("""This interactive map allows you to explore biodiversity in U.S. cities and visualize
            cluster behavior. A cluster is defined as a group of five or more trees of the same genus located within
            80 meters of each other—roughly the length of a city block. You can also view details about individual trees,
            including their health, species, and whether they occur naturally. Together, these visualizations provide a
            nuanced view of the spatial distribution of urban trees and can guide landscapers in selecting and planting species
            that enhance resilience against pests, enrich local habitats, and reduce reliance on introduced species.
            """,
                   className="about-text"),
            html.P([
                "Credits: ",
                html.A("Dataset", href="https://datadryad.org/dataset/doi:10.5061/dryad.2jm63xsrf", target="_blank"),
                " | ",
                html.A("Further Reading", href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9578703/", target="_blank"),
            ], className="about-text", style={"marginTop": "1rem"}),
            html.Div(
                [
                    html.Div("City", style={"fontWeight": 600, "marginBottom": "0.25rem"}),
                    dcc.Dropdown(
                        id="city-dropdown",
                        options=[{"label": c, "value": c} for c in city_options],
                        value=default_city,
                        clearable=False,
                    ),
                ],
                style={"padding": "0.75rem", "width": "50%"},
            ),
            html.Div(
                [
                    html.Div("Color by", style={"fontWeight": 600, "marginBottom": "0.25rem"}),
                    dcc.Dropdown(
                        id="map-dropdown",
                        options=list(COLOR_BY_MAP.keys()),
                        value="Genus",
                        clearable=False,
                    ),
                ],
                style={"padding": "0.75rem", "paddingTop": 0, "width": "50%"},
            ),
            dcc.Graph(id="graph"),
            dcc.RadioItems(
                id="sync-toggle",
                options=[
                    {"label": "Sync maps", "value": "on"},
                    {"label": "Don't sync maps",  "value": "off"},
                ],
                value="on",
                inline=False,
                style={"margin": "0 4rem"},
                labelStyle={"display": "inline-flex", "alignItems": "center", "gap": "8px", "marginRight": "18px"},
                inputStyle={"marginRight": "6px"},
            ),
            dcc.Graph(
                id="map-top",
                style={"height": "60vh"},
                config={"scrollZoom": True},
            ),
            dcc.Graph(
                id="map-bottom",
                style={"height": "60vh", "width": "100%", "padding": 0, "margin": 0},
                config={"scrollZoom": True},
            ),
        ], style={
            "border": "1px solid gray",
            "borderRadius": "12px",
            "padding": "16px",
            "margin": "16px",
        })
    ]
)

@callback(
    Output("view-state", "data"),
    Input("map-top", "relayoutData"),
    Input("map-bottom", "relayoutData"),
    Input("sync-toggle", "value"),
    prevent_initial_call=True,
)
def update_view_state(relayout_top, relayout_bottom, sync_toggle):
    if sync_toggle == "off":
        return no_update
    trigger = ctx.triggered_id
    if trigger == "map-top":
        return {"view": get_view(relayout_top), "src": "top"}
    if trigger == "map-bottom":
        return {"view": get_view(relayout_bottom), "src": "bottom"}
    return no_update

@callback(
    Output("map-top", "figure",  allow_duplicate=True),
    Output("map-bottom", "figure",  allow_duplicate=True),
    Input("view-state", "data"),
    State("map-top", "figure"),
    State("map-bottom", "figure"),
    prevent_initial_call=True,
)
def update_view(state, map_top_cur, map_bottom_cur):
    if not map_top_cur or not map_bottom_cur:
        return no_update, no_update

    src = state.get("src")
    view = state["view"]
    if src == "top":
        bottom_out = apply_view(map_bottom_cur, view)
        return no_update, bottom_out
    elif src == "bottom":
        top_out = apply_view(map_top_cur, view)
        return top_out, no_update

    return no_update, no_update

@callback(
    Output("map-top", "figure"),
    Output("graph", "figure"),
    Output("map-bottom", "figure"),
    Input("map-dropdown", "value"),
    Input("city-dropdown", "value"),
)
def update_output(color_by, city_value):
    df_city = df[df["greater_metro"] == city_value].copy()

    # Helper variables
    condition = COLOR_BY_MAP.get(color_by)
    if condition == "genus":
        grouping = [GENUS_COL, "genus"]
    else:
        grouping = condition

    # -------- COLOR MAP

    df_counts = (
        df[df["greater_metro"] == city_value]  # filter if needed
        .groupby(grouping)
        .size()
        .reset_index(name="count")
    )
    city_center = get_city_coords(city_value)
    print(city_value, city_center)
    pie_fig = get_pie_chart(df_counts, condition, city_value)
    fig_map = get_tree_map(df_city, condition, city_value, city_center)
    fig_cluster = get_cluster_map(df_city, city_value, city_center)

    return fig_map, pie_fig, fig_cluster

def get_pie_chart(df_counts, condition, city_value):
    # -------- pie --------
    pie_fig = px.pie(
        df_counts,
        values="count",
        names=GENUS_COL if condition == "genus" else condition,
        hole=.3,
        color=condition,
        color_discrete_map=color_map_global,
    )
    pie_fig.update_traces(
        textinfo="none",
        hovertemplate="%{label}: %{percent}<extra></extra>"
    )
    pie_fig.update_layout(showlegend=False,
                          title=dict(text=f"Breakdown of Tree Types in {city_value}",
                                     x=0.5,
                                     xanchor="center",
                                     yanchor="top",
                                     font=dict(size=12),
                                     ),
                          )
    return pie_fig

def get_tree_map(df_city, condition, city_value, city_center):
    # -------- tree map
    fig_map = px.scatter_mapbox(
        df_city,
        lat="latitude",
        lon="longitude",
        color=condition,
        height=650,
        color_discrete_map=color_map_global,
        custom_data=["common_genus", "address", "common_name", "scientific_name"],
    )
    fig_map.update_traces(marker=dict(size=4),
                          text=None,
                          hovertemplate=(
                              "%{customdata[0]}"
                              "<br>%{customdata[1]}"
                              "<br>%{customdata[2]}"
                              "<br><i>%{customdata[3]}</i>"
                              "<extra></extra>"
                          ),
                          )
    fig_map.update_layout(mapbox_style="mapbox://styles/mapbox/streets-v12",
                          mapbox_accesstoken=mapbox_token,
                          mapbox_zoom=12,
                          showlegend=False,
                          mapbox_center=city_center,
                          title=dict(
                              text=f"Tree Map of {city_value}",
                              x=0.5, xanchor="center",
                              y=0.98, yanchor="top",
                              font=dict(size=14),
                          ),
                          margin=dict(l=0, r=0, t=60, b=0),
                          )

    return fig_map

def get_cluster_map(df_city, city_value, city_center):
    # -------- cluster map
    cent = clusters_to_centroids(df_city)
    fig_cluster = px.scatter_mapbox(
        cent, lat="cy", lon="cx",
        size="size", size_max=30,
        hover_data={"size": True, "cx": False, "cy": False, "genus": False, "common_genus": True},
        color="genus",
        height=650,
        color_discrete_map=color_map_global,
        custom_data=["common_genus", "size"],
    )

    fig_cluster.update_traces(
        text=None,
        hovertemplate=(
            "%{customdata[0]}</b>"
            "<br>Cluster size: %{customdata[1]}"
            "<extra></extra>"
        ),
    )
    fig_cluster.update_layout(
        mapbox_style="mapbox://styles/mapbox/streets-v12",
        mapbox_accesstoken=mapbox_token,
        mapbox_zoom=12,
        showlegend=False,
        mapbox_center=city_center,
        title=dict(
            text=f"Tree Clusters in {city_value}",
            x=0.5, xanchor="center",
            y=0.98, yanchor="top",
            font=dict(size=14),
        ),
        margin=dict(l=0, r=0, t=60, b=60),
    )
    return fig_cluster

def clusters_to_centroids(df_city):
    dfc = df_city[df_city["cluster"] >= 0]
    g = (
        dfc.groupby("cluster", as_index=False)
        .agg(cx=("longitude", "mean"), cy=("latitude", "mean"), size=("cluster", "size"), genus=("genus", "first"),
             common_genus=("common_genus", "first"))
    )
    return g

def get_view(relayout):
    center = relayout.get("mapbox.center")

    zoom = relayout.get("mapbox.zoom")
    bearing = relayout.get("mapbox.bearing")
    pitch = relayout.get("mapbox.pitch")

    return {"center": center, "zoom": zoom, "bearing": bearing, "pitch": pitch}

def apply_view(fig_dict, view):
    fig = go.Figure(fig_dict)
    updates = {}
    updates["mapbox_center"] = view["center"]
    updates["mapbox_zoom"]  = view["zoom"]
    updates["mapbox_bearing"] = view["bearing"]
    updates["mapbox_pitch"] = view["pitch"]
    fig.update_layout(**updates)
    return fig


def get_city_coords(city):
    url = f"https://api.mapbox.com/geocoding/v5/mapbox.places/{city}.json"
    params = {"access_token": mapbox_token, "limit": 1, "types": "place"}
    resp = requests.get(url, params=params).json()

    if not resp["features"]:
        return None

    lon, lat = resp["features"][0]["center"]
    return {"lon": lon, "lat": lat}