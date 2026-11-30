BASE_UNITS = {
    "weight": "kg",
    "fluid": "l",
    "pcs": "pcs",
    "dozens": "dozens"
}

UNIT_ALIASES = {
    "kg": "weight",
    "kgs": "weight",
    "kilogram": "weight",
    "kilograms": "weight",
    "g": "weight",
    "gm": "weight",
    "gram": "weight",
    "grams": "weight",
    "mg": "weight",
    "milligram": "weight",
    "ton": "weight",
    "l": "fluid",
    "ltr": "fluid",
    "liter": "fluid",
    "litre": "fluid",
    "liters": "fluid",
    "litres": "fluid",
    "ml": "fluid",
    "milliliter": "fluid",
    "kl": "fluid",
    "pc": "pcs",
    "pcs": "pcs",
    "piece": "pcs",
    "pieces": "pcs",
    "dozen": "dozens",
    "dozens": "dozens",
    "dz": "dozens"
}

CONVERSION_FACTORS = {
    "kg": 1,
    "kgs": 1,
    "kilogram": 1,
    "kilograms": 1,
    "g": 0.001,
    "gm": 0.001,
    "gram": 0.001,
    "grams": 0.001,
    "mg": 0.000001,
    "milligram": 0.000001,
    "ton": 1000,
    "l": 1,
    "ltr": 1,
    "liter": 1,
    "litre": 1,
    "liters": 1,
    "litres": 1,
    "ml": 0.001,
    "milliliter": 0.001,
    "kl": 1000,
    "pc": 1,
    "pcs": 1,
    "piece": 1,
    "pieces": 1,
    "dozen": 1,
    "dozens": 1,
    "dz": 1
}

def normalize_unit(unit):
    if not isinstance(unit, str):
        return None
    return UNIT_ALIASES.get(unit.lower().strip())

def convert_to_base(quantity, unit):
    if not isinstance(unit, str):
        return None
    unit = unit.lower().strip()
    category = normalize_unit(unit)
    if not category:
        return None
    base_unit = BASE_UNITS[category]
    value = quantity * CONVERSION_FACTORS[unit]
    return (value, base_unit)

def convert_price_rate(price, unit):
    if not isinstance(unit, str):
        return None
    unit = unit.lower().strip()
    category = normalize_unit(unit)
    if not category:
        return None
    base_unit = BASE_UNITS[category]
    value = price / CONVERSION_FACTORS[unit]
    return (value, base_unit)

if __name__ == "__main__":
    print(convert_to_base(1000, "gram"))
    print(convert_to_base(500, "ml"))
    print(convert_to_base(2, "ton"))
    print(convert_to_base(5, "pcs"))
    print(convert_to_base(2, "dozen"))
    print(convert_price_rate(5, "gram"))
    print(convert_price_rate(100, "kg"))
    print(convert_price_rate(2, "ml"))
    print(convert_price_rate(100, "liter"))