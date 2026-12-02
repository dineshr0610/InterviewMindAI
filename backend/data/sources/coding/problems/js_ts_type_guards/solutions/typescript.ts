type Money = { amount: number; currency: "EUR" | "USD" | "INR" };
type LineItem = { sku: string; qty: number; price: Money };
type Order = { id: string; status: "open" | "paid" | "shipped"; items: LineItem[]; note?: string; coupon: string | null };
type OrderEvent =
  | { type: "created"; order: Order }
  | { type: "paid"; orderId: string; paidAt: string }
  | { type: "cancelled"; orderId: string; reason?: string };

const isRecord = (x: unknown): x is Record<string, unknown> => typeof x === "object" && x !== null && !Array.isArray(x);
const isNonEmptyString = (x: unknown): x is string => typeof x === "string" && x.length > 0;

function isMoney(x: unknown): x is Money {
  return isRecord(x) && typeof x.amount === "number" && Number.isFinite(x.amount) && x.amount >= 0 &&
    (x.currency === "EUR" || x.currency === "USD" || x.currency === "INR");
}

function isLineItem(x: unknown): x is LineItem {
  return isRecord(x) && isNonEmptyString(x.sku) && Number.isInteger(x.qty) && (x.qty as number) >= 1 && isMoney(x.price);
}

function isOrder(x: unknown): x is Order {
  if (!isRecord(x)) return false;
  if (!isNonEmptyString(x.id)) return false;
  if (x.status !== "open" && x.status !== "paid" && x.status !== "shipped") return false;
  if (!Array.isArray(x.items) || !x.items.every(isLineItem)) return false;
  if (x.note !== undefined && typeof x.note !== "string") return false;
  if (!("coupon" in x) || (x.coupon !== null && typeof x.coupon !== "string")) return false;
  return true;
}

function isOrderEvent(x: unknown): x is OrderEvent {
  if (!isRecord(x)) return false;
  switch (x.type) {
    case "created":
      return isOrder(x.order);
    case "paid":
      return isNonEmptyString(x.orderId) && typeof x.paidAt === "string" && !Number.isNaN(Date.parse(x.paidAt));
    case "cancelled":
      return isNonEmptyString(x.orderId) && (x.reason === undefined || typeof x.reason === "string");
    default:
      return false;
  }
}

function parseEvents(input: unknown): { valid: OrderEvent[]; invalid: number[] } {
  const result: { valid: OrderEvent[]; invalid: number[] } = { valid: [], invalid: [] };
  if (!Array.isArray(input)) return result;
  input.forEach((item, i) => {
    if (isOrderEvent(item)) result.valid.push(item);
    else result.invalid.push(i);
  });
  return result;
}
