# 几乎肯定会被问到的问题（导师讨论 / 答辩准备）

> 每题包括：**英文问题**（答辩时多半用英文）→ **中文要点** → **一句英文回答骨架**。
> 回答时尽量用你自己正式实验的数字替换示例；这里引用的数字只来自沙盒里的快速运行，**只能说明趋势**。
> 建议：每学完一个 Step，就回来把对应的题目用自己的话回答一遍，答不上来就说明那一段还要再看。

---

## A. 选题与定位

### A1. Why compare a blockchain with databases at all? Isn't it obvious that the database is faster?
- 是的，速度上数据库更快，这本来就在预期之内，所以速度不是本研究的核心问题。
- 核心问题是：两者提供的**保证不同**。比较的是"每项保证花多少代价"，以及"哪些保证数据库补建得了、哪些补建不了"。
- 骨架：*"Speed alone is not the interesting question, because the systems provide different guarantees. My thesis asks what each guarantee costs and which guarantees a database can or cannot replicate."*

### A2. What is your contribution beyond existing benchmarks such as BLOCKBENCH?
- 现有 benchmark 多是通用 workload、以吞吐量为主。
- 你的贡献：① 证券登记这个具体场景；② 以功能保证为核心的比较框架；③ 可逐项开关保证的 prototype，可以测"同一个系统加上某项保证的成本"；④ 确定性的功能矩阵（攻击、篡改、故障）；⑤ 明确界定单节点区块链能证明什么、不能证明什么。
- 骨架：*"Instead of a generic throughput benchmark, I compare functional guarantees for one concrete domain, and I measure the cost of each guarantee by switching it on and off in the same system."*

### A3. What are your research questions?
- RQ1 功能性质（原生提供 / 可以补建 / 无法补建）；RQ2 保证的成本；RQ3 并发、篡改和故障下的正确性。见 `THESIS_OUTLINE.md`。

### A4. Why these three backends?
- SQLite：嵌入式、单写者，是最简单的基线。PostgreSQL：成熟的多用户数据库，支持真正的并发，有 MVCC 和行锁。EVM：智能合约平台，签名、事件日志和原子执行都是原生的。
- 三者覆盖了"单进程 → 多用户集中式 → 账本式"三个层次。

---

## B. 方法论与公平性

### B1. Your blockchain is a single Anvil node. Isn't that an unfair, or even meaningless, comparison?
- **最可能被追问的问题，要主动承认。**
- 单节点上，去中心化、多方验证、抗审查这些保证都不存在。所以论文**不声称**测量了这些，而是放进讨论部分做定性分析。
- 单节点仍然能测的：协议层强制的签名授权、合约强制执行业务规则、事件日志、原子执行（DvP）、按 nonce 顺序执行。
- 你的实验甚至能**展示**单节点的局限：A4（rollback 只能靠 checkpoint 发现），A5（dev 节点可以冒充账户）。
- 骨架：*"Yes, and I make that explicit. A single node cannot show decentralisation, so I do not claim it. What it can show are protocol-level properties, and my results even demonstrate where a single node is no better than a database."*

### B2. Why do some experiments run only once? Where are the statistics?
- 功能性质是**确定性**的：伪造的签名每次都会被拒绝，跑 500 次也只是 500 个相同的结果，统计没有意义。所以用"场景 × backend"的矩阵呈现。
- 性能和并发结果是**统计性**的：用重复 run，报告 median、p95 和分布。
- 骨架：*"Functional properties are deterministic, so I report them as a test matrix. Costs and concurrency outcomes vary, so those are measured repeatedly and reported statistically."*

### B3. How did you make sure the measurements are comparable?
- 所有实验都走同一条路径：`client → HTTP → FastAPI → 存储`。旧的 `phase6` 里 SQLite 是进程内调用、区块链要走 RPC，那样测不公平，所以 v2 不再使用。
- 每次实验前都用 FRESH 重置；有 warmup；每轮随机打乱系统的执行顺序；`metadata.json` 记录所有配置。
- **例子：receipt 轮询陷阱**。web3 默认每 100 ms 查一次 receipt，导致签名模式下区块链转让测出 136 ms，修正后约 40 ms。这说明 benchmark 很容易测到客户端库的配置，而不是系统本身。

