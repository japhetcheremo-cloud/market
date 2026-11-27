from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Welcome & Shop Front
    path("", views.welcome, name="welcome"),
    path("shop/", views.home, name="home"),
    path("catalog/", views.catalog, name="catalog"),
    path("category/<slug:slug>/", views.category_detail, name="category_detail"),
    path("product/<int:id>/", views.product_detail, name="product_detail"),
    path("product/<int:id>/<slug:slug>/", views.product_detail, name="product_detail_slug"),
    path("product/<int:product_id>/review/", views.add_review, name="add_review"),
    path("buy/<int:id>/", views.product_detail, name="buy_product"), # Backwards compatibility

    # API & Search
    path("api/search-suggestions/", views.search_suggestions, name="search_suggestions"),
    path("newsletter/subscribe/", views.newsletter_subscribe, name="newsletter_subscribe"),

    # Shopping Cart
    path("cart/", views.cart, name="cart"),
    path("cart/add/<int:id>/", views.add_to_cart, name="add_to_cart"),
    path("cart/remove/<int:id>/", views.remove_from_cart, name="remove_from_cart"),
    path("cart/increase/<int:id>/", views.increase_quantity, name="increase_quantity"),
    path("cart/decrease/<int:id>/", views.decrease_quantity, name="decrease_quantity"),
    path("cart/coupon/apply/", views.apply_coupon, name="apply_coupon"),
    path("cart/coupon/remove/", views.remove_coupon, name="remove_coupon"),

    # Wishlist & Comparison
    path("wishlist/", views.wishlist, name="wishlist"),
    path("wishlist/toggle/<int:id>/", views.toggle_wishlist, name="toggle_wishlist"),
    path("compare/", views.compare_products, name="compare_products"),
    path("compare/toggle/<int:id>/", views.toggle_compare, name="toggle_compare"),

    # Checkout, Orders & M-Pesa
    path("checkout/", views.checkout, name="checkout"),
    path("order/confirmation/<str:order_number>/", views.order_confirmation, name="order_confirmation"),
    path("mpesa/stk/<str:order_number>/", views.initiate_mpesa_stk, name="initiate_mpesa_stk"),
    path("mpesa/status/<str:order_number>/", views.check_mpesa_payment_status, name="check_mpesa_payment_status"),
    path("mpesa/callback/", views.mpesa_callback, name="mpesa_callback"),
    path("track-order/", views.track_order, name="track_order"),

    # Customer Account
    path("signup/", views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(template_name="login.html", next_page="/shop/"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="/shop/"), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("orders/", views.my_orders, name="my_orders"),
    path("orders/<str:order_number>/", views.order_detail, name="order_detail"),
    path("orders/<str:order_number>/cancel/", views.cancel_order, name="cancel_order"),

    # Comprehensive Admin Dashboard
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-dashboard/products/", views.admin_products, name="admin_products"),
    path("admin-dashboard/products/add/", views.admin_product_add, name="admin_product_add"),
    path("admin-dashboard/products/<int:id>/edit/", views.admin_product_edit, name="admin_product_edit"),
    path("admin-dashboard/products/<int:id>/delete/", views.admin_product_delete, name="admin_product_delete"),
    path("admin-dashboard/categories/", views.admin_categories, name="admin_categories"),
    path("admin-dashboard/categories/add/", views.admin_category_add, name="admin_category_add"),
    path("admin-dashboard/categories/<int:id>/edit/", views.admin_category_edit, name="admin_category_edit"),
    path("admin-dashboard/categories/<int:id>/delete/", views.admin_category_delete, name="admin_category_delete"),
    path("admin-dashboard/orders/", views.admin_orders, name="admin_orders"),
    path("admin-dashboard/orders/<str:order_number>/", views.admin_order_detail, name="admin_order_detail"),
    path("admin-dashboard/customers/", views.admin_customers, name="admin_customers"),
    path("admin-dashboard/coupons/", views.admin_coupons, name="admin_coupons"),
    path("admin-dashboard/coupons/add/", views.admin_coupon_add, name="admin_coupon_add"),
    path("admin-dashboard/banners/", views.admin_banners, name="admin_banners"),
    path("admin-dashboard/banners/add/", views.admin_banner_add, name="admin_banner_add"),
    path("admin-dashboard/settings/", views.admin_settings, name="admin_settings"),
    path("admin-dashboard/inventory/", views.admin_inventory, name="admin_inventory"),

    # Information & Support Pages
    path("about/", views.about_us, name="about"),
    path("contact/", views.contact_us, name="contact"),
    path("faq/", views.faq, name="faq"),
    path("terms/", views.terms, name="terms"),
    path("privacy/", views.privacy, name="privacy"),
    path("returns/", views.return_policy, name="returns"),
]
