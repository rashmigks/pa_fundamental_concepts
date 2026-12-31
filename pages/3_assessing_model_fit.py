import ast
import math
import operator

import plotly.graph_objects as go
import streamlit as st


def calculate_error(expression, actual, fitted):
    if len(expression) > 120:
        raise ValueError('Keep the error formula under 120 characters.')
    try:
        expression_tree = ast.parse(expression, mode='eval')
    except SyntaxError:
        raise ValueError('Enter a valid arithmetic formula.') from None

    binary_operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
    }
    unary_operators = {ast.UAdd: operator.pos, ast.USub: operator.neg}

    def evaluate(node):
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Name) and node.id in ('actual', 'fitted'):
            return actual if node.id == 'actual' else fitted
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in binary_operators:
            left = evaluate(node.left)
            right = evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError('Use an exponent between -10 and 10.')
            if isinstance(node.op, ast.Div) and right == 0:
                raise ValueError('The formula divides by zero.')
            return binary_operators[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in unary_operators:
            return unary_operators[type(node.op)](evaluate(node.operand))
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == 'abs'
            and len(node.args) == 1
            and not node.keywords
        ):
            return abs(evaluate(node.args[0]))
        raise ValueError(
            'Use actual, fitted, numbers, +, -, *, /, **, and abs(...).'
        )

    try:
        value = evaluate(expression_tree)
    except (ArithmeticError, OverflowError):
        raise ValueError('The formula result is outside the numeric range.') from None
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('The formula must produce a finite number.')
    return value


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
    'Candidate A': (slope, intercept),
    'Candidate B': (1.0, 200.0),
}

fit_results = []
for name, (candidate_slope, candidate_intercept) in candidates.items():
    fit_results.append(
        {
            'name': name,
            'slope': candidate_slope,
            'intercept': candidate_intercept,
        }
    )

st.subheader('Choose how to calculate prediction errors')
selected_candidate = st.selectbox(
    'Candidate model for error calculations',
    [result['name'] for result in fit_results],
)
selected_result = next(
    result for result in fit_results if result['name'] == selected_candidate
)
error_formulas = {
    'Fitted − actual': 'fitted - actual',
    'Actual − fitted': 'actual - fitted',
    'Absolute error': 'abs(fitted - actual)',
    'Squared error': '(fitted - actual) ** 2',
    'Absolute percentage error (%)': 'abs((fitted - actual) / actual) * 100',
}
error_choice = st.selectbox(
    'Error calculation',
    [*error_formulas, 'Custom formula'],
)
if error_choice == 'Custom formula':
    error_formula = st.text_input(
        'Formula',
        value='fitted - actual',
        help=(
            'Use actual and fitted as variables. Supported operators: +, -, *, /, **; '
            'abs(...) is also available.'
        ),
        max_chars=120,
    )
else:
    error_formula = error_formulas[error_choice]

selected_predictions = [
    selected_result['slope'] * spend + selected_result['intercept']
    for spend in prior_spend
]
calculated_errors = None
try:
    calculated_errors = [
        calculate_error(expression=error_formula, actual=actual, fitted=fitted)
        for actual, fitted in zip(actual_wtp, selected_predictions)
    ]
except ValueError as error:
    st.error(f'Unable to calculate errors: {error}')

error_sum = sum(calculated_errors) if calculated_errors is not None else None
error_mean = error_sum / len(calculated_errors) if error_sum is not None else None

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

if calculated_errors is not None:
    error_color = colors[[result['name'] for result in fit_results].index(selected_candidate)]
    error_line_x = []
    error_line_y = []
    error_midpoints = []
    for spend, actual, fitted in zip(prior_spend, actual_wtp, selected_predictions):
        error_line_x.extend([spend, spend, None])
        error_line_y.extend([actual, fitted, None])
        error_midpoints.append((actual + fitted) / 2)
    fig.add_trace(
        go.Scatter(
            x=error_line_x,
            y=error_line_y,
            mode='lines',
            name=f'Prediction errors: {selected_candidate}',
            line=dict(color=error_color, width=2, dash='dot'),
            hoverinfo='skip',
        )
    )
    fig.add_trace(
        go.Scatter(
            x=prior_spend,
            y=error_midpoints,
            mode='markers+text',
            name='Calculated errors',
            marker=dict(color=error_color, size=5),
            text=[f'{value:,.2f}' for value in calculated_errors],
            textposition='middle right',
            textfont=dict(color=error_color, size=11),
            customdata=list(zip(actual_wtp, selected_predictions, calculated_errors)),
            hovertemplate=(
                'Prior spend: $%{x:,.0f}<br>'
                'Actual: $%{customdata[0]:,.2f}<br>'
                'Fitted: $%{customdata[1]:,.2f}<br>'
                'Calculated error: %{customdata[2]:,.4f}<extra></extra>'
            ),
            showlegend=False,
        )
    )
    fig.add_annotation(
        x=0.02,
        y=0.98,
        xref='paper',
        yref='paper',
        xanchor='left',
        yanchor='top',
        text=(
            f'<b>Error summary</b><br>'
            f'Sum: {error_sum:,.4f}<br>'
            f'Mean: {error_mean:,.4f}'
        ),
        align='left',
        bgcolor='white',
        bordercolor='#d0d7de',
        borderwidth=1,
        borderpad=8,
        font=dict(color='#172B4D', size=12),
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
    'Vertical dotted lines connect each actual value to its fitted value for '
    'the selected candidate. Labels show the chosen calculation; hover over a '
    'label for the actual and fitted values. Custom formulas may use actual, '
    'fitted, arithmetic operators, and abs(...).'
)
if calculated_errors is not None:
    st.code(f'error = {error_formula}', language='text')
    st.dataframe(
        [
            {
                'Observation': index,
                'Prior annual spend ($)': spend,
                'Actual WTP ($)': actual,
                'Fitted WTP ($)': round(fitted, 2),
                'Calculated error': round(error_value, 4),
            }
            for index, (spend, actual, fitted, error_value) in enumerate(
                zip(prior_spend, actual_wtp, selected_predictions, calculated_errors),
                start=1,
            )
        ],
        hide_index=True,
        use_container_width=True,
    )
    total_column, average_column = st.columns(2)
    total_column.metric('Sum of calculated errors', f'{error_sum:,.4f}')
    average_column.metric('Average calculated error', f'{error_mean:,.4f}')
    st.caption(
        'The sum and average use the selected calculation as-is; signed errors '
        'can cancel one another.'
    )
