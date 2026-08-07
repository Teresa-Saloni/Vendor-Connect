"""End-to-end checks. Run: python test_app.py"""
import os
import sys
import tempfile
from datetime import date

from vendorconnect import create_app
from vendorconnect.config import Config
from vendorconnect.extensions import db

RESULTS = {'pass': 0, 'fail': []}


def ck(name, cond, detail=''):
    if cond:
        RESULTS['pass'] += 1
        print(f'PASS  {name}')
    else:
        RESULTS['fail'].append(name)
        print(f'FAIL  {name}  -> {detail}')


def main():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)

    class TestConfig(Config):
        SQLALCHEMY_DATABASE_URI = f'sqlite:///{path}'
        TESTING = True

    app = create_app(TestConfig)

    def login(c, email, pw):
        return c.post('/auth/login', data={'email': email, 'password': pw},
                      follow_redirects=True)

    with app.test_client() as c:
        ck('landing page', c.get('/').status_code == 200)
        ck('marketplace lists seeded products', b'Onions' in c.get('/marketplace').data)
        ck('auth required for orders', b'Sign in' in c.get('/orders', follow_redirects=True).data)
        ck('vendor login', b'Welcome back' in login(c, 'vendor@example.com', 'vendor123').data)

        c.post('/cart/add/1', data={'qty': 5}, follow_redirects=True)
        ck('checkout places order', b'placed' in c.post('/checkout', follow_redirects=True).data)
        with app.app_context():
            from vendorconnect.models import Product
            ck('stock decremented', db.session.get(Product, 1).stock == 115)

        c.post('/cart/add/1', data={'qty': 99999}, follow_redirects=True)
        ck('oversell blocked', b'in stock' in c.post('/checkout', follow_redirects=True).data)
        c.post('/cart/remove/1')

        c.post('/recurring/create', data={'product_id': 2, 'qty': 7,
                                          'frequency_days': 3, 'start_now': 'on'},
               follow_redirects=True)
        ck('auto-repeat places order',
           b'placed 1 order' in c.post('/recurring/run', follow_redirects=True).data)
        ck('auto-repeat not re-run when not due',
           b'No schedules are due' in c.post('/recurring/run', follow_redirects=True).data)

        for q in (20, 40, 60):
            r = c.post('/group-orders/join', data={'product_id': 1, 'qty': q},
                       follow_redirects=True)
        ck('group buying hits 15% tier', b'15.0% bulk discount' in r.data)

        for rating in (5, 4, 5, 5):
            c.post('/review/1', data={'rating': rating}, follow_redirects=True)
        with app.app_context():
            from vendorconnect.services import reputation
            ck('reputation above baseline', reputation.compute(1)['trust_score'] > 60)

        d = c.post('/api/voice/text', json={'text': 'I need 20 kilo onions'}).get_json()
        ck('voice english', d['intent'] == 'buy' and d['qty'] == 20)
        d = c.post('/api/voice/text', json={'text': 'mujhe pyaz chahiye',
                                            'language': 'hindi'}).get_json()
        ck('voice hindi maps pyaz->onion', any('Onion' in p['name'] for p in d['products']))

    with app.test_client() as c:
        login(c, 'supplier@example.com', 'supplier123')
        ck('supplier dashboard', b'FreshHarvest' in c.get('/supplier/').data)
        ck('supplier adds product', b'Carrots listed' in c.post(
            '/supplier/products/add',
            data={'name': 'Carrots', 'category': 'Vegetables', 'price': 40, 'stock': 55},
            follow_redirects=True).data)
        ck('supplier accepts order', b'marked accepted' in c.post(
            '/orders/1/status', data={'status': 'accepted'}, follow_redirects=True).data)
        ck('illegal transition blocked', b'Cannot move' in c.post(
            '/orders/1/status', data={'status': 'delivered'}, follow_redirects=True).data)

    with app.test_client() as c:
        login(c, 'admin@example.com', 'admin123')
        ck('admin dashboard', b'Top selling' in c.get('/admin/').data)

    with app.app_context():
        from vendorconnect.services.alerts import festival_price_alerts, upcoming_festivals
        ck('festival calendar', any(f['name'] == 'Diwali'
                                    for f in upcoming_festivals(45, date(2026, 10, 10))))
        sent = festival_price_alerts(45, date(2026, 10, 10))
        ck('festival alert generated', sent and 'Diwali' in sent[0]['message'])

    os.unlink(path)
    print('\n' + '=' * 55)
    print(f"PASSED: {RESULTS['pass']}   FAILED: {len(RESULTS['fail'])}")
    for f in RESULTS['fail']:
        print('  -', f)
    return 1 if RESULTS['fail'] else 0


if __name__ == '__main__':
    sys.exit(main())
