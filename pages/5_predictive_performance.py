import csv
import hashlib
import io
import math
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.append(str(root_dir))

from common.core import ID, TARGET, load


def parse_team_predictions(text, validation_ids):
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError('Paste a table with a header row and predicted values.')

    delimiter = '\t' if '\t' in lines[0] else ','
    rows = [
        [cell.strip() for cell in row]
        for row in csv.reader(io.StringIO(text), delimiter=delimiter)
        if any(cell.strip() for cell in row)
    ]
    if not rows:
        raise ValueError('Paste a table with a header row and predicted values.')
    headers = rows[0]
    has_ids = headers[0].casefold() in (
        'customer_id',
        'id',
        'observation',
        'observation_number',
    )
    team_names = headers[1:] if has_ids else headers
    if not team_names or any(not name for name in team_names):
        raise ValueError('Every prediction column needs a team or model name.')
    if len({name.casefold() for name in team_names}) != len(team_names):
        raise ValueError('Team or model names must be unique.')
    if len(rows) < 2:
        raise ValueError('No predicted-value rows found.')
    if any(len(row) != len(headers) for row in rows[1:]):
        raise ValueError('Every row must contain one value per column.')

    ids = [row[0] for row in rows[1:]] if has_ids else None
    if ids and any(not observation_id for observation_id in ids):
        raise ValueError('Customer IDs cannot be empty.')
    if ids and len(set(ids)) != len(ids):
        raise ValueError('Customer IDs must be unique.')
    if ids and set(ids) != set(validation_ids):
        raise ValueError('Customer IDs must match the validation observations.')
    if len(rows) - 1 != len(validation_ids):
        raise ValueError(f'Each model must have {len(validation_ids)} predictions.')

    offset = 1 if has_ids else 0
    predictions = {}
    for column, team in enumerate(team_names):
        try:
            values = [float(row[column + offset]) for row in rows[1:]]
        except ValueError:
            raise ValueError(f'Predictions for {team} must be numeric.') from None
        if any(not math.isfinite(value) or value < 0 for value in values):
            raise ValueError(
                f'Predictions for {team} must be finite, nonnegative amounts.'
            )
        if ids:
            values_by_id = dict(zip(ids, values))
            values = [values_by_id[customer_id] for customer_id in validation_ids]
        predictions[team] = values
    return predictions


st.set_page_config(page_title='BAN 840 | Predictive Performance', layout='wide')
st.title('Predictive performance on validation data')

validation = load(root_dir / 'data' / 'validation.csv')
if TARGET not in validation:
    raise ValueError(f'The validation data must include {TARGET}.')
actual = pd.to_numeric(validation[TARGET], errors='coerce').tolist()
if any(pd.isna(value) or not math.isfinite(value) for value in actual):
    raise ValueError(f'Validation values in {TARGET} must be finite numbers.')
validation_ids = validation[ID].astype(str).tolist()

st.caption(
    f'Actual annual willingness to pay is loaded from validation.csv '
    f'({len(actual)} observations). Paste team predictions in validation row order, '
    'or include customer_id as the first column to match and reorder them automatically.'
)

if 'predictive_performance_teams' not in st.session_state:
    st.session_state.predictive_performance_teams = {}

predictions_text = st.text_area(
    'Paste predicted values for all teams',
    height=180,
    help=(
        'Use a header row with one column per team or model. You may include '
        'customer_id as the first column. Tab-separated Excel data and CSV are supported.'
    ),
    key='predictive_performance_predictions',
)
if st.button('Add / replace all team predictions'):
    try:
        st.session_state.predictive_performance_teams = parse_team_predictions(
            predictions_text, validation_ids
        )
        st.success(
            f'Loaded predictions for '
            f'{len(st.session_state.predictive_performance_teams)} teams.'
        )
    except ValueError as error:
        st.error(str(error))

teams = st.session_state.predictive_performance_teams
ensemble_choice = st.session_state.get('predictive_performance_ensemble', 'No')
show_ensemble = ensemble_choice == 'Yes' and bool(teams)

