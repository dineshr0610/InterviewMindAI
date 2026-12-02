class Wallet {
  static #count = 0;
  #balance;
  #nick = null;
  #history = [];

  constructor(owner, opening = 0) {
    if (typeof owner !== "string" || owner.trim() === "") throw new TypeError("owner required");
    if (typeof opening !== "number" || !Number.isFinite(opening) || opening < 0) throw new RangeError("invalid amount");
    this.owner = owner.trim();
    this.#balance = opening;
    Wallet.#count++;
  }

  static #check(amount) {
    if (typeof amount !== "number" || !Number.isFinite(amount) || amount <= 0) throw new RangeError("invalid amount");
  }

  get balance() { return this.#balance; }

  get nickname() { return this.#nick === null ? this.owner : this.#nick; }

  set nickname(value) {
    const v = String(value).trim();
    if (!v) throw new RangeError("nickname empty");
    this.#nick = v;
  }

  deposit(amount) {
    Wallet.#check(amount);
    this.#balance += amount;
    this.#history.push("deposit:" + amount);
    return this;
  }

  withdraw(amount) {
    Wallet.#check(amount);
    if (amount > this.#balance) throw new RangeError("insufficient funds");
    this.#balance -= amount;
    this.#history.push("withdraw:" + amount);
    return this;
  }

  history() { return [...this.#history]; }

  toJSON() { return { owner: this.owner, balance: this.#balance }; }

  static fromJSON(text) {
    const data = JSON.parse(text);
    return new Wallet(data.owner, data.balance);
  }

  static get created() { return Wallet.#count; }
}
