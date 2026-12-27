from werkzeug.security import generate_password_hash
from storage import Database,init_schema
from pathlib import Path
import argparse, os, datetime, secrets
ROOT=Path(__file__).resolve().parent
CATS=[('Cement','ಸಿಮೆಂಟ್','◉'),('Steel','ಉಕ್ಕು','▥'),('Bricks & Blocks','ಇಟ್ಟಿಗೆ ಮತ್ತು ಬ್ಲಾಕ್‌ಗಳು','▦'),('Sand & Aggregates','ಮರಳು ಮತ್ತು ಜಲ್ಲಿ','◈'),('Plumbing','ಪ್ಲಂಬಿಂಗ್','◒'),('Paint & Finishes','ಬಣ್ಣಗಳು','◐'),('Tools & Hardware','ಉಪಕರಣಗಳು','⚒'),('Electrical','ವಿದ್ಯುತ್ ಸಾಮಗ್ರಿಗಳು','◫'),('Safety Gear','ಸುರಕ್ಷತಾ ಸಾಮಗ್ರಿಗಳು','◇')]
MATERIALS=[
('OPC Cement 53 Grade','OPC ಸಿಮೆಂಟ್ 53 ಗ್ರೇಡ್','BuildPro (Demo)','50 kg bag','OPC 53 grade, 50 kg sealed bag.',385,400,40,20,80),
('TMT Steel 12 mm','TMT ಉಕ್ಕು 12 mm','BuildPro (Demo)','rod','12 mm diameter; 12 metre rod.',660,645,70,90,45),
('Red Clay Brick','ಕೆಂಪು ಮಣ್ಣಿನ ಇಟ್ಟಿಗೆ','Local (Demo)','piece','Standard red clay brick, verify dimensions.',10,11,150,100,1000),
('Manufactured Sand','ಎಂ ಸ್ಯಾಂಡ್','Local (Demo)','50 kg bag','Bagged manufactured sand.',110,115,50,35,100),
('PVC Pipe 25 mm','PVC ಪೈಪ್ 25 mm','FlowLine (Demo)','3 m piece','25 mm diameter PVC pipe, sample length 3 m.',190,185,35,45,70),
('Interior Wall Paint','ಒಳಾಂಗಣ ಗೋಡೆ ಬಣ್ಣ','ColorCraft (Demo)','1 L can','One litre interior paint.',320,310,35,50,40),
('Measuring Tape 5 m','ಅಳತೆ ಟೇಪ್','MeasurePro (Demo)','piece','Five metre measuring tape.',165,175,25,20,65),
('PVC Cable Conduit','ಕೇಬಲ್ ಕಂಡ್ಯೂಟ್','WireSafe (Demo)','3 m piece','PVC cable protection conduit.',90,95,35,25,80),
('Safety Helmet','ಸುರಕ್ಷತಾ ಹೆಲ್ಮೆಟ್','SiteSafe (Demo)','piece','Sample site helmet; check applicable certification.',240,250,35,30,50)]
def setup(mode='mysql',filename=None,demo=True):
    cloud=os.getenv('NB_CLOUD_DEMO')=='1'
    passwords={}
    if cloud and demo:
        import json
        passwords=json.loads(os.environ['NB_DEMO_PASSWORDS'])
        if set(passwords)!={'admin','customer','supplier1','supplier2','pending'} or any(len(v)<16 for v in passwords.values()) or len(set(passwords.values()))!=5:
            raise ValueError('Cloud demo requires five distinct randomly generated passwords.')
    filename=str(filename or ROOT/'instance'/'demo.sqlite3');Path(filename).parent.mkdir(exist_ok=True,parents=True)
    init_schema(mode,filename)
    d=Database(mode,filename)
    with d.transaction():
        cats=[]
        for name,kn,icon in CATS:
            r=d.one('SELECT id FROM categories WHERE name=?',(name,))
            cats.append(r['id'] if r else d.write('INSERT INTO categories(name,name_kn,icon) VALUES(?,?,?)',(name,kn,icon))[1])
        if not demo:return
        ids={}
        for email,name,role,status in [('admin','Demo Administrator','admin','active'),('customer','Demo Customer','customer','active'),('supplier1','Demo Supplier One','supplier','active'),('supplier2','Demo Supplier Two','supplier','active'),('pending','Demo Pending Supplier','supplier','pending')]:
            address=email+'@nammabuild.test';u=d.one('SELECT * FROM users WHERE email=?',(address,))
            if u:
                if u['role']!=role:raise ValueError('Demo account role mismatch')
                ids[email]=u['id']
            else:ids[email]=d.write('INSERT INTO users(name,email,password_hash,role,phone,status) VALUES(?,?,?,?,?,?)',(name,address,generate_password_hash(passwords[email] if cloud else 'DemoBuild@123'),role,'9000000000',status))[1]
        for k,name in [('supplier1','Davangere Build Depot'),('supplier2','Namma Materials Hub'),('pending','Demo Builders Store')]:
            if not d.one('SELECT user_id FROM supplier_profiles WHERE user_id=?',(ids[k],)):
                d.write('INSERT INTO supplier_profiles(user_id,shop_name,location,address,description) VALUES(?,?,?,?,?)',(ids[k],name,'Davangere','Fictional demo location','Sample college demonstration supplier.'))
        if not d.one('SELECT id FROM addresses WHERE user_id=?',(ids['customer'],)):
            d.write('INSERT INTO addresses(user_id,label,recipient,phone,address,city,pincode) VALUES(?,?,?,?,?,?,?)',(ids['customer'],'Demo Site','Demo Customer','9000000000','Sample Site, Demo Road','Davangere','577004'))
        for cid,material in zip(cats,MATERIALS):
            name,kn,brand,unit,spec,p1,p2,d1,d2,stock=material
            row=d.one('SELECT id FROM materials WHERE category_id=? AND name=? AND brand=? AND unit=?',(cid,name,brand,unit))
            mid=row['id'] if row else d.write('INSERT INTO materials(category_id,name,name_kn,brand,unit,specifications) VALUES(?,?,?,?,?,?)',(cid,name,kn,brand,unit,spec))[1]
            for k,price,delivery in [('supplier1',p1,d1),('supplier2',p2,d2)]:
                if not d.one('SELECT id FROM products WHERE supplier_id=? AND material_id=?',(ids[k],mid)):
                    d.write('INSERT INTO products(supplier_id,material_id,price,delivery_charge,stock,description) VALUES(?,?,?,?,?,?)',(ids[k],mid,price,delivery,stock,'Sample listing for the college demonstration.'))
    d.conn.close()
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--sqlite',action='store_true')
    args=parser.parse_args();setup('sqlite' if args.sqlite else os.getenv('NB_DB_MODE','mysql'))
    print('Database schema and demonstration data initialized. Existing accounts and listings preserved.')
    if os.getenv('NB_CLOUD_DEMO')!='1': print('Demo passwords for newly seeded accounts: DemoBuild@123')
