from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from decimal import Decimal


# ==============================================================================
# CATEGORY & BRAND MODELS
# ==============================================================================

class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=150, unique=True, blank=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='subcategories'
    )
    icon = models.CharField(max_length=50, blank=True, default='📦', help_text="Emoji or icon class, e.g. 📱, 💻, 👕")
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    description = models.TextField(blank=True)
    is_featured = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name_plural = 'Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} → {self.name}"
        return self.name

    def product_count(self):
        return self.products.filter(is_active=True).count()


class Brand(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=150, unique=True, blank=True)
    logo = models.ImageField(upload_to='brands/', blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


# ==============================================================================
# PRODUCT MODELS
# ==============================================================================

class Product(models.Model):
    # Preserved existing fields
    name = models.CharField(max_length=200)
    image = models.ImageField(upload_to='products/')
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=1)
    category = models.CharField(max_length=100, blank=True)  # Preserved legacy field
    featured = models.BooleanField(default=False)            # Preserved legacy field
    created_at = models.DateTimeField(auto_now_add=True)

    # Upgraded fields
    slug = models.SlugField(max_length=250, blank=True)
    category_ref = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products'
    )
    brand = models.ForeignKey(
        Brand,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products'
    )
    original_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Original regular price before discount for strike-through"
    )
    sku = models.CharField(max_length=60, blank=True, unique=False)
    is_active = models.BooleanField(default=True)
    is_bestseller = models.BooleanField(default=False)
    is_flash_sale = models.BooleanField(default=False)
    flash_sale_end = models.DateTimeField(null=True, blank=True)
    specifications = models.TextField(
        blank=True,
        help_text="Key specifications, one per line in 'Key: Value' format"
    )
    available_colors = models.CharField(
        max_length=200,
        blank=True,
        help_text="Comma-separated colors, e.g. Black, White, Red, Blue"
    )
    available_sizes = models.CharField(
        max_length=200,
        blank=True,
        help_text="Comma-separated sizes, e.g. S, M, L, XL or 39, 40, 41"
    )
    views_count = models.PositiveIntegerField(default=0)
    rating_average = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal('5.00'))
    rating_count = models.PositiveIntegerField(default=0)
    warranty_info = models.CharField(max_length=150, blank=True, default="6 Months Warranty")
    return_policy = models.CharField(max_length=150, blank=True, default="7 Days Free Return")

    class Meta:
        ordering = ['-featured', '-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        
        # Sync legacy category field if category_ref exists
        if self.category_ref and not self.category:
            self.category = self.category_ref.name
        elif self.category and not self.category_ref:
            cat_match = Category.objects.filter(name__iexact=self.category.strip()).first()
            if cat_match:
                self.category_ref = cat_match

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def discount_percentage(self):
        if self.original_price and self.original_price > self.price:
            diff = self.original_price - self.price
            return int(round((diff / self.original_price) * 100))
        return 0

    @property
    def in_stock(self):
        return self.stock > 0

    @property
    def display_category(self):
        if self.category_ref:
            return self.category_ref.name
        return self.category or "General"

    def get_specs_list(self):
        specs = []
        if self.specifications:
            for line in self.specifications.splitlines():
                line = line.strip()
                if ':' in line:
                    k, v = line.split(':', 1)
                    specs.append({'key': k.strip(), 'value': v.strip()})
                elif line:
                    specs.append({'key': '', 'value': line})
        return specs

    def colors_list(self):
        if self.available_colors:
            return [c.strip() for c in self.available_colors.split(',') if c.strip()]
        return []

    def sizes_list(self):
        if self.available_sizes:
            return [s.strip() for s in self.available_sizes.split(',') if s.strip()]
        return []

    def update_rating(self):
        reviews = self.reviews.all()
        if reviews.exists():
            avg = sum(r.rating for r in reviews) / reviews.count()
            self.rating_average = round(Decimal(avg), 2)
            self.rating_count = reviews.count()
        else:
            self.rating_average = Decimal('5.00')
            self.rating_count = 0
        self.save(update_fields=['rating_average', 'rating_count'])


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/gallery/')
    alt_text = models.CharField(max_length=200, blank=True)
    is_feature = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.name} Image #{self.id}"


