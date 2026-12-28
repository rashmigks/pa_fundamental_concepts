import io
import pandas as pd
import plotly.express as px
import streamlit as st
st.set_page_config(page_title='BAN 840 | Prediction Lab',layout='wide')
st.title('BAN 840 | Prediction Lab')
st.write('Instructor view: paste class submissions from Excel or Microsoft Forms. No login or database is required.')
st.info('Do not reveal the actual value until every team has submitted its first prediction.')
example='team_id\tprediction\tmodel\tlower\tupper\nTeam A\t232\tLinear regression\t200\t265\nTeam B\t247\tRandom forest\t215\t278'
with st.expander('Paste example'):st.code(example)
raw=st.text_area('Paste tab-separated or CSV data: team_id, prediction, model; optional lower and upper',height=170)
try:
    if raw.strip():
        delim='\t' if '\t' in raw.splitlines()[0] else ','
        data=pd.read_csv(io.StringIO(raw),sep=delim)
        data.columns=[str(c).strip().lower() for c in data.columns]
        required={'team_id','prediction','model'}
        if not required.issubset(data.columns):raise ValueError('Required columns: team_id, prediction, model')
        if len(data)>200:raise ValueError('Maximum 200 submissions')
        if data.team_id.isna().any() or data.team_id.astype(str).duplicated().any():raise ValueError('Team IDs must be present and unique')
        data['prediction']=pd.to_numeric(data['prediction'],errors='raise')
        if data.prediction.isna().any() or not data.prediction.between(0,100000).all():raise ValueError('Predictions must be numbers from 0 to 100,000')
        if {'lower','upper'}.issubset(data.columns):
            data[['lower','upper']]=data[['lower','upper']].apply(pd.to_numeric,errors='coerce')
            invalid=data.lower.notna()&data.upper.notna()&((data.lower>data.prediction)|(data.upper<data.prediction))
            if invalid.any():raise ValueError('Prediction must lie within each submitted interval')
        data['team_id']=data.team_id.astype(str).str.slice(0,45)
        data['model']=data.model.fillna('Unspecified').astype(str).str.slice(0,60)
        st.success(f'{len(data)} class predictions loaded')
        reveal=st.toggle('Reveal actual outcome',value=False)
        fig=px.scatter(data,x='prediction',y='team_id',color='model',hover_data=['model'],title='Class forecasts by model family')
        fig.update_traces(marker={'size':12})
        if reveal:fig.add_vline(x=240,line_width=3,line_dash='dash',line_color='#202020',annotation_text='Actual: 240')
        fig.update_layout(height=max(440,25*len(data)+150),xaxis_title='Predicted subscription sign-ups',yaxis_title='Team')
        st.plotly_chart(fig,use_container_width=True)
        if {'lower','upper'}.issubset(data.columns):
            st.caption('Intervals are displayed below when both bounds are provided. Students must state how the bounds were obtained; they are not automatically calibrated.')
            bounded=data.dropna(subset=['lower','upper'])
            if not bounded.empty:
                f2=px.scatter(bounded,x='prediction',y='team_id',color='model',title='Submitted prediction intervals')
                for _,r in bounded.iterrows():f2.add_shape(type='line',x0=float(r.lower),x1=float(r.upper),y0=r.team_id,y1=r.team_id,line=dict(color='#718096',width=2))
                if reveal:f2.add_vline(x=240,line_dash='dash',line_color='black')
                st.plotly_chart(f2,use_container_width=True)
        if reveal:
            data['error_actual_minus_prediction']=240-data.prediction
            data['absolute_error']=data.error_actual_minus_prediction.abs()
            st.metric('Class mean absolute error on this ONE case',f'{data.absolute_error.mean():.1f} sign-ups')
            st.dataframe(data[['team_id','model','prediction','error_actual_minus_prediction','absolute_error']],hide_index=True,use_container_width=True)
            st.warning('One target case is not enough to establish which model generalizes best. Compare models on multiple unseen periods.')
        st.download_button('Download submissions',data.to_csv(index=False).encode(),'BAN840_session3_predictions.csv','text/csv')
    else:st.caption('Paste submissions to display the chart.')
except Exception as e:st.error(str(e))
