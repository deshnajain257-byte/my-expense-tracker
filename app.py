import os
import sqlite3
from flask import Flask, jsonify, render_template, request
app = Flask(__name__)
DB_NAME="expenses.db"

def get_db_connection():
    conn=sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn
def init_db():
    conn=get_db_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            tx_type TEXT NOT NULL,
            tx_date TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS settings(
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL)"""
    )
    conn.execute(
        "INSERT OR IGNORE INTO settings (key, value) VALUES ('monthly_budget', '10000')"
    )
    conn.commit()
    conn.close()
    
@app.route("/")
def home():
    return render_template("index.html")
@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    conn=get_db_connection()
    rows= conn.execute(
        "SELECT * FROM transactions ORDER BY tx_date DESC, id DESC"
    ).fetchall()
    conn.close()

    transactions = [dict(row) for row in rows]
    return jsonify(transactions)
@app.route("/api/transactions", methods=["POST"])
def add_transactions():
    data= request.get_json() or {}
    title= data.get("title","").strip()
    amount= float(data.get("amount",0))
    category= data.get("category","Other").strip()
    tx_type= data.get("tx_type","expense").strip()
    tx_date= data.get("tx_date","").strip()

    if not title or amount <=0 or tx_type not in ("income","expense") or not tx_date:
        return jsonify({"error":"Please enter valid transaction details"}), 400
    conn= get_db_connection()
    cursor = conn.execute(
        """
        INSERT INTO transactions (title, amount, category, tx_type, tx_date)
        VALUES (?, ?, ?, ?, ?)
        """,
        (title, amount, category, tx_type, tx_date),
    )
    conn.commit()
    new_id= cursor.lastrowid
    conn.close()
    return jsonify({"id": new_id, "message": "Transaction added!"}), 201
@app.route("/api/transactions/<int:tx_id>", methods=["DELETE"])
def delete_transaction(tx_id):
    conn= get_db_connection()
    cursor= conn.execute("DELETE FROM transactions WHERE id=?", (tx_id,))
    conn.commit()
    conn.close()
    if cursor.rowcount==0:
        return jsonify({"error":"Transaction not found"}), 404
    return jsonify({"message":"Transaction deleted!"}), 200
@app.route("/api/summary", methods=["GET"])
def get_summary():
    conn = get_db_connection()
    row = conn.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN tx_type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
            COALESCE(SUM(CASE WHEN tx_type = 'expense' THEN amount ELSE 0 END), 0) AS total_expenses
        FROM transactions
        """
    ).fetchone()
    budget_row = conn.execute(
        "SELECT value FROM settings WHERE key = 'monthly_budget'"
    ).fetchone()
    conn.close()

    total_income = round(float(row["total_income"]), 2)
    total_expenses = round(float(row["total_expenses"]), 2)
    balance = round(total_income - total_expenses, 2)
    monthly_budget = float(budget_row["value"]) if budget_row else 10000.0
    budget_used_pct = round((total_expenses / monthly_budget) * 100, 1) if monthly_budget > 0 else 0

    return jsonify(
        {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "balance": balance,
            "monthly_budget": monthly_budget,
            "budget_used_pct": budget_used_pct,
        }
    )
    conn.close()

    total_income = round(float(row["total_income"]), 2)
    total_expenses = round(float(row["total_expenses"]), 2)
    balance = round(total_income - total_expenses, 2)

    return jsonify(
        {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "balance": balance,
        }
    )
@app.route("/api/budget", methods=["POST"])
def update_budget():
    data = request.get_json() or {}
    new_budget = float(data.get("monthly_budget", 0))
    if new_budget <=0:
        return jsonify({"error": "Budget must be greater than zero"}),400
    conn= get_db_connection()
    conn.execute(
        """
        INSERT INTO settings (key, value) VALUES ('monthly_budget', ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (str(new_budget),),
    )
    conn.commit()
    conn.close()
    return jsonify({"monthly_budget" : new_budget}), 200
init_db()
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)