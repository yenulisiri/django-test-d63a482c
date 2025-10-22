from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import UserProfile, Product, DiscountCode, ShoppingCart, CartItem, Order, OrderItem, Payment, Review
from .serializers import UserProfileSerializer, ProductSerializer, DiscountCodeSerializer, ShoppingCartSerializer, CartItemSerializer, OrderSerializer, OrderItemSerializer, PaymentSerializer, ReviewSerializer, UserSerializer
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .permissions import IsVendor

class UserRegistrationAPIView(APIView):
    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            UserProfile.objects.create(user=user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_object_or_404(UserProfile, user=request.user)
        serializer = UserProfileSerializer(profile)
        return Response(serializer.data)

    def put(self, request):
        profile = get_object_or_404(UserProfile, user=request.user)
        serializer = UserProfileSerializer(profile, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProductListAPIView(APIView):
    def get(self, request):
        products = Product.objects.all()
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)

class ProductDetailAPIView(APIView):
    def get(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        serializer = ProductSerializer(product)
        return Response(serializer.data)

class ProductCreateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsVendor]

    def post(self, request):
        serializer = ProductSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(vendor=request.user.user_profile)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProductUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsVendor]

    def put(self, request, pk):
        product = get_object_or_404(Product, pk=pk, vendor=request.user.user_profile)
        serializer = ProductSerializer(product, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProductDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated, IsVendor]

    def delete(self, request, pk):
        product = get_object_or_404(Product, pk=pk, vendor=request.user.user_profile)
        product.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class DiscountCodeListAPIView(APIView):
    def get(self, request):
        discount_codes = DiscountCode.objects.all()
        serializer = DiscountCodeSerializer(discount_codes, many=True)
        return Response(serializer.data)

class DiscountCodeCreateAPIView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = DiscountCodeSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ShoppingCartAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart, created = ShoppingCart.objects.get_or_create(user=request.user.user_profile)
        serializer = ShoppingCartSerializer(cart)
        return Response(serializer.data)

class CartItemCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        cart, created = ShoppingCart.objects.get_or_create(user=request.user.user_profile)
        product_id = request.data.get('productId')
        quantity = int(request.data.get('quantity', 1))

        product = get_object_or_404(Product, pk=product_id)
        cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
        cart_item.quantity = quantity
        cart_item.save()

        serializer = ShoppingCartSerializer(cart)
        return Response(serializer.data)

class CartItemDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        cart = get_object_or_404(ShoppingCart, user=request.user.user_profile)
        cart_item = get_object_or_404(CartItem, pk=pk, cart=cart)
        cart_item.delete()
        serializer = ShoppingCartSerializer(cart)
        return Response(serializer.data)

class ApplyDiscountCodeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        cart, created = ShoppingCart.objects.get_or_create(user=request.user.user_profile)
        code = request.data.get('code')
        try:
            discount = DiscountCode.objects.get(code=code)
            if discount.validate(cart.calculate_total()):
                cart.discountCode = discount
                cart.save()
                serializer = ShoppingCartSerializer(cart)
                return Response(serializer.data)
            else:
                return Response({"message": "Invalid discount code."}, status=status.HTTP_400_BAD_REQUEST)
        except DiscountCode.DoesNotExist:
            return Response({"message": "Discount code not found."}, status=status.HTTP_404_NOT_FOUND)

class OrderListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = Order.objects.filter(user=request.user.user_profile)
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)

class OrderCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        cart = get_object_or_404(ShoppingCart, user=request.user.user_profile)
        if not cart.cartitem_set.exists():
            return Response({"message": "Cart is empty."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = OrderSerializer(data=request.data)
        if serializer.is_valid():
            order = serializer.save(user=request.user.user_profile)
            for cart_item in cart.cartitem_set.all():
                OrderItem.objects.create(order=order, product=cart_item.product, quantity=cart_item.quantity, unitPrice=cart_item.unitPrice)

                product = cart_item.product
                product.stockLevel -= cart_item.quantity
                product.save()

            payment = Payment.objects.create(
                order=order,
                user=request.user.user_profile,
                amount=cart.total_amount,
                paymentGateway='Stripe',  # Hardcoded for now
            )
            payment.process_payment({}) # Empty details for now

            cart.clear_cart()
            return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class OrderDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk, user=request.user.user_profile)
        serializer = OrderSerializer(order)
        return Response(serializer.data)

class OrderUpdateStatusAPIView(APIView):
    permission_classes = [IsAdminUser]

    def put(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        order.status = request.data.get('status', order.status)
        order.save()
        serializer = OrderSerializer(order)
        return Response(serializer.data)

class PaymentDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        payment = get_object_or_404(Payment, pk=pk, user=request.user.user_profile)
        serializer = PaymentSerializer(payment)
        return Response(serializer.data)

class ReviewCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ReviewSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user.user_profile)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ReviewListAPIView(APIView):
    def get(self, request, product_id):
        reviews = Review.objects.filter(product_id=product_id)
        serializer = ReviewSerializer(reviews, many=True)
        return Response(serializer.data)

class ReviewModerateAPIView(APIView):
    permission_classes = [IsAdminUser]

    def put(self, request, pk):
        review = get_object_or_404(Review, pk=pk)
        action = request.data.get('action')
        review.moderate(action)
        serializer = ReviewSerializer(review)
        return Response(serializer.data)

from rest_framework import permissions

class IsVendor(permissions.BasePermission):
    """
    Allows access only to vendors.
    """

    def has_permission(self, request, view):
        return hasattr(request.user, 'user_profile') and request.user.user_profile.vendor_products.exists()