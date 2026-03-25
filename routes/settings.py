from flask import Blueprint, render_template, session, redirect, url_for, request, flash, jsonify
from models import db, User, SubAccount, Role, ChatSettings
import json

settings_bp = Blueprint('settings_bp', __name__, url_prefix='/settings')

def get_current_user():
    if 'user_id' not in session:
        return None
    return User.query.get(session['user_id'])

def login_required_redirect():
    return redirect(url_for('auth_bp.login'))


# ── Settings Hub ──────────────────────────────────────────────────────────────
@settings_bp.route('/')
def index():
    user = get_current_user()
    if not user:
        return login_required_redirect()
    return render_template('settings/index.html', user=user)


# ── Profile / Settings ────────────────────────────────────────────────────────
@settings_bp.route('/profile', methods=['GET', 'POST'])
def profile():
    user = get_current_user()
    if not user:
        return login_required_redirect()

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'change_logo':
            logo = request.files.get('logo')
            if logo and logo.filename:
                import os
                from werkzeug.utils import secure_filename
                ext = logo.filename.rsplit('.', 1)[-1].lower()
                if ext in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
                    save_path = os.path.join('static', 'img', 'logo.' + ext)
                    logo.save(save_path)
                    flash('Logo updated successfully.', 'success')
                else:
                    flash('Invalid file type. Use JPG, PNG or GIF.', 'danger')
            return redirect(url_for('settings_bp.profile'))

        if action == 'change_storename':
            store_name = request.form.get('store_name_en', '').strip()
            if store_name:
                user.username = store_name.lower().replace(' ', '_')
                db.session.commit()
                flash('Store name updated successfully.', 'success')
            return redirect(url_for('settings_bp.profile'))

    return render_template('settings/profile.html', user=user)


# ── Account Settings ──────────────────────────────────────────────────────────
@settings_bp.route('/account-settings', methods=['GET', 'POST'])
def account_settings():
    user = get_current_user()
    if not user:
        return login_required_redirect()

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'change_email':
            new_email = request.form.get('new_email', '').strip()
            if new_email and new_email != user.email:
                existing = User.query.filter_by(email=new_email).first()
                if existing:
                    flash('This email is already in use.', 'danger')
                else:
                    user.email = new_email
                    db.session.commit()
                    flash('Email updated successfully.', 'success')
            return redirect(url_for('settings_bp.account_settings'))

        if action == 'change_phone':
            new_phone = request.form.get('new_phone', '').strip()
            user.phone = new_phone
            db.session.commit()
            flash('Phone number updated successfully.', 'success')
            return redirect(url_for('settings_bp.account_settings'))

        if action == 'change_password':
            current_pw = request.form.get('current_password', '')
            new_pw     = request.form.get('new_password', '')
            confirm_pw = request.form.get('confirm_password', '')
            if not user.check_password(current_pw):
                flash('Current password is incorrect.', 'danger')
            elif new_pw != confirm_pw:
                flash('New passwords do not match.', 'danger')
            elif len(new_pw) < 6:
                flash('Password must be at least 6 characters.', 'danger')
            else:
                user.set_password(new_pw)
                db.session.commit()
                flash('Password changed successfully.', 'success')
            return redirect(url_for('settings_bp.account_settings'))

    return render_template('settings/account_settings.html', user=user)


