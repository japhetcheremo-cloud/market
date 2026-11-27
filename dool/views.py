import json
from decimal import Decimal
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count, Avg
from django.http import JsonResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .forms import (
    CustomSignupForm, UserProfileForm, AddressForm, CheckoutForm,
    ProductForm, CategoryForm, CouponForm, ReviewForm,
    HeroBannerForm, SiteSettingForm
)
from .models import (
    Product, ProductImage, Category, Brand, Cart, Wishlist,
    CustomerProfile, Address, Coupon, Order, OrderItem,
    MpesaTransaction, Review, HeroBanner, SiteSetting
)
from .mpesa import MpesaClient, format_kenyan_phone


def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


# ==============================================================================
# HOMEPAGE & BROWSING
# ==============================================================================

def welcome(request):
    """Welcome splash page for new visitors; redirects logged in users to home."""
    if request.user.is_authenticated:
        return redirect("home")
    return render(request, "welcome.html")


def home(request):
    """
    Main marketplace homepage comparable to Kilimall.
    Features: Hero slider, flash sales with countdown, category cards,
    featured products, bestsellers, trending, recently viewed, and brand showcase.
    """
    banners = HeroBanner.objects.filter(is_active=True).order_by('order')
    categories = Category.objects.filter(parent__isnull=True).order_by('order', 'name')
    featured_categories = Category.objects.filter(is_featured=True).order_by('order')[:8]

    # Flash sales
    flash_sales = Product.objects.filter(
        is_active=True,
        is_flash_sale=True,
        stock__gt=0
    ).select_related('category_ref', 'brand')[:8]

    # If no explicitly marked flash sales, pick items with highest discount
    if not flash_sales.exists():
        flash_sales = Product.objects.filter(
            is_active=True,
            original_price__isnull=False,
            stock__gt=0
        ).order_by('-created_at')[:8]

    featured_products = Product.objects.filter(
        is_active=True,
        featured=True,
        stock__gt=0
    ).select_related('category_ref', 'brand')[:12]

    # Fallback if none marked featured
    if not featured_products.exists():
        featured_products = Product.objects.filter(is_active=True).order_by('-created_at')[:12]

    bestsellers = Product.objects.filter(
        is_active=True,
        stock__gt=0
    ).order_by('-rating_count', '-created_at')[:8]

    new_arrivals = Product.objects.filter(
        is_active=True,
        stock__gt=0
    ).order_by('-created_at')[:8]

    brands = Brand.objects.filter(is_featured=True)[:10]

    # Recently viewed products from session
    recent_ids = request.session.get('recently_viewed', [])
    recently_viewed = []
    if recent_ids:
        recently_viewed = Product.objects.filter(id__in=recent_ids, is_active=True)[:6]

    context = {
        'banners': banners,
        'categories': categories,
        'featured_categories': featured_categories,
        'flash_sales': flash_sales,
        'featured_products': featured_products,
        'bestsellers': bestsellers,
        'new_arrivals': new_arrivals,
        'brands': brands,
        'recently_viewed': recently_viewed,
    }
    return render(request, "home.html", context)


def catalog(request):
    """
    Advanced product catalog with search, multi-category filter,
    price filter slider, brand filter, stock status, and sorting.
    """
    products = Product.objects.filter(is_active=True).select_related('category_ref', 'brand')

    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    brand_slug = request.GET.get('brand', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    sort = request.GET.get('sort', 'newest')
    in_stock_only = request.GET.get('in_stock', '')

    selected_category = None
    if category_slug:
        selected_category = Category.objects.filter(slug=category_slug).first()
        if selected_category:
            # Include child subcategories
            cat_ids = [selected_category.id] + list(selected_category.subcategories.values_list('id', flat=True))
            products = products.filter(Q(category_ref__id__in=cat_ids) | Q(category__iexact=selected_category.name))

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__icontains=query) |
            Q(brand__name__icontains=query) |
            Q(specifications__icontains=query)
        )

    if brand_slug:
        products = products.filter(brand__slug=brand_slug)

    if min_price:
        try:
            products = products.filter(price__gte=Decimal(min_price))
        except Exception:
            pass

    if max_price:
        try:
            products = products.filter(price__lte=Decimal(max_price))
        except Exception:
            pass

    if in_stock_only == '1':
        products = products.filter(stock__gt=0)

    # Sorting
    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    elif sort == 'bestseller':
        products = products.order_by('-rating_count', '-created_at')
    elif sort == 'rating':
        products = products.order_by('-rating_average')
    else:  # newest
        products = products.order_by('-created_at')

    paginator = Paginator(products, 16)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    all_categories = Category.objects.filter(parent__isnull=True).order_by('name')
    all_brands = Brand.objects.all().order_by('name')

    context = {
        'page_obj': page_obj,
        'products': page_obj.object_list,
        'total_count': paginator.count,
        'query': query,
        'category_slug': category_slug,
        'selected_category': selected_category,
        'brand_slug': brand_slug,
        'min_price': min_price,
        'max_price': max_price,
        'sort': sort,
        'in_stock_only': in_stock_only,
        'all_categories': all_categories,
        'all_brands': all_brands,
    }
    return render(request, "catalog.html", context)


