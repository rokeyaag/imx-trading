from flask import Blueprint, render_template, session, redirect, url_for, request, jsonify
from models import Product, Order, db
from sqlalchemy import func

assortment_bp = Blueprint('assortment', __name__, url_prefix='/assortment')


def login_required():
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    return None


@assortment_bp.route('/')
def index():
    r = login_required()
    if r: return r
    return redirect(url_for('assortment.growth_center'))


@assortment_bp.route('/growth-center')
def growth_center():
    return render_template('assortment/growth_center.html')

    # Get filter params
    search      = request.args.get('search', '').strip()
    category    = request.args.get('category', '').strip()
    filter_type = request.args.get('filter_type', 'Product Title').strip()
    step        = request.args.get('step', 'potential').strip()

    # Get all categories for dropdown
    categories = db.session.query(Product.category).filter(
        Product.category != None, Product.category != ''
    ).distinct().all()
    categories = [c[0] for c in categories]

    # Base query — active products only
    query = Product.query.filter(Product.status == 'active')

    # Search filter
    if search:
        if filter_type == 'Product Title':
            query = query.filter(Product.name.ilike(f'%{search}%'))
        elif filter_type == 'SKU':
            query = query.filter(Product.sku.ilike(f'%{search}%'))

    # Category filter
    if category:
        query = query.filter(Product.category == category)

    products = query.order_by(Product.created_at.desc()).all()

    # Stats for step indicators
    total_products   = Product.query.filter_by(status='active').count()
    total_orders     = Order.query.count()
    shipped_orders   = Order.query.filter(Order.status.in_(['shipped','delivered'])).count()

    # Determine step completion
    step1_done = total_products > 0
    step2_done = total_orders > 0
    step3_done = total_products >= 3
    step4_done = shipped_orders >= 5

    # Enrich products with performance data
    enriched = []
    for p in products:
        # Get order count for this product
        order_count = Order.query.filter(
            Order.product_name.ilike(f'%{p.name}%')
        ).count()

        # Calculate performance score
        perf_score = 0
        if p.stock > 10: perf_score += 30
        if p.price > 0:  perf_score += 20
        if p.image:      perf_score += 20
        if p.description and len(p.description) > 50: perf_score += 15
        if order_count > 0: perf_score += 15

        # Determine benefit level
        if perf_score >= 80:
            benefit = 'Hero Product'
            benefit_class = 'hero'
        elif perf_score >= 60:
            benefit = 'Potential Hero'
            benefit_class = 'potential'
        elif perf_score >= 40:
            benefit = 'Growing'
            benefit_class = 'growing'
        else:
            benefit = 'New Listing'
            benefit_class = 'new'

        # Stock status
        if p.stock == 0:
            stock_status = 'Out of Stock'
            stock_class  = 'danger'
        elif p.stock <= 5:
            stock_status = 'Low Stock'
            stock_class  = 'warning'
        else:
            stock_status = 'In Stock'
            stock_class  = 'success'

        enriched.append({
            'product':      p,
            'order_count':  order_count,
            'perf_score':   perf_score,
            'benefit':      benefit,
            'benefit_class':benefit_class,
            'stock_status': stock_status,
            'stock_class':  stock_class,
        })

    # PHP Benefits count
    php_total    = len(products)
    php_complete = sum(1 for e in enriched if e['perf_score'] >= 60)

    return render_template('assortment/growth_center.html',
        enriched=enriched,
        categories=categories,
        search=search,
        category=category,
        filter_type=filter_type,
        step=step,
        total_products=total_products,
        total_orders=total_orders,
        step1_done=step1_done,
        step2_done=step2_done,
        step3_done=step3_done,
        step4_done=step4_done,
        php_total=php_total,
        php_complete=php_complete,
    )


@assortment_bp.route('/api/product-performance/<int:product_id>')
def product_performance(product_id):
    r = login_required()
    if r: return jsonify({'error': 'unauthorized'}), 401

    product = Product.query.get_or_404(product_id)
    order_count = Order.query.filter(
        Order.product_name.ilike(f'%{product.name}%')
    ).count()
    total_revenue = db.session.query(func.sum(Order.total)).filter(
        Order.product_name.ilike(f'%{product.name}%')
    ).scalar() or 0

    return jsonify({
        'name':          product.name,
        'price':         product.price,
        'stock':         product.stock,
        'order_count':   order_count,
        'total_revenue': float(total_revenue),
        'status':        product.status,
    })