from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, make_response, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from config import Config
from models import db, User, Category, Account, Transaction
from forms import LoginForm, RegisterForm, TransactionForm, CategoryForm, AccountForm
from datetime import datetime, date
import io, csv
from flask_compress import Compress

login_manager = LoginManager()
login_manager.login_view = 'login'

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    # Improve static file caching (one year) and enable compression
    app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 31536000
    Compress(app)
    db.init_app(app)
    login_manager.init_app(app)

    # Ensure database tables exist on first run so the app can start without running db_init.py
    with app.app_context():
        db.create_all()
        # Minimal seed: create admin user if database is fresh
        if not User.query.filter_by(username='admin').first():
            u = User(username='admin', email='admin@example.com')
            u.set_password('admin')
            db.session.add(u)
            db.session.commit()

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.route('/')
    def home():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        return redirect(url_for('login'))

    @app.route('/dashboard')
    @login_required
    def dashboard():
        # summary
        total_income = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.type=='income', Transaction.user_id==current_user.id).scalar() or 0
        total_expense = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.type=='expense', Transaction.user_id==current_user.id).scalar() or 0
        # monthly breakdown last 6 months
        from datetime import date
        import calendar
        today = date.today()
        labels = []
        income_data = []
        expense_data = []
        for i in range(5, -1, -1):
            m = (today.month - i -1) % 12 + 1
            y = today.year + ((today.month - i -1)//12)
            labels.append(f"{calendar.month_abbr[m]} {y}")
            start = datetime(y,m,1).date()
            # compute end of month
            last_day = calendar.monthrange(y,m)[1]
            end = datetime(y,m,last_day).date()
            inc = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.type=='income', Transaction.user_id==current_user.id, Transaction.date>=start, Transaction.date<=end).scalar() or 0
            exp = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.type=='expense', Transaction.user_id==current_user.id, Transaction.date>=start, Transaction.date<=end).scalar() or 0
            income_data.append(inc)
            expense_data.append(exp)

        today_str = today.strftime('%d %B %Y')
        month_str = today.strftime('%B %Y')
        year_str = str(today.year)
        income_today = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.type=='income', Transaction.user_id==current_user.id, Transaction.date==today).scalar() or 0
        expense_today = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.type=='expense', Transaction.user_id==current_user.id, Transaction.date==today).scalar() or 0
        month_start = datetime(today.year, today.month, 1).date()
        month_end = datetime(today.year, today.month, calendar.monthrange(today.year, today.month)[1]).date()
        income_month = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.type=='income', Transaction.user_id==current_user.id, Transaction.date>=month_start, Transaction.date<=month_end).scalar() or 0
        expense_month = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.type=='expense', Transaction.user_id==current_user.id, Transaction.date>=month_start, Transaction.date<=month_end).scalar() or 0

        chart_data = {
            'labels': labels,
            'datasets': [
                {
                    'label': 'Pemasukan',
                    'backgroundColor': '#4caf50',
                    'borderColor': '#4caf50',
                    'data': income_data
                },
                {
                    'label': 'Pengeluaran',
                    'backgroundColor': '#f44336',
                    'borderColor': '#f44336',
                    'data': expense_data
                }
            ]
        }
        pie_data = {
            'labels': ['Pemasukan', 'Pengeluaran'],
            'datasets': [
                {
                    'data': [total_income, total_expense],
                    'backgroundColor': ['#4caf50', '#f44336']
                }
            ]
        }

        return render_template(
            'dashboard.html',
            total_income=total_income,
            total_expense=total_expense,
            labels=labels,
            income_data=income_data,
            expense_data=expense_data,
            chart_data=chart_data,
            pie_data=pie_data,
            income_today=income_today,
            expense_today=expense_today,
            income_month=income_month,
            expense_month=expense_month,
            today_str=today_str,
            month_str=month_str,
            year_str=year_str,
        )

    @app.route('/login', methods=['GET','POST'])
    def login():
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(username=form.username.data).first()
            if user and user.check_password(form.password.data):
                login_user(user)
                return redirect(request.args.get('next') or url_for('dashboard'))
            flash('Login gagal. Periksa username dan password.')
        return render_template('login.html', form=form)

    @app.route('/register', methods=['GET','POST'])
    def register():
        form = RegisterForm()
        if form.validate_on_submit():
            if User.query.filter_by(username=form.username.data).first():
                flash('Username sudah dipakai.')
            else:
                u = User(username=form.username.data, email=form.email.data)
                u.set_password(form.password.data)
                db.session.add(u)
                db.session.commit()
                flash('Registrasi berhasil. Silakan login.')
                return redirect(url_for('login'))
        return render_template('register.html', form=form)

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        return redirect(url_for('login'))

    # Transactions CRUD
    @app.route('/transactions')
    @login_required
    def list_transactions():
        page = request.args.get('page', 1, type=int)
        q = Transaction.query.filter_by(user_id=current_user.id).order_by(Transaction.date.desc()).paginate(page=page, per_page=10)
        return render_template('list_transactions.html', transactions=q)

    @app.route('/transactions/add', methods=['GET','POST'])
    @login_required
    def add_transaction():
        form = TransactionForm()
        form.category.choices = [(c.id,c.name) for c in Category.query.filter_by(user_id=current_user.id).all()]
        form.account.choices = [(a.id,a.name) for a in Account.query.filter_by(user_id=current_user.id).all()]
        if form.validate_on_submit():
            t = Transaction(date=form.date.data, description=form.description.data, amount=form.amount.data, type=form.type.data, category_id=form.category.data, account_id=form.account.data, note=form.note.data, user_id=current_user.id)
            db.session.add(t)
            db.session.commit()
            flash('Transaksi disimpan.')
            return redirect(url_for('list_transactions'))
        return render_template('add_edit_transaction.html', form=form)

    @app.route('/transactions/edit/<int:id>', methods=['GET','POST'])
    @login_required
    def edit_transaction(id):
        t = Transaction.query.get_or_404(id)
        # ensure transaction belongs to current user
        if t.user_id != current_user.id:
            abort(404)
        form = TransactionForm(obj=t)
        form.category.choices = [(c.id,c.name) for c in Category.query.filter_by(user_id=current_user.id).all()]
        form.account.choices = [(a.id,a.name) for a in Account.query.filter_by(user_id=current_user.id).all()]
        if form.validate_on_submit():
            t.date = form.date.data
            t.description = form.description.data
            t.amount = form.amount.data
            t.type = form.type.data
            t.category_id = form.category.data
            t.account_id = form.account.data
            t.note = form.note.data
            db.session.commit()
            flash('Transaksi diperbarui.')
            return redirect(url_for('list_transactions'))
        # set defaults for select fields
        form.category.data = t.category_id
        form.account.data = t.account_id
        return render_template('add_edit_transaction.html', form=form)

    @app.route('/transactions/delete/<int:id>', methods=['POST'])
    @login_required
    def delete_transaction(id):
        t = Transaction.query.get_or_404(id)
        if t.user_id != current_user.id:
            abort(404)
        db.session.delete(t)
        db.session.commit()
        flash('Transaksi dihapus.')
        return redirect(url_for('list_transactions'))

    # CSV Export
    @app.route('/export/csv')
    @login_required
    def export_csv():
        si = io.StringIO()
        cw = csv.writer(si)
        cw.writerow(['id','date','description','type','category','account','amount','note'])
        for t in Transaction.query.filter_by(user_id=current_user.id).order_by(Transaction.date.desc()).all():
            cw.writerow([t.id, t.date.isoformat(), t.description or '', t.type, t.category.name if t.category else '', t.account.name if t.account else '', t.amount, t.note or ''])
        output = make_response(si.getvalue())
        output.headers['Content-Disposition'] = 'attachment; filename=transactions.csv'
        output.headers['Content-Type'] = 'text/csv; charset=utf-8'
        return output

    # CSV Import
    @app.route('/import/csv', methods=['GET','POST'])
    @login_required
    def import_csv():
        if request.method == 'POST':
            f = request.files.get('file')
            if not f:
                flash('Tidak ada file yang diunggah.')
                return redirect(url_for('import_csv'))
            stream = io.StringIO(f.stream.read().decode('utf-8', errors='ignore'))
            reader = csv.DictReader(stream)
            created = 0
            for row in reader:
                # parse fields with some robustness
                d = None
                for fmt in ('%Y-%m-%d','%d/%m/%Y','%d-%m-%Y'):
                    try:
                        d = datetime.strptime(row.get('date','').strip(), fmt).date()
                        break
                    except Exception:
                        continue
                if d is None:
                    d = date.today()
                desc = row.get('description') or row.get('keterangan') or ''
                typ = (row.get('type') or row.get('tipe') or 'income').strip().lower()
                amount_raw = row.get('amount') or row.get('jumlah') or '0'
                amount = int(''.join(ch for ch in amount_raw if ch.isdigit())) if any(ch.isdigit() for ch in amount_raw) else 0
                cat_name = row.get('category') or row.get('kategori') or 'Lainnya'
                acc_name = row.get('account') or row.get('akun') or 'Kas'
                note = row.get('note') or row.get('catatan') or ''
                # find or create category/account
                cat = Category.query.filter_by(name=cat_name, user_id=current_user.id).first()
                if not cat:
                    cat = Category(name=cat_name, type='income' if typ=='income' else 'expense', user_id=current_user.id)
                    db.session.add(cat)
                    db.session.flush()
                acc = Account.query.filter_by(name=acc_name, user_id=current_user.id).first()
                if not acc:
                    acc = Account(name=acc_name, user_id=current_user.id)
                    db.session.add(acc)
                    db.session.flush()
                t = Transaction(date=d, description=desc, amount=amount, type=typ if typ in ('income','expense') else 'income', category_id=cat.id, account_id=acc.id, note=note, user_id=current_user.id)
                db.session.add(t)
                created += 1
            db.session.commit()
            flash(f'Import selesai. {created} baris ditambahkan.')
            return redirect(url_for('list_transactions'))
        return render_template('import_csv.html')

    # Reports
    @app.route('/reports')
    @login_required
    def reports():
        # support optional date range or quick period filters (daily/monthly/yearly)
        period = request.args.get('period')  # 'daily', 'monthly', 'yearly' or None
        date_s = request.args.get('date')    # for daily (YYYY-MM-DD)
        month_s = request.args.get('month')  # for monthly (YYYY-MM)
        year_s = request.args.get('year')    # for yearly (YYYY)

        start = None
        end = None
        # compute start/end based on period
        try:
            if period == 'daily' and date_s:
                d = datetime.strptime(date_s, '%Y-%m-%d').date()
                start = d
                end = d
            elif period == 'monthly' and month_s:
                y,m = month_s.split('-')
                y = int(y); m = int(m)
                start = datetime(y,m,1).date()
                import calendar
                last = calendar.monthrange(y,m)[1]
                end = datetime(y,m,last).date()
            elif period == 'yearly' and year_s:
                y = int(year_s)
                start = datetime(y,1,1).date()
                end = datetime(y,12,31).date()
        except Exception:
            start = None; end = None

        # fallback to explicit start/end if provided
        start_s = request.args.get('start')
        end_s = request.args.get('end')
        try:
            if start_s:
                start = datetime.strptime(start_s, '%Y-%m-%d').date()
        except Exception:
            pass
        try:
            if end_s:
                end = datetime.strptime(end_s, '%Y-%m-%d').date()
        except Exception:
            pass

        q = Transaction.query.filter_by(user_id=current_user.id)
        if start:
            q = q.filter(Transaction.date >= start)
        if end:
            q = q.filter(Transaction.date <= end)
        transactions = q.order_by(Transaction.date.desc()).all()
        total_income = sum([t.amount for t in transactions if t.type=='income'])
        total_expense = sum([t.amount for t in transactions if t.type=='expense'])
        # friendly label for current filter
        if period == 'daily' and date_s:
            filter_label = f"Harian: {date_s}"
        elif period == 'monthly' and month_s:
            filter_label = f"Bulanan: {month_s}"
        elif period == 'yearly' and year_s:
            filter_label = f"Tahunan: {year_s}"
        elif start and end:
            filter_label = f"Periode: {start.isoformat()} — {end.isoformat()}"
        else:
            filter_label = 'Semua Waktu'

        return render_template('reports.html', transactions=transactions, total_income=total_income, total_expense=total_expense, start=start.isoformat() if start else '', end=end.isoformat() if end else '', filter_label=filter_label, period=period or '')

    # REST API for transactions (basic)
    @app.route('/api/transactions', methods=['GET','POST'])
    @login_required
    def api_transactions():
        if request.method == 'GET':
            # optional filters
            typ = request.args.get('type')
            q = Transaction.query.filter_by(user_id=current_user.id)
            if typ in ('income','expense'):
                q = q.filter(Transaction.type==typ)
            items = []
            for t in q.order_by(Transaction.date.desc()).all():
                items.append({
                    'id': t.id, 'date': t.date.isoformat(), 'description': t.description, 'type': t.type, 'category': t.category.name if t.category else None, 'account': t.account.name if t.account else None, 'amount': t.amount, 'note': t.note
                })
            return jsonify(items)
        else:
            data = request.get_json() or {}
            # minimal validation
            try:
                d = datetime.strptime(data.get('date'), '%Y-%m-%d').date() if data.get('date') else date.today()
                amount = int(data.get('amount',0))
                typ = data.get('type','income')
                cat_name = data.get('category') or 'Lainnya'
                acc_name = data.get('account') or 'Kas'
            except Exception as e:
                return jsonify({'error':'invalid payload', 'detail': str(e)}), 400
            cat = Category.query.filter_by(name=cat_name, user_id=current_user.id).first()
            if not cat:
                cat = Category(name=cat_name, type='income' if typ=='income' else 'expense', user_id=current_user.id)
                db.session.add(cat)
                db.session.flush()
            acc = Account.query.filter_by(name=acc_name, user_id=current_user.id).first()
            if not acc:
                acc = Account(name=acc_name, user_id=current_user.id)
                db.session.add(acc)
                db.session.flush()
            t = Transaction(date=d, description=data.get('description'), amount=amount, type=typ if typ in ('income','expense') else 'income', category_id=cat.id, account_id=acc.id, note=data.get('note'), user_id=current_user.id)
            db.session.add(t)
            db.session.commit()
            return jsonify({'status':'created','id':t.id}), 201

    @app.route('/api/transactions/<int:id>', methods=['GET','PUT','DELETE'])
    @login_required
    def api_transaction_detail(id):
        t = Transaction.query.get_or_404(id)
        if t.user_id != current_user.id:
            abort(404)
        if request.method == 'GET':
            return jsonify({ 'id': t.id, 'date': t.date.isoformat(), 'description': t.description, 'type': t.type, 'category': t.category.name if t.category else None, 'account': t.account.name if t.account else None, 'amount': t.amount, 'note': t.note })
        if request.method == 'DELETE':
            db.session.delete(t)
            db.session.commit()
            return jsonify({'status':'deleted'})
        # PUT
        data = request.get_json() or {}
        try:
            if 'date' in data:
                t.date = datetime.strptime(data.get('date'), '%Y-%m-%d').date()
            if 'description' in data:
                t.description = data.get('description')
            if 'amount' in data:
                t.amount = int(data.get('amount'))
            if 'type' in data and data.get('type') in ('income','expense'):
                t.type = data.get('type')
            if 'category' in data:
                cat = Category.query.filter_by(name=data.get('category')).first()
                if not cat:
                    cat = Category(name=data.get('category'), type=t.type)
                    db.session.add(cat)
                    db.session.flush()
                t.category_id = cat.id
            if 'account' in data:
                acc = Account.query.filter_by(name=data.get('account')).first()
                if not acc:
                    acc = Account(name=data.get('account'))
                    db.session.add(acc)
                    db.session.flush()
                t.account_id = acc.id
            if 'note' in data:
                t.note = data.get('note')
            db.session.commit()
            return jsonify({'status':'updated'})
        except Exception as e:
            return jsonify({'error':'update failed', 'detail': str(e)}), 400

    # Simple management of categories and accounts (list/add only for brevity)
    @app.route('/categories', methods=['GET','POST'])
    @login_required
    def categories():
        form = CategoryForm()
        if form.validate_on_submit():
            c = Category(name=form.name.data, type=form.type.data, user_id=current_user.id)
            db.session.add(c)
            db.session.commit()
            flash('Kategori ditambahkan.')
            return redirect(url_for('categories'))
        cats = Category.query.filter_by(user_id=current_user.id).all()
        return render_template('categories.html', form=form, categories=cats)

    @app.route('/accounts', methods=['GET','POST'])
    @login_required
    def accounts():
        form = AccountForm()
        if form.validate_on_submit():
            a = Account(name=form.name.data, user_id=current_user.id)
            db.session.add(a)
            db.session.commit()
            flash('Akun ditambahkan.')
            return redirect(url_for('accounts'))
        accs = Account.query.filter_by(user_id=current_user.id).all()
        return render_template('accounts.html', form=form, accounts=accs)

    return app

if __name__ == '__main__':
    # When run directly, fallback to development server. For production-like usage we will run via run_server.py (waitress).
    app = create_app()
    app.run(debug=False, host='127.0.0.1', port=1998)
