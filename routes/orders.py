from flask import Blueprint, render_template, session, redirect, url_for
from models import Order

orders_bp = Blueprint('orders_bp', __name__, url_prefix='/orders')

@orders_bp.route('/')
def list_orders():
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('orders/list.html', orders=orders)

@orders_bp.route('/returns')
def return_orders():
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    return_orders = Order.query.filter(
        Order.status.in_(['cancelled', 'refund', 'returned'])
    ).order_by(Order.created_at.desc()).all()
    return render_template('orders/return_orders.html', return_orders=return_orders)

@orders_bp.route('/print/awb/<int:order_id>')
def print_awb(order_id):
    order = Order.query.get_or_404(order_id)
    return render_template('orders/print_awb.html', order=order)

@orders_bp.route('/print/invoice/<int:order_id>')
def print_invoice(order_id):
    order = Order.query.get_or_404(order_id)
    return render_template('orders/print_invoice.html', order=order)

@orders_bp.route('/print/picklist/<int:order_id>')
def print_picklist(order_id):
    order = Order.query.get_or_404(order_id)
    return render_template('orders/print_picklist.html', order=order)

@orders_bp.route('/reviews')
def reviews():
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    return render_template('orders/reviews.html')