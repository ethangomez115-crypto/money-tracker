# Money Tracker

A terminal-based personal income and expense tracker using Python's standard library and SQLite.

## Features
- Record income and expenses with category, amount, date and note
- View recent transactions and category totals
- Filter summaries by month
- Export transactions to CSV
- Persistent local database

## Run
```bash
python tracker.py add
python tracker.py list
python tracker.py summary
python tracker.py export transactions.csv
``
No third-party packages are required. Use `python tracker.py --help` for commands.

## Privacy
Your transactions stay in the local `money_tracker.db` file. Do not commit personal financial data.

## License
MIT