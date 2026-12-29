import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
@st.cache_resource
def book():
    cred=Credentials.from_service_account_info(dict(st.secrets['gcp_service_account']),scopes=['https://www.googleapis.com/auth/spreadsheets'])
    return gspread.authorize(cred).open_by_key(st.secrets['sheet_id'])
def sheet():
    try:return book().worksheet('numeric_fitted')
    except gspread.WorksheetNotFound:
        ws=book().add_worksheet(title='numeric_fitted',rows=20000,cols=6)
        ws.append_row(['timestamp','team_id','model_family','method','customer_id','fitted_wtp'])
        return ws
def submit(rows):sheet().append_rows(rows,value_input_option='RAW')
def read():return sheet().get_all_records()
