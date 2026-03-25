from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80), unique=True, nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    phone         = db.Column(db.String(20), default='')
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class SubAccount(db.Model):
    __tablename__ = 'sub_accounts'
    id         = db.Column(db.Integer, primary_key=True)
    owner_id   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name       = db.Column(db.String(100), default='')
    email      = db.Column(db.String(120), nullable=False)
    role       = db.Column(db.String(100), default='Viewer')
    status     = db.Column(db.Boolean, default=True)
    is_owner   = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    owner = db.relationship('User', backref='sub_accounts')


class Role(db.Model):
    __tablename__ = 'roles'
    id          = db.Column(db.Integer, primary_key=True)
    owner_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name        = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), default='')
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    owner = db.relationship('User', backref='roles')


class ChatSettings(db.Model):
    __tablename__ = 'chat_settings'
    id                    = db.Column(db.Integer, primary_key=True)
    owner_id              = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    weekday_from          = db.Column(db.String(10), default='00:00')
    weekday_to            = db.Column(db.String(10), default='23:59')
    weekend_from          = db.Column(db.String(10), default='00:00')
    weekend_to            = db.Column(db.String(10), default='23:59')
    allow_offer           = db.Column(db.Boolean, default=False)
    enable_lisa           = db.Column(db.Boolean, default=True)
    lisa_priority         = db.Column(db.String(50), default='Live Agent Priority')
    assign_to_admin       = db.Column(db.Boolean, default=True)
    assign_by_capacity    = db.Column(db.Boolean, default=False)
    # Quick Reply / Auto Reply / Notification stored as JSON text
    quick_replies         = db.Column(db.Text, default='[]')
    auto_reply_msg        = db.Column(db.Text, default='')
    auto_reply_enabled    = db.Column(db.Boolean, default=False)
    notif_sound           = db.Column(db.Boolean, default=True)
    notif_desktop         = db.Column(db.Boolean, default=True)
    updated_at            = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    owner = db.relationship('User', backref='chat_settings')


class Product(db.Model):
    __tablename__ = 'products'
    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(200), nullable=False)
    sku           = db.Column(db.String(100))
    category      = db.Column(db.String(100))
    description   = db.Column(db.Text)
    price         = db.Column(db.Float, default=0)
    special_price = db.Column(db.Float, default=0)
    stock         = db.Column(db.Integer, default=0)
    weight        = db.Column(db.Float, default=0)
    image         = db.Column(db.String(200), default='')
    status        = db.Column(db.String(20), default='active')
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)


class Order(db.Model):
    __tablename__ = 'orders'
    id             = db.Column(db.Integer, primary_key=True)
    order_number   = db.Column(db.String(50), unique=True)
    customer_name  = db.Column(db.String(100))
    customer_phone = db.Column(db.String(20))
    product_name   = db.Column(db.String(200))
    product_sku    = db.Column(db.String(100))
    quantity       = db.Column(db.Integer, default=1)
    original_price = db.Column(db.Float, default=0)
    total          = db.Column(db.Float, default=0.0)
    delivery       = db.Column(db.String(50), default='Standard')
    tracking_number= db.Column(db.String(100))
    payment_method = db.Column(db.String(20), default='COD')
    status         = db.Column(db.String(50), default='ready_to_ship')
    is_campaign    = db.Column(db.Boolean, default=False)
    created_at     = db.Column(db.DateTime, default=datetime.utcnow)


class Transaction(db.Model):
    __tablename__    = 'transactions'
    id               = db.Column(db.Integer, primary_key=True)
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow)
    fee_name         = db.Column(db.String(100))
    statement_number = db.Column(db.String(60))
    amount           = db.Column(db.Float, default=0.0)
    order_number     = db.Column(db.String(60))
    order_line_id    = db.Column(db.String(60))
    product_name     = db.Column(db.String(200))
    comment          = db.Column(db.String(200), default='')
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)