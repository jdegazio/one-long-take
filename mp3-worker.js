// Turns raw audio into an MP3 off the main thread, so the page stays responsive.
importScripts('lame.js');
let enc, parts;
onmessage = ({ data: m }) => {
  if (m.t === 'start') { enc = new lamejs.Mp3Encoder(m.ch, 44100, m.kbps); parts = []; }
  if (m.t === 'data') {
    const out = m.R ? enc.encodeBuffer(m.L, m.R) : enc.encodeBuffer(m.L);
    if (out.length) parts.push(new Uint8Array(out));
    postMessage({ t: 'ack' });
  }
  if (m.t === 'end') {
    const out = enc.flush();
    if (out.length) parts.push(new Uint8Array(out));
    postMessage({ t: 'done', blob: new Blob(parts, { type: 'audio/mpeg' }) });
  }
};
