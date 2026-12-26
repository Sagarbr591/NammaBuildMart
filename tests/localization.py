"""Check English and Kannada marketplace rendering against a temporary database."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import create_app
from seed import setup
with tempfile.TemporaryDirectory() as directory:
    f=str(Path(directory)/'lang.sqlite3')
    setup('sqlite',f)
    c=create_app({'TESTING':True,'DB_MODE':'sqlite','SQLITE_FILE':f}).test_client()
    def get(page,**args):
        r=c.get('/',query_string={'page':page,**args})
        assert r.status_code==200,(page,r.status_code)
        return r.get_data(as_text=True)
    def post(action,**args):
        token=c.get('/api/session').json['csrf']
        r=c.post('/action',data=dict(action=action,csrf=token,**args))
        assert r.status_code==302,(action,r.status_code)
    assert 'Shop by category' in get('home')
    post('language',lang='kn')
    home=get('home')
    assert '<html lang="kn">' in home
    for text in ('ಗುಣಮಟ್ಟದ ನಿರ್ಮಾಣ ಸಾಮಗ್ರಿಗಳು','ವರ್ಗದ ಪ್ರಕಾರ ಖರೀದಿಸಿ','ವಿಶೇಷ ಸಾಮಗ್ರಿಗಳು','ಸಗಟು ಆರ್ಡರ್‌ಗಳು','ವೀಕ್ಷಿಸಿ →','ಸಾಮಗ್ರಿಗಳನ್ನು ಖರೀದಿಸಿ'):
        assert text in home,text
    for text in ('Shop by category','Featured materials','Explore →','Plan a bulk order'):
        assert text not in home,text
    assert 'ಕನಿಷ್ಠ ಬೆಲೆ' in get('catalog')
    assert 'ಪೂರೈಕೆದಾರರ ಬೆಲೆಯನ್ನು ಹೋಲಿಸಿ' in get('compare')
    assert 'ಸಾಮಗ್ರಿಗಳ ಪ್ರಮಾಣ ಅಂದಾಜು' in get('estimator')
    assert 'ವಿಶೇಷಣಗಳು' in get('product',id=1)
    post('login_customer',back='customer-login',email='customer@nammabuild.test',password='DemoBuild@123')
    assert 'ಖರೀದಿ ಕಾರ್ಟ್' in get('cart')
    post('cart_add',back='catalog',id=1,quantity=1)
    assert 'ಸಿಮೆಂಟ್' in c.get('/api/cart').json['items'][0]['name_kn']
    assert 'ಆರ್ಡರ್ ಮಾಡಿ' in get('checkout')
    post('language',lang='en')
    assert 'Shop by category' in get('home')
    assert 'Proceed to checkout' in get('cart')
    css=Path('static/css/style.css').read_text(encoding='utf-8')
    assert 'html[lang="kn"] .hero{height:auto' in css
    assert 'categories-extra.png' in css and Path('static/images/categories-extra.png').is_file()
    print('PASS English/Kannada homepage, catalog, product, comparison, estimator, cart and checkout')
    print('PASS localized cart data; dedicated Kannada hero sizing rules and new category asset present')
