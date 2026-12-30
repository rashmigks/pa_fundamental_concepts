import sys
from pathlib import Path
import hmac
import pandas as pd
import plotly.express as px
import streamlit as st

# Add the root directory (pa_fundamental_concepts) to the Python path
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.append(str(root_dir))
    
from common.core import load
from common.storage import read
st.set_page_config(page_title='BAN 840 | Instructor model comparison',layout='wide')
st.title('BAN 840 | Actual versus fitted willingness to pay')
secret=str(st.secrets.get('instructor_password',''))
password=st.text_input('Instructor password',type='password')
if not secret or not hmac.compare_digest(password,secret):st.info('Instructor access required');st.stop()

# Standalone instructor-controlled teaching demonstration (illustrative five customers).
st.header('How to select the model that best fits the data')
st.caption('Five illustrative customer observations. Both lines are candidate linear prediction rules, not separately estimated OLS solutions.')
import plotly.graph_objects as go
xs=[100,200,300,400,500]
ys=[22,38,63,78,99]
models=[('Blue line', '#1476bd',lambda x:x//5,'ŷ = 0.20x'),('Orange line','#e07822',lambda x:120-x//5,'ŷ = 120 − 0.20x')]
if 'sse_step' not in st.session_state:st.session_state.sse_step=0
c1,c2=st.columns([1,1])
with c1:
    if st.button('Next step ▶',key='sse_next'):st.session_state.sse_step=min(st.session_state.sse_step+1,11)
with c2:
    if st.button('Reset demonstration',key='sse_reset'):st.session_state.sse_step=0
step=st.session_state.sse_step
fig=go.Figure()
fig.add_trace(go.Scatter(x=xs,y=ys,mode='markers',name='Actual observations',marker=dict(color='#263746',size=12,symbol='circle')))
for label,color,fn,eq in models:
    fig.add_trace(go.Scatter(x=[100,500],y=[fn(100),fn(500)],mode='lines',name=f'{label}: {eq}',line=dict(color=color,width=3)))
fig.add_annotation(x=110,y=113 if label=='Orange line' else 0,text='',showarrow=False) if False else None
# Step 1-5 reveal blue errors; 6-10 reveal orange errors; 11 squared errors.
for index,(label,color,fn,eq) in enumerate(models):
    visible=max(0,min(5,step-(index*5)))
    for i in range(visible):
        estimate=fn(xs[i]);err=ys[i]-estimate
        fig.add_trace(go.Scatter(x=[xs[i],xs[i]],y=[estimate,ys[i]],mode='lines',line=dict(color=color,dash='dash',width=2),showlegend=False,hoverinfo='skip'))
        fig.add_annotation(x=xs[i]+8,y=(estimate+ys[i])/2,text=f'{err:+d}',font=dict(color=color,size=13),showarrow=False,bgcolor='rgba(255,255,255,0.8)')
fig.update_layout(height=530,margin=dict(l=30,r=30,t=35,b=40),xaxis=dict(title='Prior annual spend ($)',range=[75,550],dtick=50,showgrid=True,gridcolor='#d8e0e8',zeroline=False),yaxis=dict(title='Annual willingness to pay ($)',range=[-5,145],dtick=10,showgrid=True,gridcolor='#d8e0e8',zeroline=False),legend=dict(orientation='h',y=1.12),plot_bgcolor='white')
st.plotly_chart(fig,use_container_width=True)
st.markdown('**Candidate equations:** <span style="color:#1476bd">Blue: ŷ = 0.20x</span> &nbsp;&nbsp; <span style="color:#e07822">Orange: ŷ = 120 − 0.20x</span>',unsafe_allow_html=True)
st.caption('Error = actual − fitted. Positive errors mean underprediction; negative errors mean overprediction.')
for index,(label,color,fn,eq) in enumerate(models):
    visible=max(0,min(5,step-index*5))
    if visible:
        errors=[ys[i]-fn(xs[i]) for i in range(visible)]
        st.markdown(f'**{label} errors revealed ({visible}/5):** '+', '.join(f'{e:+d}' for e in errors))
        if visible==5:st.markdown(f'**{label} mean signed error:** {sum(errors)}/5 = **{sum(errors)/5:+.1f}**')
if step>=11:
    import pandas as pd
    rows=[]
    for i,x in enumerate(xs):
        row={'Prior spend ($)':x,'Actual WTP ($)':ys[i]}
        for label,color,fn,eq in models:
            error=ys[i]-fn(x)
            row[label+' error']=f'{error:+d}'
            row[label+' squared error']=error**2
        rows.append(row)
    st.subheader('Squared errors: why cancellation no longer works')
    st.dataframe(pd.DataFrame(rows),hide_index=True)
    for label,color,fn,eq in models:
        squared=[(ys[i]-fn(xs[i]))**2 for i in range(5)]
        st.markdown(f'**{label}:** SSE = **{sum(squared):,}**; MSE = {sum(squared):,} / 5 = **{sum(squared)/5:,.1f}**')
    st.success('Choose the blue line: its SSE is smaller. Mean signed error can be zero even for a visibly poor model.')
else:
    st.info('Click Next step to reveal one residual at a time: blue line first, then orange, then squared errors and SSE/MSE.')
st.divider()
st.header('Class model submissions')

train=load(Path(__file__).resolve().parents[1]/'data'/'training.csv')
st.header('Paste student fitted values')
st.caption('From each completed Excel template, copy the two columns including headers, then paste below. Enter team ID and modeling technique. Submissions remain in this browser session; export the collection to retain it.')
if 'class_submissions' not in st.session_state: st.session_state.class_submissions=[]
with st.form('paste_fits',clear_on_submit=False):
    team=st.text_input('Team ID',max_chars=40)
    family=st.selectbox('Modeling technique',['Historical average','Linear regression','Polynomial regression','Decision tree','Random forest','Gradient boosting','Other'])
    method=st.text_input('Method or model details',max_chars=250)
    pasted=st.text_area('Paste Excel cells: customer_id and fitted_wtp (tab-separated; include header)',height=170)
    add=st.form_submit_button('Add this team')
if add:
    try:
        import io
        from common.core import fitted
        if not team.strip():raise ValueError('Enter a team ID')
        frame=fitted(io.StringIO(pasted),train) if ',' in pasted.splitlines()[0] and '\t' not in pasted.splitlines()[0] else fitted(io.StringIO(pasted.replace('\t',',')),train)
        rows=frame.copy();rows['team_id']=team.strip();rows['model_family']=family;rows['method']=method
        st.session_state.class_submissions=[x for x in st.session_state.class_submissions if x['team_id'].iloc[0]!=team.strip()]+[rows]
        st.success(f'Added {len(rows)} predictions for {team}')
    except Exception as e:st.error(f'Could not add team: {e}')
with st.expander('Restore previously exported class submissions'):
    restore=st.file_uploader('Upload a previously exported combined CSV',type='csv')
    if restore and st.button('Restore CSV'):
        try:
            from common.core import fitted
            import io
            df=pd.read_csv(restore)
            if not {'team_id','model_family','customer_id','fitted_wtp'}.issubset(df.columns):raise ValueError('Incorrect columns')
            restored=[]
            for name,g in df.groupby('team_id'):
                checked=fitted(io.StringIO(g[['customer_id','fitted_wtp']].to_csv(index=False)),train)
                checked['team_id']=str(name);checked['model_family']=str(g.model_family.iloc[0]);checked['method']=str(g.method.iloc[0]) if 'method' in g else ''
                restored.append(checked)
            st.session_state.class_submissions=restored
            st.success(f'Restored {len(restored)} teams')
        except Exception as e:st.error(str(e))
if not st.session_state.class_submissions:
    st.info('Paste a team’s Excel data to begin comparing models.');st.stop()
raw=pd.concat(st.session_state.class_submissions,ignore_index=True)
st.download_button('Export all pasted submissions (CSV)',raw.to_csv(index=False),'BAN840_class_fitted_submissions.csv','text/csv')
if st.button('Clear all pasted submissions'):st.session_state.class_submissions=[];st.rerun()
raw['fitted_wtp']=pd.to_numeric(raw.fitted_wtp,errors='coerce')
raw['customer_id']=raw.customer_id.astype(str);train['customer_id']=train.customer_id.astype(str)
merged=raw.merge(train[['customer_id','annual_willingness_to_pay']],on='customer_id')
merged['abs_error']=(merged.fitted_wtp-merged.annual_willingness_to_pay).abs()
merged['squared_error']=(merged.fitted_wtp-merged.annual_willingness_to_pay)**2
metrics=merged.groupby(['team_id','model_family'],as_index=False).agg(MAE=('abs_error','mean'),MSE=('squared_error','mean'))
metrics['RMSE']=metrics.MSE.pow(.5);metrics=metrics.drop(columns='MSE')
st.subheader('Training error by team')
st.dataframe(metrics.sort_values('MAE'),hide_index=True)
tech=sorted(raw.model_family.unique());selected=st.multiselect('Modeling techniques',tech,default=tech)
teams=sorted(raw[raw.model_family.isin(selected)].team_id.unique());chosen=st.multiselect('Teams to display',teams,default=teams[:4])
actual=train[['customer_id','annual_willingness_to_pay']].rename(columns={'annual_willingness_to_pay':'value'}).copy();actual['team']='Actual';actual['technique']='Actual'
lines=[actual]
for team in chosen:
    part=raw[raw.team_id==team][['customer_id','fitted_wtp','model_family']].rename(columns={'fitted_wtp':'value','model_family':'technique'}).copy();part['team']=team;lines.append(part)
plot=pd.concat(lines,ignore_index=True)
order=train.sort_values('annual_willingness_to_pay').customer_id.tolist()
fig=px.line(plot,x='customer_id',y='value',color='technique',line_dash='team',category_orders={'customer_id':order},hover_data=['team'],title='Actual and fitted willingness to pay')
fig.update_layout(xaxis_title='Customers sorted by actual willingness to pay',yaxis_title='Annual willingness to pay ($)',xaxis_showticklabels=False)
st.plotly_chart(fig,use_container_width=True)
st.subheader('Actual versus fitted scatterplot')
chosen_rows=merged[merged.team_id.isin(chosen)]
if not chosen_rows.empty:
    scatter=px.scatter(chosen_rows,x='annual_willingness_to_pay',y='fitted_wtp',color='model_family',symbol='team_id',hover_data=['customer_id'],labels={'annual_willingness_to_pay':'Actual ($)','fitted_wtp':'Fitted ($)'})
    low=min(chosen_rows.annual_willingness_to_pay.min(),chosen_rows.fitted_wtp.min());high=max(chosen_rows.annual_willingness_to_pay.max(),chosen_rows.fitted_wtp.max())
    scatter.add_shape(type='line',x0=low,y0=low,x1=high,y1=high,line=dict(color='gray',dash='dash'))
    st.plotly_chart(scatter,use_container_width=True)
st.warning('Training fit is not out-of-sample validation.')
