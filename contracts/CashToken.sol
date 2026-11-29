// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

// step 5 (D): a minimal "cash" token, standing in for the money side of a settlement.
// In reality this would be run by a different institution than the securities register
// (e.g. a bank or a tokenised-deposit issuer). Not a full ERC-20, on purpose.
contract CashToken {
    address public issuer;
    address public settlementAgent;   // the SecurityRegistry, allowed to move cash in a DvP
    mapping(address => uint256) public balanceOf;

    event Transfer(address indexed from, address indexed to, uint256 amount);

    constructor() {
        issuer = msg.sender;
    }

    function setSettlementAgent(address agent) external {
        require(msg.sender == issuer, "Only issuer");
        require(settlementAgent == address(0), "Agent already set");
        settlementAgent = agent;
    }

    function mint(address to, uint256 amount) external {
        require(msg.sender == issuer, "Only issuer");
        balanceOf[to] += amount;
        emit Transfer(address(0), to, amount);
    }

    function transfer(address to, uint256 amount) external {
        _move(msg.sender, to, amount);
    }

    // Only the settlement contract may call this, and it only does so inside acceptOffer,
    // i.e. in a transaction signed by the buyer (= the payer) himself.
    function settlementTransfer(address from, address to, uint256 amount) external {
        require(msg.sender == settlementAgent, "Only settlement agent");
        _move(from, to, amount);
    }

    function _move(address from, address to, uint256 amount) internal {
        require(balanceOf[from] >= amount, "Insufficient cash");
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
        emit Transfer(from, to, amount);
    }
}
