"""Tests for Shopify integration utilities."""

import pytest

from src.shopify.storefront import format_product_card
from src.shopify.admin_api import format_order_status


class TestProductCardFormat:
    def test_basic_product_card(self):
        product = {
            "title": "Hand-Tied Weft - Dark Brown",
            "handle": "hand-tied-weft-dark-brown",
            "description": "Premium hand-tied weft extensions",
            "priceRange": {
                "minVariantPrice": {"amount": "89.99", "currencyCode": "USD"}
            },
            "availableForSale": True,
            "images": {"edges": [{"node": {"url": "https://cdn.shopify.com/test.jpg", "altText": "test"}}]},
        }
        card = format_product_card(product)
        assert "Hand-Tied Weft - Dark Brown" in card
        assert "$89.99" in card
        assert "In Stock" in card
        assert "haircompounds.com/products/hand-tied-weft-dark-brown" in card

    def test_out_of_stock(self):
        product = {
            "title": "Test Product",
            "handle": "test",
            "description": "",
            "priceRange": {"minVariantPrice": {"amount": "50.00", "currencyCode": "USD"}},
            "availableForSale": False,
            "images": {"edges": []},
        }
        card = format_product_card(product)
        assert "Out of Stock" in card

    def test_no_image(self):
        product = {
            "title": "Test",
            "handle": "test",
            "description": "",
            "priceRange": {"minVariantPrice": {"amount": "10.00", "currencyCode": "USD"}},
            "availableForSale": True,
            "images": {"edges": []},
        }
        card = format_product_card(product)
        assert "Image:" not in card


class TestOrderStatusFormat:
    def test_basic_order_format(self):
        order = {
            "name": "#1234",
            "displayFinancialStatus": "PAID",
            "displayFulfillmentStatus": "FULFILLED",
            "totalPriceSet": {"shopMoney": {"amount": "199.99", "currencyCode": "USD"}},
            "lineItems": {
                "edges": [
                    {"node": {"title": "Hand-Tied Weft", "quantity": 2}},
                ]
            },
            "fulfillments": [
                {
                    "trackingInfo": [
                        {"number": "1Z999AA10123456784", "url": "https://track.example.com", "company": "UPS"}
                    ],
                    "status": "SUCCESS",
                }
            ],
        }
        status = format_order_status(order)
        assert "#1234" in status
        assert "PAID" in status
        assert "FULFILLED" in status
        assert "$199.99" in status
        assert "Hand-Tied Weft" in status
        assert "UPS" in status
        assert "1Z999AA10123456784" in status
