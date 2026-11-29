# 从旧 zip 到 v2：完整变迁说明（用于自己从头重建）

> 读者：已经理解旧 zip（`thesis_source_audit.zip`）的你。
> 目标：读完以后，你能**不看我的代码**，从旧 zip 出发一步步把 v2 自己写出来。
> 写法：每个模块都按「旧的样子 → 新的样子 → 为什么 → 自己重建的清单 → 容易踩的坑」来写。
>
> 配套文件：`docs/LEARNING.md` 偏学习路线和练习，这份偏"施工图纸"。
> git 里每个 Step 一个 commit，可以随时用 `git show <commit>` 对照真实 diff。

---

## 目录

- [第 0 部分：一句话总结 + 全局对比图](#第-0-部分一句话总结--全局对比图)
- [第 1 部分：文件对照表（每个旧文件去哪了）](#第-1-部分文件对照表每个旧文件去哪了)
- [第 2 部分：一次"转让"请求的旅程，旧 vs 新](#第-2-部分一次转让请求的旅程旧-vs-新)
- [第 3 部分：逐模块变迁（施工细节）](#第-3-部分逐模块变迁施工细节)
  - 3.1 智能合约 SecurityRegistry.sol
  - 3.2 新合约 CashToken.sol
  - 3.3 编译与部署脚本
  - 3.4 模式开关 backend/config.py
  - 3.5 共享 Schema
  - 3.6 签名授权 backend/auth.py
  - 3.7 SQLite backend
  - 3.8 PostgreSQL backend
  - 3.9 Blockchain backend
  - 3.10 审计核心 backend/audit.py
  - 3.11 篡改接口 /admin/tamper
  - 3.12 DvP：backend/dvp_flow.py + dvp_store.py
  - 3.13 客户端 client/sdk.py + client/accounts.py
  - 3.14 实验 experiments/v2/
  - 3.15 启动脚本 scripts/start_all.sh 等
  - 3.16 UI ui/app.py
  - 3.17 测试
- [第 4 部分：API 全表（旧 vs 新）](#第-4-部分api-全表旧-vs-新)
- [第 5 部分：数据结构全表（表结构、合约 storage）](#第-5-部分数据结构全表表结构合约-storage)
- [第 6 部分：自己重建的路线图（按顺序 + 每步验证命令）](#第-6-部分自己重建的路线图按顺序--每步验证命令)
- [第 7 部分：常见坑与排错](#第-7-部分常见坑与排错)
- [附录：术语小词典](#附录术语小词典)

---

## 第 0 部分：一句话总结 + 全局对比图

**一句话**：旧版"三个 backend 能做 issue / read / transfer，并测延迟"；v2 在**完全相同的 HTTP 接口风格**上，给每个 backend 逐项加上（并能逐项关掉）四种功能性保证——**签名授权、可审计历史、并发正确性检查、原子结算 DvP**——并且为每种保证配了实验。

### 旧架构

```
                ┌────────────── experiments/ (多套脚本，测量路径不一致) ──────────────┐
                │ repeated_benchmark.py  phase6/scaling_benchmark.py  http_benchmark.py │
                │ (进程内直接调用)        (进程内直接调用)             (HTTP)             │
                └──────┬──────────────────────┬──────────────────────────┬──────────────┘
                       │                      │                          │
          ┌────────────▼───────┐   ┌──────────▼─────────┐   ┌────────────▼───────┐
          │ centralized_api    │   │ blockchain_api     │   │ postgresql_api     │
          │ (SQLite) :8000     │   │ :8001              │   │ :8002              │
          │ securities 表      │   │ web3 → Anvil       │   │ securities 表      │
          │ (只有当前 owner)    │   │ 节点替 sender 签名  │   │ (只有当前 owner)    │
          └────────────────────┘   └────────────────────┘   └────────────────────┘
```

### v2 架构

```
    ui/app.py (Streamlit)     experiments/v2/*.py       tests/test_v2_api.py
              └──────────────────────┬──────────────────────┘
                                     ▼
                         client/sdk.py  (唯一的 HTTP 客户端)
                         client/accounts.py (私钥只在这里，客户端签名)
                                     │  HTTP，三个 backend 接口完全相同
          ┌──────────────────────────┼──────────────────────────┐
          ▼                          ▼                          ▼
  centralized_api (SQLite)   blockchain_api (Anvil)     postgresql_api
  :8000                      :8001                      :8002
  ├ securities (+version)    ├ SecurityRegistry.sol     ├ securities (+version)
  ├ ownership_events         │   (+issuer, +events,     ├ ownership_events
  ├ offers                   │    +DvP offer/accept)    ├ offers
  └ 第二个文件: 现金账本       └ CashToken.sol            └ 第二个数据库: thesis_cash
          │                                                     │
          └──────── 共享: backend/config.py  auth.py  audit.py  dvp_flow.py ────────┘
```

**三条贯穿全局的设计原则**（重建时始终记住）：

1. **测量路径统一**：所有实验只经过 `client → HTTP → FastAPI → 存储`。
2. **一个开关只控制一项保证**：`AUTH_MODE`、`AUDIT_MODE`、`PG_LOCKING`……这样才能测"加了这项保证多花多少"。
3. **三个 backend 的接口一模一样**：同一个 client、同一份实验代码能打三个系统。差异只在 backend 内部实现。

---

## 第 1 部分：文件对照表（每个旧文件去哪了）

图例：🟢 没动　🟡 修改　🔵 新增　⚪ 保留但已过时（legacy，不再用于正式结果）

### contracts/

| 文件 | 状态 | 说明 |
|---|---|---|
| `Counter.sol` | 🟢 | 你学习用的示例，没动 |
| `SecurityRegistry.sol` | 🟡 | 修注释；加 issuer；改 events；加 DvP（offer/accept） |
| `CashToken.sol` | 🔵 | DvP 的"钱" |

### scripts/

| 文件 | 状态 | 说明 |
|---|---|---|
| `compile_contracts.py` | 🟡 | 已安装 solc 就不再下载 |
| `common.py` | 🟡 | `save_deployment()` 多存一个 `block_number` |
| `deploy_security_registry.py` | 🟡 | 部署两个合约并互相关联 |
| `deploy_counter.py`, `use_counter.py`, `use_security_registry.py` | 🟢 | 没动 |
| `start_all.sh`, `stop_all.sh`, `run_all_experiments.sh` | 🔵 | 一键启动 / 停止 / 跑全部实验 |

### backend/

| 文件 | 状态 | 说明 |
|---|---|---|
| `common.py` | 🟢 | `validate_owner` / `validate_id` 原样复用 |
| `config.py` | 🔵 | 读取所有模式开关 |
| `auth.py` | 🔵 | 数据库用的签名校验 |
| `audit.py` | 🔵 | hash chain + 审计校验逻辑（两个数据库共用） |
| `dvp_flow.py` | 🔵 | 数据库版 DvP 流程（两个数据库共用） |
| `centralized_api/app.py` | 🟡 | 加 `lifespan`，启动时建表 |
| `centralized_api/repository.py` | 🟡 **改动最大之一** | 事务方式改为 `BEGIN IMMEDIATE`；加 version、事件表、offers、现金库 |
| `centralized_api/service.py` | 🟡 | transfer 改为"锁→验签→检查→更新→写事件"；加 audit / tamper |
| `centralized_api/routes.py` | 🟡 | 加新 endpoints；health 显示模式 |
| `centralized_api/schemas.py` | 🟡 | 加 `signature`、`version`、`PreparedPayload`、`TamperRequest`、DvP 请求 |
| `centralized_api/dvp_store.py` | 🔵 | SQLite 版 DvP 所需的 SQL 操作 |
| `postgresql_api/database.py` | 🟡 | 自动建库；加列、加表；第二个 engine（现金库） |
| `postgresql_api/repository.py` | 🟡 | `transfer_locked()` 拆成 `lock()` + `set_owner()`；加事件相关 |
| `postgresql_api/service.py` | 🟡 | 同 SQLite 的思路；加 `PG_LOCKING` 分支 |
| `postgresql_api/routes.py` / `schemas.py` / `app.py` | 🟡/🟢 | 同上 |
| `postgresql_api/dvp_store.py` | 🔵 | PostgreSQL 版 DvP 操作 |
| `blockchain_api/client.py` | 🟡 | 加 `build_unsigned_tx` / `send_raw_tx` / `get_cash`；轮询间隔 5 ms |
| `blockchain_api/service.py` | 🟡 **改动最大之一** | 客户端签名；`_execute`；history/verify/tamper；DvP |
| `blockchain_api/routes.py` / `schemas.py` | 🟡 | 加新 endpoints |

### experiments/

| 文件 | 状态 | 说明 |
|---|---|---|
| `benchmark.py`, `repeated_benchmark.py`, `analyze_results.py`, `config.py`, `metrics.py`, `workloads.py` | ⚪ | 旧的进程内 benchmark |
| `blockchain_adapter.py`, `centralized_adapter.py` | ⚪ | `centralized_adapter` 导入的 `centralized.service` 在 zip 里本来就不存在 |
| `http_benchmark.py`, `postgresql_http_benchmark.py` | ⚪ | 被 `v2/baseline.py` 取代 |
| `phase6/*` | ⚪ | 进程内测量，路径不公平；没有 PostgreSQL |
| `v2/common.py`, `baseline.py`, `functional_matrix.py`, `audit_scaling.py`, `concurrency.py`, `dvp.py`, `analyze.py` | 🔵 | 新的实验体系 |

### 其他

| 文件 | 状态 | 说明 |
|---|---|---|
| `client/sdk.py`, `client/accounts.py` | 🔵 | 统一 HTTP 客户端 + 测试账户 |
| `ui/app.py` | 🔵 | Streamlit 前端 |
| `tests/test_http_api.py`, `test_postgresql_api.py`, `test_phase6_business.py` | 🟢 | 没动；在 `AUTH_MODE=none` 下仍然全部通过 |
| `tests/test_v2_api.py` | 🔵 | 新测试，所有模式都能跑 |
| `requirements.txt`, `README.md`, `.gitignore`, `docs/` | 🔵 | |

---

## 第 2 部分：一次"转让"请求的旅程，旧 vs 新

这是理解整个 v2 最关键的一节。以"Alice 把证券 X 转给 Bob"为例。

### 2.1 旧版

```
client ── POST /securities/X/transfer  {"sender": "0xAlice", "new_owner": "0xBob"} ──► API
```

| backend | API 内部做了什么 | 问题 |
|---|---|---|
| SQLite | `UPDATE securities SET owner=Bob WHERE security_id=X AND owner=Alice`，`rowcount==0` 就报错 | `sender` 只是字符串，**谁都可以写 Alice** |
| PostgreSQL | `SELECT owner ... FOR UPDATE` → 比较 → `UPDATE` | 同上 |
| Blockchain | `transferSecurity(X, Bob).transact({'from': Alice})` | Anvil 的账户是 *unlocked*，**节点替 Alice 签名**——依然是"谁都可以写 Alice" |

结果：三个系统在"认证"这件事上其实**都一样不安全**；旧版的区块链也没有体现出签名的价值。

### 2.2 新版（`AUTH_MODE=signature`）：三步走

```
① client ── GET /securities/X/transfer-payload?sender=Alice&new_owner=Bob ──► API
            ◄── {"kind": "message", "message": "TRANSFER|X|0xbob...|v0"}       (数据库)
            ◄── {"kind": "tx", "tx": {to, data, nonce, gas, chainId, ...}}     (区块链)

② client 本地：用 Alice 的私钥签名
            数据库: Account.sign_message(encode_defunct(text=message), key) → signature
            区块链: Account.sign_transaction(tx, key)                      → raw_transaction

③ client ── POST /securities/X/transfer {"sender": Alice, "new_owner": Bob, "signature": "0x..."} ──► API
```

API 在第 ③ 步内部：

| backend | 步骤 |
|---|---|
| SQLite | `BEGIN IMMEDIATE`（锁住整个库）→ 读行（含 version）→ 用 version 重建消息 → 从签名**恢复**签名者地址，必须等于 sender → sender 必须是当前 owner → `UPDATE owner, version+1` → 追加一条 `ownership_events` → `COMMIT` |
| PostgreSQL | `BEGIN` → `SELECT ... FOR UPDATE`（锁住这一行）→ 同上验签 / 检查 → `UPDATE` → 追加事件（hash chain 模式下先拿 advisory lock）→ `COMMIT` |
| Blockchain | 解码 raw tx：签名者必须是 sender，`to` 必须是合约，`data` 必须正好是 `transferSecurity(X, Bob)` → `send_raw_transaction` → **节点再验一次签名**，合约里 `msg.sender` 就是 Alice → 等 receipt |

**为什么消息里有 `v0`（version）**：防重放。Alice 这次签的是 "v0"；转让成功后 version 变成 1。哪怕有人截获这个签名，以后再提交，后端会用 "v1" 重建消息，恢复出来的地址就不是 Alice，于是被拒。区块链上同样的作用由 **nonce** 完成（每个 nonce 只能用一次）。

### 2.3 `AUTH_MODE=none` 时

client 跳过 ①②，直接 ③ 且 `signature=None`；后端 `require_signature()` 直接返回、区块链走旧的 `transact({'from': sender})`。也就是**和旧版行为完全一样**——这就是为什么旧测试还能通过。

---

## 第 3 部分：逐模块变迁（施工细节）

### 3.1 智能合约 `contracts/SecurityRegistry.sol`

#### 旧

```solidity
mapping(string => Security) private securities;
event SecurityIssued(string indexed isin, uint256 nominalValue, address indexed owner);
event SecurityTransferred(string indexed isin, address indexed oldOwner, address indexed newOwner);

#发行 Security                      ← ❌ Solidity 不认识 #，整个文件编译失败
function issueSecurity(...) public {  ← ❌ 任何地址都能发行
```

#### 新（共 4 处变化）

**变化 1：注释** `#` → `//`。

**变化 2：发行权限**

```solidity
address public issuer;                 // storage slot 1
constructor() { issuer = msg.sender; } // 部署者 = 发行人
modifier onlyIssuer() { require(msg.sender == issuer, "Only issuer can issue"); _; }
function issueSecurity(...) public onlyIssuer { ... }
```

**变化 3：events 让审计员能读回 ISIN**

```solidity
event SecurityIssued(bytes32 indexed isinKey, string isin, uint256 nominalValue, address indexed owner);
event SecurityTransferred(bytes32 indexed isinKey, string isin, address indexed oldOwner, address indexed newOwner);
emit SecurityIssued(keccak256(bytes(isin)), isin, nominalValue, owner);
```

为什么：`string indexed` 在 log 里**只保存 keccak256(isin)**，原字符串丢了。审计时要"列出所有证券并重放历史"，必须拿到原字符串。所以：
- `bytes32 indexed isinKey` → 用来**过滤**（查某一只证券的历史）
- `string isin`（不 indexed）→ 用来**读取**

**变化 4：DvP（Step 5）**

```solidity
struct Offer { address seller; address buyer; uint256 price; bool active; }
CashToken public cash;                  // slot 2
mapping(string => Offer) private offers; // slot 3

function setCashToken(address token) external;          // 只能 issuer，只能设置一次
function offerSecurity(string isin, address buyer, uint256 price) public;  // 卖方（当前 owner）
function acceptOffer(string isin) public;               // 买方：付款 + 交割在同一笔交易
function getOffer(string isin) public view returns (address, address, uint256, bool);
event OfferCreated(...); event Settled(...);
```

`acceptOffer` 的核心（重建时照这个顺序写）：

```solidity
Offer memory o = offers[isin];
require(o.active, "No active offer");
require(msg.sender == o.buyer, "Only the buyer can accept");
require(securities[isin].owner == o.seller, "Seller no longer owns the security");
cash.settlementTransfer(o.buyer, o.seller, o.price);   // 付款 leg（钱不够会 revert）
securities[isin].owner = o.buyer;                       // 交割 leg
delete offers[isin];
emit SecurityTransferred(...);  emit Settled(...);
```

任何一个 `require` 失败（包括 CashToken 里的余额检查），**整笔交易回滚**，不存在"付了钱没拿到证券"的中间状态。

#### storage 布局（篡改实验会用到，重建时**状态变量顺序不能乱**）

| slot | 变量 |
|---|---|
| 0 | `mapping(string => Security) securities` |
| 1 | `address issuer` |
| 2 | `CashToken cash` |
| 3 | `mapping(string => Offer) offers` |

新变量**只能加在后面**，否则 slot 0 会移动，篡改实验算出的位置就错了。

#### 重建清单
- [ ] 改注释，`python scripts/compile_contracts.py` 能编译过
- [ ] 加 `issuer` + `onlyIssuer`
- [ ] 改两个 event 的签名和两个 `emit`
- [ ] （Step 5）`import "./CashToken.sol";` + struct/变量/四个函数/两个 event

#### 坑
- 改了 event 签名后，**ABI 变了**：必须重新编译 + 重新部署 + **重启 blockchain API**（`get_client()` 用 `lru_cache` 缓存了旧合约对象）。`start_all.sh` 会自动做这三件事。

---

### 3.2 新合约 `contracts/CashToken.sol`

最小版"现金"，故意不是完整 ERC-20：

| 成员 | 作用 |
|---|---|
| `issuer` | 部署者，能 `mint` |
| `settlementAgent` | 只允许 SecurityRegistry 调用 `settlementTransfer` |
| `balanceOf` | 余额 |
| `setSettlementAgent(address)` | issuer 调用一次 |
| `mint(to, amount)` | issuer 发钱 |
| `transfer(to, amount)` | 普通转账 |
| `settlementTransfer(from, to, amount)` | 只有 agent 能调，用于 DvP |
| `_move` | `require(balanceOf[from] >= amount, "Insufficient cash")` |

**为什么不用 ERC-20 的 approve/transferFrom**：那样买方要先发一笔 `approve`，DvP 变成两笔交易。现在买方调用 `acceptOffer` 这笔交易本身就代表他同意付款（`msg.sender == o.buyer`），registry 再用 agent 权限扣钱——更简单，安全性不变。

---

### 3.3 编译与部署脚本

**`compile_contracts.py`**：

```python
# 旧: install_solc(SOLC_VERSION)        # 每次都联网下载
# 新:
if SOLC_VERSION not in [str(v) for v in get_installed_solc_versions()]:
    install_solc(SOLC_VERSION)
```

编译多个 `.sol` 时 `compile_standard` 的 sources 以文件名为 key，`import "./CashToken.sol"` 能被自动解析。

**`common.py`**：`save_deployment(name, address, block_number=0)`，JSON 变成 `{"address": ..., "block_number": ...}`。审计时 `get_logs(from_block=block_number)`，不用从 0 扫。

**`deploy_security_registry.py`**（整个重写，但逻辑简单）：

```python
registry = deploy("SecurityRegistry")
cash = deploy("CashToken")
registry.functions.setCashToken(cash.address).transact({"from": deployer})
cash.functions.setSettlementAgent(registry.address).transact({"from": deployer})
```

---

### 3.4 模式开关 `backend/config.py`（新）

```python
AUTH_MODE   = os.getenv('AUTH_MODE', 'signature')    # none | signature
AUDIT_MODE  = os.getenv('AUDIT_MODE', 'hashchain')   # none | log | hashchain
PG_LOCKING  = os.getenv('PG_LOCKING', 'for_update')  # for_update | none
ENABLE_TAMPER = os.getenv('ENABLE_TAMPER', '0') == '1'
ENABLE_FAULTS = os.getenv('ENABLE_FAULTS', '0') == '1'
def modes(): return {...}   # /health 会返回它
```

**重点**：值在**进程启动时**读取一次。要换模式必须**重启 API**（`AUTH_MODE=none scripts/start_all.sh`）。

`/health` 返回模式，实验脚本把它写进每一行数据（`mode` 列）和 `metadata.json`——以后看结果时永远知道数据是在什么配置下测的。

---

### 3.5 共享 Schema（`centralized_api/schemas.py`，另外两个 backend 直接 import）

| 类 | 旧 | 新 |
|---|---|---|
| `IssueRequest` | security_id, nominal_value, owner | 不变 |
| `TransferRequest` | sender, new_owner | **+ `signature: Optional[str]`** |
| `SecurityResponse` | security_id, nominal_value, owner | **+ `version: Optional[int]`**（区块链返回 None） |
| `PreparedPayload` | — | 🔵 `kind` ('message'/'tx'), `message`, `tx` |
| `TamperRequest` | — | 🔵 `security_id`, `kind`, `fake_owner` |
| `MintRequest` | — | 🔵 `to`, `amount` |
| `OfferRequest` | — | 🔵 `sender`(卖方), `buyer`, `price`, `signature` |
| `AcceptRequest` | — | 🔵 `sender`(买方), `signature`, `inject_fault` |

`signature` 对数据库是"消息签名"，对区块链是"整笔签好的交易"——**同一个字段，两种含义**，这样 client 和 schema 才能统一。

---

### 3.6 签名授权 `backend/auth.py`（新，数据库专用）

#### 概念（先弄懂这个）

- 以太坊账户 = 一对密钥。**私钥**签名，任何人都能用签名 + 原文**恢复出地址**。
- 所以后端不需要知道私钥，也不需要存密码：只要 `recover(消息, 签名) == 声称的 sender`，就证明请求确实来自持有私钥的人。
- EIP-191（`personal_sign`）是给"文本消息"签名的标准格式，`encode_defunct(text=...)` 就是在做这个包装。

#### 代码骨架

```python
def transfer_message(security_id, new_owner, version):
    return f'TRANSFER|{security_id}|{new_owner.lower()}|v{version}'
def offer_message(sid, buyer, price, version):  return f'OFFER|{sid}|{buyer.lower()}|{price}|v{version}'
def accept_message(sid, seller, price, version): return f'ACCEPT|{sid}|{seller.lower()}|{price}|v{version}'

def recover_signer(message, signature):
    return Account.recover_message(encode_defunct(text=message), signature=signature)  # 失败 → 401

def require_signature(message, signature, expected_signer):
    if AUTH_MODE == 'none': return              # 旧行为
    if not signature: raise 401 'Signature required'
    if recover_signer(...).lower() != expected_signer.lower(): raise 403
```

#### 设计要点
- 消息里**必须**包含：做什么（TRANSFER）、哪只证券、给谁、version。少任何一项都能被利用：
  - 少了 new_owner → 攻击者把收款人改成自己（功能矩阵 B5）
  - 少了 version → 旧签名能重放（B4）
- 地址统一 `.lower()` 再拼进消息，避免大小写（checksum）导致消息不一致。

---

### 3.7 SQLite backend（`backend/centralized_api/`）

#### 3.7.1 `repository.py`：事务方式的根本变化

**旧**：

```python
@contextmanager
def connect():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.execute('CREATE TABLE IF NOT EXISTS securities (...)')   # 每次请求都建表
    with con: yield con                                          # Python 默认的隐式事务
```

转让靠**一条**条件更新保证原子：`UPDATE ... WHERE security_id=? AND owner=?`。

**新**：

```python
def initialize():                       # app 启动时调用一次（app.py 的 lifespan）
    with connect(write=True) as con:
        for s in SCHEMAS: con.execute(s)
        _migrate(con)                   # 旧库没有 version 列就 ALTER TABLE 加上
    with connect(write=True, path=CASH_DB_PATH) as con: ...   # 现金库

@contextmanager
def connect(write=False, path=None):
    con = sqlite3.connect(str(path or DB_PATH), timeout=10, isolation_level=None)  # 自己管事务
    con.execute('PRAGMA busy_timeout=10000')
    try:
        con.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        yield con
        con.execute('COMMIT')
    except BaseException:
        con.execute('ROLLBACK'); raise
    finally:
        con.close()
```

**为什么必须改**：现在转让要"先读 version → 用它验签 → 再更新"，是**多条语句**。
- Python sqlite3 默认的隐式事务在第一条**写**语句时才加锁，读 version 那一刻没有锁 → 两个请求可能读到同一个 version。
- `BEGIN IMMEDIATE` 在事务**开头**就拿到 SQLite 唯一的写锁，整个"读-验-写-记事件"过程不会被别的写者插队。
- `isolation_level=None` 是为了关掉 Python 的自动事务，让我们手动 `BEGIN/COMMIT`。

其他新增函数：

| 函数 | 作用 |
|---|---|
| `fetch(con, sid)` | 现在多返回 `version`；内部用 `_rows()` 把结果转成 dict |
| `set_owner(con, sid, new_owner)` | `UPDATE ... owner=?, version=version+1` |
| `last_event(con)` | 最后一条事件 |
| `append_event(con, event_type, sid, ...)` | 追加事件；hashchain 模式下计算 `prev_hash` 和 `hash` |
| `history(con, sid)` / `all_events(con)` / `all_state(con)` | 审计用的查询 |
| `rehash_from(con, seq)` | 只给篡改实验用：从某条开始重算所有 hash |

`append_event` 的逻辑（重建时照写）：

```python
if AUDIT_MODE == 'none': return
last = last_event(con)
ev = dict(seq=(last['seq'] + 1) if last else 1, event_type=..., security_id=..., from_owner=...,
          to_owner=..., nominal_value=..., price=..., auth_message=..., signature=...,
          prev_hash=None, hash=None)
if AUDIT_MODE == 'hashchain':
    ev['prev_hash'] = last['hash'] if last else GENESIS     # GENESIS = '0' * 64
    ev['hash'] = event_hash(ev)                              # 见 3.10
con.execute('INSERT INTO ownership_events (...) VALUES (?, ...)', ...)
```

`seq = last + 1` 之所以安全，是因为调用它时一定在 `BEGIN IMMEDIATE` 里（全库只有一个写者）。

#### 3.7.2 `service.py`

**issue**：在 INSERT 之后追加 `append_event(con, 'issue', sid, to_owner=owner, nominal_value=...)`，**同一个事务**。

**transfer**（新的标准顺序，三个 backend 思路一致）：

```python
with connect(write=True) as con:                 # ① 加锁
    row = fetch(con, sid)                        # ② 读（含 version）
    if row is None: 404
    message = transfer_message(sid, new_owner, row['version'])
    require_signature(message, payload.signature, sender)   # ③ 认证：真是 sender 签的？
    if row['owner'].lower() != sender.lower(): 403          # ④ 授权：sender 是 owner？
    set_owner(con, sid, new_owner)                          # ⑤ 改状态
    repo.append_event(con, 'transfer', sid, from_owner=row['owner'], to_owner=new_owner,
                      auth_message=message if payload.signature else None,
                      signature=payload.signature)          # ⑥ 记历史（同一事务）
    return fetch(con, sid)
```

**认证（authentication）和授权（authorization）是两件事**：③ 证明"你是谁"，④ 判断"你有没有权"。B6 场景（Carol 用自己的签名转 Alice 的证券）就是 ③ 通过、④ 拒绝。

**为什么签名也存进事件**：审计员事后可以独立验证"每一次转让都是当时的 owner 本人授权的"——运营方就算能改数据库，也伪造不出 Alice 的签名（见 3.11 的 A3/A5）。

新增函数：`prepare_transfer`、`history`、`head`、`verify`、`tamper`（见 3.10、3.11）。

#### 3.7.3 `routes.py`

加了 `transfer-payload`、`history`、`/audit/*`、`/admin/tamper`、DvP 系列（完整列表见第 4 部分）。health 的 `system` 从 `'centralized'` 改成 `'sqlite'`（因为 PostgreSQL 也是 centralized，旧名字会混淆）。

#### 3.7.4 `app.py`

加了 `lifespan`，启动时调用 `initialize()`。

---

### 3.8 PostgreSQL backend（`backend/postgresql_api/`）

#### `database.py`
- `ensure_database(url)`：连到 `postgres` 库，`CREATE DATABASE` 如果不存在（需要 autocommit）。
- `initialize()` 里新增：`ALTER TABLE securities ADD COLUMN IF NOT EXISTS version ...`、`ownership_events`（`seq BIGSERIAL`）、索引、`offers`，以及现金库 `thesis_cash` 和它的 `balances` 表。
- 第二个 engine：`cash_engine`（`PGDATABASE_CASH`，默认 `thesis_cash`）。
- 连接池大小由 `PG_POOL_SIZE` 控制；`start_all.sh` 设成 20，因为并发实验有 16 个线程。

#### `repository.py`

**旧**：`transfer_locked(con, sid, sender, new_owner)` 一个函数做完"锁 + 检查 + 更新"。
**新**：拆开，因为验签必须插在中间：

```python
def lock(con, sid):       # SELECT ... FOR UPDATE，行锁持有到 COMMIT；不存在就 raise MissingSecurity
def set_owner(con, sid, new_owner):   # UPDATE owner, version=version+1
```

**`append_event` 和 SQLite 最大的不同**：PostgreSQL 允许**多个事务同时写**。两个转让（不同证券）可能同时读到同一个"最后 hash"，然后各自接在它后面——链就分叉了。解决：

```python
if AUDIT_MODE == 'hashchain':
    con.execute(text('SELECT pg_advisory_xact_lock(:id)'), {'id': 4242})   # 只串行化"追加"这一步，到 COMMIT 释放
    last = last_event(con)
    ev['seq'] = con.execute(text("SELECT nextval(pg_get_serial_sequence('ownership_events','seq'))")).scalar_one()
    ev['prev_hash'] = last['hash'] if last else GENESIS
    ev['hash'] = event_hash(ev)
    INSERT（带 seq）
else:   # log 模式不需要 hash，让 BIGSERIAL 自己生成 seq，不加锁
    INSERT（不带 seq）
```

**这就是 hash chain 的成本**：全局一条链 = 所有写入在这一点上排队。并发实验里看得到。

为什么用 advisory lock 而不是 `SELECT ... ORDER BY seq DESC LIMIT 1 FOR UPDATE`：后者在 READ COMMITTED 下，等锁之后只会重新检查**同一行**，不会重新找"现在的最后一行"，仍然可能分叉。

#### `service.py`

transfer 和 SQLite 同样的 ①–⑥，差别是 ① 用 `engine.begin()` + `repo.lock()`，以及 Step 4 的开关：

```python
if PG_LOCKING == 'for_update':
    row = repo.lock(con, sid)        # 正确
else:
    row = repo.fetch(con, sid)       # 故意不加锁 → 并发时可能双花
```

`verify()` 用 `REPEATABLE READ` 隔离级别读取事件表和状态表，保证两者来自**同一个快照**（否则读事件和读状态之间有新转让，会误报不一致）。

---

### 3.9 Blockchain backend（`backend/blockchain_api/`）

#### `client.py` 新增

```python
def build_unsigned_tx(fn, sender, gas=300_000):
    tx = fn.build_transaction({'from': sender, 'gas': gas,
                               'nonce': w3.eth.get_transaction_count(sender, 'pending')})
    tx.pop('from', None)              # 'from' 不属于要签名的内容
    return {k: (v.hex() if isinstance(v, bytes) else v) for k, v in tx.items()}   # 变成可 JSON 的 dict

def send_raw_tx(raw_tx_hex):
    tx_hash = w3.eth.send_raw_transaction(raw_tx_hex)       # 节点验签；重放 → "nonce too low"
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30, poll_latency=0.005)
    if receipt['status'] != 1: 409

def get_cash():   # 和 get_client() 一样，读 build/ 和 deployments/ 的 CashToken
```

⚠️ **`poll_latency=0.005` 非常重要**（`send_tx` 里也加了）。web3 默认每 100 ms 查一次 receipt，签名模式下几乎每笔都要多等一轮：转让测出来 136 ms，其中约 100 ms 是空等。改成 5 ms 后约 40 ms。

`gas` 写死 300000，没有调用 `estimate_gas`：estimate 本身要多一次 RPC，而且数据库那边也没有"预检查"，这样更对等。

#### `service.py`

**`_check_signed_tx(raw_hex, sender, expected_fn)`**：广播前检查三件事：

```python
raw = HexBytes(raw_hex)                                # ⚠️ 必须是 HexBytes，bytes 会报错
signer = Account.recover_transaction(raw)               # 1) 签名者 == sender
decoded = TypedTransaction.from_bytes(raw).as_dict()
decoded['to'] == 合约地址                               # 2) 发给的是我们的合约
Web3.to_hex(decoded['data']) == expected_fn._encode_transaction_data()   # 3) 调用内容完全一致
```

第 3 点防止"Alice 签的是转给 Bob，请求里却写转给 Carol"（B5）。即使不检查，节点也只会执行 Alice 真正签过的内容；检查的作用是让 API 返回明确的错误，而不是"成功地做了另一件事"。

**`_execute(fn, sender, signature)`**：transfer / offer / accept 共用：

```python
if AUTH_MODE == 'none':  return send_tx(fn, validate_sender(w3, sender))   # 旧行为：节点代签
if not signature:        raise 401
_check_signed_tx(signature, sender, fn)
return send_raw_tx(signature)
```

**issue** 仍由服务器用 `accounts[0]`（issuer，unlocked）发送——发行人就是运营方，这是合理的。

**审计相关**：
- `_events(isin=None)`：`SecurityIssued.get_logs(...) + SecurityTransferred.get_logs(...)`，按 `(blockNumber, logIndex)` 排序，转换成和数据库**同样字段**的 dict（`seq` 用区块号）。查单只证券时 `argument_filters={'isinKey': Web3.keccak(text=isin)}`。
- `history(sid)`、`head()`（最新区块号 + 区块 hash）、`verify(checkpoint, check_blocks)`：重放 events，对每只证券调用一次 `getSecurity` 比对 storage；可选逐块检查 `parentHash`；checkpoint 检查那个区块是否还在、hash 是否不变。
- 签名不需要审计：每个 event 都来自节点已经验过签名的交易。

health 里 `audit_mode` 固定显示 `'events'`（区块链总有事件日志，不受 `AUDIT_MODE` 影响）。

---

### 3.10 审计核心 `backend/audit.py`（新，两个数据库共用）

#### hash chain 是什么

```
事件1: hash1 = SHA256(GENESIS + 内容1)
事件2: hash2 = SHA256(hash1   + 内容2)
事件3: hash3 = SHA256(hash2   + 内容3)
```

改了事件 2 的任何字段 → hash2 对不上；就算重算 hash2，事件 3 的 `prev_hash` 又对不上……所以**想不被发现，就得从被改的那条开始重算到最后**。数据库运营方**做得到**（`rehash_from`），所以单靠 hash chain 防不住运营方——这正是实验 A3 要展示的；能防住的是**外部 checkpoint**（审计员之前存下的 head hash）和**签名**。

```python
HASHED_FIELDS = ('seq', 'event_type', 'security_id', 'from_owner', 'to_owner',
                 'nominal_value', 'price', 'auth_message', 'signature', 'prev_hash')
def event_hash(event):
    canonical = json.dumps({k: event.get(k) for k in HASHED_FIELDS}, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode()).hexdigest()
```

**canonical JSON**（固定字段、排序 key、无空格）保证同样的内容永远得到同样的 hash。

#### `verify(events, state_rows, hashchain, checkpoint, require_signatures)`：四项检查

| # | 检查 | 能发现什么 | problem kind |
|---|---|---|---|
| 1 | hash chain：每条的 `prev_hash` 等于上一条的 `hash`，且 `hash` 重算一致 | 历史被修改或删除（未重算时） | `broken_link`、`hash_mismatch` |
| 2 | 签名：每条 transfer/settle 的签名能恢复出正确的人，消息内容与事件一致 | 历史被改（即使重算了 hash）；运营方伪造转让 | `bad_signature`、`missing_signature` |
| 3 | 重放：从头按历史推演 owner，必须等于当前 `securities` 表 | 直接改状态；历史与状态不一致；双花 | `state_mismatch`、`invalid_transition`、`state_without_history`、`history_without_state` |
| 4 | checkpoint：审计员保存的那条事件还在，hash 不变 | 连 hash 一起重写、删除最新记录 | `checkpoint_mismatch` |

`_signature_ok(ev)`：
- `transfer`：签名者 == `from_owner`，消息里的 sid 和收款人与事件一致
- `settle`：`auth_message` 是 `OFFER...\nACCEPT...`，`signature` 是 `卖方签名,买方签名`；OFFER 必须由卖方签、ACCEPT 必须由买方签、两边价格一致
- 没有签名 → 返回 None；`require_signatures=True`（即 `AUTH_MODE=signature`）时，无签名本身就是问题

`head(last_event)` 返回 `{'seq', 'hash'}`。log 模式没有存 hash，就现场算一个，作为 checkpoint。

---

### 3.11 篡改接口 `POST /admin/tamper`（仅实验，`ENABLE_TAMPER=1`）

模拟**运营方/管理员**能直接做的事，不经过正常 API 逻辑：

| kind | SQLite / PostgreSQL 做了什么 | Blockchain 做了什么 |
|---|---|---|
| `state` | `UPDATE securities SET owner=fake` | `anvil_setStorageAt` 改合约 storage |
| `history` | 改最后一次转让事件的 `to_owner`，同时改状态 | 422 → "not possible" |
| `rewrite_redirect` | 同上 + `rehash_from()` | 422 |
| `rewrite_erase` | 删除最后一次转让事件，owner 改回去，version-1，`rehash_from()` | — |
| `rollback` | — | `anvil_rollback(1)` 删除最后一个区块 |
| `forge_transfer` | 直接改 owner + 追加一条**没有签名**的 transfer 事件 | `anvil_impersonateAccount(owner)` 后以 owner 身份发交易 |

区块链 `state` 的 storage 位置计算（重建时最容易错）：

```python
base = int.from_bytes(Web3.keccak(sid.encode() + (0).to_bytes(32, 'big')), 'big')  # mapping 在 slot 0
owner_slot = base + 2          # struct: isin(+0) nominalValue(+1) owner+exists(+2)
value = (1 << 160) | int(fake_owner, 16)    # owner 占低 20 字节，exists=true 紧跟其后
w3.provider.make_request('anvil_setStorageAt', [contract.address, hex(owner_slot), '0x' + value.to_bytes(32, 'big').hex()])
```

- `string` 作为 mapping 的 key：`keccak256(key 的原始字节 ++ slot 的 32 字节)`
- `string isin` 字段本身占 +0（短字符串直接存在这个 slot），所以 owner 在 +2

**结果解读**（`functional_matrix.py` A1–A5，见 LEARNING.md 的表）：签名 + 历史 + hash chain 让数据库在单一运营方场景下检测到大部分篡改；"删除最新记录"三方都只能靠 checkpoint；dev 节点能冒充账户，所以 A5 在区块链上反而检测不到——这说明区块链的保证依赖**多节点**和**节点不持有用户私钥**。

---

### 3.12 DvP：`backend/dvp_flow.py` + `*/dvp_store.py`（新）

#### 为什么数据库要用两个库
现实里证券登记机构和现金（银行）是**两个机构**，各自一个数据库，一个数据库事务**跨不了**两个库。这正是区块链（共享账本）有结构性优势的场景。

- SQLite：`data/http_centralized.db` + `data/http_centralized_cash.db`
- PostgreSQL：`thesis_securities` + `thesis_cash`

#### `dvp_flow.accept()` 的步骤（核心，照着重建）

```
0) 只读检查：offer 存在；sender 是 buyer；验买方 ACCEPT 签名；卖方仍是 owner 且 version 没变
1) 付款 leg（现金库，独立事务）：余额够 → 买方 -price，卖方 +price → COMMIT
   ── 如果 inject_fault=True 且 ENABLE_FAULTS=1：这里直接抛 500，模拟进程崩溃（不交割、不退款）
2) 交割 leg（证券库，独立事务）：加锁 → 再检查一遍卖方仍是 owner、version 未变、offer 还在
   → set_owner(buyer) → 删除 offer → append_event('settle', ..., 两个签名) → COMMIT
3) 如果 2) 失败（业务原因，比如卖方刚刚卖给了别人）：
   补偿事务（现金库）：卖方 -price，买方 +price，然后返回 409 "payment refunded by compensation"
```

这就是 **saga 模式**：没有全局事务，用"正向操作 + 补偿操作"近似原子性。它能处理**业务失败**，处理不了**崩溃**（崩溃后谁来执行补偿？需要额外的恢复日志——练习 5）。

#### 为什么拆成 flow + store
两个数据库的流程完全一样，只有 SQL 语法不同。所以：
- `dvp_flow.py`：流程写一次，只调用 `store.xxx()`
- `dvp_store.py`：每个 backend 提供同名方法：`securities_tx`、`cash_tx`、`fetch`、`lock`、`set_owner`、`get_offer`、`put_offer`、`delete_offer`、`balance`、`add_balance`

SQLite 的 `lock` 就是 `fetch`（`BEGIN IMMEDIATE` 已经锁了全库）；PostgreSQL 的 `lock` 是 `FOR UPDATE`，`balance` 也用 `FOR UPDATE`。

**PostgreSQL `add_balance` 的坑**：不能用 `INSERT ... ON CONFLICT DO UPDATE`——PostgreSQL 会先对"拟插入的行"（amount = -price）检查 `CHECK (amount >= 0)` 并失败。所以写成"先 UPDATE，rowcount 为 0 再 INSERT"。

#### 区块链一侧
`offer` / `accept` 都走 `_execute`。`accept` 遇到 `inject_fault`：在**广播之前**抛 500——因为区块链上唯一可能"崩溃"的位置就是那一笔交易之前或之后，没有中间状态。

---

### 3.13 客户端 `client/`

#### `accounts.py`
从 Anvil 的公开助记词推导私钥：`Account.from_mnemonic(MNEMONIC, account_path=f"m/44'/60'/0'/0/{i}")`。三个 backend 用**同一批地址**；第 0 个是 issuer/Alice，1 是 Bob，2 是 Carol。

#### `sdk.py`：`BackendClient`

| 方法 | 作用 |
|---|---|
| `call(method, path, json, params)` | 统一发请求，返回 `Call(status, body, ms, prepare_ms)`；网络错误返回 status=0 |
| `health()`、`modes`、`auth_mode` | 读取 backend 模式（缓存） |
| `issue` / `get` | 同旧 |
| `prepare_transfer` / `sign` / `submit_transfer` | 三步走的三个零件（攻击场景需要单独调用它们） |
| `transfer(sid, new_owner, sender)` | 正常转让：none 模式 1 个请求；signature 模式 prepare → sign → submit，`ms` 是总时间 |
| `history` / `head` / `verify(checkpoint)` / `tamper` | 审计 |
| `mint` / `cash_balance` / `get_offer` / `offer` / `accept` | DvP，内部用 `_signed_call` |

`sign(payload, signer)`：`kind == 'message'` → `sign_message`；`kind == 'tx'` → `sign_transaction`，返回 `Web3.to_hex(...)`。⚠️ 新版 hexbytes 的 `.hex()` 不带 `0x`，所以统一用 `Web3.to_hex`。

`requests.Session` 保持 keep-alive；**多线程时每个线程一个 client**（concurrency.py 里用 `threading.local`）。

---

### 3.14 实验 `experiments/v2/`

| 文件 | 类型 | 做什么 | 关键输出 |
|---|---|---|---|
| `common.py` | 工具 | `new_run_dir`、`clients()`（检查 health）、`write_csv`、`write_metadata`、`backend_mode` | `results/v2/<exp>/<时间戳>/` |
| `baseline.py` | 统计 | 顺序执行 issue→read→transfer→read；有 warmup；每轮随机打乱系统顺序 | `raw.csv`（含 `prepare_ms`） |
| `functional_matrix.py` | **确定性** | 用 `@scenario(group, expected)` 注册场景：B1–B6、A0–A5、D1–D4；每个场景每个系统跑一次 | `matrix.csv`、`matrix.md` |
| `audit_scaling.py` | 统计 | 历史长度逐级增长，测 `verify_all` 和 `history_one` | `raw.csv` |
| `concurrency.py` | 统计 | workers × 冲突组 g；每只证券独立 owner；批后检查不变量 | `raw.csv`、`batches.csv`、`audit_after.txt` |
| `dvp.py` | 统计 | 按 `--crash`/`--race` 概率生成**同一份计划**给所有系统；检查两个账本是否一致 | `raw.csv`（outcome） |
| `analyze.py` | 工具 | 任意 raw.csv 按 `--by` 分组汇总 n、成功率、mean/median/p95/stdev | `summary.csv` |

**functional_matrix 的写法**（加新场景只要写一个函数）：

```python
@scenario('B', 'rejected')                      # 组别、安全系统应有的结果
def b2_impersonation_without_signature(c):
    """Carol sends {sender: Alice, new_owner: Carol} without any signature."""   # 自动成为表格描述
    sid = fresh(c)
    return outcome(c.submit_transfer(sid, ALICE.address, CAROL.address, signature=None))
```

A 组通用的 `detection()`：篡改 → 先做**内部**审计，只看和本证券有关的 problem → 没有就带 checkpoint 再审计一次 → 返回 `detected` / `checkpoint-only` / `undetected` / `not possible`。

**concurrency 的不变量**：每只证券恰好 1 次成功（>1 = `double_success`）；最终 owner 等于成功那次的收款人；历史条数 = 1 + 成功次数。

---

### 3.15 启动脚本

**`scripts/start_all.sh`**：
1. 设置默认环境变量（模式开关、`PG_POOL_SIZE=20`、`ANVIL_ACCOUNTS=60`）
2. `FRESH=1`：停服务、杀 Anvil、删 SQLite 文件、`DROP DATABASE` 两个 PG 库
3. Anvil 没在跑就启动（`--accounts 60`，并发实验需要很多独立账户）
4. 编译 + 部署合约
5. 用 `uvicorn` 后台启动三个 API，日志写到 `logs/`
6. 轮询 `/health` 直到可用，再打印结果

**`run_all_experiments.sh`**：按论文结构依次跑矩阵（5 种配置）、baseline（4 种）、并发（3 种）、audit scaling、DvP，每块之前 `FRESH=1`。`QUICK=1` 是小规模版本（约 8–10 分钟）。

---

### 3.16 UI `ui/app.py`

只用 `client/sdk.py`，和实验走同一条路径。侧边栏选择 backend 并显示它的模式；4 个 tab：

1. **Securities**：issue / transfer（用所选人的私钥签名）/ read / history（地址显示成人名）
2. **Attacks & audit**：Carol 冒充、各种 tamper、保存 checkpoint（`st.session_state`）、完整审计
3. **DvP settlement**：mint、余额、offer、accept（可勾选注入崩溃）
4. **Experiments**：用 `subprocess` 运行 `experiments/v2/*.py`，显示输出、matrix 或汇总表 + 柱状图

Streamlit 每次点击按钮都会**从头重新执行整个脚本**，所以跨点击要保留的东西（checkpoint）必须放进 `st.session_state`。

---

### 3.17 测试

- 旧测试：一行没改。它们发送无签名的 transfer，所以需要 `AUTH_MODE=none` 启动；在这个模式下全部通过——这验证了 v2 的"兼容开关"确实等于旧行为。
- `tests/test_v2_api.py`：pytest，`@pytest.fixture(params=SYSTEMS)` 让每个测试自动跑三个系统；依赖模式的测试用 `pytest.skip`。

---

## 第 4 部分：API 全表（旧 vs 新）

三个 backend 的路径**完全相同**。

| 方法 | 路径 | 旧 | 新 | 说明 |
|---|---|---|---|---|
| GET | `/health` | ✓ | 🟡 | 额外返回 `auth_mode`、`audit_mode`、`pg_locking`、`tamper_enabled`、`faults_enabled` |
| POST | `/securities` | ✓ | 🟡 | 发行；同时写 issue 事件 |
| GET | `/securities/{id}` | ✓ | 🟡 | 多返回 `version` |
| GET | `/securities/{id}/transfer-payload?sender&new_owner` | | 🔵 | 返回待签内容 |
| POST | `/securities/{id}/transfer` | ✓ | 🟡 | body 多了 `signature` |
| GET | `/securities/{id}/history` | | 🔵 | 所有权历史；`AUDIT_MODE=none` 时返回 501 |
| GET | `/audit/head` | | 🔵 | `{seq, hash}`，作为 checkpoint 保存 |
| GET | `/audit/verify?checkpoint_seq&checkpoint_hash[&check_blocks]` | | 🔵 | 完整审计报告 |
| POST | `/admin/tamper` | | 🔵 | 仅实验 |
| POST | `/cash/mint` | | 🔵 | DvP |
| GET | `/cash/{account}` | | 🔵 | DvP |
| GET | `/securities/{id}/offer` | | 🔵 | DvP |
| GET | `/securities/{id}/offer-payload?sender&buyer&price` | | 🔵 | DvP |
| POST | `/securities/{id}/offer` | | 🔵 | DvP（卖方签名） |
| GET | `/securities/{id}/accept-payload?sender` | | 🔵 | DvP |
| POST | `/securities/{id}/accept` | | 🔵 | DvP（买方签名，可 `inject_fault`） |

**HTTP 状态码约定**：201 发行成功；401 缺少签名或签名格式错误；403 签名者不对 / 不是 owner / 功能被关闭；404 不存在；409 冲突（已存在、交易被拒或 revert、卖方已不是 owner、DvP 补偿）；422 参数不合法或不支持的 tamper kind；500 注入的崩溃；501 未启用审计。

---

## 第 5 部分：数据结构全表（表结构、合约 storage）

### SQLite / PostgreSQL：`securities`

| 列 | 旧 | 新 |
|---|---|---|
| security_id (PK) | ✓ | ✓ |
| nominal_value | ✓ | ✓ |
| owner | ✓ | ✓ |
| version | | 🔵 每次转让 +1，写进签名消息 |

### 🔵 `ownership_events`（证券库）

| 列 | 含义 |
|---|---|
| seq | 序号（SQLite：手动 last+1；PG：BIGSERIAL / nextval） |
| event_type | `issue` / `transfer` / `settle` |
| security_id | 索引 `idx_events_security` |
| from_owner / to_owner | issue 时 from 为空 |
| nominal_value | 只有 issue 有 |
| price | 只有 settle 有 |
| auth_message / signature | 被签名的原文和签名（settle 是两段拼接） |
| prev_hash / hash | 只在 hashchain 模式下有值 |
| created_at | 写入时间（**不参与 hash**） |

### 🔵 `offers`（证券库）
`security_id (PK), seller, buyer, price, version, message, signature`

### 🔵 `balances`（**现金库**，另一个文件 / 另一个数据库）
`account (PK), amount CHECK (amount >= 0)`

### 合约 storage
见 3.1 的表（slot 0–3）。

---

## 第 6 部分：自己重建的路线图（按顺序 + 每步验证命令）

建议从旧 zip 新开一个分支，严格按顺序做，每一步**验证通过再往下**。

### 阶段 1：地基（对应 Step 1）
1. 修合约注释，加 issuer；部署脚本保存 block_number。
   验证：`cd scripts && python compile_contracts.py && python deploy_security_registry.py`
2. 写 `client/accounts.py`、`client/sdk.py`（先只有 call / health / issue / get / transfer）。
3. 写 `experiments/v2/common.py`、`baseline.py`、`analyze.py`。
4. 写 `scripts/start_all.sh`（可以先手动启动三个 uvicorn）。
   验证：`python experiments/v2/baseline.py --runs 10` → 0 failed；`analyze.py` 能出表。

### 阶段 2：签名（Step 2）
5. `backend/config.py`（先只有 AUTH_MODE）、`backend/auth.py`。
6. schemas 加 `signature`、`version`、`PreparedPayload`。
7. SQLite：`connect(write=True)` + `BEGIN IMMEDIATE`；`initialize()` + lifespan；`version` 列；`prepare_transfer`；新 transfer 顺序。
8. PostgreSQL：`lock()` / `set_owner()` 拆分；`version` 列；同样的 transfer 顺序。
9. Blockchain：`build_unsigned_tx`、`send_raw_tx`、`_check_signed_tx`、`_execute`。
10. SDK：`prepare_transfer` / `sign` / `submit_transfer`，`transfer()` 根据 `auth_mode` 选择路径。
11. `functional_matrix.py` 的框架 + B1–B6。
    验证：`AUTH_MODE=none` 和 `AUTH_MODE=signature` 各跑一次矩阵，结果应与 LEARNING.md 一致；旧测试在 none 模式下通过。

### 阶段 3：审计（Step 3）
12. 合约 events 改成 `isinKey + isin`（重新编译、部署、重启）。
13. `backend/audit.py`：`event_hash`、`verify`（先做重放检查，再加 hash、签名、checkpoint）、`head`。
14. 两个数据库：`ownership_events` 表、`append_event`（PG 用 advisory lock）、history / head / verify 路由。
15. 区块链：`_events`、history / head / verify。
16. tamper：先做 `state`（三方），再做数据库的 `history` / `rewrite_*` / `forge_transfer` 和区块链的 `rollback` / `forge_transfer`。
17. 矩阵 A0–A5、`audit_scaling.py`。
    验证：`FRESH=1` 后在 4 种 AUTH/AUDIT 组合下跑矩阵 A 组。

### 阶段 4：并发（Step 4）
18. `PG_LOCKING` 分支；`PG_POOL_SIZE`。
19. `concurrency.py`（`threading.local` 客户端、不变量检查）。
    验证：默认配置 double=0；`PG_LOCKING=none` 时 PostgreSQL 出现 double>0，且 `verify` 报 `invalid_transition`。

### 阶段 5：DvP（Step 5）
20. `CashToken.sol`、合约 offer / accept、部署时互相关联。
21. `auth.py` 加两个消息；`audit.py` 支持 settle 的双签名。
22. `dvp_flow.py` + 两个 `dvp_store.py` + 路由；区块链 DvP service + 路由。
23. SDK DvP 方法；矩阵 D1–D4；`dvp.py`。
    验证：D4 时数据库 `paid_not_delivered`、区块链 `consistent`。

### 阶段 6：UI 和收尾
24. `ui/app.py`；`tests/test_v2_api.py`；`run_all_experiments.sh`。
    验证：`pytest -q tests/test_v2_api.py`；`QUICK=1 scripts/run_all_experiments.sh` 无报错。

---

## 第 7 部分：常见坑与排错

| 现象 | 原因 | 解决 |
|---|---|---|
| 合约编译失败 | `#` 注释 | 改成 `//` |
| 改合约后 API 报 ABI / event 相关错误 | blockchain API 缓存了旧合约（`lru_cache`） | 重新部署后**重启 API**（`start_all.sh` 会做） |
| `Malformed signed transaction: expected Hexbytes` | 把 `bytes` 传给了 `TypedTransaction.from_bytes` | 用 `HexBytes(raw_hex)` |
| 签名长度不对、少 `0x` | hexbytes ≥ 1.0 的 `.hex()` 不带前缀 | 用 `Web3.to_hex()` |
| 区块链延迟莫名多出约 100 ms | receipt 默认轮询间隔 100 ms | `poll_latency=0.005` |
| PG：`balances_amount_check` 失败 | `ON CONFLICT` 先检查了拟插入的负数行 | 先 UPDATE，rowcount 为 0 再 INSERT |
| PG：hash chain 分叉 | 并发事务读到同一个 last hash | `pg_advisory_xact_lock` |
| SQLite：`database is locked` | 写锁等待超时 | `busy_timeout`；`BEGIN IMMEDIATE` 让等待发生在开头 |
| SQLite 里 `"issue"` 被当成列名 | SQL 里双引号表示标识符 | 字符串用单引号 `'issue'` |
| 审计一直报以前的问题 | tamper 实验留下的问题数据 | 正式实验前 `FRESH=1` |
| 并发实验里区块链出现大量 nonce 错误 | 多只证券共用一个 owner | 每只证券用独立账户（Anvil `--accounts 60`） |
| PG 并发时报连接池超时 | 默认连接池只有 5 + 5 | `PG_POOL_SIZE=20` |
| 旧测试失败 | 它们不带签名 | 用 `AUTH_MODE=none` 启动 |
| 区块链转让在 none 模式下也"成功冒充" | Anvil 的账户是 unlocked | 这是预期结果，正好是实验要展示的 |
| `/history` 返回 501 | `AUDIT_MODE=none` | 预期行为 |

---

## 附录：术语小词典

| 术语 | 一句话解释 |
|---|---|
| authentication（认证） | 证明"你是谁"——这里靠签名 |
| authorization（授权） | 判断"你有没有权做这件事"——这里是"是不是当前 owner" |
| EIP-191 / personal_sign | 以太坊给文本消息签名的标准格式 |
| recover（恢复签名者） | 由"消息 + 签名"算出签名者地址，不需要私钥 |
| nonce | 账户发出的交易序号，每个只能用一次，用来防重放 |
| replay（重放） | 把截获的旧签名或旧交易再提交一次 |
| unlocked account | 私钥存放在节点里，节点可以替这个账户签名（只有开发节点会这样） |
| impersonate | Anvil 的作弊接口：无需私钥，直接以任意账户身份发交易 |
| hash chain | 每条记录都包含上一条记录的 hash，改动任何一条都会破坏后面的链接 |
| checkpoint | 审计员在外部保存的某一时刻的 head hash，用来发现"连 hash 一起重写"的篡改 |
| replay（审计意义上的重放） | 从第一条历史开始推演状态，与当前状态比对 |
| advisory lock | PostgreSQL 的应用层锁，锁的是一个数字，不是某张表或某一行 |
| `BEGIN IMMEDIATE` | SQLite 在事务开始时就获取写锁 |
| `SELECT ... FOR UPDATE` | PostgreSQL 锁住选中的行，直到事务结束 |
| lost update / double spend | 并发时两个请求都基于旧状态成功了 |
| DvP | delivery versus payment：交割和付款要么同时完成，要么都不发生 |
| saga / compensation | 没有全局事务时，用"正向操作 + 补偿操作"近似原子性 |
| automine | Anvil 每收到一笔交易就立即出块 |
| canonical JSON | 固定的序列化方式，保证同样的内容得到同样的 hash |
