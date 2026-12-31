import sys
from pathlib import Path
import streamlit as st

# Add the root directory (pa_fundamental_concepts) to the Python path
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.append(str(root_dir))
  
from common.core import load
st.set_page_config(page_title='BAN 840 | Prediction Lab',layout='wide')
st.title('BAN 840 | Prediction Lab' | Data Download)
folder=Path(__file__).resolve().parents[1]/'data'
train=load(folder/'training.csv')
validation=load(folder/'validation.csv')
st.subheader('1. Download the training data')
st.dataframe(train.head(8),hide_index=True)
st.download_button('Download training CSV',train.to_csv(index=False),'BAN840_training.csv','text/csv')