def category_detail(request, slug):
    """Direct category landing page."""
    category = get_object_or_404(Category, slug=slug)
    cat_ids = [category.id] + list(category.subcategories.values_list('id', flat=True))
    products = Product.objects.filter(
        Q(category_ref__id__in=cat_ids) | Q(category__iexact=category.name),
        is_active=True
    ).order_by('-created_at')

    paginator = Paginator(products, 16)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'category': category,
        'page_obj': page_obj,
        'products': page_obj.object_list,
        'subcategories': category.subcategories.all(),
    }
    return render(request, "category_detail.html", context)


def product_detail(request, id, slug=None):
    """
    World-class Kilimall-style product detail view.
    Gallery images, specs, reviews, rating summary, related products,
    wishlist toggle, buyer protection, WhatsApp enquiry option.
    """
    product = get_object_or_404(Product, id=id, is_active=True)

    # Track view count
    product.views_count += 1
    product.save(update_fields=['views_count'])

    # Track in session for recently viewed
    recently_viewed = request.session.get('recently_viewed', [])
    if product.id in recently_viewed:
        recently_viewed.remove(product.id)
    recently_viewed.insert(0, product.id)
    request.session['recently_viewed'] = recently_viewed[:10]

    # Gallery
    gallery_images = product.images.all()

    # Related products
    related_products = Product.objects.filter(
        is_active=True
    ).exclude(id=product.id)
    if product.category_ref:
        related_products = related_products.filter(category_ref=product.category_ref)
    elif product.category:
        related_products = related_products.filter(category__iexact=product.category)
    related_products = related_products.order_by('-created_at')[:4]

    # Reviews
    reviews = product.reviews.select_related('user').all()
    user_has_reviewed = False
    if request.user.is_authenticated:
        user_has_reviewed = reviews.filter(user=request.user).exists()

    review_form = ReviewForm()

    # Wishlist check
    in_wishlist = False
    if request.user.is_authenticated:
        in_wishlist = Wishlist.objects.filter(user=request.user, product=product).exists()

    # WhatsApp message pre-fill
    settings = SiteSetting.get_settings()
    wa_message = f"Hello Cheremo Promised Shop, I am interested in: {product.name} (Price: KSh {product.price}). Is it available?"
    wa_link = f"https://wa.me/{settings.whatsapp_number}?text={quote(wa_message)}"

    context = {
        'product': product,
        'gallery_images': gallery_images,
        'related_products': related_products,
        'reviews': reviews,
        'review_form': review_form,
        'user_has_reviewed': user_has_reviewed,
        'in_wishlist': in_wishlist,
        'specs_list': product.get_specs_list(),
        'colors': product.colors_list(),
        'sizes': product.sizes_list(),
        'wa_link': wa_link,
    }
    return render(request, "product_detail.html", context)


def search_suggestions(request):
    """Live search suggestions endpoint for instant autocomplete dropdown."""
    q = request.GET.get('q', '').strip()
    if len(q) < 2:
        return JsonResponse({'results': []})

    products = Product.objects.filter(
        Q(name__icontains=q) | Q(category__icontains=q) | Q(brand__name__icontains=q),
        is_active=True
    )[:6]

    results = []
    for p in products:
        results.append({
            'id': p.id,
            'name': p.name,
            'price': str(p.price),
            'image_url': p.image.url if p.image else '',
            'category': p.display_category,
            'url': f"/product/{p.id}/"
        })

    return JsonResponse({'results': results})


def newsletter_subscribe(request):
    """Handle newsletter subscription with feedback."""
    if request.method == "POST":
        email = request.POST.get('email', '').strip()
        if email and '@' in email:
            messages.success(request, f"Thank you for subscribing! A welcome voucher has been noted for {email}.")
        else:
            messages.error(request, "Please enter a valid email address.")
    return redirect(request.META.get('HTTP_REFERER', 'home'))


# ==============================================================================
# SHOPPING CART & WISHLIST & COMPARE
# ==============================================================================

