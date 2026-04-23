// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title BEER Mining Reward Pool - Deterministic Web Mining V2
 * @notice
 *   - Uses a deterministic challenge that miners can fetch before mining
 *   - Difficulty target adjusts gradually with recent miner activity
 *   - Rewards are still transparent and claimable on-chain
 *   - Designed to make browser-based mining much more stable than timestamp-based proofs
 */

interface IBEER {
    function transfer(address to, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

contract BEERMiningPool {
    IBEER public beerToken;
    address public tokenAddress = 0xFB36aC3c58d10a2393CEef471C5a15E438e0787d;

    uint256 public constant REWARD_PER_BLOCK = 100 * 10 ** 18;
    uint256 public constant BASE_TARGET = type(uint256).max / 2 ** 20;
    uint256 public constant MIN_TARGET = BASE_TARGET / 16;
    uint256 public constant EPOCH_DURATION = 5 minutes;
    uint256 public constant MINERS_PER_STEP = 3;

    uint256 public currentBlockNumber;
    bytes32 public currentChallenge;
    uint256 public totalRewardsDistributed;
    uint256 public totalMinesSubmitted;

    mapping(address => uint256) public minerShares;
    mapping(address => uint256) public minerRewards;
    mapping(address => uint256) public lastMineTime;
    mapping(address => uint256) public minerEpochSeen;

    uint256 public currentEpoch;
    uint256 public currentEpochMinerCount;
    uint256 public previousEpochMinerCount;

    struct MiningRecord {
        address miner;
        uint256 blockNumber;
        uint256 hashRate;
        uint256 reward;
        uint256 timestamp;
        bytes32 challenge;
        uint256 difficultyTarget;
        uint256 nonce;
    }

    MiningRecord[] public miningHistory;

    event BlockMined(
        address indexed miner,
        uint256 blockNumber,
        uint256 hashRate,
        uint256 reward,
        bytes32 challenge,
        uint256 difficultyTarget,
        uint256 nonce
    );
    event RewardClaimed(address indexed miner, uint256 amount);
    event PoolCreated(address indexed tokenAddress, uint256 rewardPerBlock, bytes32 initialChallenge);
    event ChallengeAdvanced(bytes32 previousChallenge, bytes32 newChallenge, uint256 blockNumber);

    constructor() {
        beerToken = IBEER(tokenAddress);
        currentEpoch = block.timestamp / EPOCH_DURATION;
        currentChallenge = keccak256(
            abi.encodePacked(blockhash(block.number - 1), address(this), tokenAddress, block.timestamp)
        );
        emit PoolCreated(tokenAddress, REWARD_PER_BLOCK, currentChallenge);
    }

    function submitMiningProof(
        uint256 nonce,
        bytes32 expectedChallenge,
        uint256 hashRate
    ) public returns (bool) {
        require(expectedChallenge == currentChallenge, "Challenge changed");

        uint256 difficultyTarget = getDifficulty();
        bytes32 proofHash = keccak256(abi.encodePacked(nonce, msg.sender, expectedChallenge));
        uint256 hashValue = uint256(proofHash);
        require(hashValue < difficultyTarget, "Invalid proof-of-work: difficulty not met");

        _rollEpochIfNeeded();
        _markMinerActive(msg.sender);

        currentBlockNumber++;
        totalMinesSubmitted++;

        uint256 reward = REWARD_PER_BLOCK;
        minerShares[msg.sender]++;
        minerRewards[msg.sender] += reward;
        lastMineTime[msg.sender] = block.timestamp;
        totalRewardsDistributed += reward;

        miningHistory.push(
            MiningRecord({
                miner: msg.sender,
                blockNumber: currentBlockNumber,
                hashRate: hashRate,
                reward: reward,
                timestamp: block.timestamp,
                challenge: expectedChallenge,
                difficultyTarget: difficultyTarget,
                nonce: nonce
            })
        );

        bytes32 previousChallenge = currentChallenge;
        currentChallenge = keccak256(
            abi.encodePacked(expectedChallenge, nonce, msg.sender, blockhash(block.number - 1), currentBlockNumber)
        );

        emit BlockMined(msg.sender, currentBlockNumber, hashRate, reward, expectedChallenge, difficultyTarget, nonce);
        emit ChallengeAdvanced(previousChallenge, currentChallenge, currentBlockNumber);
        return true;
    }

    function claimRewards() public returns (uint256) {
        uint256 reward = minerRewards[msg.sender];
        require(reward > 0, "No rewards to claim");

        minerRewards[msg.sender] = 0;
        require(beerToken.transfer(msg.sender, reward), "Token transfer failed");

        emit RewardClaimed(msg.sender, reward);
        return reward;
    }

    function getPendingRewards(address miner) public view returns (uint256) {
        return minerRewards[miner];
    }

    function getMinerShares(address miner) public view returns (uint256) {
        return minerShares[miner];
    }

    function getMiningHistoryLength() public view returns (uint256) {
        return miningHistory.length;
    }

    function getMiningRecord(uint256 index) public view returns (MiningRecord memory) {
        require(index < miningHistory.length, "Index out of bounds");
        return miningHistory[index];
    }

    function getPoolStats() public view returns (uint256[] memory) {
        uint256[] memory stats = new uint256[](4);
        stats[0] = currentBlockNumber;
        stats[1] = getEffectiveMinerCount();
        stats[2] = totalMinesSubmitted;
        stats[3] = totalRewardsDistributed;
        return stats;
    }

    function getDifficulty() public view returns (uint256) {
        uint256 effectiveMinerCount = getEffectiveMinerCount();
        uint256 divisor = 1 + (effectiveMinerCount / MINERS_PER_STEP);
        uint256 difficultyTarget = BASE_TARGET / divisor;
        if (difficultyTarget < MIN_TARGET) {
            return MIN_TARGET;
        }
        return difficultyTarget;
    }

    function getEffectiveMinerCount() public view returns (uint256) {
        uint256 liveEpoch = block.timestamp / EPOCH_DURATION;
        if (liveEpoch == currentEpoch) {
            return currentEpochMinerCount + ((previousEpochMinerCount + 1) / 2);
        }
        if (liveEpoch == currentEpoch + 1) {
            return previousEpochMinerCount / 2;
        }
        return 0;
    }

    function getCurrentChallenge() public view returns (bytes32) {
        return currentChallenge;
    }

    function getBlockReward() public pure returns (uint256) {
        return REWARD_PER_BLOCK;
    }

    function _rollEpochIfNeeded() internal {
        uint256 liveEpoch = block.timestamp / EPOCH_DURATION;
        if (liveEpoch == currentEpoch) {
            return;
        }

        if (liveEpoch == currentEpoch + 1) {
            previousEpochMinerCount = currentEpochMinerCount;
        } else {
            previousEpochMinerCount = 0;
        }

        currentEpoch = liveEpoch;
        currentEpochMinerCount = 0;
    }

    function _markMinerActive(address miner) internal {
        if (minerEpochSeen[miner] != currentEpoch) {
            minerEpochSeen[miner] = currentEpoch;
            currentEpochMinerCount++;
        }
    }
}
