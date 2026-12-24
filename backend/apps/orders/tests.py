from rest_framework.test import APITestCase
from apps.accounts.models import CustomUser
from apps.products.models import Product
from .models import Cart, CartItem, Order

CHECKOUT = '/api/orders/checkout/'
ADDRESS = {'shipping_address': '123 Long Street, City'}


class CheckoutTests(APITestCase):
    def setUp(self):
        def user(email, role='CUSTOMER'):
            return CustomUser.objects.create_user(email, 'pass12345', first_name='a', last_name='b', role=role)
        self.vendor = user('v1@x.com', 'VENDOR')
        other = user('v2@x.com', 'VENDOR')
        self.customer = user('c@x.com')
        self.a = Product.objects.create(vendor=self.vendor, name='A', description='d', price=100, stock_quantity=5)
        self.b = Product.objects.create(vendor=other, name='B', description='d', price=50, stock_quantity=1)
        self.cart = Cart.objects.create(customer=self.customer)
        CartItem.objects.create(cart=self.cart, product=self.a, quantity=2)
        self.item_b = CartItem.objects.create(cart=self.cart, product=self.b, quantity=3)
        self.client.force_authenticate(self.customer)

    def test_failed_checkout_changes_nothing(self):
        response = self.client.post(CHECKOUT, ADDRESS)
        self.a.refresh_from_db()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.a.stock_quantity, 5)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(self.cart.items.count(), 2)

    def test_vendor_sees_only_own_items(self):
        self.item_b.quantity = 1
        self.item_b.save()
        self.assertEqual(self.client.post(CHECKOUT, ADDRESS).status_code, 201)
        self.client.force_authenticate(self.vendor)
        order = self.client.get('/api/orders/dashboard/vendor/').data['recent_orders'][0]
        self.assertEqual([i['product_name'] for i in order['items']], ['A'])
        self.assertEqual(order['total_price'], '200.00')

    def test_categories_is_a_plain_list(self):
        self.assertEqual(self.client.get('/api/products/categories/').data, [])
