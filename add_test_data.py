from main import app
from models import db, Order
with app.app_context():
    statuses = ['pending','shipped','delivered','cancelled','returned','shipped','delivered','pending']
    for i, s in enumerate(statuses):
        o = Order(status=s, total=round(500 + i*150.5, 2))
        db.session.add(o)
    db.session.commit()
    print("Test orders added!")
