
import pandas as pd
from dash import Dash, html, dcc, Input, Output, dash_table
import plotly.express as px

df = pd.read_csv("loan_data.csv")
df.columns = [c.strip() for c in df.columns]

for c in ["Income", "Loan_Amount", "Debts"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")

df = df.dropna()
df["DTI"] = df["Debts"] / df["Income"]

app = Dash(__name__)
server = app.server

theme = {
    "bg": "#0f172a",
    "card": "#1e293b",
    "text": "#f8fafc",
    "accent": "#8b5cf6"
}

def card(title, value):
    return html.Div([
        html.P(title, className="card-title"),
        html.H2(value, className="card-value")
    ], className="kpi-card")

app.layout = html.Div(className="main-container", children=[

    html.Div(className="sidebar", children=[
        html.H1("LoanIQ", className="logo"),

        html.H3("Filters"),

        html.Label("Loan Status"),
        dcc.Dropdown(
            id="status",
            options=[{"label":"All","value":"All"}] +
                    [{"label":x,"value":x} for x in df["Loan_Status"].unique()],
            value="All",
            clearable=False
        ),

        html.Br(),

        html.Label("Gender"),
        dcc.Dropdown(
            id="gender",
            options=[{"label":"All","value":"All"}] +
                    [{"label":x,"value":x} for x in df["Gender"].unique()],
            value="All",
            clearable=False
        ),

        html.Br(),

        html.Label("Income Range"),
        dcc.RangeSlider(
            id="income",
            min=int(df["Income"].min()),
            max=int(df["Income"].max()),
            value=[int(df["Income"].min()), int(df["Income"].max())],
            tooltip={"placement": "bottom"}
        )
    ]),

    html.Div(className="content", children=[

        html.Div([
            html.H1("Loan Risk & Approval Dashboard", className="title"),
            html.P("Professional fintech analytics dashboard", className="subtitle")
        ]),

        html.Div(id="kpis", className="kpi-container"),

        html.Div(className="chart-grid", children=[
            dcc.Graph(id="bar"),
            dcc.Graph(id="scatter"),
            dcc.Graph(id="hist"),
            dcc.Graph(id="box"),
        ]),

        html.Div(className="table-card", children=[
            html.H3("Applicant Records"),
            dash_table.DataTable(
                id="table",
                page_size=8,
                style_table={"overflowX":"auto"},
                style_header={
                    "backgroundColor":"#111827",
                    "color":"white",
                    "fontWeight":"bold"
                },
                style_cell={
                    "backgroundColor":"#1e293b",
                    "color":"white",
                    "border":"1px solid #334155",
                    "textAlign":"center",
                    "padding":"10px"
                }
            )
        ]),

        html.Div(id="insight-box", className="insight-box")
    ])
])

@app.callback(
    Output("kpis","children"),
    Output("bar","figure"),
    Output("scatter","figure"),
    Output("hist","figure"),
    Output("box","figure"),
    Output("table","data"),
    Output("table","columns"),
    Output("insight-box","children"),
    Input("status","value"),
    Input("gender","value"),
    Input("income","value")
)
def update(status, gender, income_range):

    dff = df.copy()

    if status != "All":
        dff = dff[dff["Loan_Status"] == status]

    if gender != "All":
        dff = dff[dff["Gender"] == gender]

    dff = dff[
        (dff["Income"] >= income_range[0]) &
        (dff["Income"] <= income_range[1])
    ]

    total = len(dff)
    avg_income = round(dff["Income"].mean(), 1) if total else 0
    approval = round(
        (dff["Loan_Status"].str.lower() == "approved").mean() * 100, 1
    ) if total else 0

    avg_loan = round(dff["Loan_Amount"].mean(), 1) if total else 0

    kpis = [
        card("Total Applicants", total),
        card("Average Income", f"${avg_income}"),
        card("Approval Rate", f"{approval}%"),
        card("Average Loan", f"${avg_loan}")
    ]

    common_layout = dict(
        template="plotly_dark",
        paper_bgcolor="#1e293b",
        plot_bgcolor="#1e293b",
        font=dict(color="white")
    )

    fig_bar = px.bar(
        dff,
        x="Loan_Status",
        color="Loan_Status",
        title="Loan Approval Distribution"
    )
    fig_bar.update_layout(**common_layout)

    fig_scatter = px.scatter(
        dff,
        x="Income",
        y="Loan_Amount",
        color="Loan_Status",
        size="DTI",
        hover_data=["Gender"]
    )
    fig_scatter.update_layout(**common_layout)

    fig_hist = px.histogram(
        dff,
        x="Income",
        nbins=25,
        color="Loan_Status",
        title="Income Distribution"
    )
    fig_hist.update_layout(**common_layout)

    fig_box = px.box(
        dff,
        x="Loan_Status",
        y="Income",
        color="Loan_Status",
        title="Income vs Loan Status"
    )
    fig_box.update_layout(**common_layout)

    columns = [{"name": i, "id": i} for i in dff.columns]
    data = dff.head(50).to_dict("records")

    if approval < 50:
        insight = "⚠️ Approval rates are currently low. Most applicants may not meet lending criteria."
    else:
        insight = "✅ Approval rates are healthy. Applicants generally meet risk requirements."

    return kpis, fig_bar, fig_scatter, fig_hist, fig_box, data, columns, insight

if __name__ == "__main__":
    app.run(debug=True)
