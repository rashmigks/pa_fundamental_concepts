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

st.subheader('Select candidate models and error calculation')
selected_models = st.multiselect(
    'Candidate models to display',
    [result['name'] for result in fit_results],
    default=[],
    help='Leave this empty to show only the actual observations.',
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
    ['Select an error calculation', *error_formulas, 'Custom formula'],
    index=0,
    key='error_calculation_choice',
)
if error_choice == 'Select an error calculation':
    error_formula = None
elif error_choice == 'Custom formula':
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

selected_results = [
    result for result in fit_results if result['name'] in selected_models
]
predictions_by_model = {
    result['name']: [
        result['slope'] * spend + result['intercept'] for spend in prior_spend
    ]
    for result in selected_results
}
errors_by_model = {}
if error_formula is not None:
    try:
        for result in selected_results:
            predictions = predictions_by_model[result['name']]
            errors = [
                calculate_error(expression=error_formula, actual=actual, fitted=fitted)
                for actual, fitted in zip(actual_wtp, predictions)
            ]
            error_sum = sum(errors)
            errors_by_model[result['name']] = {
                'errors': errors,
                'sum': error_sum,
                'mean': error_sum / len(errors),
            }
    except ValueError as error:
        errors_by_model = None
        st.error(f'Unable to calculate errors: {error}')

if selected_results:
    st.subheader('Regression equations')
    for result in selected_results:
        st.markdown(
            f"**{result['name']}:** "
            f"Predicted WTP = {result['slope']:.2f} × prior spend "
            f"{result['intercept']:+,.2f}"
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
    if result['name'] not in selected_models:
        continue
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

if errors_by_model:
    for model_index, result in enumerate(fit_results):
        model_name = result['name']
        if model_name not in errors_by_model:
            continue
        error_color = colors[model_index]
        predictions = predictions_by_model[model_name]
        calculated_errors = errors_by_model[model_name]['errors']
        error_line_x = []
        error_line_y = []
        error_midpoints = []
        for spend, actual, fitted in zip(prior_spend, actual_wtp, predictions):
            error_line_x.extend([spend, spend, None])
            error_line_y.extend([actual, fitted, None])
            error_midpoints.append((actual + fitted) / 2)
        fig.add_trace(
            go.Scatter(
                x=error_line_x,
                y=error_line_y,
                mode='lines',
                name=f'Prediction errors: {model_name}',
                line=dict(color=error_color, width=2, dash='dot'),
                hoverinfo='skip',
            )
        )
        text_position = (
            'middle left' if len(errors_by_model) > 1 and model_index == 0
            else 'middle right'
        )
        fig.add_trace(
            go.Scatter(
                x=prior_spend,
                y=error_midpoints,
                mode='markers+text',
                name=f'Calculated errors: {model_name}',
                marker=dict(color=error_color, size=5),
                text=[f'{value:,.2f}' for value in calculated_errors],
                textposition=text_position,
                textfont=dict(color=error_color, size=11),
                customdata=list(zip(actual_wtp, predictions, calculated_errors)),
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
        text='<b>Error summary</b><br>' + '<br>'.join(
            f'{name}: sum {values["sum"]:,.2f}, mean {values["mean"]:,.2f}'
            for name, values in errors_by_model.items()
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

st.subheader('Compare prediction errors')
st.caption(
    'Vertical dotted lines connect actual values to fitted values for the '
    'selected candidates. Labels show the chosen calculation; hover over a '
    'label for actual and fitted values. Custom formulas may use actual, '
    'fitted, arithmetic operators, and abs(...).'
)
if not selected_models:
    st.caption('Select one or both candidate models to display their errors.')
elif error_formula is None:
    st.caption('Select an error calculation to display residuals and summaries.')
elif errors_by_model is not None:
    st.code(f'error = {error_formula}', language='text')
    st.dataframe(
        [
            {
                'Candidate': result['name'],
                'Observation': index,
                'Prior annual spend ($)': spend,
                'Actual WTP ($)': actual,
                'Fitted WTP ($)': round(fitted, 2),
                'Calculated error': round(error_value, 4),
            }
            for result in selected_results
            for index, (spend, actual, fitted, error_value) in enumerate(
                zip(
                    prior_spend,
                    actual_wtp,
                    predictions_by_model[result['name']],
                    errors_by_model[result['name']]['errors'],
                ),
                start=1,
            )
        ],
        hide_index=True,
        use_container_width=True,
    )
    for result in selected_results:
        total_column, average_column = st.columns(2)
        error_summary = errors_by_model[result['name']]
        total_column.metric(
            f"{result['name']} sum of errors",
            f"{error_summary['sum']:,.4f}",
        )
        average_column.metric(
            f"{result['name']} mean error",
            f"{error_summary['mean']:,.4f}",
        )
    st.caption(
        'The sum and average use the selected calculation as-is; signed errors '
        'can cancel one another.'
    )
