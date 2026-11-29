// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SecurityRegistry {
    struct Security {
        string isin;
        uint256 nominalValue;
        address owner;
        bool exists;
    }

    mapping(string => Security) private securities;

    event SecurityIssued(string indexed isin, uint256 nominalValue, address indexed owner);
    event SecurityTransferred(string indexed isin, address indexed oldOwner, address indexed newOwner);

    #发行 Security
    function issueSecurity(
        string memory isin,
        uint256 nominalValue,
        address owner
    ) public {
        require(!securities[isin].exists, "Security already exists");
        require(owner != address(0), "Invalid owner");

        securities[isin] = Security(isin, nominalValue, owner, true);
        emit SecurityIssued(isin, nominalValue, owner);
    }

#修改 Security Owner
    function transferSecurity(string memory isin, address newOwner) public {
        require(securities[isin].exists, "Security does not exist");
        require(newOwner != address(0), "Invalid new owner");

        address oldOwner = securities[isin].owner;
        require(msg.sender == oldOwner, "Only current owner can transfer");

        securities[isin].owner = newOwner;
        emit SecurityTransferred(isin, oldOwner, newOwner);
    }


#查询 Security Information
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
