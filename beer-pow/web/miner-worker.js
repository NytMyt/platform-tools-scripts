self.importScripts("https://cdn.jsdelivr.net/npm/js-sha3@0.9.3/src/sha3.min.js");

function hasLeadingZeroBitsFromHex(hex, difficultyBits) {
  const fullBytes = Math.floor(difficultyBits / 8);
  const remBits = difficultyBits % 8;

  for (let i = 0; i < fullBytes; i++) {
    const b = parseInt(hex.slice(i * 2, i * 2 + 2), 16);
    if (b !== 0) return false;
  }

  if (remBits > 0) {
    const b = parseInt(hex.slice(fullBytes * 2, fullBytes * 2 + 2), 16);
    const mask = (0xff << (8 - remBits)) & 0xff;
    if ((b & mask) !== 0) return false;
  }

  return true;
}

self.onmessage = (event) => {
  const msg = event.data;
  if (!msg || msg.type !== "start") return;

  const challenge = msg.challenge;
  const miner = msg.miner;
  const difficulty = msg.difficulty;
  let nonce = Number(msg.startNonce) || 0;
  const step = Number(msg.step) || 1;

  const reportEvery = 50000;
  let tries = 0;

  while (true) {
    const nonceHex = nonce.toString(16).padStart(16, "0");
    const dataHex = challenge + miner + nonceHex;
    const hashHex = self.keccak256(dataHex);

    if (hasLeadingZeroBitsFromHex(hashHex, difficulty)) {
      self.postMessage({
        type: "found",
        nonce,
        hash: hashHex,
      });
      return;
    }

    nonce += step;
    tries += 1;

    if (tries >= reportEvery) {
      self.postMessage({ type: "progress", tries });
      tries = 0;
    }
  }
};