selected_teams = []
if teams:
    team_names = list(teams)
    team_signature = hashlib.sha256('\0'.join(team_names).encode()).hexdigest()[:12]
    selected_teams = st.multiselect(
        'Team models to display',
        team_names,
        default=team_names,
        key=f'predictive_performance_selected_{team_signature}',
    )

metrics = {
    team: math.sqrt(
        sum(
            (prediction - observed) ** 2
            for prediction, observed in zip(values, actual)
        )
        / len(actual)
    )
    for team, values in teams.items()
}
ensemble_values = []
ensemble_rmse = None
if teams:
    ensemble_values = [
        sum(teams[team][index] for team in teams) / len(teams)
        for index in range(len(actual))
    ]
    ensemble_rmse = math.sqrt(
        sum(
            (prediction - observed) ** 2
            for prediction, observed in zip(ensemble_values, actual)
        )
        / len(actual)
    )

observation_numbers = list(range(1, len(actual) + 1))
fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=observation_numbers,
        y=actual,
        mode='markers',
        name='Actual',
        marker=dict(color='#172B4D', size=10, symbol='circle'),
    )
)
colors = ['#0078D4', '#E66C37', '#107C41', '#8B5CF6', '#D13438', '#B8860B', '#008B8B']
symbols = ['diamond', 'square', 'triangle-up', 'x', 'star', 'cross', 'triangle-down']
for index, team in enumerate(teams):
    if team not in selected_teams:
        continue
    fig.add_trace(
        go.Scatter(
            x=observation_numbers,
            y=teams[team],
            mode='markers',
            name=team,
            marker=dict(
                color=colors[index % len(colors)],
                symbol=symbols[index % len(symbols)],
                size=9,
            ),
            opacity=0.78,
        )
    )
if show_ensemble:
    fig.add_trace(
        go.Scatter(
            x=observation_numbers,
            y=ensemble_values,
            mode='lines+markers',
            name='Ensemble (all teams)',
            line=dict(color='#172B4D', width=3),
            marker=dict(size=6),
        )
    )

annotations = [f'{team} RMSE: ${metrics[team]:,.2f}' for team in selected_teams]
if show_ensemble:
    annotations.append(f'Ensemble RMSE: ${ensemble_rmse:,.2f}')
if annotations:
    fig.add_annotation(
        x=0.01,
        y=0.99,
        xref='paper',
        yref='paper',
        text='<br>'.join(annotations),
        showarrow=False,
        align='left',
        xanchor='left',
        yanchor='top',
        bgcolor='rgba(255,255,255,0.85)',
        bordercolor='#d9e0e8',
        borderwidth=1,
    )
fig.update_layout(
    height=540,
    xaxis_title='Validation observation #',
    yaxis_title='Annual willingness to pay ($)',
    plot_bgcolor='white',
    legend_title='Actual / predicted series',
)
fig.update_xaxes(showgrid=True, gridcolor='#e1e7ee')
fig.update_yaxes(showgrid=True, gridcolor='#e1e7ee')
st.plotly_chart(fig, use_container_width=True)
st.caption(
    'RMSE is calculated across all validation observations, regardless of which models are shown.'
)

if teams:
    comparison = [
        {'Model': team, 'RMSE ($)': rmse, 'Observations': len(actual)}
        for team, rmse in metrics.items()
    ]
    if show_ensemble:
        comparison.append(
            {
                'Model': 'Ensemble (all teams)',
                'RMSE ($)': ensemble_rmse,
                'Observations': len(actual),
            }
        )
    comparison = pd.DataFrame(comparison).sort_values('RMSE ($)', ignore_index=True)
    st.dataframe(
        comparison,
        hide_index=True,
        use_container_width=True,
        column_config={'RMSE ($)': st.column_config.NumberColumn(format='$%.2f')},
    )
else:
    st.info('Paste team predictions to compare model performance.')

st.radio(
    "Show the ensemble model, which averages all teams' predictions?",
    ['No', 'Yes'],
    horizontal=True,
    key='predictive_performance_ensemble',
    disabled=not teams,
)
st.subheader('Discussion questions')
st.markdown(
    '- How confident are you in your model\'s predictions?\n'
    '- If the model predicts $85, what can we conclude about the customer’s willingness to pay?\n'
    '- How can we incorporate the estimation uncertainty into our results and decisions?\n'
)
