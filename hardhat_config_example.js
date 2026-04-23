// hardhat.config.js
require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config();

const PRIVATE_KEY = "0xbdd4560772dee4837629cee3af2d2d0c05fef896f56e6d6e27ab94002ef37ad7";

module.exports = {
  solidity: "0.8.19",
  networks: {
    polygon: {
      url: "https://rpc-mainnet.matic.network",
      accounts: [PRIVATE_KEY],
      gasPrice: 50000000000, // 50 gwei
    },
    mumbai: {
      url: "https://rpc-mumbai.maticvigil.com",
      accounts: [PRIVATE_KEY],
      gasPrice: 20000000000, // 20 gwei
    },
  },
};