@login_required
def cart(request):
    """View shopping cart with full item breakdown, totals, shipping and coupons."""
    cart_items = Cart.objects.filter(user=request.user).select_related('product')
    subtotal = sum(item.subtotal() for item in cart_items)

    # Coupon handling from session
    coupon_code = request.session.get('applied_coupon')
    discount_amount = Decimal('0.00')
    coupon_obj = None

    if coupon_code and subtotal > 0:
        coupon_obj = Coupon.objects.filter(code__iexact=coupon_code, is_active=True).first()
        if coupon_obj:
            valid, _ = coupon_obj.is_valid(subtotal)
            if valid:
                discount_amount = coupon_obj.calculate_discount(subtotal)
            else:
                request.session.pop('applied_coupon', None)
                coupon_obj = None

    # Free delivery threshold
    free_delivery_threshold = Decimal('3000.00')
    standard_shipping = Decimal('250.00') if subtotal < free_delivery_threshold and subtotal > 0 else Decimal('0.00')
    total = max(Decimal('0.00'), subtotal - discount_amount + standard_shipping)

    context = {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'discount_amount': discount_amount,
        'shipping_cost': standard_shipping,
        'total': total,
        'coupon': coupon_obj,
        'free_delivery_threshold': free_delivery_threshold,
        'amount_to_free_shipping': max(Decimal('0.00'), free_delivery_threshold - subtotal),
    }
    return render(request, "cart.html", context)


@login_required
def add_to_cart(request, id):
    """Add product to cart with optional color and size parameters."""
    product = get_object_or_404(Product, id=id, is_active=True)

    if not product.in_stock:
        messages.error(request, f"Sorry, '{product.name}' is currently out of stock.")
        return redirect(request.META.get('HTTP_REFERER', 'home'))

    quantity = 1
    if request.method == "POST":
        try:
            quantity = max(1, int(request.POST.get('quantity', 1)))
        except ValueError:
            quantity = 1

    color = request.POST.get('color', '').strip()
    size = request.POST.get('size', '').strip()

    cart_item, created = Cart.objects.get_or_create(
        user=request.user,
        product=product,
        color=color,
        size=size,
        defaults={'quantity': quantity}
    )

    if not created:
        cart_item.quantity += quantity
        cart_item.save()

    messages.success(request, f"Added {quantity}x '{product.name}' to your cart.")
    
    # Check if 'buy_now' was clicked
    if request.POST.get('action') == 'buy_now':
        return redirect('checkout')

    return redirect(request.META.get('HTTP_REFERER', 'cart'))


@login_required
def remove_from_cart(request, id):
    """Remove item from cart."""
    item = get_object_or_404(Cart, id=id, user=request.user)
    product_name = item.product.name
    item.delete()
    messages.info(request, f"Removed '{product_name}' from your cart.")
    return redirect("cart")


@login_required
def increase_quantity(request, id):
    """Increase quantity of item in cart."""
    item = get_object_or_404(Cart, id=id, user=request.user)
    if item.quantity < item.product.stock:
        item.quantity += 1
        item.save()
    else:
        messages.warning(request, f"Maximum available stock for {item.product.name} is {item.product.stock}.")
    return redirect("cart")


@login_required
def decrease_quantity(request, id):
    """Decrease quantity of item in cart."""
    item = get_object_or_404(Cart, id=id, user=request.user)
    if item.quantity > 1:
        item.quantity -= 1
        item.save()
    else:
        item.delete()
        messages.info(request, f"Removed '{item.product.name}' from your cart.")
    return redirect("cart")


@login_required
def apply_coupon(request):
    """Apply discount coupon code."""
    if request.method == "POST":
        code = request.POST.get('coupon_code', '').strip()
        cart_items = Cart.objects.filter(user=request.user)
        subtotal = sum(item.subtotal() for item in cart_items)

        coupon = Coupon.objects.filter(code__iexact=code, is_active=True).first()
        if not coupon:
            messages.error(request, "Invalid or non-existent coupon code.")
        else:
            valid, msg = coupon.is_valid(subtotal)
            if valid:
                request.session['applied_coupon'] = coupon.code
                messages.success(request, f"Coupon '{coupon.code}' applied successfully!")
            else:
                messages.error(request, msg)

    return redirect("cart")


@login_required
def remove_coupon(request):
    """Remove active coupon."""
    if 'applied_coupon' in request.session:
        del request.session['applied_coupon']
        messages.info(request, "Coupon removed.")
    return redirect("cart")


