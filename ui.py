# Full updated code
import numpy as np
import pickle as pk
import streamlit as st
import hashlib
import sqlite3
import pandas as pd
from datetime import datetime
import plotly.express as px

# Load models and scalers
model = pk.load(open('model.pkl', 'rb'))
sc = pk.load(open('standscaler.pkl', 'rb'))
mx = pk.load(open('minmaxscaler.pkl', 'rb'))

# Crop info dictionaries
crop_dict = {1: "Rice", 2: "Maize", 3: "Jute", 4: "Cotton", 5: "Coconut",
             6: "Papaya", 7: "Orange", 8: "Apple", 9: "Muskmelon", 10: "Watermelon",
             11: "Grapes", 12: "Mango", 13: "Banana", 14: "Pomegranate", 15: "Lentil",
             16: "Blackgram", 17: "Mungbean", 18: "Mothbeans", 19: "Pigeonpeas",
             20: "Kidneybeans", 21: "Chickpea", 22: "Coffee"}

crop_description_dict = {
    "Rice": "Rice requires a hot and humid climate with heavy rainfall...",
    "Maize": "Maize thrives in warm climates and well-drained loamy soil...",
    "Jute": "Jute needs a warm and wet climate with standing water...",
    "Cotton": "Cotton prefers black soil, high temperatures, and moderate rainfall...",
    "Coconut": "Coconut thrives in sandy or laterite soils in tropical regions...",
    "Papaya": "Papaya grows best in warm climates and well-drained loamy soil...",
    "Orange": "Oranges need subtropical climates and sandy loam soils...",
    "Apple": "Apples grow well in temperate climates with cold winters...",
    "Muskmelon": "Muskmelons thrive in hot, dry climates and sandy loam soils...",
    "Watermelon": "Watermelons require warm climates and sandy, well-drained soils...",
    "Grapes": "Grapes grow in temperate climates with dry soil...",
    "Mango": "Mango trees need tropical climates and well-drained loamy soil...",
    "Banana": "Bananas grow in humid tropical climates with rich, well-drained soils...",
    "Pomegranate": "Pomegranates are drought-tolerant and grow in hot, dry climates...",
    "Lentil": "Lentils prefer cool, dry climates and loamy soil...",
    "Blackgram": "Blackgram grows in warm and humid climates with loamy to clay soils...",
    "Mungbean": "Mungbeans thrive in hot climates and sandy loam soils...",
    "Mothbeans": "Mothbeans are drought-resistant and prefer hot climates...",
    "Pigeonpeas": "Pigeonpeas need warm climates and grow in a variety of soils...",
    "Kidneybeans": "Kidney beans grow in warm climates and require rich, well-drained soil...",
    "Chickpea": "Chickpeas thrive in cool, dry climates with loamy soil...",
    "Coffee": "Coffee requires a tropical climate with rich, well-drained soil..."
}

crop_water_needs = {
    "Rice": 1200, "Maize": 600, "Wheat": 450, "Cotton": 700,
    "Banana": 900, "Sugarcane": 1500, "Lentil": 300,
    "Chickpea": 350, "Coffee": 800, "Pomegranate": 400,
    "Mango": 700, "Papaya": 600
}

