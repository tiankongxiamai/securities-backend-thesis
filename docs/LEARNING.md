# 学习指南：从 Step 0 到 v2

这个版本以你上传的原始代码为 **Step 0**，之后每个 step 是一个 git commit。
建议的学习方法是一次只看一个 step：

```bash
git log --oneline                 # 7 个 step 的列表
git show --stat <commit>          # 这个 step 改了哪些文件
git show <commit> -- backend/     # 只看 backend 的改动
git diff a56ea36 HEAD -- contracts/SecurityRegistry.sol   # 合约：原始版 vs 最终版
git checkout <commit>             # 回到某一步亲手运行（看完用 git checkout master 回来）
```

每个 step 后面都有一个**练习**。建议先自己写，再和下一个 step 的代码对比。

---

## 0. 运行环境

| 需要 | 说明 |
|---|---|
| Python ≥ 3.10 | `pip install -r requirements.txt` |
| Anvil (Foundry) | `curl -L https://foundry.paradigm.xyz \| bash && foundryup` |
| PostgreSQL | 本地运行，默认用户 `postgres`，可以用 `PGUSER/PGPASSWORD/PGHOST/PGPORT` 修改 |

```bash
FRESH=1 scripts/start_all.sh    # 启动 anvil、编译部署合约、启动 3 个 API (8000/8001/8002)
streamlit run ui/app.py          # 前端，浏览器打开 http://localhost:8501
pytest -q tests/test_v2_api.py   # 集成测试
scripts/stop_all.sh
```

`FRESH=1` 会清空 SQLite 文件和 PostgreSQL 数据库，并重启 Anvil。**每次正式实验前都用它启动**，因为篡改实验会在数据里留下"问题"。

### 模式开关（启动时用环境变量设置）

| 变量 | 取值 | 含义 |
|---|---|---|
| `AUTH_MODE` | `none` / `signature`（默认） | `none` 等于原始 prototype：请求里写谁是 sender 就算谁 |
| `AUDIT_MODE` | `none` / `log` / `hashchain`（默认） | 数据库是否保存历史，以及是否用 hash chain 连接历史记录 |
| `PG_LOCKING` | `for_update`（默认） / `none` | `none` 故意不加锁，用来演示双花 |
| `ENABLE_TAMPER` / `ENABLE_FAULTS` | `1` / `0` | 是否开放实验专用的篡改和故障注入接口 |

例如 `AUTH_MODE=none AUDIT_MODE=none scripts/start_all.sh` 时，系统的行为和原始版本一样。

同一套代码，每个开关只打开或关闭**一项 guarantee**。所以可以测量"同一个 backend 加上保证 X 之后，成本增加多少"，也就是论文里的 *cost of guarantees*。

---

## Step 1 — 统一测量路径

**改了什么**
- `contracts/SecurityRegistry.sol`：`#` 注释改成 `//`（原来的文件编译不过）。加了 `issuer` 和 `onlyIssuer`，原来任何地址都可以发行证券。
- `scripts/compile_contracts.py`：已经安装过 solc 就不再下载。
- `scripts/deploy_security_registry.py` 和 `common.py`：部署时额外保存 `block_number`，auditor 从这个区块开始扫描 events。
- 新增 `client/sdk.py`：所有实验、测试和 UI **只通过这个 HTTP client** 访问 backend。
- 新增 `client/accounts.py`：从 Anvil 的 mnemonic 推导出私钥，三个 backend 使用同一批地址。
- 新增 `experiments/v2/baseline.py`：一个脚本、一个 CSV，覆盖三个系统，替代原来的 `http_benchmark.py` 和 `postgresql_http_benchmark.py`。
- 新增 `experiments/v2/analyze.py`：通用的统计汇总（mean、median、p95、stdev）。

**为什么**：`phase6/scaling_benchmark.py` 里，SQLite 是进程内直接调用，区块链却要经过 RPC，两者的测量路径不一样。v2 的所有数字都走 `client → HTTP → FastAPI → 存储` 这一条路径。

**练习 1**：给三个 backend 都加上 `GET /securities?owner=0x...`，列出某个地址持有的所有证券。数据库写一条 SQL 就行。区块链上不能遍历 mapping，要怎么办？（提示：看 Step 3 里的 events。）

---

## Step 2 (B) — 授权：prepare → sign → submit

**核心问题**：原来的 `TransferRequest` 里，`sender` 只是一个字符串，任何人都能冒充 Alice。
区块链的版本其实也一样：Anvil 的账户是 *unlocked* 的，`transact({'from': alice})` 是**节点**替 Alice 签名。

**新的流程（三个 backend 相同）**
1. `GET /securities/{id}/transfer-payload?sender=..&new_owner=..`
   - 数据库返回要签名的文本：`TRANSFER|sid|new_owner|v{version}`
   - 区块链返回一笔未签名的交易（包含 nonce、gas、data）
