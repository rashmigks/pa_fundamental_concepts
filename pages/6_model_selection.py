import csv
import io
import math

import pandas as pd
import streamlit as st


def calculate_rmse(actual, predicted):
    if not actual or len(actual) != len(predicted):
        raise ValueError('Actual and predicted values must have the same nonzero length.')

    error_norm = 0.0
    for observed, estimate in zip(actual, predicted):
        error = estimate - observed
        if not math.isfinite(error):
            raise ValueError('RMSE is outside the supported numeric range.')
        error_norm = math.hypot(error_norm, error)

    rmse = error_norm / math.sqrt(len(actual))
    if not math.isfinite(rmse):
        raise ValueError('RMSE is outside the supported numeric range.')
    return rmse


def parse_model_values(text, dataset_name):
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError(f'Paste the {dataset_name} data with a header row.')

    delimiter = '\t' if '\t' in lines[0] else ','
    rows = [
        [cell.strip() for cell in row]
        for row in csv.reader(io.StringIO(text), delimiter=delimiter)
        if any(cell.strip() for cell in row)
    ]
    if not rows:
        raise ValueError(f'Paste the {dataset_name} data with a header row.')

    headers = rows[0]
    normalized_headers = [
        header.strip().casefold().replace(' ', '_').replace('-', '_')
        for header in headers
    ]
    id_headers = {'customer_id', 'id', 'observation', 'observation_number'}
    has_ids = normalized_headers[0] in id_headers
    id_offset = 1 if has_ids else 0
    actual_headers = {
        'actual',
        'actual_wtp',
        'actual_values',
        'annual_willingness_to_pay',
    }
    actual_columns = [
        index
        for index, header in enumerate(normalized_headers)
        if header in actual_headers
    ]
    if len(actual_columns) != 1:
        raise ValueError(
            f'The {dataset_name} table must include one "actual" column '
            'and one column for each team.'
        )
    actual_column = actual_columns[0]
    if actual_column < id_offset:
        raise ValueError(f'The {dataset_name} actual column cannot be the customer ID.')

    team_columns = [
        index
        for index in range(id_offset, len(headers))
        if index != actual_column
    ]
    team_names = [headers[index] for index in team_columns]
    if not team_names or any(not name for name in team_names):
        raise ValueError(f'Every team needs a named column in the {dataset_name} table.')
    if len({name.casefold() for name in team_names}) != len(team_names):
        raise ValueError(f'Team names must be unique in the {dataset_name} table.')
    if len(rows) < 2:
        raise ValueError(f'The {dataset_name} table has no observations.')
    if any(len(row) != len(headers) for row in rows[1:]):
        raise ValueError(f'Every {dataset_name} row must contain a value for each column.')

    if has_ids:
        ids = [row[0] for row in rows[1:]]
        if any(not customer_id for customer_id in ids):
            raise ValueError(f'Customer IDs cannot be empty in the {dataset_name} table.')
        if len(set(ids)) != len(ids):
            raise ValueError(f'Customer IDs must be unique in the {dataset_name} table.')

    def numeric_column(column_index, column_name):
        try:
            values = [float(row[column_index]) for row in rows[1:]]
        except ValueError:
            raise ValueError(
                f'{column_name} values must be numeric in the {dataset_name} table.'
            ) from None
        if any(not math.isfinite(value) for value in values):
            raise ValueError(
                f'{column_name} values must be finite in the {dataset_name} table.'
            )
        return values

    actual = numeric_column(actual_column, 'Actual')
    predictions = {
        team: numeric_column(column, team)
        for team, column in zip(team_names, team_columns)
    }
    return {'teams': team_names, 'actual': actual, 'predictions': predictions}


st.set_page_config(page_title='BAN 840 | Model Selection', layout='wide')
st.title('Compare model performance')
st.caption(
    'Paste one table for training data and one for validation data. Each table '
    'needs an "actual" column and one fitted or predicted-value column per team. '
    'You may include customer_id as the first column; tab-separated Excel data '
    'and CSV are supported. Click a table heading to sort.'
)

training_text = st.text_area(
    'Training data: actual and fitted values for all teams',
    height=200,
    key='model_selection_training_values',
    help='Include one row per training observation.',
)
validation_text = st.text_area(
    'Validation data: actual and predicted values for all teams',
    height=200,
    key='model_selection_validation_values',
    help='Include one row per validation observation.',
)

training = None
validation = None
if training_text.strip():
    try:
        training = parse_model_values(training_text, 'training')
    except ValueError as error:
        st.error(str(error))
if validation_text.strip():
    try:
        validation = parse_model_values(validation_text, 'validation')
    except ValueError as error:
        st.error(str(error))

if training and validation:
    training_teams = {team.casefold(): team for team in training['teams']}
    validation_teams = {team.casefold(): team for team in validation['teams']}
    if training_teams.keys() != validation_teams.keys():
        missing_validation = [
            team
            for key, team in training_teams.items()
            if key not in validation_teams
        ]
        missing_training = [
            team
            for key, team in validation_teams.items()
            if key not in training_teams
        ]
        messages = []
        if missing_validation:
            messages.append(
                f'Missing from validation data: {", ".join(missing_validation)}.'
            )
        if missing_training:
            messages.append(
                f'Missing from training data: {", ".join(missing_training)}.'
            )
        st.error('Team columns must match between datasets. ' + ' '.join(messages))
    else:
        rows = []
        try:
            for team in training['teams']:
                validation_team = validation_teams[team.casefold()]
                rows.append(
                    {
                        'Team name': team,
                        'RMSE on training data': calculate_rmse(
                            training['actual'], training['predictions'][team]
                        ),
                        'RMSE on validation data': calculate_rmse(
                            validation['actual'],
                            validation['predictions'][validation_team],
                        ),
                    }
                )
        except (OverflowError, ValueError) as error:
            st.error(f'Unable to calculate RMSE: {error}')
        else:
            comparison = pd.DataFrame(rows)
            st.dataframe(
                comparison,
                hide_index=True,
                use_container_width=True,
                column_config={
                    'Team name': st.column_config.TextColumn('Team name'),
                    'RMSE on training data': st.column_config.NumberColumn(
                        'RMSE on training data',
                        format='$%.2f',
                    ),
                    'RMSE on validation data': st.column_config.NumberColumn(
                        'RMSE on validation data',
                        format='$%.2f',
                    ),
                },
            )
elif not training_text.strip() or not validation_text.strip():
    st.info('Paste both training and validation tables to compare model performance.')
st.subheader('Discussion questions')
st.markdown(
    '- Which model fits the historical data the best?\n'
    '- Which model has the lowest prediction error with the validation data?\n'
    '- Which model should we choose to use going forward?\n'
    '- Could there be a better prediction model?\n'
    '- Are there other criteria that we should consider in selecting a model?\n'
    '- What makes a model good? What makes it useful?\n'
)
