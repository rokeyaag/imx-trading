from flask import Blueprint, render_template, session, redirect, url_for
from models import Order, Product, User

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@dashboard_bp.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    user = User.query.get(session['user_id'])
    total_orders = Order.query.count()
    total_products = Product.query.count()
    unpaid_orders = Order.query.filter_by(status='unpaid').count()
    pending_orders = Order.query.filter_by(status='ready_to_ship').count()
    shipped_orders = Order.query.filter_by(status='shipped').count()
    delivered_orders = Order.query.filter_by(status='delivered').count()
    cancelled_orders = Order.query.filter_by(status='cancelled').count()
    total_revenue = sum([o.total for o in Order.query.filter_by(status='delivered').all()])
    return render_template('dashboard/index.html',
        user=user,
        total_orders=total_orders,
        total_products=total_products,
        unpaid_orders=unpaid_orders,
        pending_orders=pending_orders,
        shipped_orders=shipped_orders,
        delivered_orders=delivered_orders,
        cancelled_orders=cancelled_orders,
        total_revenue=total_revenue
    )
