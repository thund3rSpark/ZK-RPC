// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title PrivacyDemo
 * @dev Lightweight contract you can deploy to any EVM testnet/mainnet
 *      to showcase ZK-RPC Hybrid. It stores anonymous balance attestations
 *      and lets you read aggregate metrics without exposing per-wallet data.
 */
contract PrivacyDemo {
    struct Attestation {
        uint256 timestamp;
        bytes32 encryptedQueryId; // matches zk_prover.encrypted_query
        uint256 maskedBalance;    // balance XOR'ed with prover nonce
    }

    event Attested(address indexed relayer, bytes32 indexed queryId, uint256 maskedBalance);

    Attestation[] private attestations;

    /**
     * @notice Submit an anonymised balance attestation.
     * @param encryptedQueryId ID emitted by the local ZK prover.
     * @param maskedBalance Balance obfuscated client-side (any randomisation works).
     */
    function submitAttestation(bytes32 encryptedQueryId, uint256 maskedBalance) external {
        attestations.push(
            Attestation({
                timestamp: block.timestamp,
                encryptedQueryId: encryptedQueryId,
                maskedBalance: maskedBalance
            })
        );

        emit Attested(msg.sender, encryptedQueryId, maskedBalance);
    }

    /**
     * @return total Number of stored attestations.
     */
    function totalAttestations() external view returns (uint256 total) {
        return attestations.length;
    }

    /**
     * @notice Fetch a window of attestations for UI visualisation.
     * @dev Intended for off-chain dashboards; avoid calling with large ranges on-chain.
     */
    function getAttestations(uint256 offset, uint256 limit) external view returns (Attestation[] memory slice) {
        require(offset < attestations.length, "offset out of bounds");

        uint256 end = offset + limit;
        if (end > attestations.length) {
            end = attestations.length;
        }

        uint256 sliceLength = end - offset;
        slice = new Attestation[](sliceLength);

        for (uint256 i = 0; i < sliceLength; i++) {
            slice[i] = attestations[offset + i];
        }
    }
}

