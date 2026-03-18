"""Tests for retrieval and RAG pipeline components."""

import pytest

from src.vectorstore.ingest import classify_content_type, get_category_from_url


class TestContentClassification:
    def test_faq_classification(self):
        url = "https://www.haircompounds.com/pages/frequently-asked-questions"
        assert classify_content_type(url) == "faq"

    def test_policy_classification(self):
        url = "https://www.haircompounds.com/pages/privacy-policy-of-hc"
        assert classify_content_type(url) == "policy"

    def test_guide_classification(self):
        url = "https://www.haircompounds.com/pages/hand-tied-weft-hair-extensions-complete-guide"
        assert classify_content_type(url) == "guide"

    def test_blog_classification(self):
        url = "https://www.haircompounds.com/blogs/maintenance/blow-dry-not-blow-fry"
        assert classify_content_type(url) == "blog"

    def test_custom_order_classification(self):
        url = "https://www.haircompounds.com/pages/private-label-hair-extensions"
        assert classify_content_type(url) == "custom_order"

    def test_reference_classification(self):
        url = "https://www.haircompounds.com/pages/hair-extension-color-chart"
        assert classify_content_type(url) == "reference"


class TestCategoryExtraction:
    def test_faq_category(self):
        assert get_category_from_url("https://haircompounds.com/pages/frequently-asked-questions") == "faq"

    def test_weft_category(self):
        assert get_category_from_url("https://haircompounds.com/pages/hand-tied-weft-hair-extensions-complete-guide") == "weft"

    def test_color_category(self):
        assert get_category_from_url("https://haircompounds.com/pages/hair-extension-color-chart") == "color"

    def test_custom_category(self):
        assert get_category_from_url("https://haircompounds.com/pages/bridal-hair-extensions") == "custom"
