"""Personal finance tracker. Uses only Python's standard library."""
import argparse
import csv
import sqlite3
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

DB = Path(__file__).with_name("money_tracker.db")

def db_connect():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS transactions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kind TEXT NOT NULL CHECK(kind IN ('income','expense')),
        amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
        category TEXT NOT NULL,
        note TEXT NOT NULL DEFAULT '',
        happened_on TEXT NOT NULL
    )""")
    return conn

def to_cents(value):
    try:
        amount = Decimal(value).quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("Enter a valid amount, e.g. 125.50") from exc
    if amount <= 0:
        raise argparse.ArgumentTypeError("Amount must be greater than zero.")
    return int(amount * 100)

def add_transaction(args):
    kind = args.kind or input("Type (income/expense): ").strip().lower()
    if kind not in ("income", "expense"):
        raise SystemExit("Type must be income or expense.")
    raw = args.amount or input("Amount: ").strip()
    cents = to_cents(raw)
    category = args.category or input("Category: ").strip()
    if not category:
        raise SystemExit("Category cannot be empty.")
    note = args.note if args.note is not None else input("Note (optional): ").strip()
    happened = args.date or date.today().isoformat()
    try:
        datetime.strptime(happened, "%Y-%m-%d")
    except ValueError:
        raise SystemExit("Date must use YYYY-MM-DD.")
    with db_connect() as conn:
        cur = conn.execute("INSERT INTO transactions(kind,amount_cents,category,note,happened_on) VALUES(?,?,?,?,?)",
                           (kind, cents, category, note, happened))
        print(f"Saved transaction #{cur.lastrowid}.")

def list_transactions(args):
    with db_connect() as conn:
        rows = conn.execute("SELECT * FROM transactions ORDER BY happened_on DESC,id DESC LIMIT ?",
                            (args.limit,)).fetchall()
    if not rows:
        print("No transactions yet.")
        return
    print(f"{'ID':<5} {'DATE':<12} {'TYPE':<9} {'AMOUNT':>12}  CATEGORY")
    for row in rows:
        amount = row["amount_cents"] / 100
        print(f"{row['id']:<5} {row['happened_on']:<12} {row['kind']:<9} {amount:>12.2f}  {row['category']}")

def summary(args):
    month = args.month or date.today().strftime("%Y-%m")
    if len(month) != 7 or month[4] != "-":
        raise SystemExit("Month must use YYYY-MM.")
    with db_connect() as conn:
        rows = conn.execute("""SELECT kind,category,SUM(amount_cents) AS total
            FROM transactions WHERE substr(happened_on,1,7)=?
            GROUP BY kind,category ORDER BY kind,total DESC""", (month,)).fetchall()
    income = sum(r["total"] for r in rows if r["kind"] == "income")
    expense = sum(r["total"] for r in rows if r["kind"] == "expense")
    print(f"\nSummary for {month}\nIncome:  {income/100:.2f}\nExpense: {expense/100:.2f}\nNet:     {(income-expense)/100:.2f}")
    if rows:
        print("\nCategory breakdown:")
        for row in rows:
            print(f"  {row['kind']:<8} {row['category']:<20} {row['total']/100:.2f}")

def export_csv(args):
    with db_connect() as conn:
        rows = conn.execute("SELECT id,kind,amount_cents,category,note,happened_on FROM transactions ORDER BY happened_on,id").fetchall()
    output = Path(args.file)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id","type","amount","category","note","date"])
        for row in rows:
            writer.writerow([row["id"],row["kind"],f"{row['amount_cents']/100:.2f}",
                             row["category"],row["note"],row["happened_on"]])
    print(f"Exported {len(rows)} transactions to {output.resolve()}")

def main():
    parser = argparse.ArgumentParser(description="Track income and expenses locally.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("add", help="Add a transaction")
    p.add_argument("--kind", choices=["income","expense"])
    p.add_argument("--amount", help="Positive amount, e.g. 99.50")
    p.add_argument("--category")
    p.add_argument("--note")
    p.add_argument("--date", help="YYYY-MM-DD; defaults to today")
    p.set_defaults(func=add_transaction)
    p = sub.add_parser("list", help="List recent transactions")
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(func=list_transactions)
    p = sub.add_parser("summary", help="Show a monthly summary")
    p.add_argument("--month", help="YYYY-MM; defaults to current month")
    p.set_defaults(func=summary)
    p = sub.add_parser("export", help="Export all transactions to CSV")
    p.add_argument("file", nargs="?", default="transactions.csv")
    p.set_defaults(func=export_csv)
    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
