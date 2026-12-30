import csv
import hashlib
import io
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='BAN 840 | Prediction Lab',layout='wide')
st.title('Compare actual and fitted values')
st.caption('Paste Excel columns. Each row represents one observation; observation number is its position in the actual dataset.')
if 'actual' not in st.session_state: st.session_state.actual=None
if 'teams' not in st.session_state: st.session_state.teams={}

def parse(text,kind):
    lines=[line.strip() for line in text.strip().splitlines() if line.strip()]
    if not lines:raise ValueError('Paste at least one value.')
    rows=[line.split('\t') if '\t' in line else line.split(',') for line in lines]
    if rows[0][0].lower() in ('observation','observation_number','observation #','customer_id','actual','fitted','fitted_wtp') or not _number(rows[0][-1]):rows=rows[1:]
    if not rows:raise ValueError('No numeric rows found.')
    if any(len(row)>2 for row in rows):raise ValueError('Paste one value column or two columns (ID and value).')
    ids=[row[0].strip() for row in rows] if len(rows[0])==2 else None
    vals=[float(row[-1].strip()) for row in rows]
    if not all(pd.notna(v) and abs(v)!=float('inf') for v in vals):raise ValueError('Values must be finite.')
    if ids and len(set(ids))!=len(ids):raise ValueError('Duplicate observation IDs.')
    return ids,vals

def _number(v):
    try:float(v);return True
    except (ValueError,TypeError):return False

def parse_team_values(text):
    lines=[line for line in text.splitlines() if line.strip()]
    if not lines:raise ValueError('Paste a table with a header row and fitted values.')
    delimiter='\t' if '\t' in lines[0] else ','
    rows=[[cell.strip() for cell in row] for row in csv.reader(io.StringIO(text),delimiter=delimiter) if any(cell.strip() for cell in row)]
    headers=rows[0]
    if len(headers)<2:raise ValueError('Include one column for each team.')
    has_ids=headers[0].lower() in ('observation','observation_number','observation #','customer_id','id')
    team_names=headers[1:] if has_ids else headers
    if any(not name for name in team_names):raise ValueError('Every fitted-value column needs a team name.')
    if len({name.casefold() for name in team_names})!=len(team_names):raise ValueError('Team names must be unique.')
    if len(rows)<2:raise ValueError('No fitted-value rows found.')
    if any(len(row)!=len(headers) for row in rows[1:]):raise ValueError('Every row must contain one value per column.')
    ids=[row[0] for row in rows[1:]] if has_ids else None
    if ids and any(not observation_id for observation_id in ids):raise ValueError('Observation IDs cannot be empty.')
    if ids and len(set(ids))!=len(ids):raise ValueError('Duplicate observation IDs.')
    offset=1 if has_ids else 0
    values={}
    for column,team in enumerate(team_names):
        try:team_values=[float(row[column+offset]) for row in rows[1:]]
        except ValueError:raise ValueError(f'Fitted values for {team} must be numeric.') from None
        if not all(pd.notna(value) and abs(value)!=float('inf') for value in team_values):
            raise ValueError(f'Fitted values for {team} must be finite.')
        values[team]=team_values
    return ids,values

def parse_team_families(text,team_names):
    families=[family.strip() for family in text.split(',')]
    if len(families)!=len(team_names):
        raise ValueError(f'Enter exactly {len(team_names)} model families, separated by commas.')
    if any(not family for family in families):raise ValueError('Model families cannot be empty.')
    return dict(zip(team_names,families))

with st.expander('Step 1: Paste actual values',expanded=st.session_state.actual is None):
    actual_text=st.text_area('Paste actual values, optionally with customer_id in the first column',height=170,key='actual_input')
    if st.button('Set actual values'):
        try:
            ids,vals=parse(actual_text,'actual')
            st.session_state.actual={'ids':ids or [str(i) for i in range(1,len(vals)+1)],'values':vals}
            st.session_state.teams={}
            st.success(f'Loaded {len(vals)} actual observations. Previous team data cleared.')
        except Exception as e:st.error(str(e))
