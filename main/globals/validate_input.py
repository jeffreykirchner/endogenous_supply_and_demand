from decimal import Decimal, InvalidOperation

#check non-negative integer, zero is included
def is_non_negative(num):
    return isinstance(num, int) and not isinstance(num, bool) and num >= 0

#check if non-negative float with at most # of decimal places, zero is included
def is_non_negative_float(num, decimal_places=2):
    if (
        not isinstance(decimal_places, int)
        or isinstance(decimal_places, bool)
        or decimal_places < 0
    ):
        return False

    if num is None:
        return False

    try:
        value = Decimal(str(num))
    except (InvalidOperation, TypeError, ValueError):
        return False

    if not value.is_finite() or value < 0:
        return False

    decimal_value = value.as_tuple()
    if decimal_value.exponent >= -decimal_places:
        return True

    excess_places = -decimal_places - decimal_value.exponent
    return all(digit == 0 for digit in decimal_value.digits[-excess_places:])