@login_required
def toggle_wishlist(request, id):
    """Toggle product in user's wishlist."""
    product = get_object_or_404(Product, id=id)
    item = Wishlist.objects.filter(user=request.user, product=product).first()
    
    if item:
        item.delete()
        added = False
        msg = f"Removed '{product.name}' from your wishlist."
    else:
        Wishlist.objects.create(user=request.user, product=product)
        added = True
        msg = f"Added '{product.name}' to your wishlist."

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        count = Wishlist.objects.filter(user=request.user).count()
        return JsonResponse({'success': True, 'added': added, 'count': count, 'message': msg})

    messages.info(request, msg)
    return redirect(request.META.get('HTTP_REFERER', 'home'))


@login_required
def wishlist(request):
    """Display user's saved wishlist."""
    items = Wishlist.objects.filter(user=request.user).select_related('product')
    return render(request, "wishlist.html", {'wishlist_items': items})


def toggle_compare(request, id):
    """Add or remove product from comparison session list."""
    product = get_object_or_404(Product, id=id)
    compare_list = request.session.get('compare_list', [])

    if product.id in compare_list:
        compare_list.remove(product.id)
        msg = f"Removed '{product.name}' from product comparison."
    else:
        if len(compare_list) >= 4:
            messages.warning(request, "You can compare up to 4 products at a time.")
            return redirect(request.META.get('HTTP_REFERER', 'catalog'))
        compare_list.append(product.id)
        msg = f"Added '{product.name}' to product comparison."

    request.session['compare_list'] = compare_list
    messages.info(request, msg)
    return redirect(request.META.get('HTTP_REFERER', 'catalog'))


def compare_products(request):
    """Side-by-side product comparison view."""
    compare_ids = request.session.get('compare_list', [])
    products = Product.objects.filter(id__in=compare_ids, is_active=True)
    return render(request, "compare.html", {'products': products})


# ==============================================================================
# CHECKOUT & ORDER PLACEMENT & M-PESA
# ==============================================================================

@login_required
def checkout(request):
    """
    Professional multi-step checkout:
    1. Saved delivery addresses or new address.
    2. Shipping method selection.
    3. Payment method selection (M-Pesa STK Push, Card, Cash on Delivery).
    4. Order summary with subtotal, discounts, and real totals.
    """
    cart_items = Cart.objects.filter(user=request.user).select_related('product')
    if not cart_items.exists():
        messages.warning(request, "Your shopping cart is empty. Add some products before checking out!")
        return redirect("cart")

    subtotal = sum(item.subtotal() for item in cart_items)
    saved_addresses = Address.objects.filter(user=request.user)
    default_address = saved_addresses.filter(is_default=True).first() or saved_addresses.first()

    # Coupon
    coupon_code = request.session.get('applied_coupon')
    coupon_obj = None
    discount_amount = Decimal('0.00')
    if coupon_code:
        coupon_obj = Coupon.objects.filter(code__iexact=coupon_code, is_active=True).first()
        if coupon_obj:
            valid, _ = coupon_obj.is_valid(subtotal)
            if valid:
                discount_amount = coupon_obj.calculate_discount(subtotal)

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            # Shipping cost
            shipping_method = form.cleaned_data['shipping_method']
            if shipping_method == 'express':
                shipping_cost = Decimal('450.00')
            elif shipping_method == 'pickup':
                shipping_cost = Decimal('0.00')
            else: # standard
                shipping_cost = Decimal('0.00') if subtotal >= Decimal('3000.00') else Decimal('250.00')

            total = max(Decimal('0.00'), subtotal - discount_amount + shipping_cost)

            # Create Order
            order = Order.objects.create(
                user=request.user,
                full_name=form.cleaned_data['full_name'],
                email=form.cleaned_data['email'],
                phone=form.cleaned_data['phone'],
                county=form.cleaned_data['county'],
                town=form.cleaned_data['town'],
                street_address=form.cleaned_data['street_address'],
                shipping_method=shipping_method,
                shipping_cost=shipping_cost,
                coupon=coupon_obj,
                discount_amount=discount_amount,
                subtotal=subtotal,
                total=total,
                payment_method=form.cleaned_data['payment_method'],
                payment_status='unpaid',
                order_status='pending',
                customer_notes=form.cleaned_data['customer_notes']
            )

            # Create Order Items & deduct stock
            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    product_name=item.product.name,
                    product_image_url=item.product.image.url if item.product.image else '',
                    price=item.product.price,
                    quantity=item.quantity,
                    color=item.color,
                    size=item.size,
                    subtotal=item.subtotal()
                )
                # Deduct stock
                if item.product.stock >= item.quantity:
                    item.product.stock -= item.quantity
                    item.product.save(update_fields=['stock'])

            # Update coupon usage
            if coupon_obj:
                coupon_obj.used_count += 1
                coupon_obj.save(update_fields=['used_count'])
                del request.session['applied_coupon']

            # Clear cart
            cart_items.delete()

            # Save address if user has none
            if not saved_addresses.exists():
                Address.objects.create(
                    user=request.user,
                    full_name=form.cleaned_data['full_name'],
                    phone=form.cleaned_data['phone'],
                    county=form.cleaned_data['county'],
                    town=form.cleaned_data['town'],
                    street_address=form.cleaned_data['street_address'],
                    is_default=True
                )

            # Trigger STK push automatically if M-Pesa was chosen and phone provided
            if order.payment_method == 'mpesa':
                mpesa_phone = form.cleaned_data.get('mpesa_phone') or order.phone
                client = MpesaClient()
                result = client.trigger_stk_push(order, mpesa_phone)
                if not result.get('success'):
                    messages.warning(request, result.get('message'))

            return redirect('order_confirmation', order_number=order.order_number)
    else:
        initial = {
            'full_name': request.user.get_full_name() or request.user.username,
            'email': request.user.email,
        }
        if hasattr(request.user, 'profile'):
            initial['phone'] = request.user.profile.phone
            initial['county'] = request.user.profile.county or "Nairobi"
            initial['town'] = request.user.profile.town
            initial['street_address'] = request.user.profile.delivery_address

        if default_address:
            initial['full_name'] = default_address.full_name
            initial['phone'] = default_address.phone
            initial['county'] = default_address.county
            initial['town'] = default_address.town
            initial['street_address'] = default_address.street_address

        form = CheckoutForm(initial=initial)

    standard_shipping = Decimal('0.00') if subtotal >= Decimal('3000.00') else Decimal('250.00')
    total = max(Decimal('0.00'), subtotal - discount_amount + standard_shipping)

    context = {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'discount_amount': discount_amount,
        'shipping_cost': standard_shipping,
        'total': total,
        'coupon': coupon_obj,
        'saved_addresses': saved_addresses,
        'form': form,
    }
    return render(request, "checkout.html", context)


