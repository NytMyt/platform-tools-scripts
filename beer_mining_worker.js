// Web Worker for CPU mining
// Save as: beer_mining_worker.js

const CONFIG = {
    DIFFICULTY_TARGET: 1000000000000000n,
};

// SHA256 implementation for web workers
class SHA256 {
    static hash(data) {
        // Simple SHA256 implementation
        const encoder = new TextEncoder();
        const bytes = encoder.encode(data);
        
        // Use SubtleCrypto if available
        return crypto.subtle.digest('SHA-256', bytes).then(hashBuffer => {
            const hashArray = Array.from(new Uint8Array(hashBuffer));
            const hashHex = hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
            return BigInt('0x' + hashHex);
        });
    }
}

// Mining loop
async function mineBlock(data, startNonce, numHashes) {
    let nonce = startNonce;
    let hashCount = 0;

    for (let i = 0; i < numHashes; i++) {
        const input = nonce.toString() + data;
        const hashValue = await SHA256.hash(input);

        if (hashValue < CONFIG.DIFFICULTY_TARGET) {
            // Block found!
            self.postMessage({
                type: 'block_found',
                nonce: nonce,
                hash: hashValue.toString(16),
            });
        }

        hashCount++;
        nonce++;

        // Report progress every 1000 hashes
        if (hashCount % 1000 === 0) {
            self.postMessage({
                type: 'progress',
                hashCount: hashCount,
                currentNonce: nonce,
            });
        }
    }

    // Return final nonce for next batch
    self.postMessage({
        type: 'batch_complete',
        hashCount: hashCount,
        finalNonce: nonce,
    });
}

// Listen for messages from main thread
self.onmessage = async function(event) {
    const { type, data, startNonce, numHashes } = event.data;

    if (type === 'start_mining') {
        await mineBlock(data, startNonce, numHashes);
    } else if (type === 'stop') {
        // Worker will stop naturally when mining loop completes
        self.postMessage({ type: 'stopped' });
    }
};