# Database setup
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT, created_date TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS predictions (username TEXT, date TEXT, N INTEGER, P INTEGER, K INTEGER, temp REAL, humidity REAL, ph REAL, rainfall REAL, crop TEXT, soil TEXT)''')
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def user_exists(username):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT username FROM users WHERE username=?', (username,))
    exists = c.fetchone() is not None
    conn.close()
    return exists

def add_user(username, password):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('INSERT INTO users VALUES (?, ?, ?)', (username, hash_password(password), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

def verify_login(username, password):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username=? AND password=?', (username, hash_password(password)))
    valid = c.fetchone() is not None
    conn.close()
    return valid

def log_prediction(username, features, crop, soil):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('INSERT INTO predictions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
              (username, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), *features, crop, soil))
    conn.commit()
    conn.close()

def init_session_state():
    keys = ['logged_in', 'username', 'show_signup', 'show_result', 'predicted_crop', 'inputs', 'soil_type', 'admin', 'logout']
    for key in keys:
        if key not in st.session_state:
            st.session_state[key] = False if key in ['logged_in', 'show_signup', 'show_result', 'admin', 'logout'] else None

def logout():
    st.session_state.logout = True

def user_count_by_day(df):
    df['date_only'] = pd.to_datetime(df['date']).dt.date
    return df.groupby('date_only')['username'].nunique().reset_index(name='User Count')

def crop_distribution_pie(df):
    counts = df['crop'].value_counts().reset_index()
    counts.columns = ['Crop', 'Count']
    return counts

def login_page():
    st.subheader("Login")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    if st.button("Login"):
        if verify_login(username, password):
            st.session_state.logged_in = True
            st.session_state.username = username
            st.session_state.admin = (username.lower() == 'admin')
            st.experimental_rerun()
        else:
            st.error("Invalid credentials")
    if st.button("Sign Up Instead"):
        st.session_state.show_signup = True
        st.experimental_rerun()

def signup_page():
    st.subheader("Sign Up")
    uname = st.text_input("Choose Username")
    pw = st.text_input("Choose Password", type="password")
    cpw = st.text_input("Confirm Password", type="password")
    if st.button("Sign Up"):
        if pw != cpw:
            st.error("Passwords do not match")
        elif user_exists(uname):
            st.error("Username already exists")
        else:
            add_user(uname, pw)
            st.success("Account created! Login to continue.")
            st.session_state.show_signup = False
    if st.button("Login Instead"):
        st.session_state.show_signup = False
        st.experimental_rerun()

def crop_prediction_page():
    st.subheader(f"Welcome, {st.session_state.username}")
    if st.button("Logout"):
        logout()
    st.subheader("Crop Prediction")
    with st.form("predict_form"):
        N = st.number_input("Nitrogen", 0, 140)
        P = st.number_input("Phosphorus", 0, 140)
        K = st.number_input("Potassium", 0, 200)
        temp = st.number_input("Temperature (°C)", 0.0, 50.0)
        humidity = st.number_input("Humidity (%)", 0.0, 100.0)
        ph = st.number_input("pH", 3.5, 10.0)
        rainfall = st.number_input("Rainfall (mm)", 0.0, 300.0)
        soil = st.selectbox("Soil Type", ["Loamy", "Alluvial", "Black", "Sandy", "Clay"])
        submit = st.form_submit_button("Predict")
    if submit:
        if any(v == 0 or v is None for v in [N, P, K, temp, humidity, ph, rainfall]):
            st.error("All fields must be non-zero.")
        else:
            features = [N, P, K, temp, humidity, ph, rainfall]
            scaled = sc.transform(mx.transform(np.array(features).reshape(1, -1)))
            pred = crop_dict.get(model.predict(scaled)[0], "Unknown")
            st.session_state.predicted_crop = pred
            st.session_state.show_result = True
            st.session_state.inputs = dict(N=N, P=P, K=K, temp=temp, humidity=humidity, ph=ph, rainfall=rainfall)
            st.session_state.soil_type = soil
            log_prediction(st.session_state.username, features, pred, soil)
            st.experimental_rerun()

def result_page():
    crop = st.session_state.predicted_crop
    inputs = st.session_state.inputs
    st.success(f"{crop} is suitable.")
    st.info(crop_description_dict.get(crop, "No description."))
    st.markdown("### Soil Health")
    if inputs['N'] < 40: st.warning("Low N: Use urea")
    if inputs['P'] < 30: st.warning("Low P: Use SSP")
    if inputs['K'] < 20: st.warning("Low K: Use MOP")
    if inputs['ph'] < 6: st.warning("Low pH: Add lime")
    if inputs['ph'] > 7.5: st.warning("High pH: Add gypsum")
    st.markdown("### Estimated Yield")
    f = (inputs['N'] + inputs['P'] + inputs['K']) / 300 + inputs['rainfall'] / 250 + (7 - abs(inputs['ph'] - 6.5)) / 7
    st.info(f"Yield Estimate: {round(2000 * f)} kg/hectare")
    st.markdown("### Water Requirement")
    st.info(f"{crop_water_needs.get(crop, 600)} mm")
    if st.button("← Back"):
        st.session_state.show_result = False
        st.experimental_rerun()

def admin_dashboard():
    st.subheader(f"Admin Dashboard - {st.session_state.username}")
    if st.button("Logout"):
        logout()
    conn = sqlite3.connect('users.db')
    df = pd.read_sql_query("SELECT * FROM predictions", conn, parse_dates=['date'])
    conn.close()
    if df.empty:
        st.info("No data.")
    else:
        st.dataframe(df)
        st.plotly_chart(px.histogram(df, x='crop', title='Crop Predictions'), use_container_width=True)
        daily = user_count_by_day(df)
        st.plotly_chart(px.line(daily, x='date_only', y='User Count', title='Daily Users', markers=True), use_container_width=True)
        pie_df = crop_distribution_pie(df)
        st.plotly_chart(px.pie(pie_df, names='Crop', values='Count', title='Crop Share'), use_container_width=True)
        user_per_crop = df.groupby('crop')['username'].nunique().reset_index()
        st.plotly_chart(px.bar(user_per_crop, x='crop', y='username', title='Unique Users per Crop', labels={'username': 'Users'}), use_container_width=True)

def main():
    st.set_page_config(page_title="Crop Recommendation", layout="wide")
    init_db()
    init_session_state()
    if st.session_state.logout:
        for key in st.session_state.keys():
            st.session_state[key] = False if isinstance(st.session_state[key], bool) else None
        st.experimental_rerun()
    st.title("🌾 Crop Recommendation System")
    if not st.session_state.logged_in:
        if st.session_state.show_signup:
            signup_page()
        else:
            login_page()
    elif st.session_state.admin:
        admin_dashboard()
    elif st.session_state.show_result:
        result_page()
    else:
        crop_prediction_page()

if __name__ == '__main__':
    main()
