import os

def w(p, c):
    os.makedirs(os.path.dirname(p) if os.path.dirname(p) else ".", exist_ok=True)
    open(p, "w", encoding="utf-8").write(c)
    print("OK", p)

w("main.py", """from flask import Flask, redirect, url_for
from models import db
from flask_wtf.csrf import CSRFProtect
app = Flask(__name__)
app.config["SECRET_KEY"] = "imx-trading-secret-2024"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///imx_trading.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)
CSRFProtect(app)
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.products import products_bp
from routes.orders import orders_bp
from routes.finance import finance_bp
from routes.settings import settings_bp
app.register_blueprint(auth_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(products_bp)
app.register_blueprint(orders_bp)
app.register_blueprint(finance_bp)
app.register_blueprint(settings_bp)
@app.route("/")
def index():
    return redirect(url_for("auth_bp.login"))
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        print("Database ready.")
    app.run(debug=True, host="0.0.0.0", port=5000)
""")
print("main.py done!")

