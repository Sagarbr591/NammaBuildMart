"""NammaBuild Mart — Flask marketplace. Academic demonstration; cloud mode is not intended for real transactions."""
import os, re, secrets, hashlib, hmac, json, time, uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from functools import wraps
from threading import Lock
from collections import OrderedDict
_cloud_attempts=OrderedDict()
_cloud_lock=Lock()
def cloud_login_limit(email):
    if os.getenv("NB_CLOUD_DEMO")!="1": return
    now=time.monotonic()
    key=email.lower()
    with _cloud_lock:
        recent=[v for v in _cloud_attempts.get(key,[]) if now-v<120]
        if len(recent)>=15: fail("Too many sign-in attempts. Try again in two minutes.")
        _cloud_attempts[key]=recent+[now]
        _cloud_attempts.move_to_end(key)
        while len(_cloud_attempts)>2000: _cloud_attempts.popitem(last=False)
from flask import Flask, render_template, request, redirect, url_for, session, flash, g, abort, send_from_directory, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.exceptions import HTTPException
from storage import db, close_db, ROOT

def now(): return datetime.now(timezone(timedelta(hours=5,minutes=30))).replace(tzinfo=None)
def stamp(): return now().strftime('%Y-%m-%d %H:%M:%S')
def future(hours=0,minutes=0):return (now()+timedelta(hours=hours,minutes=minutes)).strftime('%Y-%m-%d %H:%M:%S')
def as_time(x):return x if isinstance(x,datetime) else datetime.fromisoformat(str(x))
def money(v):return f'₹{Decimal(str(v or 0)):,.2f}'
def num(v):return Decimal(str(v or 0)).quantize(Decimal('.01'))
def ref(i):return f'NB-{int(i):06d}'
STAGES=['placed','confirmed','preparing','ready_dispatch','out_for_delivery','otp_verified','delivered']
def label(s,fulfillment='delivery'):
    if fulfillment=='pickup' and s in ('ready_dispatch','out_for_delivery'):return 'Ready for pickup' if s=='out_for_delivery' else 'Preparing pickup'
    return {'placed':'Order placed','confirmed':'Supplier confirmed','preparing':'Preparing materials','ready_dispatch':'Ready for dispatch','out_for_delivery':'Out for delivery','otp_verified':'OTP verified','delivered':'Delivered','cancelled':'Cancelled','rejected':'Rejected'}.get(s,s.capitalize())
def secret():
    if os.getenv("NB_CLOUD_DEMO") == "1":
        value = os.environ.get("NB_SECRET_KEY", "")
        if len(value) < 32: raise RuntimeError("Cloud demo requires a strong NB_SECRET_KEY.")
        return value
    path=ROOT/'instance'/'secret.key';path.parent.mkdir(exist_ok=True)
    if not path.exists():path.write_text(secrets.token_hex(32))
    return path.read_text().strip()
LOGIN_PAGES={'customer-login':'customer','supplier-login':'supplier','admin-login':'admin'}
def link(page='home',**kw):
    if page in LOGIN_PAGES:return url_for('role_login',role=LOGIN_PAGES[page],**kw)
    return url_for('page',page=page,**kw)
def go(page='home',**kw):return redirect(link(page,**kw))
def fail(msg):raise ValueError(msg)
def text(name,maxlen=255,required=True):
    v=request.form.get(name,'').strip()
    if (required and not v) or len(v)>maxlen:fail('Check the '+name.replace('_',' ')+' field.')
    return v
def integer(name,minimum=1,maximum=1000000):
    try:v=int(request.form.get(name,''))
    except (ValueError,TypeError):fail('Invalid '+name.replace('_',' ')+'.')
    if not minimum<=v<=maximum:fail('Invalid '+name.replace('_',' ')+'.')
    return v
def price(name,minimum=0):
    v=text(name,15)
    if not re.fullmatch(r'\d{1,9}(\.\d{1,2})?',v):fail('Use a valid amount.')
    return num(v) if num(v)>=Decimal(str(minimum)) else fail('Invalid amount.')
def email_field():
    v=text('email',190).lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',v):fail('Enter a valid email.')
    return v
def phone():
    p=text('phone',25)
    if not re.fullmatch(r'[0-9+()\s-]{7,25}',p) or len(re.sub(r'\D','',p))<7:fail('Enter a valid phone number.')
    return p
def password(name='password'):
    p=text(name,128)
    if len(p)<8:fail('Use at least eight characters for the password.')
    return p
def require(role=None,approved=False):
    u=g.user
    if not u or (role and u['role']!=role):abort(403)
    if approved and u['status']!='active':fail('Your supplier account must be approved and active.')
    return u
def notify(uid,title,message):db().write('INSERT INTO notifications(user_id,title,message) VALUES(?,?,?)',(uid,title,message))
def event(oid,status,uid,note=''):db().write('INSERT INTO order_events(order_id,status,actor_id,note) VALUES(?,?,?,?)',(oid,status,uid,note))
OFFER="""SELECT p.*,m.name,m.name_kn,m.brand,m.unit,m.specifications,m.category_id,c.name category,c.name_kn category_kn,c.icon,s.shop_name,s.location,
 (SELECT AVG(r.product_rating) FROM reviews r WHERE r.product_id=p.id AND r.visible=1) rating
 FROM products p JOIN materials m ON m.id=p.material_id JOIN categories c ON c.id=m.category_id
 JOIN users u ON u.id=p.supplier_id JOIN supplier_profiles s ON s.user_id=u.id"""
