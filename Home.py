import streamlit as st
st.set_page_config(page_title='BAN 840 | Prediction Lab',layout='wide')
st.title('BAN 840 | Prediction Lab')
st.page_link('pages/1_download_training_data.py',label='1. Download data',icon='📊')
st.page_link('pages/2_compare_fitted_values.py',label='2. Compare actual and fitted values',icon='📊')
st.page_link('pages/3_assessing_model_fit.py',label='3. Assess model fit',icon='📊')
st.page_link('pages/4_download_validation_data.py',label='4. Download data',icon='📊')
st.page_link('pages/5_predictive_performance.py',label='5. Assess predictive performance',icon='📊')
st.page_link('pages/6_model_selection.py',label='6. Model selection',icon='📊')
