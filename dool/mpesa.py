import base64
import requests
from datetime import datetime
from decimal import Decimal
import logging
from django.utils import timezone
from .models import SiteSetting, MpesaTransaction, Order

logger = logging.getLogger(__name__)


def format_kenyan_phone(phone_str):
    """
    Format any Kenyan phone number to 254XXXXXXXXX standard.
    Handles:
    - 07XXXXXXXX -> 2547XXXXXXXX
    - 01XXXXXXXX -> 2541XXXXXXXX
    - +254...    -> 254...
    - 254...     -> 254...
    - 7XXXXXXXX  -> 2547XXXXXXXX
    """
    if not phone_str:
        return ""
    clean = "".join(filter(str.isdigit, str(phone_str)))
    if clean.startswith("0") and len(clean) == 10:
        return "254" + clean[1:]
    if clean.startswith("254") and len(clean) == 12:
        return clean
    if len(clean) == 9 and (clean.startswith("7") or clean.startswith("1")):
        return "254" + clean
    return clean


class MpesaClient:
    """
    Safaricom Daraja API Client for STK Push & Payment Query
    """

    def __init__(self):
        settings = SiteSetting.get_settings()
        self.env = settings.mpesa_env
        self.shortcode = settings.mpesa_business_shortcode or "174379"
        self.passkey = settings.mpesa_passkey or "bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919"
        self.consumer_key = settings.mpesa_consumer_key
        self.consumer_secret = settings.mpesa_consumer_secret
        self.callback_url = settings.mpesa_callback_url

        if self.env == "production":
            self.base_url = "https://api.safaricom.co.ke"
        else:
            self.base_url = "https://sandbox.safaricom.co.ke"

    def get_access_token(self):
        """Fetch OAuth Bearer token from Safaricom Daraja API"""
        if not self.consumer_key or not self.consumer_secret:
            logger.warning("M-Pesa Consumer Key or Consumer Secret not configured.")
            return None, "M-Pesa API credentials (Consumer Key / Secret) are not yet configured."

        url = f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials"
        try:
            response = requests.get(
                url,
                auth=(self.consumer_key.strip(), self.consumer_secret.strip()),
                timeout=15
            )
            data = response.json()
            if response.status_code == 200 and "access_token" in data:
                return data["access_token"], None
            error_msg = data.get("errorMessage", f"HTTP {response.status_code}: {response.text}")
            return None, error_msg
        except Exception as e:
            logger.exception("Error getting Daraja access token")
            return None, str(e)

    def trigger_stk_push(self, order: Order, phone_number: str):
        """
        Initiate an STK Push to the customer's phone.
        """
        formatted_phone = format_kenyan_phone(phone_number)
        if not formatted_phone or len(formatted_phone) != 12:
            return {
                "success": False,
                "message": "Invalid Kenyan phone number. Use format 07XXXXXXXX or 01XXXXXXXX."
            }

        amount = int(round(order.total))
        if amount <= 0:
            return {
                "success": False,
                "message": "Order amount must be greater than zero."
            }

        token, err = self.get_access_token()
        if not token:
            return {
                "success": False,
                "message": f"M-Pesa Gateway Notice: {err}. Please enter Daraja credentials in Admin Settings.",
                "credentials_needed": True
            }

        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        password_str = f"{self.shortcode}{self.passkey}{timestamp}"
        password = base64.b64encode(password_str.encode()).decode("utf-8")

        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": amount,
            "PartyA": formatted_phone,
            "PartyB": self.shortcode,
            "PhoneNumber": formatted_phone,
            "CallBackURL": self.callback_url,
            "AccountReference": order.order_number[:12],
            "TransactionDesc": f"Payment for Order {order.order_number}",
        }

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

        url = f"{self.base_url}/mpesa/stkpush/v1/processrequest"

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=20)
            data = response.json()

            if response.status_code == 200 and data.get("ResponseCode") == "0":
                merchant_req_id = data.get("MerchantRequestID", "")
                checkout_req_id = data.get("CheckoutRequestID", "")

                # Record transaction
                MpesaTransaction.objects.create(
                    order=order,
                    merchant_request_id=merchant_req_id,
                    checkout_request_id=checkout_req_id,
                    phone_number=formatted_phone,
                    amount=Decimal(amount),
                    status="PENDING"
                )

                # Update order tracking
                order.mpesa_checkout_request_id = checkout_req_id
                order.mpesa_phone = formatted_phone
                order.payment_status = "pending"
                order.order_status = "awaiting_payment"
                order.save(update_fields=[
                    'mpesa_checkout_request_id', 'mpesa_phone',
                    'payment_status', 'order_status'
                ])

                return {
                    "success": True,
                    "checkout_request_id": checkout_req_id,
                    "customer_message": data.get("CustomerMessage", "STK push initiated. Please check your phone."),
                }
            else:
                msg = data.get("errorMessage") or data.get("CustomerMessage") or data.get("ResponseDescription") or "STK push failed"
                return {
                    "success": False,
                    "message": f"Safaricom M-Pesa error: {msg}"
                }

        except Exception as e:
            logger.exception("STK Push request exception")
            return {
                "success": False,
                "message": f"Connection error contacting Safaricom gateway: {str(e)}"
            }

    def query_stk_status(self, checkout_request_id: str):
        """
        Query Safaricom for the status of an initiated STK push.
        """
        token, err = self.get_access_token()
        if not token:
            return {"success": False, "message": err}

        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        password_str = f"{self.shortcode}{self.passkey}{timestamp}"
        password = base64.b64encode(password_str.encode()).decode("utf-8")

        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "CheckoutRequestID": checkout_request_id,
        }

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

        url = f"{self.base_url}/mpesa/stkpushquery/v1/query"

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=15)
            data = response.json()
            return {"success": True, "data": data}
        except Exception as e:
            return {"success": False, "message": str(e)}
