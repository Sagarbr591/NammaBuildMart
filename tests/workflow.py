"""Integration checks using a temporary SQLite database; MySQL smoke test is separate."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import create_app
from seed import setup
from storage import Database
import re
def extract_quote(data):return re.search(rb'name="quote" value="([^"]*)"',data).group(1).decode()
def extract_otp(data):return re.search(rb'class="otp-box"><h3>Delivery OTP</h3><strong>([0-9]{4})',data).group(1).decode()
with tempfile.TemporaryDirectory() as temp:
    f=str(Path(temp)/'test.sqlite3');setup('sqlite',f);app=create_app({'TESTING':True,'DB_MODE':'sqlite','SQLITE_FILE':f})
    c=app.test_client()
    def visit(page='home',**args):
        r=c.get('/',query_string={'page':page,**args});assert r.status_code==200,(page,r.status_code,r.data[:200]);return r
    def post(action,**data):
        with c.session_transaction() as s:token=s['csrf']
        r=c.post('/action',data={'csrf':token,'action':action,**data});assert r.status_code==302,(action,r.status_code);return r
    def login(name):
        role='customer' if name=='customer' else 'admin' if name=='admin' else 'supplier'
        visit(role+'-login');r=post('login_'+role,email=name+'@nammabuild.test',password='DemoBuild@123',back=role+'-login');assert 'page='+role in r.location,r.location
        with c.session_transaction() as s:assert s.get('uid')
    def logout():post('logout')
    def sql(query,args=()):
        d=Database('sqlite',f);r=d.one(query,args);d.conn.close();return r
    for p in ['home','catalog','compare','estimator','login','customer-login','supplier-login','admin-login','register','forgot','product']:visit(p,id=1)
    assert c.get('/api/products').status_code==200
    print('PASS public pages and catalog API')
    for wrong_role,email in [('admin','customer'),('supplier','admin'),('customer','supplier1')]:
        assert c.get('/login/'+wrong_role).status_code==200
        response=post('login_'+wrong_role,email=email+'@nammabuild.test',password='DemoBuild@123',back=wrong_role+'-login')
        assert '/login/'+wrong_role in response.location
        with c.session_transaction() as sess:assert not sess.get('uid')
    token=c.get('/api/session').json['csrf']
    assert c.post('/api/login',json={'role':'admin','email':'customer@nammabuild.test','password':'DemoBuild@123'},headers={'X-CSRF-Token':token}).status_code==400
    print('PASS dedicated portals and cross-role login rejection')
    login('customer')
    for p in ['customer','profile','addresses','notifications','cart','checkout','orders']:visit(p)
    token=c.get('/api/session').json['csrf']
    r=c.post('/api/cart/add',json={'id':1,'quantity':2},headers={'X-CSRF-Token':token});assert r.status_code==200,r.data
    assert c.get('/api/cart').json['count']==2
    assert c.post('/api/cart/add',json={'id':1,'quantity':999999},headers={'X-CSRF-Token':token}).status_code==400
    page=visit('checkout');sig=extract_quote(page.data)
    stock=sql('SELECT stock FROM products WHERE id=1')['stock']
    post('checkout',source='cart',quote=sig,fulfillment='delivery',payment='cod',address_id=1)
    o=sql('SELECT * FROM orders ORDER BY id DESC LIMIT 1');oid=o['id'];assert o['status']=='placed';assert sql('SELECT stock FROM products WHERE id=1')['stock']==stock-2
    visit('order',id=oid)
    logout();login('supplier1')
    for p in ['supplier','supplier-products','supplier-orders','supplier-reviews','supplier-reports','profile','notifications']:visit(p)
    for state in ['confirmed','preparing','ready_dispatch','out_for_delivery']:post('order_status',id=oid,status=state)
    post('order_status',id=oid,status='delivered');assert sql('SELECT status FROM orders WHERE id=?',(oid,))['status']=='out_for_delivery'
    logout();login('customer');html=visit('order',id=oid).data;otp=extract_otp(html)
    logout();login('supplier1')
    wrong='0000' if otp!='0000' else '1111';post('otp_verify',id=oid,otp=wrong);assert sql('SELECT otp_attempts FROM orders WHERE id=?',(oid,))['otp_attempts']==1
    post('otp_verify',id=oid,otp=otp);assert sql('SELECT status FROM orders WHERE id=?',(oid,))['status']=='otp_verified'
    post('order_status',id=oid,status='delivered');assert sql('SELECT status FROM orders WHERE id=?',(oid,))['status']=='delivered'
    logout();login('customer');i=sql('SELECT id FROM order_items WHERE order_id=?',(oid,))['id']
    post('review',id=oid,item_id=i,product_rating=5,supplier_rating=5,comment='Test delivered order')
    post('review',id=oid,item_id=i,product_rating=5,supplier_rating=5,comment='Duplicate')
    assert sql('SELECT COUNT(*) n FROM reviews')['n']==1
    post('cart_add',id=1,quantity=1,back='catalog');sig=extract_quote(visit('checkout').data)
    post('checkout',source='cart',quote=sig,fulfillment='pickup',payment='demo_online',demo_confirm=1)
    second=sql('SELECT id FROM orders ORDER BY id DESC LIMIT 1')['id'];post('order_cancel',id=second)
    assert sql('SELECT status FROM orders WHERE id=?',(second,))['status']=='cancelled'
    assert sql('SELECT stock FROM products WHERE id=1')['stock']==stock-2
    print('PASS cart API, stock check, checkout, transition, OTP, review, cancellation and restock')
    logout();login('admin')
    for p in ['admin','admin-users','admin-products','admin-categories','admin-orders','admin-reviews','admin-reports','profile','notifications']:visit(p)
    pending=sql("SELECT id FROM users WHERE email='pending@nammabuild.test'")['id']
    post('admin_user',id=pending,status='active');assert sql('SELECT status FROM users WHERE id=?',(pending,))['status']=='active'
    logout();login('pending');visit('supplier-products')
    assert c.get('/?page=admin').status_code==403
    assert c.get('/?page=order&id='+str(oid)).status_code==403
    print('PASS all dashboards, supplier approval, and unauthorized access checks')
