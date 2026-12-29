import sys
from pathlib import Path
import streamlit as st

# Add the root directory (pa_fundamental_concepts) to the Python path
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.append(str(root_dir))
  
from common.core import load
st.set_page_config(page_title='BAN 840 | Model fitting',layout='wide')
st.title('BAN 840 | AI-assisted numerical prediction')
st.write('Download the training data, build a regression model using an AI tool, and generate fitted values for all 250 customers.')
folder=Path(__file__).resolve().parents[1]/'data'
train=load(folder/'training.csv')
st.subheader('1. Download the training data')
st.dataframe(train.head(8),hide_index=True)
st.download_button('Download training CSV',train.to_csv(index=False),'BAN840_training.csv','text/csv')
st.subheader('2. Develop a model with AI')
st.info('Predict annual_willingness_to_pay in dollars. Do not use customer_id as a predictor. Record the model family and predictors.')
st.subheader('3. Submit fitted values in Excel')
st.write('Download the Excel template. Enter your model’s predicted annual willingness to pay in the yellow **fitted_wtp** column, keeping the customer IDs unchanged. Save the completed .xlsx file and submit it through your course assignment submission process.')
st.download_button('Download Excel fitted-values template', (folder/'fitted_values_template.xlsx').read_bytes(), 'BAN840_fitted_values_template.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
st.caption('Your instructor will paste the customer_id and fitted_wtp columns into the instructor dashboard. No direct student upload or Google Sheets connection is required.')