2. client 在本地用**私钥**签名（`client/sdk.py: sign()`），私钥不会发给任何人。
3. `POST /securities/{id}/transfer`，请求里带上 `signature`
   - 数据库：`backend/auth.py` 从签名恢复出签名者地址，和 sender 比较
   - 区块链：`_check_signed_tx()` 检查签名者和调用内容，然后 `send_raw_transaction`，由节点验证签名

**防重放**：数据库表加了 `version` 列，每转让一次加 1，而且 version 写在签名的消息里，所以旧签名不能再用。区块链上起这个作用的是 nonce。

**顺带的结构变化（值得仔细看 diff）**
- SQLite：原来的 `UPDATE ... WHERE owner=?` 一条语句就保证了原子性。现在要先读 version，再验签，再更新，所以改用 `BEGIN IMMEDIATE`，从事务一开始就拿到写锁（`repository.connect(write=True)`）。
- PostgreSQL：`transfer_locked()` 拆成了 `lock()`（`SELECT ... FOR UPDATE`）和 `set_owner()`，验签放在这两步之间。

**实验**：`experiments/v2/functional_matrix.py` 的 B1–B6 场景（冒充、用自己的 key 冒充、重放、篡改收款人、非 owner）。

**练习 2**：给签名消息加一个过期时间（`...|exp{unix_time}`），过期的签名返回 401。区块链上有没有对应的机制？

---

## Step 3 (A) — 审计与完整性

**数据库**
- 新表 `ownership_events`：每次 issue 或 transfer 都追加一条，而且和状态修改在**同一个事务**里完成，所以历史和状态不可能不一致。
- `AUDIT_MODE=hashchain`：`hash = SHA-256(prev_hash + 事件内容)`，代码在 `backend/audit.py: event_hash()`。
- PostgreSQL 支持多个事务并发写入，两笔转让可能读到同一个"最后的 hash"，导致链分叉。所以追加事件时要用 `pg_advisory_xact_lock` 串行化，这是 hash chain 的成本，在并发实验里看得到。

**区块链**
- 原来的 `string indexed isin` 在 log 里只保存 `keccak256(isin)`，auditor 读不回 ISIN 本身。现在改成 `bytes32 indexed isinKey`（用于过滤）加上 `string isin`（用于读取）。

**新接口（三个 backend 相同）**
- `GET /securities/{id}/history`
- `GET /audit/head`：auditor 把返回值存为 checkpoint
- `GET /audit/verify?checkpoint_seq=..&checkpoint_hash=..`：检查 hash chain、签名、replay(history) 是否等于当前状态，以及 checkpoint
- `POST /admin/tamper`（仅用于实验），模拟运营方能做的事：

| kind | 数据库 | 区块链（单个 Anvil 节点） |
|---|---|---|
| `state` | 直接用 SQL 改 owner | `anvil_setStorageAt` 直接改合约 storage |
| `history` | 修改历史记录中的收款人 | 不可能（区块内容无法修改） |
| `rewrite_redirect` | 同上，并且重新计算 hash chain | 不可能 |
| `rewrite_erase` / `rollback` | 删除最后一次转让，并重算 hash | `anvil_rollback` 删除最后一个区块 |
| `forge_transfer` | 运营方自己写入一条"正常"的转让记录 | `anvil_impersonateAccount`（只有 dev 节点能做到） |

storage 位置的计算方法：`keccak256(bytes(isin) . uint256(slot 0))`，struct 的第 3 个字段（+2）存放 owner 和 exists，见 `blockchain_api/service.py: tamper()`。

**练习 3**：实现 `GET /audit/verify?security_id=...`，只审计一只证券。在 hash chain 模式下，为什么只检查这一只证券的事件是不够的？

---

## Step 4 (C) — 并发

`experiments/v2/concurrency.py`
- `--workers`：同时发请求的线程数
- `--group g`：每只证券同时收到 g 个转让请求，只允许其中一个成功
- 每个 batch 结束后检查不变量：恰好一次成功（多于一次即双花）、最终 owner 正确、历史记录条数正确
- 每只证券使用**不同的 owner 账户**。原因：区块链上同一个账户的交易按 nonce 排序，共用 owner 会产生和冲突无关的 nonce 碰撞
- `PG_LOCKING=none`：故意去掉 `FOR UPDATE`，就能测到双花，而且 `/audit/verify` 会报告 `invalid_transition`

**练习 4**：把 `error_class` 的分布（not_owner、stale_signature、nonce_conflict……）按 backend 画成堆叠柱状图。它说明了三种系统拒绝冲突请求的**机制**各不相同。

---

## Step 5 (D) — DvP（delivery versus payment）

- 区块链：新增 `CashToken.sol`。`SecurityRegistry.offerSecurity()` 由卖方调用，`acceptOffer()` 由买方调用，付款和交割在**同一笔交易**里完成，任何一个 `require` 失败都会全部回滚。
- 数据库：证券登记和现金账本分属两个机构，所以是**两个数据库**（SQLite 两个文件；PostgreSQL 是 `thesis_securities` 和 `thesis_cash`）。流程写在 `backend/dvp_flow.py`：
  1. 付款 leg 提交
  2. 交割 leg 提交；失败时用补偿事务退款（saga pattern）
  3. 进程在两个 leg 之间崩溃时无法补偿，结果就是"付了款没交割"
