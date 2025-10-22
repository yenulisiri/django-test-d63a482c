from django.urls import path
from . import views
from rest_framework.authtoken.views import obtain_auth_token

urlpatterns = [
    path('register/', views.UserRegistrationAPIView.as_view(), name='register'),
    path('login/', obtain_auth_token, name='login'),  # Use built-in obtain_auth_token
    path('profile/', views.UserProfileAPIView.as_view(), name='profile'),

    path('products/', views.ProductListAPIView.as_view(), name='product-list'),
    path('products/<int:pk>/', views.ProductDetailAPIView.as_view(), name='product-detail'),
    path('products/create/', views.ProductCreateAPIView.as_view(), name='product-create'),
    path('products/<int:pk>/update/', views.ProductUpdateAPIView.as_view(), name='product-update'),
    path('products/<int:pk>/delete/', views.ProductDeleteAPIView.as_view(), name='product-delete'),

    path('discount-codes/', views.DiscountCodeListAPIView.as_view(), name='discount-code-list'),
    path('discount-codes/create/', views.DiscountCodeCreateAPIView.as_view(), name='discount-code-create'),

    path('cart/', views.ShoppingCartAPIView.as_view(), name='shopping-cart'),
    path('cart/items/add/', views.CartItemCreateAPIView.as_view(), name='cart-item-add'),
    path('cart/items/<int:pk>/delete/', views.CartItemDeleteAPIView.as_view(), name='cart-item-delete'),
    path('cart/apply-discount/', views.ApplyDiscountCodeAPIView.as_view(), name='apply-discount'),

    path('orders/', views.OrderListAPIView.as_view(), name='order-list'),
    path('orders/create/', views.OrderCreateAPIView.as_view(), name='order-create'),
    path('orders/<int:pk>/', views.OrderDetailAPIView.as_view(), name='order-detail'),
    path('orders/<int:pk>/update-status/', views.OrderUpdateStatusAPIView.as_view(), name='order-update-status'),

    path('payments/<int:pk>/', views.PaymentDetailAPIView.as_view(), name='payment-detail'),

    path('reviews/create/', views.ReviewCreateAPIView.as_view(), name='review-create'),
    path('reviews/<int:product_id>/', views.ReviewListAPIView.as_view(), name='review-list'),
    path('reviews/<int:pk>/moderate/', views.ReviewModerateAPIView.as_view(), name='review-moderate'),
]