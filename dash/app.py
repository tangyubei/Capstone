from dash import Dash, html
import dash_bootstrap_components as dbc
import dash

app = Dash(__name__, title="City Tree Clusters", use_pages=True, external_stylesheets=[dbc.themes.FLATLY])
server = app.server

app.layout = dbc.Container([
    dbc.Nav([
        dbc.NavLink("Distribution", href="/", active="exact", className="nav-item"),
        dbc.NavLink("Comparison", href="/comparison", active="exact", className="nav-item"),
        dbc.NavLink("Methodology", href="/methodology", active="exact", className="nav-item"),
        dbc.NavLink("About", href="/about", active="exact", className="nav-item"),
    ], className="nav-bar", pills=True),
html.H1("Mapping over 5 Million Trees in 63 American Cities"),
    dash.page_container
])

if __name__ == "__main__":
    app.run(debug=True)