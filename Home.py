import streamlit as st
st.set_page_config(page_title='BAN 840 | Instructor Lab',layout='wide')
st.title('BAN 840 | Instructor Predictive Analytics Lab')
st.write('Use the sidebar to move through the instructor demonstrations.')
st.page_link('pages/1_Compare_Models.py',label='1. Compare actual and fitted values',icon='📊')
st.info('Additional instructor activities can be added as new pages in the pages folder.')
