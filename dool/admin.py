from django.contrib import admin
from .models import (
    Category, Brand, Product, ProductImage, Cart, Wishlist,
    CustomerProfile, Address, Coupon, Order, OrderItem,
    MpesaTransaction, Review, HeroBanner, SiteSetting
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'display_category',
        'brand',
        'price',
        'original_price',
        'stock',
        'featured',
        'is_bestseller',
        'is_flash_sale',
        'is_active',
        'created_at',
    )
    list_editable = ('price', 'stock', 'featured', 'is_bestseller', 'is_flash_sale', 'is_active')
    list_filter = (
        'category_ref',
        'brand',
        'featured',
        'is_bestseller',
        'is_flash_sale',
        'is_active',
    )
    search_fields = ('name', 'description', 'category', 'sku')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline]
    ordering = ('-created_at',)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon', 'parent', 'is_featured', 'order', 'product_count')
    list_editable = ('icon', 'is_featured', 'order')
    list_filter = ('is_featured', 'parent')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_featured', 'created_at')
    list_editable = ('is_featured',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'price', 'quantity', 'subtotal', 'color', 'size')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number',
        'full_name',
        'phone',
        'county',
        'shipping_method',
        'payment_method',
        'payment_status',
        'order_status',
        'total',
        'created_at',
    )
    list_editable = ('order_status', 'payment_status')
    list_filter = ('order_status', 'payment_status', 'payment_method', 'shipping_method', 'county')
    search_fields = ('order_number', 'full_name', 'phone', 'email', 'mpesa_receipt_number', 'tracking_number')
    inlines = [OrderItemInline]
    ordering = ('-created_at',)


@admin.register(MpesaTransaction)
class MpesaTransactionAdmin(admin.ModelAdmin):
    list_display = (
        'checkout_request_id',
        'order',
        'phone_number',
        'amount',
        'mpesa_receipt_number',
        'status',
        'result_code',
        'created_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = ('checkout_request_id', 'phone_number', 'mpesa_receipt_number', 'order__order_number')
    ordering = ('-created_at',)


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_type', 'discount_value', 'minimum_order_amount', 'is_active', 'used_count', 'usage_limit', 'valid_to')
    list_editable = ('is_active',)
    list_filter = ('discount_type', 'is_active')
    search_fields = ('code',)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'headline', 'is_verified_purchase', 'created_at')
    list_filter = ('rating', 'is_verified_purchase')
    search_fields = ('product__name', 'user__username', 'headline', 'comment')


@admin.register(HeroBanner)
class HeroBannerAdmin(admin.ModelAdmin):
    list_display = ('title', 'badge', 'button_text', 'link', 'is_active', 'order')
    list_editable = ('is_active', 'order')


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ('site_name', 'phone', 'email', 'mpesa_env', 'currency')


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'phone', 'town', 'county', 'is_default')
    list_filter = ('county', 'is_default')
    search_fields = ('full_name', 'phone', 'town', 'user__username')


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'quantity', 'added_at')
    search_fields = ('user__username', 'product__name')


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')
    search_fields = ('user__username', 'product__name')
