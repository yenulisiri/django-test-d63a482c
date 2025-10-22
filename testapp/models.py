from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='user_profile')
    address = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.user.username


class Product(models.Model):
    productId = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stockLevel = models.IntegerField()
    imageUrls = models.CharField(max_length=255, blank=True, null=True) # Store URLs as comma-separated values
    category = models.CharField(max_length=100)
    vendor = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='vendor_products')

    def __str__(self):
        return self.name

    def update_stock(self, quantity_change):
        self.stockLevel += quantity_change
        self.save()


class DiscountCode(models.Model):
    code = models.CharField(max_length=50, unique=True)
    type = models.CharField(max_length=50, choices=[('percentage', 'Percentage'), ('fixed', 'Fixed')])
    value = models.DecimalField(max_digits=10, decimal_places=2)
    expiryDate = models.DateTimeField()
    isActive = models.BooleanField(default=True)

    def __str__(self):
        return self.code

    def validate(self, total_amount):
        if self.isActive and self.expiryDate > timezone.now():
            return True
        return False


class ShoppingCart(models.Model):
    cartId = models.AutoField(primary_key=True)
    user = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name='shopping_cart')
    creationDate = models.DateTimeField(auto_now_add=True)
    discountCode = models.ForeignKey(DiscountCode, on_delete=models.SET_NULL, null=True, blank=True, related_name='shopping_carts')

    def calculate_total(self):
        total = sum(item.product.price * item.quantity for item in self.cartitem_set.all())
        return total

    def apply_discount(self, code):
        try:
            discount = DiscountCode.objects.get(code=code)
            if discount.validate(self.calculate_total()):
                self.discountCode = discount
                self.save()
        except DiscountCode.DoesNotExist:
            pass

    def clear_cart(self):
        self.cartitem_set.all().delete()
        self.discountCode = None
        self.save()

    @property
    def total_amount(self):
        total = self.calculate_total()
        if self.discountCode:
            if self.discountCode.type == 'percentage':
                total -= total * self.discountCode.value / 100
            else:
                total -= self.discountCode.value
        return total


from django.utils import timezone

class CartItem(models.Model):
    cart = models.ForeignKey(ShoppingCart, on_delete=models.CASCADE, related_name='cartitem_set')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='cart_items')
    quantity = models.IntegerField(default=1)
    unitPrice = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def __str__(self):
        return f"{self.quantity} x {self.product.name} in Cart {self.cart.cartId}"

    def save(self, *args, **kwargs):
        self.unitPrice = self.product.price
        super().save(*args, **kwargs)


class Order(models.Model):
    orderId = models.AutoField(primary_key=True)
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='orders')
    orderDate = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default='Pending')
    shippingAddress = models.CharField(max_length=255)
    billingAddress = models.CharField(max_length=255)
    paymentId = models.CharField(max_length=255, blank=True, null=True)

    @property
    def total_amount(self):
        total = sum(item.product.price * item.quantity for item in self.orderitem_set.all())
        return total

    def update_status(self, new_status):
        self.status = new_status
        self.save()

    def get_items(self):
        return self.orderitem_set.all()


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='orderitem_set')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='order_items')
    quantity = models.IntegerField(default=1)
    unitPrice = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def __str__(self):
        return f"{self.quantity} x {self.product.name} in Order {self.order.orderId}"

    def save(self, *args, **kwargs):
        self.unitPrice = self.product.price
        super().save(*args, **kwargs)


class Payment(models.Model):
    paymentId = models.AutoField(primary_key=True)
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='payment')
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paymentGateway = models.CharField(max_length=100)
    transactionId = models.CharField(max_length=255, blank=True, null=True)
    status = models.CharField(max_length=50, default='Pending')
    paymentDate = models.DateTimeField(auto_now_add=True)

    def process_payment(self, details):
        self.transactionId = 'TXN-' + str(timezone.now().timestamp())
        self.status = 'Completed'
        self.save()


class Review(models.Model):
    reviewId = models.AutoField(primary_key=True)
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='reviews')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=[(1, 1), (2, 2), (3, 3), (4, 4), (5, 5)])
    comment = models.TextField()
    reviewDate = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default='Pending')

    def submit(self):
        self.status = 'Submitted'
        self.save()

    def moderate(self, action):
        if action in ['approve', 'reject']:
            self.status = action
            self.save()