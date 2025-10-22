from django.test import TestCase
from rest_framework.test import APITestCase
from django.contrib.auth.models import User
from testapp.models import UserProfile, Product, DiscountCode, ShoppingCart, CartItem, Order, OrderItem, Payment, Review
from testapp.serializers import UserProfileSerializer, ProductSerializer, DiscountCodeSerializer, ShoppingCartSerializer, CartItemSerializer, OrderSerializer, OrderItemSerializer, PaymentSerializer, ReviewSerializer, UserSerializer
from django.utils import timezone
from decimal import Decimal


class SerializerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.user_profile = UserProfile.objects.create(user=self.user, address="123 Test St")

    def test_user_serializer_valid_data(self):
        data = {'username': 'newuser', 'email': 'new@example.com', 'password': 'newpassword'}
        serializer = UserSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        user = serializer.save()
        self.assertIsNotNone(user.password)  # Check password is hashed
        self.assertEqual(user.username, 'newuser')

    def test_user_serializer_invalid_data(self):
        data = {'email': 'invalid', 'password': 'newpassword'} # Missing username
        serializer = UserSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_user_profile_serializer_valid_data(self):
        data = {'user': {'username': 'newuser', 'email': 'new@example.com', 'password': 'newpassword'}, 'address': '456 New Ave'}
        serializer = UserProfileSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        profile = serializer.save()
        self.assertEqual(profile.address, '456 New Ave')
        self.assertEqual(profile.user.username, 'newuser')

    def test_user_profile_serializer_invalid_data(self):
        data = {'user': {'email': 'invalid', 'password': 'newpassword'}, 'address': '456 New Ave'}  # Missing username
        serializer = UserProfileSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_product_serializer_valid_data(self):
        data = {'name': 'Test Product', 'description': 'Test Desc', 'price': 10.00, 'stockLevel': 5, 'category': 'Test', 'vendor': self.user_profile.pk}
        serializer = ProductSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        product = serializer.save()
        self.assertEqual(product.name, 'Test Product')

    def test_product_serializer_invalid_data(self):
        data = {'description': 'Test Desc', 'price': 10.00, 'stockLevel': 5, 'category': 'Test', 'vendor': self.user_profile.pk} # Missing name
        serializer = ProductSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_discount_code_serializer_valid_data(self):
        data = {'code': 'TESTCODE', 'type': 'percentage', 'value': 10.00, 'expiryDate': timezone.now() + timezone.timedelta(days=1), 'isActive': True}
        serializer = DiscountCodeSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        discount_code = serializer.save()
        self.assertEqual(discount_code.code, 'TESTCODE')

    def test_discount_code_serializer_invalid_data(self):
        data = {'type': 'percentage', 'value': 10.00, 'expiryDate': timezone.now() + timezone.timedelta(days=1), 'isActive': True} # Missing code
        serializer = DiscountCodeSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_cart_item_serializer_valid_data(self):
        product = Product.objects.create(name='Test Product', description='Test Desc', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        cart = ShoppingCart.objects.create(user=self.user_profile)
        data = {'productId': product.pk, 'quantity': 2}
        serializer = CartItemSerializer(data=data)
        self.assertTrue(serializer.is_valid())

    def test_cart_item_serializer_invalid_data(self):
        data = {'quantity': 2} #Missing productId
        serializer = CartItemSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_shopping_cart_serializer_valid_data(self):
        data = {'user': self.user_profile.pk}
        serializer = ShoppingCartSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        cart = serializer.save()
        self.assertEqual(cart.user, self.user_profile)

    def test_shopping_cart_serializer_invalid_data(self):
        data = {} #Missing user
        serializer = ShoppingCartSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_order_serializer_valid_data(self):
        data = {'user': self.user_profile.pk, 'shippingAddress': 'Test Address', 'billingAddress': 'Test Address', 'status': 'Pending'}
        serializer = OrderSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        order = serializer.save()
        self.assertEqual(order.user, self.user_profile)

    def test_order_serializer_invalid_data(self):
        data = {'shippingAddress': 'Test Address', 'billingAddress': 'Test Address', 'status': 'Pending'} #Missing user
        serializer = OrderSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_order_item_serializer_valid_data(self):
        product = Product.objects.create(name='Test Product', description='Test Desc', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        order = Order.objects.create(user=self.user_profile, shippingAddress='Test Address', billingAddress='Test Address')
        data = {'productId': product.pk, 'quantity': 2}
        serializer = OrderItemSerializer(data=data)
        self.assertTrue(serializer.is_valid())

    def test_order_item_serializer_invalid_data(self):
        data = {'quantity': 2} #Missing productId
        serializer = OrderItemSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_payment_serializer_valid_data(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress='Test Address', billingAddress='Test Address')
        data = {'order': order.pk, 'user': self.user_profile.pk, 'amount': 100, 'paymentGateway': 'Stripe'}
        serializer = PaymentSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        payment = serializer.save()
        self.assertEqual(payment.user, self.user_profile)

    def test_payment_serializer_invalid_data(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress='Test Address', billingAddress='Test Address')
        data = {'user': self.user_profile.pk, 'amount': 100, 'paymentGateway': 'Stripe'} #Missing order
        serializer = PaymentSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_review_serializer_valid_data(self):
        product = Product.objects.create(name='Test Product', description='Test Desc', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        data = {'user': self.user_profile.pk, 'product': product.pk, 'rating': 5, 'comment': 'Test Comment'}
        serializer = ReviewSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        review = serializer.save()
        self.assertEqual(review.user, self.user_profile)

    def test_review_serializer_invalid_data(self):
        product = Product.objects.create(name='Test Product', description='Test Desc', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)
        data = {'product': product.pk, 'rating': 5, 'comment': 'Test Comment'} #Missing user
        serializer = ReviewSerializer(data=data)
        self.assertFalse(serializer.is_valid())