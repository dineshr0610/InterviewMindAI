function pointInTimeJoin(eventEntities, eventTimes, featureEntities, featureTimes, createdTimes, featureValues, ttl) {
  const byEntity = new Map();
  featureEntities.forEach((e, j) => {
    if (!byEntity.has(e)) byEntity.set(e, []);
    byEntity.get(e).push(j);
  });
  return eventEntities.map((e, i) => {
    const t = eventTimes[i];
    let best = -1;
    for (const j of byEntity.get(e) || []) {
      if (createdTimes[j] > t) continue;
      if (best === -1 || featureTimes[j] > featureTimes[best] ||
          (featureTimes[j] === featureTimes[best] && createdTimes[j] >= createdTimes[best])) best = j;
    }
    if (best === -1 || (ttl > 0 && t - featureTimes[best] > ttl)) return null;
    return featureValues[best];
  });
}
