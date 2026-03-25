from flask import Blueprint, render_template, session, redirect, url_for, request, flash
from models import Product, db

products_bp = Blueprint('products', __name__, url_prefix='/products')

@products_bp.route('/')
def list_products():
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    products = Product.query.all()
    return render_template('products/list.html', products=products)

@products_bp.route('/add', methods=['GET', 'POST'])
def add_product():
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    if request.method == 'POST':
        name        = request.form.get('name', '').strip()
        category    = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        price       = request.form.get('price', '').strip()
        stock       = request.form.get('stock', '0').strip()
        sku         = request.form.get('sku', '').strip()
        weight      = request.form.get('weight', '').strip()
        status      = request.form.get('status', 'active')

        if not name:
            flash('Product name is required.', 'danger')
            return render_template('products/add.html')
        if not price:
            flash('Price is required.', 'danger')
            return render_template('products/add.html')
        try:
            product = Product(
                name=name,
                category=category or None,
                description=description or None,
                price=float(price),
                stock=int(stock) if stock else 0,
                sku=sku or None,
                weight=float(weight) if weight else None,
                status=status
            )
            db.session.add(product)
            db.session.commit()
            flash(f'"{name}" {"saved as draft" if status == "draft" else "added successfully"}!', 'success')
            return redirect(url_for('products.list_products'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'danger')
    return render_template('products/add.html')

@products_bp.route('/view/<int:id>')
def view_product(id):
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    product = Product.query.get_or_404(id)
    return render_template('products/view.html', product=product)

@products_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_product(id):
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    product = Product.query.get_or_404(id)
    if request.method == 'POST':
        name        = request.form.get('name', '').strip()
        category    = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        price       = request.form.get('price', '').strip()
        stock       = request.form.get('stock', '0').strip()
        sku         = request.form.get('sku', '').strip()
        weight      = request.form.get('weight', '').strip()
        status      = request.form.get('status', product.status)

        if not name:
            flash('Product name is required.', 'danger')
            return render_template('products/edit.html', product=product)
        if not price:
            flash('Price is required.', 'danger')
            return render_template('products/edit.html', product=product)
        try:
            product.name        = name
            product.category    = category or None
            product.description = description or None
            product.price       = float(price)
            product.stock       = int(stock) if stock else 0
            product.sku         = sku or None
            product.weight      = float(weight) if weight else None
            product.status      = status
            db.session.commit()
            flash(f'"{name}" updated successfully!', 'success')
            return redirect(url_for('products.list_products'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'danger')
    return render_template('products/edit.html', product=product)

@products_bp.route('/delete/<int:id>', methods=['POST'])
def delete_product(id):
    if 'user_id' not in session:
        return redirect(url_for('auth_bp.login'))
    product = Product.query.get_or_404(id)
    try:
        name = product.name
        db.session.delete(product)
        db.session.commit()
        flash(f'"{name}" deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('products.list_products'))

@products_bp.route('/ai-seo', methods=['POST'])
def ai_seo():
    if 'user_id' not in session:
        return {'error': 'Unauthorized'}, 401
    import json, re
    from flask import jsonify

    data = request.get_json()
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'Product name required'}), 400

    # ===== KEYWORD DATABASE by category =====
    kw_db = {
        'phone': ['smartphone','mobile phone','android phone','4G phone','dual sim','camera phone','budget phone','gaming phone','fast charging phone','unlocked phone'],
        'camera': ['digital camera','DSLR camera','mirrorless camera','4K camera','camera with wifi','vlogging camera','wide angle camera','camera accessories','photography','zoom lens camera'],
        'laptop': ['laptop computer','gaming laptop','lightweight laptop','business laptop','laptop with SSD','Windows laptop','budget laptop','laptop under 50000','fast processor laptop','laptop for students'],
        'watch': ['smart watch','digital watch','analog watch','waterproof watch','fitness tracker watch','men watch','women watch','branded watch','watch with heart rate','luxury watch'],
        'headphone': ['wireless headphone','bluetooth headphone','noise cancelling headphone','earphone','earbuds','gaming headset','bass headphone','sports earphone','true wireless earbuds','HD audio headphone'],
        'shirt': ['men shirt','cotton shirt','formal shirt','casual shirt','polo shirt','half sleeve shirt','full sleeve shirt','slim fit shirt','printed shirt','office shirt'],
        'dress': ['women dress','casual dress','party dress','maxi dress','summer dress','cotton dress','printed dress','evening dress','fashion dress','trendy dress'],
        'shoes': ['men shoes','women shoes','sports shoes','running shoes','formal shoes','sneakers','casual shoes','leather shoes','waterproof shoes','comfortable shoes'],
        'bag': ['backpack','laptop bag','school bag','travel bag','handbag','shoulder bag','leather bag','waterproof bag','women bag','men bag'],
        'tv': ['smart TV','LED TV','android TV','4K TV','OLED TV','55 inch TV','HD TV','curved TV','TV with wifi','home theater TV'],
        'fan': ['ceiling fan','table fan','wall fan','rechargeable fan','USB fan','silent fan','high speed fan','energy saving fan','3 blade fan','remote control fan'],
        'rice cooker': ['electric rice cooker','automatic rice cooker','digital rice cooker','large rice cooker','mini rice cooker','non stick rice cooker','fast cook rice cooker','multi cooker','rice warmer','japanese rice cooker'],
        'cream': ['face cream','moisturizer cream','whitening cream','anti aging cream','sunscreen cream','body lotion','night cream','day cream','herbal cream','skin care cream'],
        'lipstick': ['matte lipstick','glossy lipstick','long lasting lipstick','waterproof lipstick','lip color','nude lipstick','red lipstick','lip gloss','moisturizing lipstick','Korean lipstick'],
        'trimmer': ['hair trimmer','beard trimmer','body trimmer','electric trimmer','rechargeable trimmer','waterproof trimmer','men grooming kit','shaver trimmer','cordless trimmer','precision trimmer'],
        'chair': ['office chair','gaming chair','ergonomic chair','adjustable chair','mesh chair','executive chair','computer chair','comfortable chair','reclining chair','foldable chair'],
        'default': ['best price','original product','fast delivery','high quality','premium','authentic','top rated','popular','branded','discount offer']
    }

    # ===== DETECT CATEGORY =====
    name_lower = name.lower()
    detected = 'default'
    for cat in kw_db:
        if cat in name_lower:
            detected = cat
            break

    keywords = kw_db[detected][:8]

    # ===== SEO SCORE =====
    score = 30
    words = name.split()
    if len(words) >= 3: score += 15
    if len(words) >= 5: score += 10
    if len(name) >= 20: score += 10
    if len(name) >= 40: score += 10
    if any(c.isdigit() for c in name): score += 10
    has_spec = any(x in name_lower for x in ['mm','inch','gb','tb','mb','kg','cm','ml','w ','hz','v '])
    if has_spec: score += 15
    score = min(score, 100)

    # ===== GENERATE TITLES =====
    # Title 1: Add quality + category keyword
    title1 = f"{name} - High Quality | Best Price in Bangladesh"
    # Title 2: Add top keyword
    top_kw = keywords[0] if keywords else ''
    title2 = f"{name} | {top_kw.title()} | Fast Delivery Bangladesh"
    # Title 3: Full SEO style
    title3 = f"Original {name} - {keywords[1].title() if len(keywords)>1 else 'Premium'} | Top Rated | IMX Trading"

    titles = [title1[:255], title2[:255], title3[:255]]

    # ===== GENERATE DESCRIPTIONS =====
    kw_str = ', '.join(keywords[:5])
    desc1 = (
        f"Introducing the {name} — a top-quality product available at the best price in Bangladesh. "
        f"This product is perfect for those looking for {keywords[0]} with excellent performance and durability. "
        f"Whether you need it for personal use or as a gift, the {name} delivers outstanding value. "
        f"Key features include premium build quality, long-lasting performance, and modern design. "
        f"Shop now and enjoy fast delivery across Bangladesh. "
        f"Related searches: {kw_str}. "
        f"Order today from IMX Trading — your trusted online marketplace."
    )
    desc2 = (
        f"The {name} is one of the most popular products in its category. "
        f"Designed for everyday use, it combines functionality with style. "
        f"This {keywords[0] if keywords else 'product'} is built to last and backed by quality assurance. "
        f"Available at a competitive price, it offers great value for money. "
        f"Features: high-quality materials, reliable performance, easy to use. "
        f"Perfect for buyers searching for {keywords[1] if len(keywords)>1 else name} online. "
        f"Free shipping available. 100% authentic product. Order from IMX Trading today and get it delivered fast."
    )

    return jsonify({
        'score': score,
        'titles': titles,
        'keywords': keywords,
        'descriptions': [desc1, desc2]
    })

@products_bp.route('/toggle/<int:id>', methods=['POST'])
def toggle_status(id):
    if 'user_id' not in session:
        return {'error': 'Unauthorized'}, 401
    from flask import jsonify
    import json
    product = Product.query.get_or_404(id)
    try:
        data = json.loads(request.data)
        product.status = data.get('status', 'active')
        db.session.commit()
        return jsonify({'success': True, 'status': product.status})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500