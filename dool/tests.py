from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta
from .models import (
    Product, Category, Brand, Cart, Wishlist, Order, OrderItem,
    Coupon, CustomerProfile, Address, SiteSetting, HeroBanner
)


class CheremoPromisedShopTests(TestCase):

    def setUp(self):
        self.client = Client()
        
        # Site settings
        self.settings = SiteSetting.get_settings()
        self.settings.site_name = "CHEREMO PROMISED SHOP"
        self.settings.phone = "0719 678 760"
        self.settings.save()

        # Category & Brand
        self.category = Category.objects.create(
            name="Electronics",
            icon="💻",
            description="Laptops, Phones & Accessories",
            is_featured=True,
            order=1
        )
        self.brand = Brand.objects.create(name="Samsung", is_featured=True)

        # Product
        self.product = Product.objects.create(
            name="Samsung Galaxy A15",
            category_ref=self.category,
            category="Electronics",
            brand=self.brand,
            price=Decimal("18500.00"),
            original_price=Decimal("22000.00"),
            stock=25,
            description="Brand new 128GB 4G smartphone with 50MP camera.",
            specifications="RAM: 4GB\nStorage: 128GB\nBattery: 5000mAh",
            available_colors="Black, Blue, Light Blue",
            available_sizes="128GB",
            featured=True,
            is_flash_sale=True,
            is_active=True
        )

        # Users
        self.user = User.objects.create_user(
            username="testcustomer",
            email="customer@example.com",
            password="SecurePassword123!"
        )
        self.admin_user = User.objects.create_superuser(
            username="testadmin",
            email="admin@example.com",
            password="AdminPassword123!"
        )

        # Coupon
        self.coupon = Coupon.objects.create(
            code="WELCOME10",
            discount_type="percentage",
            discount_value=Decimal("10.00"),
            minimum_order_amount=Decimal("1000.00"),
            valid_from=timezone.now() - timedelta(days=1),
            valid_to=timezone.now() + timedelta(days=30),
            is_active=True
        )

    def test_homepage_loads_successfully(self):
        """Test home page displays hero, categories, and products"""
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "CHEREMO")
        self.assertContains(response, "Samsung Galaxy A15")
        self.assertContains(response, "FLASH SALES")

    def test_product_detail_page(self):
        """Test product detail page loads with gallery and specs"""
        response = self.client.get(reverse('product_detail', args=[self.product.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Samsung Galaxy A15")
        self.assertContains(response, "18500")
        self.assertContains(response, "5000mAh")
        self.assertContains(response, "Lipa na M-Pesa")

    def test_search_suggestions_api(self):
        """Test search suggestions API returns JSON matches"""
        response = self.client.get(reverse('search_suggestions'), {'q': 'Samsung'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(len(data['results']) > 0)
        self.assertEqual(data['results'][0]['name'], "Samsung Galaxy A15")

    def test_catalog_filtering_and_sorting(self):
        """Test catalog filter by category, brand, and sorting"""
        response = self.client.get(reverse('catalog'), {
            'category': self.category.slug,
            'sort': 'price_low'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Samsung Galaxy A15")

    def test_cart_workflow(self):
        """Test adding to cart, increasing/decreasing quantity, and removing"""
        self.client.login(username="testcustomer", password="SecurePassword123!")
        
        # Add to cart
        add_response = self.client.post(reverse('add_to_cart', args=[self.product.id]), {
            'quantity': 2,
            'color': 'Blue',
            'size': '128GB'
        })
        self.assertEqual(add_response.status_code, 302)
        self.assertEqual(Cart.objects.filter(user=self.user).count(), 1)
        cart_item = Cart.objects.get(user=self.user)
        self.assertEqual(cart_item.quantity, 2)

        # Cart view
        cart_view = self.client.get(reverse('cart'))
        self.assertEqual(cart_view.status_code, 200)
        self.assertContains(cart_view, "Samsung Galaxy A15")

        # Increase quantity
        self.client.get(reverse('increase_quantity', args=[cart_item.id]))
        cart_item.refresh_from_db()
        self.assertEqual(cart_item.quantity, 3)

        # Decrease quantity
        self.client.get(reverse('decrease_quantity', args=[cart_item.id]))
        cart_item.refresh_from_db()
        self.assertEqual(cart_item.quantity, 2)

        # Apply coupon
        self.client.post(reverse('apply_coupon'), {'coupon_code': 'WELCOME10'})
        cart_with_coupon = self.client.get(reverse('cart'))
        self.assertEqual(cart_with_coupon.status_code, 200)

        # Remove from cart
        self.client.get(reverse('remove_from_cart', args=[cart_item.id]))
        self.assertEqual(Cart.objects.filter(user=self.user).count(), 0)

    def test_checkout_and_order_creation(self):
        """Test placing an order through checkout creates Order and OrderItems"""
        self.client.login(username="testcustomer", password="SecurePassword123!")

        # Add item to cart
        self.client.post(reverse('add_to_cart', args=[self.product.id]), {'quantity': 1})
        initial_stock = self.product.stock

        # Submit checkout form
        checkout_data = {
            'full_name': 'Japhet Cheremo',
            'phone': '0719678760',
            'email': 'japhet@example.com',
            'county': 'Nairobi',
            'town': 'CBD',
            'street_address': 'Tom Mboya Street, Pioneer House',
            'shipping_method': 'standard',
            'payment_method': 'mpesa',
            'mpesa_phone': '0719678760',
            'customer_notes': 'Please call when arriving'
        }
        response = self.client.post(reverse('checkout'), checkout_data)
        self.assertEqual(response.status_code, 302)

        # Verify order in DB
        order = Order.objects.filter(user=self.user).first()
        self.assertIsNotNone(order)
        self.assertEqual(order.full_name, 'Japhet Cheremo')
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.payment_method, 'mpesa')

        # Verify stock deducted
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, initial_stock - 1)

        # Order confirmation page
        conf_response = self.client.get(reverse('order_confirmation', args=[order.order_number]))
        self.assertEqual(conf_response.status_code, 200)
        self.assertContains(conf_response, order.order_number)

    def test_wishlist_toggle(self):
        """Test toggling wishlist item"""
        self.client.login(username="testcustomer", password="SecurePassword123!")
        
        # Add
        res1 = self.client.get(reverse('toggle_wishlist', args=[self.product.id]), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res1.status_code, 200)
        self.assertTrue(Wishlist.objects.filter(user=self.user, product=self.product).exists())

        # Remove
        res2 = self.client.get(reverse('toggle_wishlist', args=[self.product.id]), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res2.status_code, 200)
        self.assertFalse(Wishlist.objects.filter(user=self.user, product=self.product).exists())

    def test_admin_dashboard_security_and_access(self):
        """Ensure standard customers cannot access admin dashboard, but admins can"""
        # Customer access denied
        self.client.login(username="testcustomer", password="SecurePassword123!")
        res_customer = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(res_customer.status_code, 302)

        # Admin access granted
        self.client.login(username="testadmin", password="AdminPassword123!")
        res_admin = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(res_admin.status_code, 200)
        self.assertContains(res_admin, "Merchant Center")
        self.assertContains(res_admin, "Total Paid Sales")
