// One click handler per label: handler i returns "<label> clicked (<i>)".
function makeHandlers(labels) {
  const handlers = [];
  for (let i = 0; i < labels.length; i++) {
    handlers.push(function () {
      return labels[i] + " clicked (" + i + ")";
    });
  }
  return handlers;
}

// Counts how often the attached ticker fires.
class Counter {
  constructor(name) {
    this.name = name;
    this.count = 0;
  }

  attach(ticker) {
    ticker.onTick(() => {
      this.count++;
    });
  }

  report() {
    return this.name + ":" + this.count;
  }
}

// Calls fn only once and remembers its result.
function once(fn) {
  let called = false;
  let result;
  return function (...args) {
    if (!called) {
      called = true;
      result = fn.apply(this, args);
    }
    return result;
  };
}

// A search box that submits the most recently typed text.
function createSearchBox(fetchResults) {
  let text = "";
  return {
    type(value) {
      text = value;
    },
    submit() {
      return fetchResults(text);
    },
  };
}
