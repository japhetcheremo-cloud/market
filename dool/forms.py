from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import (
    CustomerProfile, Address, Product, Category,
    Coupon, Review, HeroBanner, SiteSetting, Order
)


class CustomSignupForm(UserCreationForm):
    full_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'Full Name', 'class': 'form-input'})
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'placeholder': 'Email Address', 'class': 'form-input'})
    )
    phone = forms.CharField(
        max_length=20,
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. 0712 345 678', 'class': 'form-input'})
    )

    class Meta:
        model = User
        fields = ['username', 'full_name', 'email', 'phone', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        parts = self.cleaned_data['full_name'].split(' ', 1)
        user.first_name = parts[0]
        if len(parts) > 1:
            user.last_name = parts[1]
        if commit:
            user.save()
            profile, _ = CustomerProfile.objects.get_or_create(user=user)
            profile.phone = self.cleaned_data['phone']
            profile.save()
        return user


class UserProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=False, widget=forms.TextInput(attrs={'class': 'form-input'}))
    last_name = forms.CharField(max_length=50, required=False, widget=forms.TextInput(attrs={'class': 'form-input'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-input'}))

    class Meta:
        model = CustomerProfile
        fields = ['phone', 'county', 'town', 'delivery_address', 'avatar']
        widgets = {
            'phone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '07XXXXXXXX'}),
            'county': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Nairobi'}),
            'town': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Westlands / CBD / etc.'}),
            'delivery_address': forms.Textarea(attrs={'class': 'form-input', 'rows': 3, 'placeholder': 'Building, Estate, Street address...'}),
        }


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = ['full_name', 'phone', 'county', 'town', 'street_address', 'is_default']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Recipient Full Name'}),
            'phone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '07XXXXXXXX'}),
            'county': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Nairobi, Kiambu, Mombasa'}),
            'town': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. CBD, Kilimani, Roysambu'}),
            'street_address': forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Apartment, Floor, House number, Landmark'}),
            'is_default': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }


class CheckoutForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Enter full name'})
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'name@example.com'})
    )
    phone = forms.CharField(
        max_length=20,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': '07XXXXXXXX or 01XXXXXXXX'})
    )
    county = forms.CharField(
        max_length=100,
        required=True,
        initial="Nairobi",
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Nairobi, Kiambu, Nakuru'})
    )
    town = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. CBD, Westlands, Thika'})
    )
    street_address = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Building, House/Office Number, Landmark'})
    )
    shipping_method = forms.ChoiceField(
        choices=Order.SHIPPING_METHODS,
        initial='standard',
        widget=forms.RadioSelect(attrs={'class': 'shipping-radio'})
    )
    payment_method = forms.ChoiceField(
        choices=Order.PAYMENT_METHODS,
        initial='mpesa',
        widget=forms.RadioSelect(attrs={'class': 'payment-radio'})
    )
    mpesa_phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Safaricom M-Pesa number (07XX...)'})
    )
    coupon_code = forms.CharField(
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Coupon code (optional)'})
    )
    customer_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Special delivery notes (optional)'})
    )


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'name', 'category_ref', 'brand', 'price', 'original_price', 'stock',
            'image', 'description', 'specifications', 'available_colors', 'available_sizes',
            'warranty_info', 'return_policy', 'featured', 'is_bestseller', 'is_flash_sale', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'category_ref': forms.Select(attrs={'class': 'form-select'}),
            'brand': forms.Select(attrs={'class': 'form-select'}),
            'price': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'original_price': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'stock': forms.NumberInput(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 4}),
            'specifications': forms.Textarea(attrs={'class': 'form-input', 'rows': 4, 'placeholder': 'Key: Value\nKey: Value'}),
            'available_colors': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Black, White, Red'}),
            'available_sizes': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'S, M, L or 40, 41, 42'}),
            'warranty_info': forms.TextInput(attrs={'class': 'form-input'}),
            'return_policy': forms.TextInput(attrs={'class': 'form-input'}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'parent', 'icon', 'image', 'description', 'is_featured', 'order']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'parent': forms.Select(attrs={'class': 'form-select'}),
            'icon': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. 📱, 💻'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
            'order': forms.NumberInput(attrs={'class': 'form-input'}),
        }


class CouponForm(forms.ModelForm):
    class Meta:
        model = Coupon
        fields = ['code', 'discount_type', 'discount_value', 'minimum_order_amount', 'valid_from', 'valid_to', 'is_active', 'usage_limit']
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-input'}),
            'discount_type': forms.Select(attrs={'class': 'form-select'}),
            'discount_value': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'minimum_order_amount': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'valid_from': forms.DateTimeInput(attrs={'class': 'form-input', 'type': 'datetime-local'}),
            'valid_to': forms.DateTimeInput(attrs={'class': 'form-input', 'type': 'datetime-local'}),
            'usage_limit': forms.NumberInput(attrs={'class': 'form-input'}),
        }


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'headline', 'comment']
        widgets = {
            'rating': forms.Select(attrs={'class': 'form-select'}),
            'headline': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Summarize your review'}),
            'comment': forms.Textarea(attrs={'class': 'form-input', 'rows': 3, 'placeholder': 'What did you like or dislike about this product?'}),
        }


class HeroBannerForm(forms.ModelForm):
    class Meta:
        model = HeroBanner
        fields = ['title', 'subtitle', 'badge', 'button_text', 'link', 'image', 'background_color', 'is_active', 'order']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-input'}),
            'subtitle': forms.TextInput(attrs={'class': 'form-input'}),
            'badge': forms.TextInput(attrs={'class': 'form-input'}),
            'button_text': forms.TextInput(attrs={'class': 'form-input'}),
            'link': forms.TextInput(attrs={'class': 'form-input'}),
            'background_color': forms.TextInput(attrs={'class': 'form-input', 'type': 'color'}),
            'order': forms.NumberInput(attrs={'class': 'form-input'}),
        }


class SiteSettingForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        fields = [
            'site_name', 'announcement_bar', 'phone', 'whatsapp_number', 'email', 'address',
            'mpesa_env', 'mpesa_business_shortcode', 'mpesa_passkey',
            'mpesa_consumer_key', 'mpesa_consumer_secret', 'mpesa_callback_url'
        ]
        widgets = {
            'site_name': forms.TextInput(attrs={'class': 'form-input'}),
            'announcement_bar': forms.TextInput(attrs={'class': 'form-input'}),
            'phone': forms.TextInput(attrs={'class': 'form-input'}),
            'whatsapp_number': forms.TextInput(attrs={'class': 'form-input'}),
            'email': forms.EmailInput(attrs={'class': 'form-input'}),
            'address': forms.TextInput(attrs={'class': 'form-input'}),
            'mpesa_env': forms.Select(attrs={'class': 'form-select'}),
            'mpesa_business_shortcode': forms.TextInput(attrs={'class': 'form-input'}),
            'mpesa_passkey': forms.TextInput(attrs={'class': 'form-input'}),
            'mpesa_consumer_key': forms.TextInput(attrs={'class': 'form-input'}),
            'mpesa_consumer_secret': forms.PasswordInput(render_value=True, attrs={'class': 'form-input'}),
            'mpesa_callback_url': forms.TextInput(attrs={'class': 'form-input'}),
        }
