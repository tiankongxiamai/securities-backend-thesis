// SPDX-License-Identifier: MIT
//solidity is the programing language for Ethereum-compatible smart contracts
pragma solidity ^0.8.20;

contract Counter {
    uint256 public count;

    function increment() public {
        count += 1;
    }
}
