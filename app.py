from flask import Flask, render_template, request, jsonify
import joblib, pandas as pd, sqlite3, os
from datetime import datetime
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

app = Flask(__name__)

FEATURES = ['Subscription_Duration_Months', 'Last_Purchase_Days_Ago', 'Monthly_Spend', 'Customer_Support_Calls', 'Satisfaction_Score']
CSV_FILE = 'ecommerce_customer_churn_data.csv'
DB_FILE = 'churn_intelligence.db'

def init_system():
    if os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
        X = df[FEATURES].fillna(df[FEATURES].median())
        y = df['Is_Churn']
        lr = LogisticRegression(max_iter=1000, class_weight='balanced').fit(X, y)
        rf = RandomForestClassifier(n_estimators=100, class_weight='balanced').fit(X, y)
        joblib.dump(lr, 'model_lr.pkl')
        joblib.dump(rf, 'model_rf.pkl')
        
        conn = sqlite3.connect(DB_FILE)
        conn.execute("""CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT,
            risk_score REAL,
            result TEXT,
            action_taken TEXT, 
            timestamp TEXT)""")
        conn.close()

init_system()

@app.route("/")
def home():
    conn = sqlite3.connect(DB_FILE)
    stats = pd.read_sql_query("SELECT COUNT(*) as total FROM audit_log", conn)
    conn.close()
    return render_template("index.html", total_checks=stats['total'][0] or 0)

@app.route("/predict", methods=["POST"])
def predict():
    try:
        cust_id = request.form.get('customer_id') 
        data_values = [float(request.form[f]) for f in FEATURES]
        input_df = pd.DataFrame([data_values], columns=FEATURES)
        
        m1, m2 = joblib.load('model_lr.pkl'), joblib.load('model_rf.pkl')
        risk_percentage = round(((m1.predict_proba(input_df)[0][1]*0.4) + (m2.predict_proba(input_df)[0][1]*0.6)) * 100, 1)
        
        # --- IDEA 2: EXPLAINABLE AI (Reasoning Logic) ---
        reasons = []
        if float(request.form['Customer_Support_Calls']) >= 3: reasons.append("High Support Calls")
        if float(request.form['Satisfaction_Score']) <= 2: reasons.append("Low Satisfaction")
        if float(request.form['Last_Purchase_Days_Ago']) > 60: reasons.append("Long Inactivity")
        
        reason_text = ", ".join(reasons) if reasons else "General Usage Patterns"
        
        status = "Churn Anomaly" if risk_percentage > 50 else "Stable Customer"
        action = "🚨 Priority Call" if risk_percentage > 80 else "⚠️ Engagement Offer" if risk_percentage > 50 else "✅ Routine Check"

        conn = sqlite3.connect(DB_FILE)
        conn.execute("INSERT INTO audit_log (customer_id, risk_score, result, action_taken, timestamp) VALUES (?,?,?,?,?)",
                     (cust_id, risk_percentage, status, action, datetime.now().strftime("%H:%M:%S")))
        conn.commit()
        conn.close()
        
        return render_template("index.html", result=status, risk=risk_percentage, rec=action, reason=reason_text)
    except Exception as e: return f"Error: {e}"

@app.route("/get_customer/<cust_id>")
def get_customer(cust_id):
    df = pd.read_csv(CSV_FILE)
    customer = df[df['CustomerID'].astype(str) == str(cust_id)]
    if not customer.empty:
        return jsonify(customer.iloc[0][FEATURES].to_dict())
    return jsonify({"error": "ID not found"}), 404

@app.route("/analytics")
def analytics():
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query("SELECT result FROM audit_log", conn)
    conn.close()
    return render_template("analytics.html", churn=len(df[df['result'] == 'Churn Anomaly']), safe=len(df[df['result'] == 'Stable Customer']))

@app.route("/view_database")
def view_database():
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query("SELECT * FROM audit_log ORDER BY id DESC", conn)
    conn.close()
    return render_template("database.html", logs=df.to_dict(orient='records'))

if __name__ == "__main__":
    app.run(debug=True)