- 每个 backend 只提供它需要的 SQL 操作（`dvp_store.py`），流程本身只写一次。这是 repository / adapter pattern 的一个例子。
- 审计时，`settle` 事件要同时验证卖方（OFFER）和买方（ACCEPT）两个签名。

**练习 5**：给现金账本加一张 `cash_journal` 表，再写一个 recovery job：找出付了款却没有对应 `settle` 事件的记录，自动退款。这就是现实中处理崩溃的办法，你会看到它增加了多少复杂度。

---

## Step 6 — UI 和测试

- `ui/app.py`（Streamlit）有 4 个 tab：Securities、Attacks & audit（伪造、篡改、checkpoint、审计）、DvP、Experiments（直接运行实验脚本并显示汇总表和图表）。
- `tests/test_v2_api.py` 适用于所有模式，依赖特定模式的检查会自动 skip。原来的测试在 `AUTH_MODE=none` 下仍然全部通过。

---

## 实验和论文结构的对应

`scripts/run_all_experiments.sh` 会把所有实验完整跑一遍（`QUICK=1` 是小规模的检查版）。

| 论文部分 | 脚本 | 输出 |
|---|---|---|
| Part 1 功能分析（确定性） | `functional_matrix.py`，每种配置跑一次 | `matrix.md` 表格 |
| Part 2a 保证的成本 | `baseline.py`，在不同 AUTH/AUDIT 模式下运行 | 每种操作的延迟分布 |
| Part 2b 并发 | `concurrency.py` | `batches.csv`（吞吐量、违反次数）和 `raw.csv` |
| Part 2c 审计成本 | `audit_scaling.py` | verify 和 history 延迟随历史长度的变化 |
| Part 2d DvP | `dvp.py` | 各类 outcome 的计数和 accept 延迟 |

汇总命令：`python experiments/v2/analyze.py results/v2/<exp>/<tag> --by system mode ...`

### 我在沙盒里测到的功能矩阵（`AUTH_MODE=signature`，`AUDIT_MODE=hashchain`）

| 场景 | SQLite | Blockchain | PostgreSQL |
|---|---|---|---|
| B2–B5 冒充、重放、篡改收款人 | 拒绝 | 拒绝 | 拒绝 |
| A1 直接修改当前状态 | 检测到 | 检测到 | 检测到 |
| A2/A3 修改历史（包括重算 hash） | 检测到（签名不匹配） | 不可能 | 检测到 |
| A4 删除最后一次转让 | 只有 checkpoint 能发现 | 只有 checkpoint 能发现 | 只有 checkpoint 能发现 |
| A5 运营方伪造转让 | 检测到（缺少签名） | **检测不到**（dev 节点可以 impersonate） | 检测到 |
| D4 结算中途崩溃 | 付了款没交割 | 一致 | 付了款没交割 |

在 `AUTH_MODE=none AUDIT_MODE=none`（等于原始 prototype）下，数据库在 A 组全部"检测不到"，B 组全部"接受"。

**解读（可以作为讨论部分的起点）**
1. 数据库加上签名、历史记录和 hash chain 之后，在**单一运营方**的场景下，大部分完整性保证可以达到和单节点区块链相同的水平。区别在于：区块链的保证由协议提供，数据库的保证靠应用代码实现。
2. 有两种攻击两边都只能靠外部 checkpoint 发现：删除或回滚最新记录，以及（在 dev 节点上）冒充账户。这两点正好说明，区块链真正的价值来自**多个独立节点**，这是单节点 prototype 测不出来的，应该在论文里定性讨论。
3. 只有在跨机构结算（D4）时，单节点区块链也表现出结构性优势：中间状态根本不存在。

### 已知局限（请写进论文的 threats to validity）
- 所有组件跑在一台机器上，绝对的 TPS 没有代表性，只适合横向比较。
- 签名和验签都在 Python 中完成（eth-account），速度慢。DB 审计的时间主要花在签名恢复上。
- Anvil 默认 automine：每笔交易立即出块，没有真实的出块间隔。可以用 `anvil --block-time 1` 做对比。
- Anvil 带有 cheat RPC（`setStorageAt`、`rollback`、`impersonate`），生产网络节点没有这些接口。
- DvP 数据库一侧没有实现崩溃恢复（练习 5）。
- **测量陷阱（已修复，值得写进方法部分）**：web3 的 `wait_for_transaction_receipt` 默认每 100 ms 才查询一次。
  签名模式下的 `send_raw_transaction` 返回时交易往往还没出块，所以每次都要多等一个轮询周期：
  转让延迟测出来是 136 ms，其中约 100 ms 纯粹是等待。现在 `poll_latency=0.005`，测得约 37 ms。
  教训：**benchmark 测到的可能是客户端库的配置，而不是系统本身。**
