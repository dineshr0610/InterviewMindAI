function kmpContains(text, pat) {
  if (pat.length === 0) return true;
  const fail = new Array(pat.length).fill(0);
  for (let i = 1, k = 0; i < pat.length; i++) {
    while (k > 0 && pat[i] !== pat[k]) k = fail[k - 1];
    if (pat[i] === pat[k]) k++;
    fail[i] = k;
  }
  for (let i = 0, k = 0; i < text.length; i++) {
    while (k > 0 && text[i] !== pat[k]) k = fail[k - 1];
    if (text[i] === pat[k]) k++;
    if (k === pat.length) return true;
  }
  return false;
}

function sublist(listOne, listTwo) {
  if (listOne.length === listTwo.length && listOne.every((v, i) => v === listTwo[i])) return "equal";
  if (listOne.length < listTwo.length && kmpContains(listTwo, listOne)) return "sublist";
  if (listOne.length > listTwo.length && kmpContains(listOne, listTwo)) return "superlist";
  return "unequal";
}