if st.session_state.actual:
    n=len(st.session_state.actual['values'])
    st.subheader('Step 2: Paste fitted values for all teams')
    st.caption('Paste a table with team names in the header row and one fitted-value column per team. You may include an observation ID column first. Excel tabs and comma-separated values are supported.')
    text=st.text_area('Paste all team fitted values',height=180,key='all_team_values')
    parsed=None
    if text.strip():
        try:
            parsed=parse_team_values(text)
        except ValueError as e:st.error(str(e))
    if parsed:
        ids,team_values=parsed
        default_families=[
            'Multiple linear regression',
            'Ridge regression',
            'Regression tree',
            'Random forest',
            'Neural network',
        ]
        default_families=(default_families+['Other']*len(team_values))[:len(team_values)]
        team_signature=hashlib.sha256('\0'.join(team_values).encode()).hexdigest()[:12]
        family_text=st.text_input(
            'Model families (comma-separated, in team order)',
            value=', '.join(default_families),
            help=f'Enter one family for each team, in this order: {", ".join(team_values)}',
            key=f'team_families_input_{team_signature}'
        )
        if st.button('Add / replace all teams'):
            try:
                team_families=parse_team_families(family_text,list(team_values))
                if any(len(values)!=n for values in team_values.values()):
                    raise ValueError(f'Each team must have {n} fitted values.')
                actual_ids=st.session_state.actual['ids']
                if ids:
                    if set(ids)!=set(actual_ids):raise ValueError('IDs must match actual observations.')
                    lookup={team:dict(zip(ids,values)) for team,values in team_values.items()}
                    team_values={team:[lookup[team][observation_id] for observation_id in actual_ids] for team in team_values}
                for team,values in team_values.items():
                    st.session_state.teams[team]={'family':team_families[team],'values':values}
                st.success(f'Added or replaced {len(team_values)} teams.')
            except ValueError as e:st.error(str(e))
    selected=st.multiselect('Teams to display',list(st.session_state.teams),default=list(st.session_state.teams))
    with st.expander('Graph settings'):
        observation_range=st.slider('Observation position range',min_value=1,max_value=n,value=(1,min(10,n)),step=1)
    first_observation,last_observation=observation_range
    start_index=first_observation-1
    end_index=last_observation
    observation_numbers=list(range(1,n+1))
    visible_observations=observation_numbers[start_index:end_index]
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=visible_observations,y=st.session_state.actual['values'][start_index:end_index],mode='markers',name='Actual',marker=dict(color='#172B4D',size=10,symbol='circle')))
    colors=['#0078D4','#E66C37','#107C41','#8B5CF6','#D13438','#B8860B','#008B8B']
    symbols=['diamond','square','triangle-up','x','star','cross','triangle-down']
    for i,team in enumerate(selected):
        record=st.session_state.teams[team]
        fig.add_trace(go.Scatter(x=visible_observations,y=record['values'][start_index:end_index],mode='markers',name=f"{team} | {record['family']}",marker=dict(color=colors[i%len(colors)],symbol=symbols[i%len(symbols)],size=9),opacity=.78))
    fig.update_layout(height=540,xaxis_title='Observation #',yaxis_title='Annual willingness to pay ($)',plot_bgcolor='white',legend_title='Actual / fitted series')
    fig.update_xaxes(showgrid=True,gridcolor='#e1e7ee');fig.update_yaxes(showgrid=True,gridcolor='#e1e7ee')
    st.plotly_chart(fig,use_container_width=True)
    st.caption('Observation # is a row position, not a time period. Colors and symbols distinguish team fitted values.')
    if st.session_state.teams:
        summary=pd.DataFrame([{'Team':k,'Technique':v['family'],'Observations':len(v['values'])} for k,v in st.session_state.teams.items()])
        st.dataframe(summary,hide_index=True)
        if st.button('Remove all teams'):st.session_state.teams={};st.rerun()
        export=pd.DataFrame({'observation_number':observation_numbers,'actual':st.session_state.actual['values']})
        for team,record in st.session_state.teams.items():export[f'{team} ({record["family"]})']=record['values']
        st.download_button('Export comparison CSV',export.to_csv(index=False),'BAN840_comparison.csv','text/csv')
else:st.info('Paste actual values to begin.')
st.subheader('Discussion questions')
st.markdown(
    '- Which model provides the best fit?\n'
    '- How can we tell?\n'
    '- Why do fitted values differ between models?\n'
    '- Is visual inspection sufficient to identify the best model?'
)