VISIBLE="p.active=1 AND p.moderated=0 AND m.active=1 AND c.active=1 AND u.role='supplier' AND u.status='active'"
def offer(pid,lock=False):return db().one(OFFER+' WHERE '+VISIBLE+' AND p.id=?'+(' FOR UPDATE' if lock else ''),(pid,))
def cart_items(source='cart'):
    return [{'id':int(pid),'quantity':int(q),'product':offer(int(pid))} for pid,q in session.get(source,{}).items()]
def quote(entries):
    data=sorted((str(x['id']),int(x['quantity']),str(num(x['product']['price'])),str(num(x['product']['delivery_charge']))) for x in entries)
    return hmac.new(g.app_key.encode(),json.dumps(data,separators=(',',':')).encode(),hashlib.sha256).hexdigest()
def otp_code(o):
    digest=hmac.new(g.app_key.encode(),f"{o['id']}:{o['otp_nonce']}:{o['otp_version']}".encode(),hashlib.sha256).hexdigest()
    return f'{int(digest[:7],16)%10000:04}'
def issue_otp(oid):db().write('UPDATE orders SET otp_nonce=?,otp_version=otp_version+1,otp_expires_at=?,otp_attempts=0 WHERE id=?',(secrets.token_hex(16),future(hours=24),oid))
def order_for(oid):
    u=require();o=db().one('SELECT o.*,u.name customer_name,s.shop_name,s.location FROM orders o JOIN users u ON u.id=o.customer_id JOIN supplier_profiles s ON s.user_id=o.supplier_id WHERE o.id=?',(oid,))
    if not o or (u['role']=='customer' and o['customer_id']!=u['id']) or (u['role']=='supplier' and o['supplier_id']!=u['id']):abort(403)
    return o
def upload():
    f=request.files.get('image')
    if not f or not f.filename:return None
    from PIL import Image
    try:
        im=Image.open(f.stream)
        if im.format not in {'JPEG','PNG','WEBP'} or im.width*im.height>20_000_000:fail('Use a JPG, PNG or WebP image, maximum 20 megapixels.')
        im.load();im.thumbnail((1400,1400));im=im.convert('RGB')
        name=uuid.uuid4().hex+'.jpg';path=ROOT/'instance'/'uploads';path.mkdir(exist_ok=True,parents=True)
        im.save(path/name,'JPEG',quality=88);return name
    except (OSError,Image.DecompressionBombError):fail('Invalid image file.')
def query_int(name,default=0,low=1,high=1000000):
    try:return max(low,min(high,int(request.args.get(name,default))))
    except (ValueError,TypeError):return default

