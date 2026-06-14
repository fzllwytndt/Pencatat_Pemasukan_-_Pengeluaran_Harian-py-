db.create_all()
from app import create_app
from models import db, User, Category, Account

app = create_app()
app.app_context().push()

# create DB and some seed data
db.create_all()

# Create admin user if not exists, and create default categories/accounts tied to admin
admin = User.query.filter_by(username='admin').first()
if not admin:
    admin = User(username='admin', email='admin@example.com')
    admin.set_password('admin')
    db.session.add(admin)
    db.session.flush()

# Seed default accounts and categories for admin user only if missing
if not Account.query.filter_by(user_id=admin.id).first():
    db.session.add_all([Account(name='Kas Operasional', user_id=admin.id), Account(name='Kas Besar', user_id=admin.id)])

if not Category.query.filter_by(user_id=admin.id).first():
    db.session.add_all([
        Category(name='Donasi', type='income', user_id=admin.id),
        Category(name='Penjualan', type='income', user_id=admin.id),
        Category(name='Gaji', type='expense', user_id=admin.id),
        Category(name='Operasional', type='expense', user_id=admin.id)
    ])

db.session.commit()
print('Database initialized and seed data created. Admin user: admin/admin')

# Create demo user with sample data (15 transactions)
demo = User.query.filter_by(username='demo').first()
if not demo:
    demo = User(username='demo', email='demo@example.com')
    demo.set_password('demo')
    db.session.add(demo)
    db.session.flush()
    # create some demo accounts and categories for demo user
    acc1 = Account(name='Demo Kas', user_id=demo.id)
    acc2 = Account(name='Demo Tabungan', user_id=demo.id)
    db.session.add_all([acc1, acc2])
    db.session.flush()
    cat_income = [Category(name='Gaji Demo', type='income', user_id=demo.id), Category(name='Penjualan Demo', type='income', user_id=demo.id)]
    cat_expense = [Category(name='Makan Demo', type='expense', user_id=demo.id), Category(name='Transport Demo', type='expense', user_id=demo.id), Category(name='Operasional Demo', type='expense', user_id=demo.id)]
    db.session.add_all(cat_income + cat_expense)
    db.session.flush()
    # create 15 transactions (mix of income & expense) over recent dates
    from datetime import date, timedelta
    base = date.today()
    demo_transactions = []
    amounts = [150000, 200000, 50000, 75000, 120000, 300000, 45000, 88000, 60000, 250000, 90000, 110000, 40000, 175000, 220000]
    types = ['income','income','expense','expense','income','income','expense','expense','expense','income','expense','income','expense','income','income']
    descs = [
        'Gaji bulan berjalan','Penjualan produk A','Makan siang','Transport kerja','Bonus proyek','Donasi masuk','Beli ATK','Langganan internet','Bensin motor','Penjualan online','Pembelian bahan','Gaji tambahan','Parkir','Penjualan event','Transfer masuk'
    ]
    for i in range(15):
        d = base - timedelta(days=(15 - i))
        ttype = types[i]
        amount = amounts[i]
        if ttype == 'income':
            cat = cat_income[i % len(cat_income)]
            acc = acc1
        else:
            cat = cat_expense[i % len(cat_expense)]
            acc = acc1 if i % 2 == 0 else acc2
        tx = Transaction(date=d, description=descs[i], amount=amount, type=ttype, category_id=cat.id, account_id=acc.id, note='Demo data', user_id=demo.id)
        demo_transactions.append(tx)
    db.session.add_all(demo_transactions)
    db.session.commit()
    print('Demo user created: demo/demo with 15 sample transactions')
else:
    print('Demo user already exists; skipping demo data creation')
