// independent approach: state kept in a module-level WeakMap instead of # fields
interface WalletState { balance: number; nick: string | null; log: string[] }
const walletState = new WeakMap<object, WalletState>();
let walletsCreated = 0;

function validAmount(x: unknown, allowZero: boolean): x is number {
  return typeof x === "number" && Number.isFinite(x) && (allowZero ? x >= 0 : x > 0);
}

class Wallet {
  owner: string;

  constructor(owner: string, opening: number = 0) {
    if (typeof owner !== "string" || owner.trim().length === 0) throw new TypeError("owner required");
    if (!validAmount(opening, true)) throw new RangeError("invalid amount");
    this.owner = owner.trim();
    walletState.set(this, { balance: opening, nick: null, log: [] });
    walletsCreated += 1;
  }

  private get state(): WalletState {
    return walletState.get(this)!;
  }

  get balance(): number {
    return this.state.balance;
  }

  get nickname(): string {
    return this.state.nick ?? this.owner;
  }

  set nickname(value: string) {
    const trimmed = `${value}`.trim();
    if (trimmed.length === 0) throw new RangeError("nickname empty");
    this.state.nick = trimmed;
  }

  deposit(amount: number): this {
    if (!validAmount(amount, false)) throw new RangeError("invalid amount");
    this.state.balance = this.state.balance + amount;
    this.state.log.push(`deposit:${amount}`);
    return this;
  }

  withdraw(amount: number): this {
    if (!validAmount(amount, false)) throw new RangeError("invalid amount");
    if (this.state.balance - amount < 0) throw new RangeError("insufficient funds");
    this.state.balance = this.state.balance - amount;
    this.state.log.push(`withdraw:${amount}`);
    return this;
  }

  history(): string[] {
    return this.state.log.slice();
  }

  toJSON(): { owner: string; balance: number } {
    return { owner: this.owner, balance: this.state.balance };
  }

  static fromJSON(text: string): Wallet {
    const { owner, balance } = JSON.parse(text);
    return new Wallet(owner, balance);
  }

  static get created(): number {
    return walletsCreated;
  }
}
