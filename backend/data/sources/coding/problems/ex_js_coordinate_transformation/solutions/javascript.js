function translate2d(dx, dy) {
  return (x, y) => [x + dx, y + dy];
}

function scale2d(sx, sy) {
  return (x, y) => [x * sx, y * sy];
}

function composeTransform(f, g) {
  return (x, y) => g(...f(x, y));
}

function memoizeTransform(f) {
  let lastX, lastY, lastResult, primed = false;
  return (x, y) => {
    if (primed && x === lastX && y === lastY) return lastResult;
    lastX = x;
    lastY = y;
    lastResult = f(x, y);
    primed = true;
    return lastResult;
  };
}
