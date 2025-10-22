from django.contrib import admin
from .models import UserProfile, Product, DiscountCode, ShoppingCart, CartItem, Order, OrderItem, Payment, Review

admin.site.register(UserProfile)
admin.site.register(Product)
admin.site.register(DiscountCode)
admin.site.register(ShoppingCart)
admin.site.register(CartItem)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Payment)
admin.site.register(Review)