### B4. Isn't Python too slow? Doesn't the signature verification dominate everything?
- 是的。签名和恢复签名者都在 Python（eth-account）里完成，所以数据库加上签名后从约 5 ms 变成约 20 ms，其中大部分是签名计算。
- 因此只做**相对比较**：三个系统用的是同一套签名库；绝对数值不能推广到生产环境。写进 threats to validity。

### B5. Anvil mines instantly. Real blockchains have block times of seconds.
- 对，automine 实际上**低估**了区块链的延迟；真实网络还要加上出块和最终性的等待时间。
- 可以补一组 `anvil --block-time 1` 的实验，或者作为局限说明。

### B6. How do you know your database implementation is not just badly written?
- 数据库一侧用的是标准做法：SQLite 用 `BEGIN IMMEDIATE`，PostgreSQL 用 `SELECT ... FOR UPDATE`，hash chain 的追加用 advisory lock 串行化。
- 有集成测试和功能矩阵验证正确性；并发实验专门检查不变量。
- `PG_LOCKING=none` 是**故意**做的反例，用来证明行锁确实在起作用。

---

## C. 授权（B 组实验）

### C1. How does authorization work in each backend?
- 数据库：客户端用私钥对 `TRANSFER|sid|new_owner|vN` 做 EIP-191 签名；后端从签名恢复出地址，和 sender 比较，再检查 sender 是不是当前 owner。
- 区块链：客户端签好整笔交易；API 检查签名者和调用内容后广播；节点再验一次签名，合约里的 `msg.sender` 就是签名者。
- 要能讲清楚：**认证**（你是谁）和**授权**（你有没有权）的区别。

### C2. How do you prevent replay attacks?
- 数据库：消息里包含 `version`，每次转让后加 1，旧签名就对不上了。区块链：每个 nonce 只能用一次。

### C3. In your original prototype the blockchain already "checked msg.sender". Why wasn't that enough?
- Anvil 的测试账户是 unlocked 的，`transact({'from': alice})` 是**节点替 Alice 签名**。所以任何人都能通过 API 冒充 Alice，B2 场景在 `AUTH_MODE=none` 下三方都接受了伪造请求。

### C4. If the database can verify signatures too, what is the advantage of the blockchain?
- 在单一运营方的场景下，授权这一项上两者的**结果相同**（B1–B6 全部一致）。
- 区别在于**由谁来保证**：区块链是协议强制的，任何节点都会验签；数据库的验签只是应用代码，运营方可以绕过（A5：数据库只有在要求所有转让都带签名时才能检测到运营方伪造的转让）。

---

## D. 审计与完整性（A 组实验）

### D1. What exactly does your audit check?
- 四项：① hash chain 的链接和内容；② 每次转让的签名；③ 从历史重放出的状态是否等于当前状态；④ 外部 checkpoint。

### D2. A hash chain in a database: can't the operator just recompute all the hashes?
- **可以**，这就是 A3（`rewrite_redirect`）测试的内容。所以单靠 hash chain 防不住运营方。
- 能防住的是：**签名**（改了收款人，签名就对不上），以及**外部 checkpoint**（审计员事先存下的 head hash）。
- 骨架：*"Yes, a local hash chain alone does not stop the operator. Signatures and an externally stored checkpoint do."*

### D3. Which tampering can no backend detect internally?
- 删除最新的记录（数据库的 `rewrite_erase`、区块链的 `rollback`）：内部数据仍然自洽，三方都只能靠 checkpoint 发现。
- 这说明对单一运营方而言，真正的防护来自**外部**：多个节点、外部锚定，或者独立的审计员。

### D4. Why did the blockchain fail A5 (forged transfer)?
- Anvil 是开发节点，有 `anvil_impersonateAccount` 这类作弊接口，可以不需要私钥就冒充任何账户。生产节点没有这种接口，也不持有用户的私钥。
- 这是对 prototype 局限的诚实报告，不是区块链本身的缺陷。

### D5. Why did you change the Solidity events?
- `string indexed isin` 在 log 里只保存 keccak 哈希，审计员读不回 ISIN 本身。改成 `bytes32 indexed isinKey`（用于过滤）加上 `string isin`（用于读取）。

### D6. What does the audit cost?
- `audit_scaling` 实验：全量审计的时间随历史长度近似线性增长。数据库一侧主要花在签名恢复上，区块链一侧主要花在逐只证券调用 `getSecurity` 上。查询单只证券的历史成本很低。

---

## E. 并发（C 组实验）

