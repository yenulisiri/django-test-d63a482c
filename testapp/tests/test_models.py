from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from testapp.models import UserProfile, Product, DiscountCode, ShoppingCart, CartItem, Order, OrderItem, Payment, Review
from django.utils import timezone
from decimal import Decimal


class ModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.user_profile = UserProfile.objects.create(user=self.user, address="123 Test St")

    def test_user_profile_str(self):
        self.assertEqual(str(self.user_profile), 'testuser')

    def test_product_str(self):
        product = Product.objects.create(name='Test Product', description='Test Desc', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        self.assertEqual(str(product), 'Test Product')

    def test_discount_code_str(self):
        discount_code = DiscountCode.objects.create(code='TESTCODE', type='percentage', value=10.00, expiryDate=timezone.now() + timezone.timedelta(days=1), isActive=True)
        self.assertEqual(str(discount_code), 'TESTCODE')

    def test_cart_item_str(self):
        product = Product.objects.create(name='Test Product', description='Test Desc', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        cart = ShoppingCart.objects.create(user=self.user_profile)
        cart_item = CartItem.objects.create(cart=cart, product=product, quantity=2)
        self.assertEqual(str(cart_item), f"2 x Test Product in Cart {cart.cartId}")

    def test_order_item_str(self):
        product = Product.objects.create(name='Test Product', description='Test Desc', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        order = Order.objects.create(user=self.user_profile, shippingAddress='Test Address', billingAddress='Test Address')
        order_item = OrderItem.objects.create(order=order, product=product, quantity=2)
        self.assertEqual(str(order_item), f"2 x Test Product in Order {order.orderId}")

    def test_product_update_stock(self):
        product = Product.objects.create(name='Test Product', description='Test Desc', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        product.update_stock(3)
        self.assertEqual(product.stockLevel, 8)
        product.update_stock(-2)
        self.assertEqual(product.stockLevel, 6)

    def test_discount_code_validation(self):
        discount_code = DiscountCode.objects.create(code='TESTCODE', type='percentage', value=10.00, expiryDate=timezone.now() + timezone.timedelta(days=1), isActive=True)
        self.assertTrue(discount_code.validate(100))
        discount_code.expiryDate = timezone.now() - timezone.timedelta(days=1)
        discount_code.save()
        self.assertFalse(discount_code.validate(100))
        discount_code.expiryDate = timezone.now() + timezone.timedelta(days=1)
        discount_code.isActive = False
        discount_code.save()
        self.assertFalse(discount_code.validate(100))

    def test_shopping_cart_calculate_total(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        product2 = Product.objects.create(name='Product 2', description='Desc 2', price=20.00, stockLevel=5, category='Test', vendor=self.user_profile)
        cart = ShoppingCart.objects.create(user=self.user_profile)
        CartItem.objects.create(cart=cart, product=product1, quantity=2)
        CartItem.objects.create(cart=cart, product=product2, quantity=1)
        self.assertEqual(cart.calculate_total(), Decimal('40.00'))

    def test_shopping_cart_apply_discount(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        cart = ShoppingCart.objects.create(user=self.user_profile)
        discount_code = DiscountCode.objects.create(code='TESTCODE', type='percentage', value=10.00, expiryDate=timezone.now() + timezone.timedelta(days=1), isActive=True)
        cart.apply_discount('TESTCODE')
        self.assertEqual(cart.discountCode, discount_code)
        cart.apply_discount('NONEXISTENT')
        self.assertEqual(cart.discountCode, discount_code)  # Should remain the same

    def test_shopping_cart_clear_cart(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        cart = ShoppingCart.objects.create(user=self.user_profile)
        CartItem.objects.create(cart=cart, product=product1, quantity=2)
        discount_code = DiscountCode.objects.create(code='TESTCODE', type='percentage', value=10.00, expiryDate=timezone.now() + timezone.timedelta(days=1), isActive=True)
        cart.discountCode = discount_code
        cart.save()
        cart.clear_cart()
        self.assertEqual(cart.cartitem_set.count(), 0)
        self.assertIsNone(cart.discountCode)

    def test_shopping_cart_total_amount_percentage_discount(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        cart = ShoppingCart.objects.create(user=self.user_profile)
        CartItem.objects.create(cart=cart, product=product1, quantity=2)
        discount_code = DiscountCode.objects.create(code='TESTCODE', type='percentage', value=10.00, expiryDate=timezone.now() + timezone.timedelta(days=1), isActive=True)
        cart.discountCode = discount_code
        cart.save()
        self.assertEqual(cart.total_amount, Decimal('18.00'))

    def test_shopping_cart_total_amount_fixed_discount(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        cart = ShoppingCart.objects.create(user=self.user_profile)
        CartItem.objects.create(cart=cart, product=product1, quantity=2)
        discount_code = DiscountCode.objects.create(code='TESTCODE', type='fixed', value=5.00, expiryDate=timezone.now() + timezone.timedelta(days=1), isActive=True)
        cart.discountCode = discount_code
        cart.save()
        self.assertEqual(cart.total_amount, Decimal('15.00'))

    def test_shopping_cart_total_amount_no_discount(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        cart = ShoppingCart.objects.create(user=self.user_profile)
        CartItem.objects.create(cart=cart, product=product1, quantity=2)
        self.assertEqual(cart.total_amount, Decimal('20.00'))

    def test_cart_item_save(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        cart = ShoppingCart.objects.create(user=self.user_profile)
        cart_item = CartItem.objects.create(cart=cart, product=product1, quantity=2)
        self.assertEqual(cart_item.unitPrice, Decimal('10.00'))

    def test_order_total_amount(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        order = Order.objects.create(user=self.user_profile, shippingAddress='Test Address', billingAddress='Test Address')
        OrderItem.objects.create(order=order, product=product1, quantity=2)
        self.assertEqual(order.total_amount, Decimal('20.00'))

    def test_order_update_status(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress='Test Address', billingAddress='Test Address')
        order.update_status('Shipped')
        self.assertEqual(order.status, 'Shipped')

    def test_order_get_items(self):
         product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
         order = Order.objects.create(user=self.user_profile, shippingAddress='Test Address', billingAddress='Test Address')
         OrderItem.objects.create(order=order, product=product1, quantity=2)
         self.assertEqual(order.get_items().count(), 1)

    def test_order_item_save(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        order = Order.objects.create(user=self.user_profile, shippingAddress='Test Address', billingAddress='Test Address')
        order_item = OrderItem.objects.create(order=order, product=product1, quantity=2)
        self.assertEqual(order_item.unitPrice, Decimal('10.00'))

    def test_payment_process_payment(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress='Test Address', billingAddress='Test Address')
        payment = Payment.objects.create(order=order, user=self.user_profile, amount=100, paymentGateway='Stripe')
        payment.process_payment({})
        self.assertEqual(payment.status, 'Completed')
        self.assertTrue(payment.transactionId.startswith('TXN-'))

    def test_review_submit(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        review = Review.objects.create(user=self.user_profile, product=product1, rating=5, comment='Test Comment')
        review.submit()
        self.assertEqual(review.status, 'Submitted')

    def test_review_moderate(self):
        product1 = Product.objects.create(name='Product 1', description='Desc 1', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        review = Review.objects.create(user=self.user_profile, product=product1, rating=5, comment='Test Comment')
        review.moderate('approve')
        self.assertEqual(review.status, 'approve')
        review.moderate('reject')
        self.assertEqual(review.status, 'reject')