@login_required
def order_confirmation(request, order_number):
    """Order confirmation and post-checkout page with live M-Pesa prompt."""
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    settings = SiteSetting.get_settings()

    # WhatsApp backup support message
    wa_message = f"Hello Cheremo Promised Shop, I have placed Order #{order.order_number} for KSh {order.total}. Please confirm my delivery."
    wa_link = f"https://wa.me/{settings.whatsapp_number}?text={quote(wa_message)}"

    context = {
        'order': order,
        'items': order.items.all(),
        'settings': settings,
        'wa_link': wa_link,
    }
    return render(request, "order_confirmation.html", context)


@login_required
def initiate_mpesa_stk(request, order_number):
    """AJAX endpoint to initiate M-Pesa STK push for an order."""
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    phone = request.POST.get('phone', '').strip() or order.phone

    client = MpesaClient()
    result = client.trigger_stk_push(order, phone)
    return JsonResponse(result)


@login_required
def check_mpesa_payment_status(request, order_number):
    """
    AJAX endpoint for polling real M-Pesa transaction status.
    Does NOT fake payment. Reads actual transaction status from DB.
    """
    order = get_object_or_404(Order, order_number=order_number, user=request.user)

    tx = order.mpesa_transactions.order_by('-created_at').first()
    status = 'PENDING'
    receipt = ''

    if tx:
        status = tx.status
        receipt = tx.mpesa_receipt_number

    if order.payment_status == 'paid':
        status = 'SUCCESS'
        receipt = order.mpesa_receipt_number

    return JsonResponse({
        'status': status,
        'payment_status': order.payment_status,
        'order_status': order.order_status,
        'receipt_number': receipt,
        'message': f"Payment status: {order.get_payment_status_display()}"
    })


