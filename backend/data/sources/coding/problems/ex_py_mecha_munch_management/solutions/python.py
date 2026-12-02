def add_item(current_cart, items_to_add):
    for item in items_to_add:
        current_cart[item] = current_cart.get(item, 0) + 1
    return current_cart


def read_notes(notes):
    return dict.fromkeys(notes, 1)


def update_recipes(ideas, recipe_updates):
    ideas.update(recipe_updates)
    return ideas


def sort_entries(cart):
    return dict(sorted(cart.items()))


def send_to_store(cart, aisle_mapping):
    return {item: [cart[item]] + list(aisle_mapping[item]) for item in sorted(cart, reverse=True)}


def update_store_inventory(fulfillment_cart, store_inventory):
    for item, (qty, _aisle, _cold) in fulfillment_cart.items():
        left = store_inventory[item][0] - qty
        store_inventory[item][0] = left if left > 0 else "Out of Stock"
    return store_inventory