# ── User Management ───────────────────────────────────────────────────────────
@settings_bp.route('/user-management')
def user_management():
    user = get_current_user()
    if not user:
        return login_required_redirect()

    role_filter   = request.args.get('role', '')
    status_filter = request.args.get('status', '')
    email_filter  = request.args.get('email', '')

    query = SubAccount.query.filter_by(owner_id=user.id)
    if role_filter:
        query = query.filter_by(role=role_filter)
    if status_filter == 'active':
        query = query.filter_by(status=True)
    elif status_filter == 'inactive':
        query = query.filter_by(status=False)
    if email_filter:
        query = query.filter(SubAccount.email.ilike(f'%{email_filter}%'))

    sub_accounts = query.order_by(SubAccount.created_at.desc()).all()

    default_roles = ['Seller Full Access', 'Seller Catalog Access',
                     'Seller Order Access', 'Seller API Access',
                     'Seller Stock Update', 'Viewer']
    custom_roles  = [r.name for r in Role.query.filter_by(owner_id=user.id).all()]
    all_roles     = default_roles + [r for r in custom_roles if r not in default_roles]

    return render_template('settings/user_management.html',
                           user=user,
                           sub_accounts=sub_accounts,
                           all_roles=all_roles,
                           role_filter=role_filter,
                           status_filter=status_filter,
                           email_filter=email_filter)


@settings_bp.route('/user-management/add', methods=['POST'])
def add_sub_account():
    user = get_current_user()
    if not user:
        return login_required_redirect()
    name  = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()
    role  = request.form.get('role', '').strip()
    if not email or not role:
        flash('Email and Role are required.', 'danger')
    else:
        existing = SubAccount.query.filter_by(owner_id=user.id, email=email).first()
        if existing:
            flash('This email already exists as a sub account.', 'danger')
        else:
            acc = SubAccount(owner_id=user.id, name=name, email=email, role=role)
            db.session.add(acc)
            db.session.commit()
            flash(f'Sub account "{email}" added successfully.', 'success')
    return redirect(url_for('settings_bp.user_management'))


@settings_bp.route('/user-management/delete/<int:acc_id>', methods=['POST'])
def delete_sub_account(acc_id):
    user = get_current_user()
    if not user:
        return login_required_redirect()
    acc = SubAccount.query.filter_by(id=acc_id, owner_id=user.id).first_or_404()
    db.session.delete(acc)
    db.session.commit()
    flash('Sub account deleted.', 'success')
    return redirect(url_for('settings_bp.user_management'))


@settings_bp.route('/user-management/toggle/<int:acc_id>', methods=['POST'])
def toggle_sub_account(acc_id):
    user = get_current_user()
    if not user:
        return jsonify({'error': 'unauthorized'}), 401
    acc = SubAccount.query.filter_by(id=acc_id, owner_id=user.id).first_or_404()
    acc.status = not acc.status
    db.session.commit()
    return jsonify({'success': True, 'status': acc.status})


@settings_bp.route('/user-management/modify/<int:acc_id>', methods=['POST'])
def modify_sub_account(acc_id):
    user = get_current_user()
    if not user:
        return login_required_redirect()
    acc  = SubAccount.query.filter_by(id=acc_id, owner_id=user.id).first_or_404()
    acc.name  = request.form.get('name', acc.name).strip()
    acc.email = request.form.get('email', acc.email).strip()
    acc.role  = request.form.get('role', acc.role).strip()
    db.session.commit()
    flash('Sub account updated.', 'success')
    return redirect(url_for('settings_bp.user_management'))


# ── Manage Roles ──────────────────────────────────────────────────────────────
@settings_bp.route('/manage-roles')
def manage_roles():
    user = get_current_user()
    if not user:
        return login_required_redirect()

    default_roles = [
        {'id': None, 'name': 'Seller Full Access',
         'description': 'The Seller Full Access role aims to manage his whole account like products, orders, reports, settings.'},
        {'id': None, 'name': 'Seller Catalog Access',
         'description': 'The Seller Catalog Access role aims to manage products like creation, update, stock handling.'},
        {'id': None, 'name': 'Seller Order Access',
         'description': 'The Seller Order Access role aims to manage orders.'},
        {'id': None, 'name': 'Seller API Access',
         'description': 'The Seller API Access role aims to manage products and orders via API. When logged in to Seller Center, the user has only access to the dashboard.'},
        {'id': None, 'name': 'Seller API Product Access',
         'description': 'The Seller API Order Access role aims to manage products via API.'},
        {'id': None, 'name': 'Seller API Order Access',
         'description': 'The Seller API Order Access role aims to manage orders via API.'},
        {'id': None, 'name': 'Seller Stock Update',
         'description': 'The Seller Stock Update Access role aims to manage stock amount.'},
        {'id': None, 'name': 'Seller Brand User',
         'description': 'Brand Portal Authentication Access'},
        {'id': None, 'name': 'Seller Decorate Shop',
         'description': 'Decorate Shop, only for ISV accounts'},
    ]
    custom_roles = Role.query.filter_by(owner_id=user.id).all()
    return render_template('settings/manage_roles.html',
                           user=user,
                           default_roles=default_roles,
                           custom_roles=custom_roles)