@csrf_exempt
def mpesa_callback(request):
    """
    Safaricom Daraja STK Push Callback Webhook.
    Receives JSON payload from Safaricom when customer enters MPESA PIN.
    """
    if request.method != "POST":
        return HttpResponse("Method not allowed", status=405)

    try:
        data = json.loads(request.body.decode('utf-8'))
        stk_callback = data.get('Body', {}).get('stkCallback', {})
        merchant_req_id = stk_callback.get('MerchantRequestID')
        checkout_req_id = stk_callback.get('CheckoutRequestID')
        result_code = stk_callback.get('ResultCode')
        result_desc = stk_callback.get('ResultDesc', '')

        tx = MpesaTransaction.objects.filter(checkout_request_id=checkout_req_id).first()
        if not tx:
            return JsonResponse({"ResultCode": 0, "ResultDesc": "Transaction not found"})

        tx.result_code = result_code
        tx.result_desc = result_desc
        tx.raw_callback_payload = json.dumps(data)

        if result_code == 0:
            # Payment success!
            tx.status = 'SUCCESS'
            meta_items = stk_callback.get('CallbackMetadata', {}).get('Item', [])
            for item in meta_items:
                name = item.get('Name')
                val = item.get('Value')
                if name == 'MpesaReceiptNumber':
                    tx.mpesa_receipt_number = str(val)

            tx.save()

            # Mark order as PAID
            order = tx.order
            order.payment_status = 'paid'
            order.order_status = 'paid'
            order.mpesa_receipt_number = tx.mpesa_receipt_number
            order.save(update_fields=['payment_status', 'order_status', 'mpesa_receipt_number'])
        else:
            tx.status = 'FAILED'
            tx.save()
            order = tx.order
            order.payment_status = 'failed'
            order.save(update_fields=['payment_status'])

        return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})

    except Exception as e:
        return JsonResponse({"ResultCode": 1, "ResultDesc": str(e)}, status=400)


# ==============================================================================
# CUSTOMER ACCOUNT & ORDERS
# ==============================================================================

def signup(request):
    """Customer registration view."""
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = CustomSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            messages.success(request, f"Welcome to Cheremo Promised Shop, {user.first_name or user.username}!")
            return redirect("home")
    else:
        form = CustomSignupForm()

    return render(request, "signup.html", {'form': form})


@login_required
def profile(request):
    """Customer profile view and update."""
    cust_profile, _ = CustomerProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = UserProfileForm(request.POST, request.FILES, instance=cust_profile)
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()

        if form.is_valid():
            form.save()
            request.user.first_name = first_name
            request.user.last_name = last_name
            if email:
                request.user.email = email
            request.user.save()
            messages.success(request, "Your profile has been updated successfully!")
            return redirect("profile")
    else:
        initial = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        }
        form = UserProfileForm(instance=cust_profile, initial=initial)

    orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
    addresses = Address.objects.filter(user=request.user)

    context = {
        'form': form,
        'profile': cust_profile,
        'recent_orders': orders,
        'addresses': addresses,
    }
    return render(request, "profile.html", context)


@login_required
def dashboard(request):
    """Customer account dashboard hub."""
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    total_orders = orders.count()
    wishlist_count = Wishlist.objects.filter(user=request.user).count()
    saved_addresses = Address.objects.filter(user=request.user).count()

    context = {
        'recent_orders': orders[:5],
        'total_orders': total_orders,
        'wishlist_count': wishlist_count,
        'saved_addresses': saved_addresses,
    }
    return render(request, "dashboard.html", context)


@login_required
def my_orders(request):
    """Customer order history."""
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, "my_orders.html", {'orders': orders})


@login_required
def order_detail(request, order_number):
    """Detailed view and receipt for a specific customer order."""
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, "order_detail.html", {'order': order, 'items': order.items.all()})


def track_order(request):
    """Public and customer order tracking page."""
    order = None
    searched = False
    order_num = request.GET.get('order_number', '').strip()
    phone = request.GET.get('phone', '').strip()

    if order_num:
        searched = True
        qs = Order.objects.filter(order_number__iexact=order_num)
        if phone:
            clean_phone = format_kenyan_phone(phone)
            qs = qs.filter(Q(phone__icontains=phone) | Q(mpesa_phone__icontains=clean_phone))
        order = qs.first()

    return render(request, "track_order.html", {
        'order': order,
        'searched': searched,
        'order_num': order_num,
        'phone': phone
    })


@login_required
def cancel_order(request, order_number):
    """Allow customer to cancel order if it is still pending."""
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    if order.can_cancel():
        order.order_status = 'cancelled'
        order.save(update_fields=['order_status'])
        # Restock items
        for item in order.items.all():
            if item.product:
                item.product.stock += item.quantity
                item.product.save(update_fields=['stock'])
        messages.success(request, f"Order #{order.order_number} has been cancelled.")
    else:
        messages.error(request, "This order cannot be cancelled as it is already being processed or shipped.")
    return redirect('order_detail', order_number=order.order_number)


@login_required
def add_review(request, product_id):
    """Submit a customer review for a product."""
    product = get_object_or_404(Product, id=product_id)
    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            review, created = Review.objects.get_or_create(
                product=product,
                user=request.user,
                defaults={
                    'rating': form.cleaned_data['rating'],
                    'headline': form.cleaned_data['headline'],
                    'comment': form.cleaned_data['comment']
                }
            )
            if not created:
                review.rating = form.cleaned_data['rating']
                review.headline = form.cleaned_data['headline']
                review.comment = form.cleaned_data['comment']
                review.save()

            # Check if verified purchase
            has_bought = OrderItem.objects.filter(
                order__user=request.user,
                product=product,
                order__payment_status='paid'
            ).exists()
            review.is_verified_purchase = has_bought
            review.save()

            product.update_rating()
            messages.success(request, "Thank you! Your product review has been submitted.")
    return redirect("product_detail", id=product.id)


