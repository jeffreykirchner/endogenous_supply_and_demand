from decimal import Decimal

from django.test import SimpleTestCase

from main.globals.validate_input import is_non_negative, is_non_negative_float


class ValidateInputTests(SimpleTestCase):
    def test_is_non_negative_rejects_booleans(self):
        self.assertFalse(is_non_negative(True))
        self.assertFalse(is_non_negative(False))
        self.assertTrue(is_non_negative(0))

    def test_is_non_negative_float_handles_large_values(self):
        self.assertTrue(is_non_negative_float(10**30))
        self.assertTrue(is_non_negative_float(Decimal("1.2300")))
        self.assertFalse(is_non_negative_float(Decimal("1.234")))

    def test_is_non_negative_float_rejects_invalid_decimal_places(self):
        self.assertFalse(is_non_negative_float(1.0, decimal_places=2.5))
        self.assertFalse(is_non_negative_float(1.0, decimal_places=-1))
