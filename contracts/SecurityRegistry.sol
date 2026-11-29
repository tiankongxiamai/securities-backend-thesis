// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SecurityRegistry {
    struct Security {
        string isin;
        uint256 nominalValue;
        address owner;
        bool exists;
    }

    // Storage slot 0. (The slot number matters for the tamper experiment, see docs/LEARNING.md.)
    mapping(string => Security) private securities;

    // Slot 1: the account that deployed the contract is the only one allowed to issue.
    address public issuer;

    // step 3: `string indexed` only stores keccak256(isin) in the log, so the auditor could
    // not read the ISIN back. Now: indexed hash (for filtering) + plain string (for reading).
    event SecurityIssued(bytes32 indexed isinKey, string isin, uint256 nominalValue, address indexed owner);
    event SecurityTransferred(bytes32 indexed isinKey, string isin, address indexed oldOwner, address indexed newOwner);

    constructor() {
        issuer = msg.sender;
    }

    modifier onlyIssuer() {
        require(msg.sender == issuer, "Only issuer can issue");
        _;
    }

    // 发行 Security (only the issuer may do this)
    function issueSecurity(
        string memory isin,
        uint256 nominalValue,
        address owner
    ) public onlyIssuer {
        require(!securities[isin].exists, "Security already exists");
        require(owner != address(0), "Invalid owner");

        securities[isin] = Security(isin, nominalValue, owner, true);
        emit SecurityIssued(keccak256(bytes(isin)), isin, nominalValue, owner);
    }

    // 修改 Security Owner
    function transferSecurity(string memory isin, address newOwner) public {
        require(securities[isin].exists, "Security does not exist");
        require(newOwner != address(0), "Invalid new owner");

        address oldOwner = securities[isin].owner;
        require(msg.sender == oldOwner, "Only current owner can transfer");

        securities[isin].owner = newOwner;
        emit SecurityTransferred(keccak256(bytes(isin)), isin, oldOwner, newOwner);
    }

    // 查询 Security Information
    function getSecurity(string memory isin)
        public
        view
        returns (string memory, uint256, address)
    {
        require(securities[isin].exists, "Security does not exist");
        Security memory security = securities[isin];
        return (security.isin, security.nominalValue, security.owner);
    }
}