# ==============================================================================
# COMPREHENSIVE ADMIN DASHBOARD & MANAGEMENT
# ==============================================================================

@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_dashboard(request):
    """
    High-end Merchant Admin Center.
    Key metrics, sales charts, low stock alerts, recent orders.
    """
    total_sales = Order.objects.filter(payment_status='paid').aggregate(Sum('total'))['total__sum'] or Decimal('0.00')
    total_orders = Order.objects.count()
    total_customers = User.objects.filter(is_staff=False).count()
    total_products = Product.objects.count()

    # Low stock items (< 5)
    low_stock_products = Product.objects.filter(stock__lt=5, is_active=True).order_by('stock')[:8]

    # Recent orders
    recent_orders = Order.objects.all().order_by('-created_at')[:10]

    # Order status counts
    pending_orders = Order.objects.filter(order_status='pending').count()
    processing_orders = Order.objects.filter(order_status='processing').count()
    delivered_orders = Order.objects.filter(order_status='delivered').count()

    context = {
        'total_sales': total_sales,
        'total_orders': total_orders,
        'total_customers': total_customers,
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'recent_orders': recent_orders,
        'pending_orders': pending_orders,
        'processing_orders': processing_orders,
        'delivered_orders': delivered_orders,
    }
    return render(request, "admin/admin_dashboard.html", context)


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_products(request):
    """Admin product management view."""
    products = Product.objects.all().select_related('category_ref', 'brand').order_by('-created_at')
    q = request.GET.get('q', '').strip()
    if q:
        products = products.filter(Q(name__icontains=q) | Q(category__icontains=q))

    paginator = Paginator(products, 20)
    page = paginator.get_page(request.GET.get('page'))

    return render(request, "admin/products.html", {'products': page, 'q': q})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_product_add(request):
    """Admin add new product."""
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            # Handle additional gallery images
            gallery_files = request.FILES.getlist('gallery_images')
            for f in gallery_files:
                ProductImage.objects.create(product=product, image=f)
            messages.success(request, f"Product '{product.name}' created successfully!")
            return redirect('admin_products')
    else:
        form = ProductForm()
    return render(request, "admin/product_form.html", {'form': form, 'title': 'Add New Product'})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_product_edit(request, id):
    """Admin edit product."""
    product = get_object_or_404(Product, id=id)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            gallery_files = request.FILES.getlist('gallery_images')
            for f in gallery_files:
                ProductImage.objects.create(product=product, image=f)
            messages.success(request, f"Product '{product.name}' updated successfully!")
            return redirect('admin_products')
    else:
        form = ProductForm(instance=product)
    return render(request, "admin/product_form.html", {'form': form, 'product': product, 'title': f'Edit {product.name}'})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_product_delete(request, id):
    """Admin delete product."""
    product = get_object_or_404(Product, id=id)
    name = product.name
    product.delete()
    messages.success(request, f"Product '{name}' deleted.")
    return redirect('admin_products')


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_categories(request):
    """Admin category list and management."""
    categories = Category.objects.all().order_by('order', 'name')
    return render(request, "admin/categories.html", {'categories': categories})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_category_add(request):
    """Admin add category."""
    if request.method == "POST":
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f"Category '{cat.name}' created!")
            return redirect('admin_categories')
    else:
        form = CategoryForm()
    return render(request, "admin/category_form.html", {'form': form, 'title': 'Add New Category'})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_category_edit(request, id):
    """Admin edit category."""
    cat = get_object_or_404(Category, id=id)
    if request.method == "POST":
        form = CategoryForm(request.POST, request.FILES, instance=cat)
        if form.is_valid():
            form.save()
            messages.success(request, f"Category '{cat.name}' updated!")
            return redirect('admin_categories')
    else:
        form = CategoryForm(instance=cat)
    return render(request, "admin/category_form.html", {'form': form, 'category': cat, 'title': f'Edit Category: {cat.name}'})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_category_delete(request, id):
    """Admin delete category."""
    cat = get_object_or_404(Category, id=id)
    name = cat.name
    cat.delete()
    messages.success(request, f"Category '{name}' deleted.")
    return redirect('admin_categories')


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_orders(request):
    """Admin order management with status filtering."""
    orders = Order.objects.all().order_by('-created_at')
    status_filter = request.GET.get('status', '').strip()
    q = request.GET.get('q', '').strip()

    if status_filter:
        orders = orders.filter(order_status=status_filter)
    if q:
        orders = orders.filter(
            Q(order_number__icontains=q) |
            Q(full_name__icontains=q) |
            Q(phone__icontains=q)
        )

    paginator = Paginator(orders, 20)
    page = paginator.get_page(request.GET.get('page'))

    return render(request, "admin/orders.html", {
        'orders': page,
        'status_filter': status_filter,
        'q': q,
        'status_choices': Order.STATUS_CHOICES,
    })


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_order_detail(request, order_number):
    """Admin order details, status update and tracking number assignment."""
    order = get_object_or_404(Order, order_number=order_number)

    if request.method == "POST":
        new_status = request.POST.get('order_status')
        new_payment_status = request.POST.get('payment_status')
        tracking_number = request.POST.get('tracking_number', '').strip()

        if new_status:
            order.order_status = new_status
        if new_payment_status:
            order.payment_status = new_payment_status
        if tracking_number:
            order.tracking_number = tracking_number

        order.save()
        messages.success(request, f"Order #{order.order_number} updated successfully!")
        return redirect('admin_order_detail', order_number=order.order_number)

    return render(request, "admin/order_detail.html", {
        'order': order,
        'items': order.items.all(),
        'status_choices': Order.STATUS_CHOICES,
        'payment_status_choices': Order.PAYMENT_STATUS,
    })


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_customers(request):
    """Admin view of all registered customers and their order history."""
    customers = User.objects.filter(is_staff=False).annotate(
        order_count=Count('orders'),
        total_spent=Sum('orders__total')
    ).order_by('-date_joined')
    return render(request, "admin/customers.html", {'customers': customers})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_coupons(request):
    """Admin view and creation of coupon codes."""
    coupons = Coupon.objects.all().order_by('-valid_to')
    return render(request, "admin/coupons.html", {'coupons': coupons})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_coupon_add(request):
    """Add coupon."""
    if request.method == "POST":
        form = CouponForm(request.POST)
        if form.is_valid():
            coupon = form.save()
            messages.success(request, f"Coupon '{coupon.code}' created!")
            return redirect('admin_coupons')
    else:
        form = CouponForm()
    return render(request, "admin/coupon_form.html", {'form': form, 'title': 'Create Discount Coupon'})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_banners(request):
    """Admin hero banner management."""
    banners = HeroBanner.objects.all().order_by('order')
    return render(request, "admin/banners.html", {'banners': banners})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_banner_add(request):
    """Add homepage hero banner."""
    if request.method == "POST":
        form = HeroBannerForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Homepage banner added!")
            return redirect('admin_banners')
    else:
        form = HeroBannerForm()
    return render(request, "admin/banner_form.html", {'form': form, 'title': 'Add Hero Banner'})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_settings(request):
    """Site settings, contact information and Safaricom M-Pesa configuration."""
    settings = SiteSetting.get_settings()
    if request.method == "POST":
        form = SiteSettingForm(request.POST, instance=settings)
        if form.is_valid():
            form.save()
            messages.success(request, "Site and M-Pesa settings saved successfully!")
            return redirect('admin_settings')
    else:
        form = SiteSettingForm(instance=settings)
    return render(request, "admin/settings.html", {'form': form, 'settings': settings})


