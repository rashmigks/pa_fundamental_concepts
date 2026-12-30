import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='BAN 840 | Assessing Model Fit', layout='wide')
st.title('Assessing model fit')
st.caption(
    'Compare two candidate linear models predicting annual willingness to pay '
    'from prior annual spend.'
)

prior_spend = [1000, 1500, 2000, 2500, 3000]
actual_wtp = [1300, 1600, 2200, 2450, 3100]

# Candidate A is the ordinary least-squares line through all five observations.
x_mean = sum(prior_spend) / len(prior_spend)
y_mean = sum(actual_wtp) / len(actual_wtp)
slope = sum(
    (x - x_mean) * (y - y_mean)
    for x, y in zip(prior_spend, actual_wtp)
) / sum((x - x_mean) ** 2 for x in prior_spend)
intercept = y_mean - slope * x_mean

# Candidate B is an alternative line, provided to compare its residual errors.
candidates = {
    'Candidate A (least squares)': (slope, intercept),
    'Candidate B (alternative)': (1.0, 200.0),
}

fit_results = []
for name, (candidate_slope, candidate_intercept) in candidates.items():
    predictions = [
        candidate_slope * x + candidate_intercept for x in prior_spend
    ]
    rmse = (
        sum((actual - predicted) ** 2 for actual, predicted in zip(actual_wtp, predictions))
        / len(actual_wtp)
    ) ** 0.5
    fit_results.append(
        {
            'name': name,
            'slope': candidate_slope,
            'intercept': candidate_intercept,
            'rmse': rmse,
        }
    )

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=prior_spend,
        y=actual_wtp,
        mode='markers',
        name='Actual observations',
        marker=dict(color='#172B4D', size=11),
    )
)
line_x = [min(prior_spend), max(prior_spend)]
colors = ['#0078D4', '#E66C37']
for result, color in zip(fit_results, colors):
    line_y = [
        result['slope'] * x + result['intercept']
        for x in line_x
    ]
    fig.add_trace(
        go.Scatter(
            x=line_x,
            y=line_y,
            mode='lines',
            name=result['name'],
            line=dict(color=color, width=3),
        )
    )

fig.update_layout(
    height=540,
    xaxis_title='Prior annual spend ($)',
    yaxis_title='Annual willingness to pay ($)',
    plot_bgcolor='white',
    legend_title='Observations and candidate models',
)
fig.update_xaxes(showgrid=True, gridcolor='#e1e7ee')
fig.update_yaxes(showgrid=True, gridcolor='#e1e7ee')
st.plotly_chart(fig, use_container_width=True)

st.subheader('Regression equations')
for result in fit_results:
    st.markdown(
        f"**{result['name']}:** "
        f"Predicted WTP = {result['slope']:.2f} × prior spend "
        f"{result['intercept']:+,.2f}"
    )

st.subheader('Compare prediction errors')
st.caption(
    'Candidate B is an alternative comparison line. RMSE summarizes how far '
    'predictions are from actual values; lower RMSE indicates a closer fit '
    'for these observations.'
)
st.dataframe(
    [
        {'Candidate': result['name'], 'RMSE ($)': round(result['rmse'], 2)}
        for result in fit_results
    ],
    hide_index=True,
    use_container_width=True,
)
