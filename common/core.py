import pandas as pd
TARGET='annual_willingness_to_pay'
ID='customer_id'
def load(path):
    df=pd.read_csv(path)
    if ID not in df or df[ID].duplicated().any() or df[ID].isna().any(): raise ValueError('Unique customer_id required')
    return df
def fitted(file,train):
    df=pd.read_csv(file)
    if not {ID,'fitted_wtp'}.issubset(df.columns): raise ValueError('Required: customer_id,fitted_wtp')
    if len(df)!=len(train) or df[ID].duplicated().any() or set(df[ID].astype(str))!=set(train[ID].astype(str)): raise ValueError('Exactly one prediction per training customer required')
    df['fitted_wtp']=pd.to_numeric(df.fitted_wtp,errors='coerce')
    if df.fitted_wtp.isna().any() or not df.fitted_wtp.map(lambda x: 0<=x<float('inf')).all(): raise ValueError('Predictions must be finite nonnegative dollar amounts')
    return df[[ID,'fitted_wtp']]
