from flask import Flask, render_template, request, redirect, url_for, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, desc
from datetime import datetime
import csv
import io
import pandas as pd

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sales.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product = db.Column(db.String(200), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    customer = db.Column(db.String(200), nullable=True)
    payment_method = db.Column(db.String(50), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

@app.before_first_request
def create_tables():
    db.create_all()

@app.route('/')
def dashboard():
    total_revenue = db.session.query(func.coalesce(func.sum(Sale.total_amount), 0)).scalar()
    total_sales = db.session.query(func.count(Sale.id)).scalar()
    avg_sale = db.session.query(func.coalesce(func.avg(Sale.total_amount), 0)).scalar()
    best_product = db.session.query(Sale.product, func.sum(Sale.quantity).label('qty'))         .group_by(Sale.product).order_by(desc('qty')).limit(1).first()
    best_product_name = best_product[0] if best_product else None
    return render_template('index.html',
                           total_revenue=round(total_revenue, 2),
                           total_sales=total_sales,
                           avg_sale=round(avg_sale, 2),
                           best_product=best_product_name)

@app.route('/add', methods=['GET','POST'])
def add_sale():
    if request.method == 'POST':
        product = request.form['product']
        quantity = int(request.form['quantity'])
        unit_price = float(request.form['unit_price'])
        customer = request.form.get('customer')
        payment_method = request.form.get('payment_method')
        timestamp = datetime.utcnow()
        total_amount = quantity * unit_price
        s = Sale(product=product, quantity=quantity, unit_price=unit_price,
                 total_amount=total_amount, customer=customer,
                 payment_method=payment_method, timestamp=timestamp)
        db.session.add(s)
        db.session.commit()
        return redirect(url_for('sales'))
    return render_template('add_sale.html')

@app.route('/sales')
def sales():
    sales = Sale.query.order_by(Sale.timestamp.desc()).all()
    return render_template('sales.html', sales=sales)

@app.route('/export')
def export():
    data = Sale.query.all()
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['id','product','quantity','unit_price','total_amount','customer','payment_method','timestamp'])
    for s in data:
        cw.writerow([s.id,s.product,s.quantity,s.unit_price,s.total_amount,s.customer,s.payment_method,s.timestamp])
    mem = io.BytesIO(si.getvalue().encode('utf-8'))
    mem.seek(0)
    return send_file(mem, as_attachment=True, download_name="sales.csv")

@app.route('/api/revenue_over_time')
def rev_api():
    rows = db.session.query(func.date(Sale.timestamp), func.sum(Sale.total_amount)).group_by(func.date(Sale.timestamp)).all()
    dates = [r[0].isoformat() for r in rows]
    revenues = [float(r[1]) for r in rows]
    return jsonify({'dates': dates, 'revenues': revenues})

@app.route('/analytics')
def analytics():
    return render_template('analytics.html')

if __name__ == '__main__':
    app.run()
