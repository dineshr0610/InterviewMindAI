const CART_COUPONS = { SAVE10: ["percent", 10], HALF: ["percent", 50], FLAT500: ["flat", 500] };

function reduceCart(state, action) {
  switch (action.type) {
    case "add": {
      const found = state.items.some((it) => it.id === action.id);
      const items = found
        ? state.items.map((it) => (it.id === action.id ? { ...it, price: action.price, qty: it.qty + action.qty } : it))
        : [...state.items, { id: action.id, price: action.price, qty: action.qty }];
      return { ...state, items };
    }
    case "remove":
      return { ...state, items: state.items.filter((it) => it.id !== action.id) };
    case "set_qty":
      if (action.qty <= 0) return { ...state, items: state.items.filter((it) => it.id !== action.id) };
      return { ...state, items: state.items.map((it) => (it.id === action.id ? { ...it, qty: action.qty } : it)) };
    case "apply_coupon":
      return Object.prototype.hasOwnProperty.call(CART_COUPONS, action.code) ? { ...state, coupon: action.code } : state;
    case "remove_coupon":
      return { ...state, coupon: null };
    case "clear":
      return { items: [], coupon: null };
    default:
      return state;
  }
}

function cartReducer(actions) {
  const state = actions.reduce(reduceCart, { items: [], coupon: null });
  const subtotal = state.items.reduce((sum, it) => sum + it.price * it.qty, 0);
  let discount = 0;
  if (state.coupon) {
    const [mode, amount] = CART_COUPONS[state.coupon];
    discount = mode === "percent" ? Math.floor((subtotal * amount) / 100) : Math.min(amount, subtotal);
  }
  return { items: state.items, coupon: state.coupon, subtotal, discount, total: subtotal - discount };
}
