// The AudioContext resamples the microphone to 16 kHz. Send 40 ms at a time.
class Capture extends AudioWorkletProcessor {
  buffer = new Int16Array(640);
  index = 0;
  process(inputs) {
    const samples = inputs[0][0];
    if (samples) for (const sample of samples) {
      this.buffer[this.index++] = Math.max(-1, Math.min(1, sample)) * 32767;
      if (this.index === this.buffer.length) {
        this.port.postMessage(this.buffer.buffer);
        this.index = 0;
      }
    }
    return true;
  }
}
registerProcessor("capture", Capture);
