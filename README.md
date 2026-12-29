# BAN 840 Streamlit: Excel submission and instructor paste

Student app: download training CSV and Excel fitted-value template, then submit completed Excel through the course assignment system. Instructor app: paste Excel columns `customer_id` and `fitted_wtp` with team ID/model family; charts compare fitted and actual outcomes. Includes interactive SSE demo. No Google Sheets or service account required.

Deploy `apps/student.py` and `apps/instructor.py` as two Streamlit apps. Configure `instructor_password` in instructor Streamlit secrets. **Instructor pasted data is stored only in Streamlit session state**. Download the combined CSV to save and later restore it. It will not automatically synchronize between browsers or survive a session reset. Do not commit secrets or instructor answer keys.
