from .models import Cart, Wishlist, Category, SiteSetting


def global_shop_context(request):
    """
    Provides global shop variables across all templates.
    """
    cart_count = 0
    wishlist_count = 0

    if request.user.is_authenticated:
        cart_count = Cart.objects.filter(user=request.user).count()
        wishlist_count = Wishlist.objects.filter(user=request.user).count()

    categories = Category.objects.filter(parent__isnull=True).order_by('order', 'name')
    featured_categories = Category.objects.filter(is_featured=True).order_by('order', 'name')[:12]

    settings = SiteSetting.get_settings()

    return {
        'cart_count': cart_count,
        'wishlist_count': wishlist_count,
        'nav_categories': categories,
        'featured_nav_categories': featured_categories,
        'site_settings': settings,
    }
