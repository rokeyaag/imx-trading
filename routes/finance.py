from flask import Blueprint, render_template, session, redirect, url_for, request, make_response
from models import db, Transaction
from datetime import datetime, timedelta
import csv
import io

finance_bp = Blueprint('finance', __name__, url_prefix='/finance')

def login_required():
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    return None

@finance_bp.route('/')
def index():
    redir = login_required()
    if redir: return redir
    return redirect(url_for('finance.income_overview'))

# ─── Income Overview tab ─────────────────────────────────────────────────────
@finance_bp.route('/overview')
def income_overview():
    redir = login_required()
    if redir: return redir
    today = datetime.now()
    days_ahead = (2 - today.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    release_date = (today + timedelta(days=days_ahead)).strftime('%d %b %Y')
    recent_transactions = Transaction.query.order_by(Transaction.transaction_date.desc()).limit(5).all()
    return render_template('finance/income_overview.html',
        to_release=25570.73,
        pending_return=0.00,
        release_date=release_date,
        recent_transactions=recent_transactions,
    )

# ─── Income Statement tab ────────────────────────────────────────────────────
@finance_bp.route('/statement')
def income_statement():
    redir = login_required()
    if redir: return redir
    return render_template('finance/income_statement.html')

# ─── Income Details tab ──────────────────────────────────────────────────────
@finance_bp.route('/income')
def my_income():
    redir = login_required()
    if redir: return redir
    date_from    = request.args.get('date_from', (datetime.today() - timedelta(days=7)).strftime('%Y-%m-%d'))
    date_to      = request.args.get('date_to', datetime.today().strftime('%Y-%m-%d'))
    txn_type     = request.args.get('txn_type', '')
    order_search = request.args.get('order_search', '')
    page         = max(1, int(request.args.get('page', 1)))
    per_page     = 20
    query = Transaction.query
    try:
        df = datetime.strptime(date_from, '%Y-%m-%d')
        dt = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
        query = query.filter(Transaction.transaction_date >= df, Transaction.transaction_date < dt)
    except Exception:
        pass
    if txn_type:
        query = query.filter(Transaction.fee_name.ilike(f'%{txn_type.replace("_", " ")}%'))
    if order_search:
        query = query.filter(Transaction.order_number.ilike(f'%{order_search}%'))
    total_count  = query.count()
    transactions = query.order_by(Transaction.transaction_date.desc())\
                        .offset((page - 1) * per_page).limit(per_page).all()
    all_txns     = query.all()
    revenue      = sum(t.amount for t in all_txns if t.amount > 0)
    deductions   = sum(t.amount for t in all_txns if t.amount < 0)
    total_amount = revenue + deductions
    total_pages  = max(1, -(-total_count // per_page))
    return render_template('finance/my_income.html',
        transactions=transactions,
        total_count=total_count,
        total_pages=total_pages,
        page=page,
        date_from=date_from,
        date_to=date_to,
        txn_type=txn_type,
        order_search=order_search,
        total_amount=total_amount,
        revenue=revenue,
        deductions=deductions,
    )

# ─── Download ────────────────────────────────────────────────────────────────
@finance_bp.route('/income/download')
def download_income():
    redir = login_required()
    if redir: return redir
    transactions = Transaction.query.order_by(Transaction.transaction_date.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Transaction Date','Fee Name','Statement Number','Amount','Order Number','Product','Comment'])
    for t in transactions:
        writer.writerow([
            t.transaction_date.strftime('%d %b %Y') if t.transaction_date else '',
            t.fee_name or '',
            t.statement_number or '',
            t.amount,
            t.order_number or '',
            t.product_name or '',
            t.comment or '',
        ])
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = 'attachment; filename=income_details.csv'
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    return response