PAGES={'home','catalog','compare','product','login','register','forgot','reset','profile','addresses','notifications','cart','checkout','customer','orders','order','estimator','supplier','supplier-products','supplier-orders','supplier-reviews','supplier-reports','admin','admin-users','admin-products','admin-categories','admin-orders','admin-reviews','admin-reports'} | set(LOGIN_PAGES)
def create_app(test_config=None):
    app=Flask(__name__,static_folder='static')
    app.config.update(SECRET_KEY=secret(),DB_MODE=os.getenv('NB_DB_MODE','mysql'),SQLITE_FILE=str(ROOT/'instance'/'demo.sqlite3'),MAX_CONTENT_LENGTH=4*1024*1024+100000,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax')
    app.config.update(CLOUD_DEMO=os.getenv("NB_CLOUD_DEMO")=="1", SESSION_COOKIE_SECURE=os.getenv("NB_CLOUD_DEMO")=="1")
    if test_config:app.config.update(test_config)
    app.teardown_appcontext(close_db)
    app.jinja_env.globals.update(link=link,money=money,ref=ref,label=label,stages=STAGES)
    @app.before_request
    def before():
        if request.endpoint in ('static','uploaded'):return
        g.app_key=app.config['SECRET_KEY'];g.user=None
        if 'csrf' not in session:session['csrf']=secrets.token_hex(32)
        if session.get('uid'):
            u=db().one('SELECT * FROM users WHERE id=?',(session['uid'],))
            if u and u['status']!='blocked' and (u['role']=='supplier' or u['status']=='active'):g.user=u
            else:session.pop('uid',None);session.pop('cart',None)
        if request.method=='POST' and not hmac.compare_digest(str(request.form.get('csrf') or request.headers.get('X-CSRF-Token','')),session['csrf']):abort(400,'Invalid or expired CSRF token.')
    @app.context_processor
    def context():
        u=g.get('user');unread=db().one('SELECT COUNT(*) n FROM notifications WHERE user_id=? AND is_read=0',(u['id'],))['n'] if u else 0
        lang=session.get('lang','en')
        return dict(cloud_demo=app.config["CLOUD_DEMO"],user=u,csrf=session.get('csrf',''),unread=unread,cart_count=sum(session.get('cart',{}).values()),lang=lang,tr=lambda en,kn:kn if lang=='kn' else en,dbmode=app.config['DB_MODE'], nav_cats=db().rows('SELECT id,name,name_kn FROM categories WHERE active=1 ORDER BY id'))
    @app.get('/uploads/<name>')
    def uploaded(name):
        if not re.fullmatch(r'[a-f0-9]{32}\.jpg',name):abort(404)
        return send_from_directory(ROOT/'instance'/'uploads',name)
    @app.get('/')
    @app.get('/index.php')
    def page():
        p=request.args.get('page','home')
        if p not in PAGES:abort(404)
        if app.config['CLOUD_DEMO'] and p in ('forgot','reset'):abort(404)
        try:return render_template(p_template(p),page=p,**page_data(p))
        except ValueError as ex:return render_template('error.html',page='error',message=str(ex)),403
    @app.get('/login/<role>')
    def role_login(role):
        p=role+'-login'
        if p not in LOGIN_PAGES:abort(404)
        return render_template('auth.html',page=p,**page_data(p))
    @app.post('/action')
    def action():
        back=request.form.get('back','home')
        if back not in PAGES:back='home'
        args={}
        if request.form.get('back_id','').isdigit():args['id']=request.form['back_id']
        if back=='checkout' and request.form.get('source')=='buy_cart':args['mode']='buy'
        try:return perform(text('action',50))
        except ValueError as ex:flash(str(ex),'error');return go(back,**args)
        except HTTPException:raise
        except Exception:
            app.logger.exception('Request failed')
            flash('Unable to complete this request. Check the server log and try again.','error');return go(back,**args)
    @app.get('/api/session')
    def api_session():
        return jsonify(csrf=session['csrf'], role=g.user['role'] if g.user else None)
    @app.get('/api/products')
    def api_products():
        data=page_data('catalog')
        public=['id','name','category','price','unit','stock','image','material_id','brand','shop_name','delivery_charge','rating']
        return jsonify(products=[{k:p[k] for k in public} for p in data['products']])
    @app.get('/api/cart')
    def api_cart():
        if not g.user or g.user['role']!='customer':return jsonify(error='Customer sign-in required.',items=[],count=0),401
        data=page_data('cart')
        items=[dict(id=i['id'],quantity=i['quantity'],name=i['product']['name'] if i['product'] else 'Unavailable listing',name_kn=i['product']['name_kn'] if i['product'] else 'ಲಭ್ಯವಿಲ್ಲದ ಉತ್ಪನ್ನ',price=float(i['product']['price']) if i['product'] else 0,stock=i['product']['stock'] if i['product'] else 0) for i in data['items']]
        return jsonify(items=items,count=sum(i['quantity'] for i in items),subtotal=float(data['subtotal']),delivery=float(data['delivery']),unavailable=data['unavailable'],checkout=link('checkout'),csrf=session['csrf'])
    @app.get('/api/orders')
    def api_orders():
        u=require()
        rows=order_rows(u['role'],u['id'])
        return jsonify(orders=[{k:o[k] for k in ('id','status','total','created_at','shop_name','fulfillment')} for o in rows])
    @app.post('/api/<path:operation>')
    def api_mutation(operation):
        from werkzeug.datastructures import ImmutableMultiDict
        operations={'register':'register','login':'login','cart/add':'cart_add','cart/update':'cart_update','orders':'checkout','admin/materials':'admin_material','admin/materials/toggle':'admin_material_toggle','admin/products':'admin_product'}
        # Route uses path converter below for multi-segment operations.
        if operation not in operations:return jsonify(error='Unknown operation.'),404
        body=request.get_json(silent=True)
        if not isinstance(body,dict):return jsonify(error='JSON object required.'),400
        request.form=ImmutableMultiDict([(k,str(v)) for k,v in body.items() if isinstance(v,(str,int,float))])
        try:
            result=perform(operations[operation])
            # Avoid returning password/session contents. Browser UI remains form based.
            return jsonify(ok=True,location=result.location,csrf=session.get('csrf'))
        except ValueError as e:return jsonify(error=str(e)),400
        except HTTPException as e:return jsonify(error=e.description),e.code
    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    def error(e):return render_template('error.html',page='error',message=e.description),e.code
    @app.errorhandler(500)
    def internal(e):return 'NammaBuild Mart: a server error occurred. Check the terminal and database setup.',500
    return app

def p_template(p):
    if p in {'login','register','forgot','reset'} or p in LOGIN_PAGES:return 'auth.html'
    if p in {'admin','supplier','customer'}:return 'dashboard.html'
    if p in {'orders','admin-orders','supplier-orders'}:return 'orders.html'
    if p in {'admin-reports','supplier-reports'}:return 'report.html'
    if p in {'admin-reviews','supplier-reviews'}:return 'reviews.html'
    return p+'.html'

def page_data(p):
    d=db()
    if p=='home':
        cats=d.rows('SELECT * FROM categories WHERE active=1 ORDER BY id LIMIT 9')
        products=d.rows(OFFER+' WHERE '+VISIBLE+' ORDER BY p.stock>0 DESC, p.material_id, p.id LIMIT 20')
        products=list({p['material_id']:p for p in reversed(products)}.values())[::-1][:8]
        suppliers=d.rows("SELECT s.*, (SELECT AVG(r.supplier_rating) FROM reviews r WHERE r.visible=1 AND r.supplier_id=s.user_id) rating,(SELECT COUNT(*) FROM reviews r WHERE r.visible=1 AND r.supplier_id=s.user_id) review_count FROM supplier_profiles s JOIN users u ON u.id=s.user_id WHERE u.status='active' ORDER BY rating DESC,s.shop_name LIMIT 3")
        reviews=d.rows('SELECT r.*,u.name,s.shop_name FROM reviews r JOIN users u ON u.id=r.customer_id JOIN supplier_profiles s ON s.user_id=r.supplier_id WHERE r.visible=1 ORDER BY r.id DESC LIMIT 3')
        compare=d.rows(OFFER+' WHERE '+VISIBLE+' AND p.material_id=? ORDER BY p.price+p.delivery_charge LIMIT 3',(products[0]['material_id'],)) if products else []
        return dict(cats=cats,products=products,suppliers=suppliers,reviews=reviews,compare=compare)
    if p=='catalog':
        where=[VISIBLE];args=[]
        for key,cols in [('q',['m.name','m.brand','m.name_kn']),('brand',['m.brand']),('location',['s.location'])]:
            v=request.args.get(key,'').strip()[:150]
            if v:
                where.append('('+' OR '.join(c+' LIKE ?' for c in cols)+')');args.extend(['%'+v+'%']*len(cols))
        for key,col in [('category','m.category_id'),('supplier','p.supplier_id')]:
            if request.args.get(key,'').isdigit():where.append(col+'=?');args.append(int(request.args[key]))
        for key,op in [('min','>='),('max','<=')]:
            try:v=Decimal(request.args.get(key,''))
            except InvalidOperation:continue
            if v.is_finite() and 0<=v<1000000000:where.append('p.price '+op+' ?');args.append(str(v))
        sorts={'low':'p.price ASC','high':'p.price DESC','rating':'rating DESC','stock':'p.stock DESC'}
        return dict(cats=d.rows('SELECT * FROM categories WHERE active=1 ORDER BY name'),products=d.rows(OFFER+' WHERE '+' AND '.join(where)+' ORDER BY '+sorts.get(request.args.get('sort'),'p.id DESC')+' LIMIT 150',args),q=request.args)
    if p=='compare':
        mats=d.rows('SELECT m.* FROM materials m JOIN categories c ON c.id=m.category_id WHERE m.active=1 AND c.active=1 ORDER BY m.name')
        mid=query_int('material',mats[0]['id'] if mats else 0);qty=query_int('quantity',1)
        products=d.rows(OFFER+' WHERE '+VISIBLE+' AND p.material_id=? ORDER BY p.price*?+p.delivery_charge,p.id',(mid,qty))
        for item in products:item['total']=num(item['price'])*qty+num(item['delivery_charge'])
        return dict(materials=mats,mid=mid,qty=qty,products=products)
    if p=='product':
        item=offer(query_int('id')); 
        if not item:abort(404)
        return dict(product=item,qty=min(item['stock'],query_int('quantity',1)),reviews=d.rows('SELECT r.*,u.name FROM reviews r JOIN users u ON u.id=r.customer_id WHERE r.product_id=? AND r.visible=1 ORDER BY r.id DESC',(item['id'],)))
    if p in LOGIN_PAGES:return {'portal_role':LOGIN_PAGES[p]}
    if p in {'login','register','forgot','reset','estimator'}:return {}
    if p=='profile':
        u=require()
        return dict(profile=d.one('SELECT * FROM supplier_profiles WHERE user_id=?',(u['id'],)) if u['role']=='supplier' else None)
    if p=='addresses':return dict(addresses=d.rows('SELECT * FROM addresses WHERE user_id=? ORDER BY id DESC',(require('customer')['id'],)))
    if p=='notifications':return dict(notices=d.rows('SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 200',(require()['id'],)))
    if p in {'cart','checkout'}:
        require('customer')
        source='buy_cart' if p=='checkout' and request.args.get('mode')=='buy' else 'cart'
        items=cart_items(source);unavailable=any(not i['product'] or i['quantity']>i['product']['stock'] for i in items)
        sub=sum((num(i['product']['price'])*i['quantity'] for i in items if i['product']),Decimal(0))
        delivery=sum((num(i['product']['delivery_charge']) for i in items if i['product']),Decimal(0))
        return dict(items=items,subtotal=sub,delivery=delivery,source=source,unavailable=unavailable,signature=quote(items) if items and not unavailable else '',addresses=d.rows('SELECT * FROM addresses WHERE user_id=?',(g.user['id'],)) if p=='checkout' else [])
    if p=='order':
        o=order_for(query_int('id'));stage=o['status']
        otp=otp_code(o) if g.user['role']=='customer' and stage=='out_for_delivery' and o['otp_nonce'] and o['otp_attempts']<5 and as_time(o['otp_expires_at'])>now() else None
        return dict(o=o,items=d.rows('SELECT * FROM order_items WHERE order_id=? ORDER BY id',(o['id'],)),events=d.rows('SELECT * FROM order_events WHERE order_id=? ORDER BY id',(o['id'],)),
                    otp=otp,review=d.one('SELECT * FROM reviews WHERE order_id=?',(o['id'],)),nextstage={'confirmed':'preparing','preparing':'ready_dispatch','ready_dispatch':'out_for_delivery','otp_verified':'delivered'}.get(stage))
    if p in {'orders','admin-orders','supplier-orders'}:
        role={'orders':'customer','admin-orders':'admin','supplier-orders':'supplier'}[p];u=require(role)
        return dict(orders=order_rows(role,u['id']))
    if p in {'admin','supplier','customer'}:
        u=require(p);role=p
        stats=summary(role,u['id'])
        if role=='admin':
            usercounts=d.one("SELECT COALESCE(SUM(role='customer'),0) customers,COALESCE(SUM(role='supplier'),0) suppliers,COALESCE(SUM(role='supplier' AND status='pending'),0) pending FROM users")
            cards=[('Customers',usercounts['customers']),('Suppliers',usercounts['suppliers']),('Pending approvals',usercounts['pending']),('Products',d.one('SELECT COUNT(*) n FROM products')['n']),('Orders',stats['total']),('Completed sales',money(stats['sales']))];shop=None
        elif role=='supplier':
            shop=d.one('SELECT * FROM supplier_profiles WHERE user_id=?',(u['id'],))
            cards=[('Active products',d.one('SELECT COUNT(*) n FROM products WHERE supplier_id=? AND active=1',(u['id'],))['n']),('Orders',stats['total']),('Pending orders',stats['pending']),('Completed sales',money(stats['sales']))]
        else:
            shop=None;cards=[('All orders',stats['total']),('In progress',stats['total']-stats['delivered']-stats['cancelled']),('Delivered',stats['delivered']),('Unread notifications',d.one('SELECT COUNT(*) n FROM notifications WHERE user_id=? AND is_read=0',(u['id'],))['n'])]
        chart=[('New orders',stats['pending']),('In progress',stats['total']-stats['pending']-stats['delivered']-stats['cancelled']),('Delivered',stats['delivered']),('Cancelled / rejected',stats['cancelled'])]
        return dict(cards=cards,shop=shop,chart=chart,total=stats['total'],orders=order_rows(role,u['id'],5))
    if p=='supplier-products':
        u=require('supplier',True)
        return dict(materials=d.rows('SELECT m.* FROM materials m JOIN categories c ON c.id=m.category_id WHERE m.active=1 AND c.active=1 ORDER BY m.name'),products=d.rows(OFFER+' WHERE p.supplier_id=? ORDER BY p.id DESC',(u['id'],)))
    if p=='admin-users':require('admin');return dict(users=d.rows("SELECT u.*,s.shop_name,s.location FROM users u LEFT JOIN supplier_profiles s ON s.user_id=u.id WHERE u.role<>'admin' ORDER BY u.role,u.id DESC"))
    if p=='admin-products':require('admin');return dict(products=d.rows(OFFER+' ORDER BY p.id DESC'))
    if p=='admin-categories':require('admin');return dict(cats=d.rows('SELECT * FROM categories ORDER BY name'),materials=d.rows('SELECT m.*,c.name category FROM materials m JOIN categories c ON c.id=m.category_id ORDER BY m.id DESC'))
    if p.endswith('-reviews'):
        role=p.split('-')[0];u=require(role);sql='SELECT r.*,u.name,m.name material,s.shop_name FROM reviews r JOIN users u ON u.id=r.customer_id JOIN products p ON p.id=r.product_id JOIN materials m ON m.id=p.material_id JOIN supplier_profiles s ON s.user_id=r.supplier_id'
        return dict(reviews=d.rows(sql+(' WHERE r.supplier_id=? AND r.visible=1' if role=='supplier' else '')+' ORDER BY r.id DESC',(u['id'],) if role=='supplier' else ()))
    if p.endswith('-reports'):
        role=p.split('-')[0];u=require(role);stats=summary(role,u['id']);orders=order_rows(role,u['id']);months={}
        for o in orders:
            if o['status']=='delivered':
                k=str(o['created_at'])[:7];a=months.setdefault(k,[0,Decimal(0)]);a[0]+=1;a[1]+=num(o['total'])
        return dict(cards=[('All orders',stats['total']),('Delivered',stats['delivered']),('Completed sales',money(stats['sales'])),('Cancelled or rejected',stats['cancelled'])],months=sorted(months.items(),reverse=True))
    return {}

def order_rows(role,uid,limit=None):
    sql='SELECT o.*,s.shop_name,u.name customer_name FROM orders o JOIN supplier_profiles s ON s.user_id=o.supplier_id JOIN users u ON u.id=o.customer_id'
    clause={'customer':' WHERE o.customer_id=?','supplier':' WHERE o.supplier_id=?','admin':''}[role]
    return db().rows(sql+clause+' ORDER BY o.id DESC'+(' LIMIT '+str(int(limit)) if limit else ''),(uid,) if clause else ())
def summary(role,uid):
    clause={'customer':' WHERE customer_id=?','supplier':' WHERE supplier_id=?','admin':''}[role]
    return db().one("SELECT COUNT(*) total,COALESCE(SUM(status='delivered'),0) delivered,COALESCE(SUM(status IN ('cancelled','rejected')),0) cancelled,COALESCE(SUM(status='placed'),0) pending,COALESCE(SUM(CASE WHEN status='delivered' THEN total ELSE 0 END),0) sales FROM orders"+clause,(uid,) if clause else ())

def perform(a):
    d=db()
    if a=='language':
        session['lang']='kn' if request.form.get('lang')=='kn' else 'en';return go()
    if a=='register':
        role=text('role',20)
        if role not in ('customer','supplier'):fail('Invalid account type.')
        name,email,ph,pw=text('name',100),email_field(),phone(),password()
        if d.one('SELECT id FROM users WHERE email=?',(email,)):fail('This email is already registered.')
        with d.transaction():
            uid=d.write('INSERT INTO users(name,email,password_hash,role,phone,status) VALUES(?,?,?,?,?,?)',(name,email,generate_password_hash(pw),role,ph,'pending' if role=='supplier' else 'active'))[1]
            if role=='supplier':
                d.write('INSERT INTO supplier_profiles(user_id,shop_name,location,address) VALUES(?,?,?,?)',(uid,text('shop_name',120),text('location',120),text('shop_address',255,False)))
                for adm in d.rows("SELECT id FROM users WHERE role='admin' AND status='active'"):notify(adm['id'],'Supplier approval requested',name+' has registered.')
        flash('Registered. Sign in to view your approval status.' if role=='supplier' else 'Registered. Please sign in.');return go(role+'-login')
    if a in ('login','login_customer','login_supplier','login_admin'):
        # Each portal constrains the account's role in the backend, not just the UI.
        role=text('role',20) if a=='login' else a.removeprefix('login_')
        if role not in ('customer','supplier','admin'):fail('Choose a valid sign-in portal.')
        attempts=[x for x in session.get('login_attempts',[]) if x>time.time()-60]
        if len(attempts)>=8:fail('Too many attempts. Try again in one minute.')
        email=email_field();cloud_login_limit(email)
        u=d.one('SELECT * FROM users WHERE email=?',(email,))
        if not u or u['role']!=role or not check_password_hash(u['password_hash'],text('password',128)) or u['status']=='blocked' or (u['role']!='supplier' and u['status']!='active'):
            session['login_attempts']=attempts+[time.time()];fail('Invalid credentials or unavailable account for this portal.')
        lang=session.get('lang','en');session.clear();session.update(uid=u['id'],lang=lang,csrf=secrets.token_hex(32))
        flash('Welcome, '+u['name']+'!');return go(u['role'])
    if a=='logout':
        lang=session.get('lang','en');session.clear();session['lang']=lang;return go('login')
    if a in ('forgot','reset'):
        if os.getenv('NB_CLOUD_DEMO')=='1' or request.remote_addr not in ('127.0.0.1','::1') or os.getenv('NB_DEMO_RESET','1')=='0':fail('Demo recovery is only available on localhost.')
        if a=='forgot':
            if time.time()-session.get('reset_at',0)<30:fail('Wait 30 seconds before requesting again.')
            u=d.one("SELECT id FROM users WHERE email=? AND role IN ('customer','supplier') AND status NOT IN ('blocked','suspended')",(email_field(),))
            session['reset_at']=time.time()
            if not u:fail('No eligible demo account found.')
            otp=f'{secrets.randbelow(10000):04}'
            with d.transaction():
                d.write('UPDATE password_resets SET used_at=? WHERE user_id=? AND used_at IS NULL',(stamp(),u['id']))
                rid=d.write('INSERT INTO password_resets(user_id,token_hash,expires_at) VALUES(?,?,?)',(u['id'],generate_password_hash(otp),future(minutes=10)))[1]
            session['reset_id']=rid;session['demo_otp']=otp;return go('reset')
        invalid=False
        with d.transaction():
            r=d.one('SELECT * FROM password_resets WHERE id=? FOR UPDATE',(session.get('reset_id',0),))
            if not r or r['used_at'] or r['attempts']>=5 or as_time(r['expires_at'])<=now():fail('OTP expired or used.')
            if not check_password_hash(r['token_hash'],text('otp',4)):
                d.write('UPDATE password_resets SET attempts=attempts+1 WHERE id=?',(r['id'],));invalid=True
            else:
                d.write('UPDATE users SET password_hash=? WHERE id=?',(generate_password_hash(password()),r['user_id']))
                d.write('UPDATE password_resets SET used_at=? WHERE id=?',(stamp(),r['id']))
        if invalid:fail('Incorrect OTP.')
        session.pop('reset_id',None);session.pop('demo_otp',None);flash('Password reset. Sign in with the new password.');return go('login')
    if a=='profile':
        u=require()
        with d.transaction():
            d.write('UPDATE users SET name=?,phone=? WHERE id=?',(text('name',100),phone(),u['id']))
            if u['role']=='supplier':d.write('UPDATE supplier_profiles SET shop_name=?,location=?,address=?,description=? WHERE user_id=?',(text('shop_name',120),text('location',120),text('shop_address',255,False),text('description',500,False),u['id']))
        flash('Profile updated.');return go('profile')
    if a=='password':
        u=require()
        if not check_password_hash(u['password_hash'],text('current_password',128)):fail('Current password is incorrect.')
        d.write('UPDATE users SET password_hash=? WHERE id=?',(generate_password_hash(password()),u['id']));flash('Password changed.');return go('profile')
    if a=='address_save':
        u=require('customer');i=integer('id',0);ph=phone();pin=text('pincode',6)
        if not re.fullmatch(r'\d{6}',pin):fail('Enter a six-digit PIN code.')
        v=(text('label',60),text('recipient',100),ph,text('address',255),text('city',120),pin)
        if i:d.write('UPDATE addresses SET label=?,recipient=?,phone=?,address=?,city=?,pincode=? WHERE id=? AND user_id=?',v+(i,u['id']))
        else:d.write('INSERT INTO addresses(label,recipient,phone,address,city,pincode,user_id) VALUES(?,?,?,?,?,?,?)',v+(u['id'],))
        flash('Address saved.');return go('addresses')
    if a=='address_delete':d.write('DELETE FROM addresses WHERE id=? AND user_id=?',(integer('id'),require('customer')['id']));flash('Address removed.');return go('addresses')
    if a=='product_save':
        u=require('supplier',True);i=integer('id',0);mid=integer('material_id');pr=price('price',.01);delivery=price('delivery_charge');stock=integer('stock',0)
        if not d.one('SELECT m.id FROM materials m JOIN categories c ON c.id=m.category_id WHERE m.id=? AND m.active=1 AND c.active=1',(mid,)):fail('Choose an active catalog material.')
        p=d.one('SELECT * FROM products WHERE id=? AND supplier_id=?',(i,u['id'])) if i else None
        if i and (not p or p['material_id']!=mid):fail('Product not found or material cannot be changed.')
        if not i and d.one('SELECT id FROM products WHERE supplier_id=? AND material_id=?',(u['id'],mid)):fail('This material already has a listing.')
        desc=text('description',1000,False);im=upload()
        if i:d.write('UPDATE products SET price=?,delivery_charge=?,stock=?,description=?,image=COALESCE(?,image) WHERE id=? AND supplier_id=?',(str(pr),str(delivery),stock,desc,im,i,u['id']))
        else:d.write('INSERT INTO products(supplier_id,material_id,price,delivery_charge,stock,description,image) VALUES(?,?,?,?,?,?,?)',(u['id'],mid,str(pr),str(delivery),stock,desc,im))
        flash('Product saved.');return go('supplier-products')
    if a=='product_toggle':
        d.write('UPDATE products SET active=1-active WHERE id=? AND supplier_id=?',(integer('id'),require('supplier',True)['id']));flash('Listing updated.');return go('supplier-products')
    if a in ('cart_add','cart_update'):
        require('customer');pid=integer('id');qty=integer('quantity',0 if a=='cart_update' else 1);cart=dict(session.get('cart',{}));key=str(pid)
        if a=='cart_update' and qty==0:cart.pop(key,None);session['cart']=cart;return go('cart')
        buy=a=='cart_add' and request.form.get('buy_now')=='1';quantity=qty+(cart.get(key,0) if a=='cart_add' and not buy else 0)
        p=offer(pid)
        if not p or quantity>p['stock']:fail('Insufficient stock or listing unavailable.')
        if buy:session['buy_cart']={key:qty};return go('checkout',mode='buy')
        cart[key]=quantity;session['cart']=cart;flash('Added to cart.' if a=='cart_add' else 'Cart updated.');return go('cart')
    if a=='checkout':return checkout()
    if a in ('order_cancel','order_status','otp_verify','otp_refresh'):return order_change(a)
    if a=='review':
        u=require('customer');oid=integer('id');o=order_for(oid)
        with d.transaction():
            locked=d.one('SELECT status FROM orders WHERE id=? FOR UPDATE',(oid,))
            if locked['status']!='delivered' or d.one('SELECT id FROM reviews WHERE order_id=?',(oid,)):fail('A delivered order can be reviewed only once.')
            item=d.one('SELECT * FROM order_items WHERE id=? AND order_id=?',(integer('item_id'),oid))
            if not item:fail('Invalid order item.')
            d.write('INSERT INTO reviews(order_id,order_item_id,customer_id,product_id,supplier_id,product_rating,supplier_rating,comment) VALUES(?,?,?,?,?,?,?,?)',(oid,item['id'],u['id'],item['product_id'],o['supplier_id'],integer('product_rating',1,5),integer('supplier_rating',1,5),text('comment',1000)))
            notify(o['supplier_id'],'New review','A customer reviewed '+ref(oid)+'.')
        flash('Review submitted.');return go('order',id=oid)
    if a=='notifications_read':d.write('UPDATE notifications SET is_read=1 WHERE user_id=?',(require()['id'],));return go('notifications')
    if a=='admin_user':
        require('admin');uid=integer('id');status=text('status',20)
        with d.transaction():
            u=d.one("SELECT * FROM users WHERE id=? AND role<>'admin' FOR UPDATE",(uid,))
            if not u:fail('Account not found.')
            allowed={'pending':['active','rejected'],'rejected':['active'],'active':['suspended'],'suspended':['active']}.get(u['status'],[]) if u['role']=='supplier' else (['blocked'] if u['status']=='active' else ['active'])
            if status not in allowed:fail('Invalid account status transition.')
            reason=text('reason',500) if status=='rejected' else None
            d.write('UPDATE users SET status=?,rejection_reason=? WHERE id=?',(status,reason,uid));notify(uid,'Account status updated','Your account is now '+status+('.' if not reason else ': '+reason))
        flash('Account updated.');return go('admin-users')
    if a=='admin_product':require('admin');d.write('UPDATE products SET moderated=1-moderated WHERE id=?',(integer('id'),));flash('Listing status changed.');return go('admin-products')
    if a=='admin_category':
        require('admin');i=integer('id',0);v=(text('name',100),text('name_kn',150,False),text('icon',20,False) or '▦')
        if i:d.write('UPDATE categories SET name=?,name_kn=?,icon=? WHERE id=?',v+(i,))
        else:d.write('INSERT INTO categories(name,name_kn,icon) VALUES(?,?,?)',v)
        flash('Category saved.');return go('admin-categories')
    if a=='admin_category_toggle':require('admin');d.write('UPDATE categories SET active=1-active WHERE id=?',(integer('id'),));return go('admin-categories')
    if a=='admin_material':
        require('admin')
        i=integer('id',0) if 'id' in request.form else 0
        values=(integer('category_id'),text('name',150),text('name_kn',150,False),text('brand',100),text('unit',60),text('specifications',1000))
        if not d.one('SELECT id FROM categories WHERE id=? AND active=1',(values[0],)):fail('Choose an active category.')
        if i:d.write('UPDATE materials SET category_id=?,name=?,name_kn=?,brand=?,unit=?,specifications=? WHERE id=?',values+(i,))
        else:d.write('INSERT INTO materials(category_id,name,name_kn,brand,unit,specifications) VALUES(?,?,?,?,?,?)',values)
        flash('Catalog material saved.');return go('admin-categories')
    if a=='admin_material_toggle':
        require('admin');d.write('UPDATE materials SET active=1-active WHERE id=?',(integer('id'),));flash('Catalog material visibility updated.');return go('admin-categories')
    if a=='admin_review':require('admin');d.write('UPDATE reviews SET visible=1-visible WHERE id=?',(integer('id'),));return go('admin-reviews')
    if a=='announcement':
        require('admin');target=text('audience',20);title=text('title',150);message=text('message',500)
        if target not in ('all','customer','supplier'):fail('Invalid audience.')
        if target=='all':d.write("INSERT INTO notifications(user_id,title,message) SELECT id,?,? FROM users WHERE role IN ('customer','supplier')",(title,message))
        else:d.write('INSERT INTO notifications(user_id,title,message) SELECT id,?,? FROM users WHERE role=?',(title,message,target))
        flash('Announcement sent.');return go('admin')
    fail('Unknown action.')

def checkout():
    d=db();u=require('customer');method=text('fulfillment',15);payment=text('payment',20)
    if method not in ('delivery','pickup') or payment not in ('cod','demo_online'):fail('Choose valid options.')
    if payment=='demo_online' and request.form.get('demo_confirm')!='1':fail('Confirm the simulated payment.')
    address='Customer pickup'
    if method=='delivery':
        a=d.one('SELECT * FROM addresses WHERE id=? AND user_id=?',(integer('address_id'),u['id']))
        if not a:fail('Choose your own saved delivery address.')
        address=', '.join(str(a[k]) for k in ('recipient','phone','address','city','pincode'))
    source='buy_cart' if request.form.get('source')=='buy_cart' else 'cart';cart=session.get(source,{})
    if not cart:fail('Your cart is empty.')
    with d.transaction():
        entries=[];groups={}
        for pid,qty in sorted(cart.items(),key=lambda x:int(x[0])):
            p=offer(int(pid),True)
            if not p or not 1<=qty<=p['stock']:fail('Stock changed. Update your cart and try again.')
            entry={'id':int(pid),'quantity':qty,'product':p};entries.append(entry);groups.setdefault(p['supplier_id'],[]).append(entry)
        if not hmac.compare_digest(quote(entries),text('quote',64)):fail('Prices or cart changed. Review checkout again.')
        ids=[]
        for sid,lines in groups.items():
            subtotal=sum(num(i['product']['price'])*i['quantity'] for i in lines)
            delivery=sum(num(i['product']['delivery_charge']) for i in lines) if method=='delivery' else Decimal(0)
            oid=d.write('INSERT INTO orders(customer_id,supplier_id,fulfillment,payment_method,payment_status,address_snapshot,subtotal,delivery_total,total) VALUES(?,?,?,?,?,?,?,?,?)',(u['id'],sid,method,payment,'pending' if payment=='cod' else 'simulated_paid',address,str(subtotal),str(delivery),str(subtotal+delivery)))[1];ids.append(oid)
            for i in lines:
                p=i['product'];qty=i['quantity']
                if d.write('UPDATE products SET stock=stock-? WHERE id=? AND stock>=?',(qty,p['id'],qty))[0]!=1:fail('Stock changed during checkout.')
                d.write('INSERT INTO order_items(order_id,product_id,material_name,brand,unit,quantity,price,delivery_charge) VALUES(?,?,?,?,?,?,?,?)',(oid,p['id'],p['name'],p['brand'],p['unit'],qty,str(num(p['price'])),str(num(p['delivery_charge']) if method=='delivery' else 0)))
            event(oid,'placed',u['id']);notify(sid,'New order',ref(oid)+' is awaiting confirmation.');notify(u['id'],'Order placed',ref(oid)+' was placed successfully.')
    session.pop(source,None);flash(f'Order placed successfully. {len(ids)} supplier order(s) created.')
    return go('order',id=ids[0]) if len(ids)==1 else go('orders')

def order_change(action):
    d=db();u=require('customer' if action in ('order_cancel','otp_refresh') else 'supplier',action not in ('order_cancel','otp_refresh'));oid=integer('id');order_for(oid)
    wrong=False
    with d.transaction():
        o=d.one('SELECT * FROM orders WHERE id=? FOR UPDATE',(oid,));status=o['status'];reason=None;payment=o['payment_status']
        valid=o['otp_expires_at'] and as_time(o['otp_expires_at'])>now()
        if action=='otp_refresh':
            if status!='out_for_delivery' or (valid and o['otp_attempts']<5) or o['otp_verified_at']:fail('OTP cannot be refreshed now.')
            issue_otp(oid);flash('New OTP issued.');return go('order',id=oid)
        if action=='otp_verify':
            if status!='out_for_delivery' or not o['otp_nonce'] or not valid or o['otp_verified_at'] or o['otp_attempts']>=5:fail('OTP unavailable, expired or locked.')
            if not hmac.compare_digest(otp_code(o),text('otp',4)):
                d.write('UPDATE orders SET otp_attempts=otp_attempts+1 WHERE id=?',(oid,));wrong=True
            else:
                d.write('UPDATE orders SET otp_verified_at=?,otp_nonce=NULL,otp_expires_at=NULL WHERE id=?',(stamp(),oid));nxt='otp_verified'
        elif action=='order_cancel':
            if status!='placed':fail('Cancellation is only allowed before supplier confirmation.')
            nxt='cancelled';reason='Cancelled by customer'
        else:
            nxt=text('status',30)
            allowed={'placed':['confirmed','rejected'],'confirmed':['preparing'],'preparing':['ready_dispatch'],'ready_dispatch':['out_for_delivery'],'otp_verified':['delivered']}.get(status,[])
            if nxt not in allowed:fail('Invalid order status transition.')
            if nxt=='delivered' and not o['otp_verified_at']:fail('OTP verification is required.')
            if nxt=='rejected':reason=text('reason',500)
        if not wrong:
            if nxt in ('cancelled','rejected'):
                for i in d.rows('SELECT product_id,quantity FROM order_items WHERE order_id=? ORDER BY product_id',(oid,)):d.write('UPDATE products SET stock=stock+? WHERE id=?',(i['quantity'],i['product_id']))
                payment='simulated_refunded' if o['payment_method']=='demo_online' else 'not_collected'
            if nxt=='delivered' and o['payment_method']=='cod':payment='paid_on_completion'
            d.write('UPDATE orders SET status=?,payment_status=?,cancellation_reason=?,updated_at=? WHERE id=?',(nxt,payment,reason,stamp(),oid))
            if nxt=='out_for_delivery':issue_otp(oid)
            event(oid,nxt,u['id'],reason or '')
            for uid in (o['customer_id'],o['supplier_id']):notify(uid,'Order update',ref(oid)+': '+label(nxt,o['fulfillment']))
    if wrong:fail('Incorrect OTP.')
    flash('Order updated.');return go('order',id=oid)

app=create_app()
if __name__=='__main__':app.run(host='127.0.0.1',port=int(os.getenv('NB_PORT','5003')),debug=False)
