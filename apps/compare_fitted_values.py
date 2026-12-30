import io
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='BAN 840 | Fitted Values',layout='wide')
st.title('Instructor 1: Compare actual and fitted values')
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
    st.subheader('Step 2: Paste fitted values for each team')
    with st.form('add_team'):
        name=st.text_input('Team name or ID')
        family=st.selectbox('Modeling technique',['Mean baseline','Linear regression','Ridge regression','Polynomial regression','Decision tree','Random forest','Gradient boosting','Other'])
        text=st.text_area('Paste fitted values in actual-observation order, or paste ID and fitted value columns',height=140)
        add=st.form_submit_button('Add / replace team')
    if add:
        try:
            if not name.strip():raise ValueError('Enter a team name.')
            ids,vals=parse(text,'fitted')
            if len(vals)!=n:raise ValueError(f'Expected {n} fitted values; received {len(vals)}.')
            actual_ids=st.session_state.actual['ids']
            if ids:
                if set(ids)!=set(actual_ids):raise ValueError('IDs must match actual observations.')
                lookup=dict(zip(ids,vals));vals=[lookup[k] for k in actual_ids]
            st.session_state.teams[name.strip()]={'family':family,'values':vals}
            st.success(f'Added {name} ({family}).')
        except Exception as e:st.error(str(e))
    selected=st.multiselect('Teams to display',list(st.session_state.teams),default=list(st.session_state.teams))
    fig=go.Figure()
    x=list(range(1,n+1))
    fig.add_trace(go.Scatter(x=x,y=st.session_state.actual['values'],mode='markers',name='Actual',marker=dict(color='#172B4D',size=10,symbol='circle')))
    colors=['#0078D4','#E66C37','#107C41','#8B5CF6','#D13438','#B8860B','#008B8B']
    symbols=['diamond','square','triangle-up','x','star','cross','triangle-down']
    for i,team in enumerate(selected):
        record=st.session_state.teams[team]
        fig.add_trace(go.Scatter(x=x,y=record['values'],mode='markers',name=f"{team} | {record['family']}",marker=dict(color=colors[i%len(colors)],symbol=symbols[i%len(symbols)],size=9),opacity=.78))
    fig.update_layout(height=540,xaxis_title='Observation #',yaxis_title='Annual willingness to pay ($)',plot_bgcolor='white',legend_title='Actual / fitted series')
    fig.update_xaxes(showgrid=True,gridcolor='#e1e7ee');fig.update_yaxes(showgrid=True,gridcolor='#e1e7ee')
    st.plotly_chart(fig,use_container_width=True)
    st.caption('Observation # is a row position, not a time period. Colors and symbols distinguish team fitted values.')
    if st.session_state.teams:
        summary=pd.DataFrame([{'Team':k,'Technique':v['family'],'Observations':len(v['values'])} for k,v in st.session_state.teams.items()])
        st.dataframe(summary,hide_index=True)
        if st.button('Remove all teams'):st.session_state.teams={};st.rerun()
        export=pd.DataFrame({'observation_number':x,'actual':st.session_state.actual['values']})
        for team,record in st.session_state.teams.items():export[f'{team} ({record["family"]})']=record['values']
        st.download_button('Export comparison CSV',export.to_csv(index=False),'BAN840_comparison.csv','text/csv')
else:st.info('Paste actual values to begin.')
