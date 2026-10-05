// Minimal WAV encoder for planar Float32 channel data.
// format: 'f32' (IEEE float, lossless w.r.t. the render) or 'pcm16'.
export function encodeWav(channels, sampleRate, format = 'f32') {
  const numChannels = channels.length;
  const length = channels[0].length;
  const bytesPerSample = format === 'f32' ? 4 : 2;
  const blockAlign = numChannels * bytesPerSample;
  const dataSize = length * blockAlign;
  const buf = new ArrayBuffer(44 + dataSize);
  const view = new DataView(buf);
  const str = (o, s) => [...s].forEach((c, i) => view.setUint8(o + i, c.charCodeAt(0)));
  str(0, 'RIFF');
  view.setUint32(4, 36 + dataSize, true);
  str(8, 'WAVE');
  str(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, format === 'f32' ? 3 : 1, true);
  view.setUint16(22, numChannels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * blockAlign, true);
  view.setUint16(32, blockAlign, true);
  view.setUint16(34, bytesPerSample * 8, true);
  str(36, 'data');
  view.setUint32(40, dataSize, true);
  let o = 44;
  for (let i = 0; i < length; i++) {
    for (let c = 0; c < numChannels; c++) {
      const s = channels[c][i];
      if (format === 'f32') {
        view.setFloat32(o, s, true);
        o += 4;
      } else {
        const v = Math.max(-1, Math.min(1, s));
        view.setInt16(o, v < 0 ? v * 0x8000 : v * 0x7fff, true);
        o += 2;
      }
    }
  }
  return new Uint8Array(buf);
}
