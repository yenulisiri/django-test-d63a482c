from django.test import TestCase
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.urls import reverse
from django.contrib.auth.models import User
from testapp.models import UserProfile, Product, DiscountCode, ShoppingCart, CartItem, Order, OrderItem, Payment, Review
from rest_framework.authtoken.models import Token
from django.utils import timezone
from decimal import Decimal


class ViewTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.user.is_staff = True
        self.user.save()
        self.user_profile = UserProfile.objects.create(user=self.user, address="123 Test St")
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)
        self.product = Product.objects.create(name='Test Product', description='Test Desc', price=10.00, stockLevel=5, category='Test', vendor=self.user_profile)

    def test_user_registration(self):
        url = reverse('register')
        data = {'username': 'newuser', 'email': 'new@example.com', 'password': 'newpassword'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 2)  # Original + New User
        self.assertEqual(UserProfile.objects.count(), 2) # Original + New UserProfile

    def test_user_profile_get(self):
        url = reverse('profile')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['address'], '123 Test St')

    def test_user_profile_put(self):
        url = reverse('profile')
        data = {'user': {'username': 'testuser', 'email': 'test@example.com'}, 'address': '456 Updated St'}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['address'], '456 Updated St')

    def test_product_list_get(self):
        url = reverse('product-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_product_detail_get(self):
        url = reverse('product-detail', args=[self.product.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Test Product')

    def test_product_create_post(self):
        self.user.is_staff = False
        self.user.save()
        url = reverse('product-create')
        data = {'name': 'New Product', 'description': 'New Desc', 'price': 20.00, 'stockLevel': 10, 'category': 'New', 'vendor': self.user_profile.pk}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.user = User.objects.create_user(
            username='testvendor',
            email='testvendor@example.com',
            password='testpass123'
        )
        self.vendor_profile = UserProfile.objects.create(user=self.user, address="Vendor Address")
        self.vendor_token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)

        url = reverse('product-create')
        data = {'name': 'New Product', 'description': 'New Desc', 'price': 20.00, 'stockLevel': 10, 'category': 'New'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.user.user_profile.vendor_products.add(self.product)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)

        url = reverse('product-create')
        data = {'name': 'New Product', 'description': 'New Desc', 'price': 20.00, 'stockLevel': 10, 'category': 'New'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.force_login(self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)

        url = reverse('product-create')
        data = {'name': 'New Product', 'description': 'New Desc', 'price': 20.00, 'stockLevel': 10, 'category': 'New'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Product.objects.count(), 1)

        self.user = User.objects.create_user(
            username='testvendor',
            email='testvendor@example.com',
            password='testpass123'
        )
        self.vendor_profile = UserProfile.objects.create(user=self.user, address="Vendor Address")
        self.vendor_token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)
        self.user.user_profile.vendor_products.add(self.product)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)
        
        url = reverse('product-create')
        data = {'name': 'New Product', 'description': 'New Desc', 'price': 20.00, 'stockLevel': 10, 'category': 'New'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Product.objects.count(), 1)

        self.user = User.objects.create_user(
            username='testvendor',
            email='testvendor@example.com',
            password='testpass123'
        )
        self.vendor_profile = UserProfile.objects.create(user=self.user, address="Vendor Address")
        self.vendor_token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)
        self.user.user_profile.vendor_products.add(self.product)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)
        
        url = reverse('product-create')
        data = {'name': 'New Product', 'description': 'New Desc', 'price': 20.00, 'stockLevel': 10, 'category': 'New', 'vendor': self.user_profile.pk}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_product_update_put(self):
        url = reverse('product-update', args=[self.product.pk])
        data = {'name': 'Updated Product', 'description': 'Updated Desc', 'price': 15.00, 'stockLevel': 7, 'category': 'Updated', 'vendor': self.user_profile.pk}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.user = User.objects.create_user(
            username='testvendor',
            email='testvendor@example.com',
            password='testpass123'
        )
        self.vendor_profile = UserProfile.objects.create(user=self.user, address="Vendor Address")
        self.vendor_token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)
        url = reverse('product-update', args=[self.product.pk])
        data = {'name': 'Updated Product', 'description': 'Updated Desc', 'price': 15.00, 'stockLevel': 7, 'category': 'Updated'}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.user = User.objects.create_user(
            username='testvendor',
            email='testvendor@example.com',
            password='testpass123'
        )
        self.vendor_profile = UserProfile.objects.create(user=self.user, address="Vendor Address")
        self.vendor_token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)
        self.user.user_profile.vendor_products.add(self.product)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)
        url = reverse('product-update', args=[self.product.pk])
        data = {'name': 'Updated Product', 'description': 'Updated Desc', 'price': 15.00, 'stockLevel': 7, 'category': 'Updated'}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        updated_product = Product.objects.get(pk=self.product.pk)
        self.assertEqual(updated_product.name, 'Updated Product')

    def test_product_delete_delete(self):
        url = reverse('product-delete', args=[self.product.pk])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.user = User.objects.create_user(
            username='testvendor',
            email='testvendor@example.com',
            password='testpass123'
        )
        self.vendor_profile = UserProfile.objects.create(user=self.user, address="Vendor Address")
        self.vendor_token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)
        url = reverse('product-delete', args=[self.product.pk])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.user = User.objects.create_user(
            username='testvendor',
            email='testvendor@example.com',
            password='testpass123'
        )
        self.vendor_profile = UserProfile.objects.create(user=self.user, address="Vendor Address")
        self.vendor_token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)
        self.user.user_profile.vendor_products.add(self.product)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.vendor_token.key)
        url = reverse('product-delete', args=[self.product.pk])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Product.objects.count(), 0)

    def test_discount_code_list_get(self):
        url = reverse('discount-code-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_