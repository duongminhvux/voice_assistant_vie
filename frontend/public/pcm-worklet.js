class PCMWorkletProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.targetRate = 16000;
    // Position of the next output sample relative to the current input block.
    // It is always >= 0. The old version could become negative and then
    // Int16Array(outLength) crashed with: Invalid typed array length: -12.
    this._nextSamplePos = 0;
  }

  process(inputs) {
    const input = inputs[0];
    if (!input || !input[0]) return true;

    const channel = input[0];
    if (!channel || channel.length === 0) return true;

    const sourceRate = sampleRate;
    const targetRate = this.targetRate;
    const ratio = sourceRate / targetRate;

    if (!Number.isFinite(ratio) || ratio <= 0) return true;

    // Upper-bound output length. Works for both down-sampling and rare up-sampling cases.
    const maxOutLength = Math.ceil(channel.length / ratio) + 4;
    if (maxOutLength <= 0 || !Number.isFinite(maxOutLength)) return true;

    const pcm = new Int16Array(maxOutLength);
    let outIndex = 0;
    let pos = this._nextSamplePos;

    while (pos < channel.length && outIndex < pcm.length) {
      const idx = Math.min(channel.length - 1, Math.max(0, Math.floor(pos)));
      let sample = channel[idx] || 0;
      sample = Math.max(-1, Math.min(1, sample));
      pcm[outIndex++] = sample < 0 ? sample * 0x8000 : sample * 0x7fff;
      pos += ratio;
    }

    // Carry the next output position to the next block. Keep it non-negative.
    this._nextSamplePos = Math.max(0, pos - channel.length);

    if (outIndex > 0) {
      const exact = pcm.buffer.slice(0, outIndex * 2);
      this.port.postMessage(exact, [exact]);
    }

    return true;
  }
}

registerProcessor('pcm-worklet-processor', PCMWorkletProcessor);