# ==============================================================================
# SHOPPING CART & WISHLIST
# ==============================================================================

class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cart_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    color = models.CharField(max_length=50, blank=True)
    size = models.CharField(max_length=50, blank=True)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product', 'color', 'size')

    def subtotal(self):
        return self.product.price * self.quantity

    def __str__(self):
        return f"{self.user.username} - {self.product.name} (x{self.quantity})"


class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.product.name}"


# ==============================================================================
# CUSTOMER PROFILE & ADDRESSES
# ==============================================================================

class CustomerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    county = models.CharField(max_length=100, blank=True, default="Nairobi")
    town = models.CharField(max_length=100, blank=True)
    delivery_address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"


@receiver(post_save, sender=User)
def create_or_update_customer_profile(sender, instance, created, **kwargs):
    if created:
        CustomerProfile.objects.create(user=instance)
    else:
        if hasattr(instance, 'profile'):
            instance.profile.save()


class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    county = models.CharField(max_length=100, default="Nairobi")
    town = models.CharField(max_length=100)
    street_address = models.TextField(help_text="Building, estate, house/door number or landmark")
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_default', '-created_at']

    def save(self, *args, **kwargs):
        if self.is_default:
            Address.objects.filter(user=self.user).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.full_name} - {self.town}, {self.county}"


# ==============================================================================
# COUPONS & DISCOUNTS
# ==============================================================================

class Coupon(models.Model):
    DISCOUNT_TYPES = (
        ('percentage', 'Percentage (%)'),
        ('fixed', 'Fixed Amount (KSh)'),
    )
    code = models.CharField(max_length=50, unique=True)
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPES, default='percentage')
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    minimum_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    valid_from = models.DateTimeField(default=timezone.now)
    valid_to = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    usage_limit = models.PositiveIntegerField(default=100)
    used_count = models.PositiveIntegerField(default=0)

    def is_valid(self, cart_total):
        now = timezone.now()
        if not self.is_active:
            return False, "This coupon is no longer active."
        if now < self.valid_from or now > self.valid_to:
            return False, "This coupon has expired."
        if self.used_count >= self.usage_limit:
            return False, "This coupon usage limit has been reached."
        if cart_total < self.minimum_order_amount:
            return False, f"Minimum order amount of KSh {self.minimum_order_amount} required for this coupon."
        return True, "Coupon is valid."

    def calculate_discount(self, cart_total):
        if self.discount_type == 'percentage':
            return (cart_total * (self.discount_value / Decimal('100.00'))).quantize(Decimal('0.01'))
        return min(self.discount_value, cart_total)

    def __str__(self):
        return f"{self.code} ({self.discount_value}{'%' if self.discount_type == 'percentage' else ' KSh'})"


# ==============================================================================
# ORDERS & ORDER ITEMS
# ==============================================================================