@settings_bp.route('/manage-roles/add', methods=['POST'])
def add_role():
    user = get_current_user()
    if not user:
        return login_required_redirect()
    name = request.form.get('name', '').strip()
    desc = request.form.get('description', '').strip()
    if not name:
        flash('Role name is required.', 'danger')
    else:
        role = Role(owner_id=user.id, name=name, description=desc)
        db.session.add(role)
        db.session.commit()
        flash(f'Role "{name}" created.', 'success')
    return redirect(url_for('settings_bp.manage_roles'))


@settings_bp.route('/manage-roles/delete/<int:role_id>', methods=['POST'])
def delete_role(role_id):
    user = get_current_user()
    if not user:
        return login_required_redirect()
    role = Role.query.filter_by(id=role_id, owner_id=user.id).first_or_404()
    db.session.delete(role)
    db.session.commit()
    flash('Role deleted.', 'success')
    return redirect(url_for('settings_bp.manage_roles'))


# ── Chat Settings ─────────────────────────────────────────────────────────────
@settings_bp.route('/chat-settings', methods=['GET', 'POST'])
def chat_settings():
    user = get_current_user()
    if not user:
        return login_required_redirect()

    cs = ChatSettings.query.filter_by(owner_id=user.id).first()
    if not cs:
        cs = ChatSettings(owner_id=user.id)
        db.session.add(cs)
        db.session.commit()

    if request.method == 'POST':
        tab = request.form.get('tab', 'user_management')
        if tab == 'user_management':
            cs.weekday_from       = request.form.get('weekday_from', '00:00')
            cs.weekday_to         = request.form.get('weekday_to', '23:59')
            cs.weekend_from       = request.form.get('weekend_from', '00:00')
            cs.weekend_to         = request.form.get('weekend_to', '23:59')
            cs.allow_offer        = 'allow_offer' in request.form
            cs.enable_lisa        = 'enable_lisa' in request.form
            cs.assign_to_admin    = 'assign_to_admin' in request.form
            cs.assign_by_capacity = 'assign_by_capacity' in request.form
        elif tab == 'auto_reply':
            cs.auto_reply_enabled = 'auto_reply_enabled' in request.form
            cs.auto_reply_msg     = request.form.get('auto_reply_msg', '')
        elif tab == 'notification':
            cs.notif_sound   = 'notif_sound' in request.form
            cs.notif_desktop = 'notif_desktop' in request.form
        elif tab == 'quick_reply':
            replies = request.form.getlist('quick_reply')
            cs.quick_replies = json.dumps([r for r in replies if r.strip()])
        db.session.commit()
        flash('Settings saved successfully.', 'success')
        return redirect(url_for('settings_bp.chat_settings', tab=tab))

    active_tab    = request.args.get('tab', 'user_management')
    quick_replies = json.loads(cs.quick_replies or '[]')
    sub_accounts  = SubAccount.query.filter_by(owner_id=user.id).all()

    return render_template('settings/chat_settings.html',
                           user=user, cs=cs,
                           active_tab=active_tab,
                           quick_replies=quick_replies,
                           sub_accounts=sub_accounts)