@login_required
@user_passes_test(is_admin, login_url='/login/')
def admin_inventory(request):
    """Inventory overview and quick stock restock."""
    products = Product.objects.all().order_by('stock', 'name')
    if request.method == "POST":
        prod_id = request.POST.get('product_id')
        new_stock = request.POST.get('stock')
        if prod_id and new_stock is not None:
            prod = get_object_or_404(Product, id=prod_id)
            prod.stock = int(new_stock)
            prod.save(update_fields=['stock'])
            messages.success(request, f"Stock updated for {prod.name} to {prod.stock}.")
            return redirect('admin_inventory')

    return render(request, "admin/inventory.html", {'products': products})


# ==============================================================================
# STATIC & INFORMATIONAL PAGES
# ==============================================================================

def about_us(request):
    return render(request, "pages/about.html")


def contact_us(request):
    if request.method == "POST":
        messages.success(request, "Thank you for contacting Cheremo Promised Shop! Our customer support team will get in touch with you shortly.")
        return redirect("contact_us")
    return render(request, "pages/contact.html")


def faq(request):
    return render(request, "pages/faq.html")


def terms(request):
    return render(request, "pages/terms.html")


def privacy(request):
    return render(request, "pages/privacy.html")


def return_policy(request):
    return render(request, "pages/returns.html")