class Order(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('awaiting_payment', 'Awaiting Payment'),
        ('paid', 'Paid'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    )

    PAYMENT_METHODS = (
        ('mpesa', 'Safaricom M-Pesa'),
        ('card', 'Credit / Debit Card'),
        ('cod', 'Cash / Pay on Delivery'),
    )

    PAYMENT_STATUS = (
        ('unpaid', 'Unpaid'),
        ('pending', 'Pending Verification'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )

    SHIPPING_METHODS = (
        ('standard', 'Standard Delivery (2-3 Days)'),
        ('express', 'Express Nairobi Delivery (Same Day / 24h)'),
        ('pickup', 'Self Pickup (Nairobi CBD Station)'),
    )

    order_number = models.CharField(max_length=32, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    
    # Customer and Delivery Info
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    county = models.CharField(max_length=100, default="Nairobi")
    town = models.CharField(max_length=100)
    street_address = models.TextField()
    customer_notes = models.TextField(blank=True)

    # Shipping & Payment
    shipping_method = models.CharField(max_length=30, choices=SHIPPING_METHODS, default='standard')
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, null=True, blank=True)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='mpesa')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='unpaid')
    order_status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='pending')

    # M-Pesa / Gateway Tracking
    mpesa_checkout_request_id = models.CharField(max_length=100, blank=True)
    mpesa_receipt_number = models.CharField(max_length=50, blank=True)
    mpesa_phone = models.CharField(max_length=20, blank=True)

    tracking_number = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.order_number:
            import uuid
            self.order_number = f"CPS-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order #{self.order_number} - {self.full_name} (KSh {self.total})"

    def can_cancel(self):
        return self.order_status in ['pending', 'awaiting_payment']


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=200)
    product_image_url = models.CharField(max_length=300, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    color = models.CharField(max_length=50, blank=True)
    size = models.CharField(max_length=50, blank=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"


# ==============================================================================
# M-PESA TRANSACTIONS
# ==============================================================================

class MpesaTransaction(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='mpesa_transactions')
    merchant_request_id = models.CharField(max_length=100, blank=True)
    checkout_request_id = models.CharField(max_length=100, blank=True, db_index=True)
    phone_number = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    mpesa_receipt_number = models.CharField(max_length=50, blank=True)
    result_code = models.IntegerField(null=True, blank=True)
    result_desc = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=(
            ('PENDING', 'Pending'),
            ('SUCCESS', 'Success'),
            ('FAILED', 'Failed')
        ),
        default='PENDING'
    )
    raw_callback_payload = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"M-Pesa {self.checkout_request_id} ({self.status}) - KSh {self.amount}"


# ==============================================================================
# REVIEWS & RATINGS
# ==============================================================================

class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField(choices=[(i, f"{i} Stars") for i in range(1, 6)], default=5)
    headline = models.CharField(max_length=150, blank=True)
    comment = models.TextField()
    is_verified_purchase = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('product', 'user')

    def __str__(self):
        return f"{self.user.username}'s review of {self.product.name} ({self.rating}★)"


# ==============================================================================
# HERO BANNERS & PROMOTIONS
# ==============================================================================

class HeroBanner(models.Model):
    title = models.CharField(max_length=150)
    subtitle = models.CharField(max_length=250, blank=True)
    badge = models.CharField(max_length=50, blank=True, default="FLASH SALE")
    button_text = models.CharField(max_length=50, default="Shop Now")
    link = models.CharField(max_length=250, default="/shop/")
    image = models.ImageField(upload_to='banners/', blank=True, null=True)
    background_color = models.CharField(max_length=30, default="#d32f2f")
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', '-created_at']

    def __str__(self):
        return self.title


# ==============================================================================
# SITE SETTINGS
# ==============================================================================

class SiteSetting(models.Model):
    site_name = models.CharField(max_length=150, default="CHEREMO PROMISED SHOP")
    announcement_bar = models.CharField(
        max_length=300,
        default="🇰🇪 Free Delivery in Nairobi for orders over KSh 3,000 | 100% Genuine Products | Call/WhatsApp: 0719 678 760"
    )
    phone = models.CharField(max_length=30, default="0719 678 760")
    whatsapp_number = models.CharField(max_length=30, default="254719678760")
    email = models.CharField(max_length=100, default="support@cheremopromisedshop.co.ke")
    address = models.CharField(max_length=255, default="Nairobi CBD, Kenya")
    currency = models.CharField(max_length=10, default="KES")
    currency_symbol = models.CharField(max_length=10, default="KSh")

    # M-Pesa Settings
    mpesa_env = models.CharField(
        max_length=20,
        choices=(('sandbox', 'Sandbox'), ('production', 'Production')),
        default='sandbox'
    )
    mpesa_business_shortcode = models.CharField(max_length=30, blank=True, default="174379")
    mpesa_passkey = models.CharField(
        max_length=255,
        blank=True,
        default="bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919"
    )
    mpesa_consumer_key = models.CharField(max_length=255, blank=True)
    mpesa_consumer_secret = models.CharField(max_length=255, blank=True)
    mpesa_callback_url = models.CharField(
        max_length=255,
        blank=True,
        default="https://cheremopromisedshop.co.ke/mpesa/callback/"
    )

    class Meta:
        verbose_name = "Site Setting"
        verbose_name_plural = "Site Settings"

    def __str__(self):
        return self.site_name

    @classmethod
    def get_settings(cls):
        obj, _ = cls.objects.get_or_create(id=1)
        return obj
