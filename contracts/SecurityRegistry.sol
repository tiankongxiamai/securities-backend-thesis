// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./CashToken.sol";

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

    // step 5 (D): delivery-versus-payment. Slot 2 and 3 (added AFTER slot 0/1 on purpose,
    // so the storage location used by the tamper experiment does not move).
    struct Offer {
        address seller;
        address buyer;
        uint256 price;
        bool active;
    }
    CashToken public cash;
    mapping(string => Offer) private offers;

    // step 3: `string indexed` only stores keccak256(isin) in the log, so the auditor could
    // not read the ISIN back. Now: indexed hash (for filtering) + plain string (for reading).
    event SecurityIssued(bytes32 indexed isinKey, string isin, uint256 nominalValue, address indexed owner);
    event SecurityTransferred(bytes32 indexed isinKey, string isin, address indexed oldOwner, address indexed newOwner);

    event OfferCreated(bytes32 indexed isinKey, string isin, address indexed seller, address indexed buyer, uint256 price);
    event Settled(bytes32 indexed isinKey, string isin, address indexed seller, address indexed buyer, uint256 price);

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

    // ------------------------------------------------------------ step 5: DvP
    function setCashToken(address token) external {
        require(msg.sender == issuer, "Only issuer");
        require(address(cash) == address(0), "Cash token already set");
        cash = CashToken(token);
    }

    // Step 1 of a DvP: the seller (current owner) offers the security to one buyer at a price.
    function offerSecurity(string memory isin, address buyer, uint256 price) public {
        require(securities[isin].exists, "Security does not exist");
        require(msg.sender == securities[isin].owner, "Only current owner can offer");
        require(buyer != address(0), "Invalid buyer");
        offers[isin] = Offer(msg.sender, buyer, price, true);
        emit OfferCreated(keccak256(bytes(isin)), isin, msg.sender, buyer, price);
    }

    // Step 2: the buyer accepts. Payment AND delivery happen in this one transaction:
    // if any require() fails (no cash, seller sold elsewhere, ...) EVERYTHING is reverted.
    function acceptOffer(string memory isin) public {
        Offer memory o = offers[isin];
        require(o.active, "No active offer");
        require(msg.sender == o.buyer, "Only the buyer can accept");
        require(securities[isin].owner == o.seller, "Seller no longer owns the security");

        cash.settlementTransfer(o.buyer, o.seller, o.price);   // payment leg
        securities[isin].owner = o.buyer;                       // delivery leg
        delete offers[isin];

        emit SecurityTransferred(keccak256(bytes(isin)), isin, o.seller, o.buyer);
        emit Settled(keccak256(bytes(isin)), isin, o.seller, o.buyer, o.price);
    }

    function getOffer(string memory isin) public view returns (address, address, uint256, bool) {
        Offer memory o = offers[isin];
        return (o.seller, o.buyer, o.price, o.active);
    }
}