### E1. What does the concurrency experiment measure?
- 两个参数：worker 线程数，以及冲突组大小 g（同一只证券同时收到 g 个转让请求）。
- 测量吞吐量、延迟、拒绝原因的分布，并检查不变量：每只证券恰好成功 1 次，最终 owner 正确，历史记录条数正确。

### E2. Why does each security have its own owner account?
- 区块链上同一账户的交易按 nonce 排序；如果多只证券共用一个 owner，会产生和冲突本身无关的 nonce 碰撞，干扰测量。

### E3. All three backends were correct. So what is the finding?
- 三者都正确，但**机制不同**：SQLite 全库只有一个写者；PostgreSQL 用行锁（加上 hash chain 时还有一个全局的追加锁）；区块链按顺序执行，冲突请求表现为 nonce 冲突或 revert。拒绝原因的分布就能展示这些差异。
- 数据库的正确性依赖**实现**：`PG_LOCKING=none` 时出现了双花，而且审计报告了 `invalid_transition`。区块链的顺序执行不依赖开发者是否记得加锁。

### E4. Why does adding the hash chain reduce PostgreSQL throughput?
- 全局只有一条链，每次追加都必须知道上一条的 hash，所以追加这一步必须串行化（advisory lock）。这是"全局可审计历史"的结构性成本。

---

## F. DvP（D 组实验）

### F1. Why two databases? Couldn't you just use one transaction?
- 在一个数据库里当然可以原子完成。但现实中证券登记机构和资金方是两个不同的机构，各自有自己的数据库，一个事务跨不了两个库。实验模拟的正是这种跨机构的情况。

### F2. What is a saga and why is it not enough?
- saga：没有全局事务，就用"正向操作 + 补偿操作"来近似原子性。它能处理业务失败（卖方已经卖给了别人 → 退款），但处理不了**进程崩溃**：崩溃之后没有人执行补偿，就会出现"付了款没交割"。
- 现实中的解决办法是持久化的恢复日志或两阶段提交（2PC），复杂度和运维成本都很高。

### F3. Can't the blockchain also crash in the middle?
- 不会出现中间状态：付款和交割在同一笔交易里，要么整笔执行，要么整笔回滚。实验里区块链的故障注入只能放在广播之前，结果就是"什么都没发生"。

---

## G. 结论与局限

### G1. So, should a securities register use a blockchain?
- 不要给绝对的答案，给有条件的答案（决策框架）：
  - 只有一个可信运营方：数据库加上签名、hash chain 和外部审计，就能以更低的成本满足大部分要求。
  - 多个互不信任的参与方，或者需要跨机构的原子结算：区块链的结构性优势才真正体现。
- 骨架：*"It depends on the trust setting. With a single trusted operator, a hardened database is sufficient and cheaper. With multiple mutually distrusting parties or cross-institution settlement, the ledger's structural properties become decisive."*

### G2. What would you do with more time?
- 多节点私链（geth 或 besu）、真实的出块时间、DvP 的崩溃恢复、把 checkpoint 锚定到外部、更快的签名实现。

### G3. What are the threats to validity?
- 单机运行；Python 的签名开销；Anvil automine；dev 节点的作弊接口；合成的 workload；样本规模。见 `LEARNING.md` 末尾。

---

## H. 实现细节（导师可能随手问）

| 问题 | 要点 |
|---|---|
| What is `BEGIN IMMEDIATE`? | SQLite 在事务开始时就获取写锁，"读→验签→写"整个过程不会被别的写者插队 |
| What is `SELECT ... FOR UPDATE`? | PostgreSQL 锁住读到的这一行，直到事务结束 |
| Why an advisory lock for the hash chain? | 在 READ COMMITTED 下，用 `FOR UPDATE` 锁"最后一行"不可靠，等锁之后不会重新寻找新的最后一行，链仍可能分叉 |
| What is EIP-191? | 以太坊给文本消息签名的标准格式；可以从"消息 + 签名"恢复出签名者地址 |
| What is a nonce? | 账户的交易序号，每个只能用一次 |
| Why `version` in the message? | 防止重放 |
| How is the storage slot computed in the tamper experiment? | `keccak256(key ++ slot)`，owner 字段在 struct 的 +2 位置 |
| Why `poll_latency=0.005`? | 避免 web3 默认 100 ms 的轮询间隔混进测量结果 |
