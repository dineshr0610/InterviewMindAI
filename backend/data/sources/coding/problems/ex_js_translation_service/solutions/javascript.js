class TranslationService {
  constructor(api) {
    this.api = api;
  }

  free(text) {
    return this.api.fetch(text).then((r) => r.translation);
  }

  batch(texts) {
    if (texts.length === 0) return Promise.reject(new BatchIsEmpty());
    return Promise.all(texts.map((t) => this.free(t)));
  }

  request(text) {
    const once = () => new Promise((resolve, reject) => {
      this.api.request(text, (err) => (err ? reject(err) : resolve()));
    });
    return once().catch(() => once()).catch(() => once());
  }

  async premium(text, minimumQuality) {
    let result;
    try {
      result = await this.api.fetch(text);
    } catch (e) {
      await this.request(text);
      result = await this.api.fetch(text);
    }
    if (result.quality < minimumQuality) throw new QualityThresholdNotMet(text);
    return result.translation;
  }
}

class QualityThresholdNotMet extends Error {
  constructor(text) {
    super(`The translation of ${text} does not meet the requested quality threshold.`);
    this.text = text;
  }
}

class BatchIsEmpty extends Error {
  constructor() {
    super("Requested a batch translation, but there are no texts in the batch.");
  }
}
