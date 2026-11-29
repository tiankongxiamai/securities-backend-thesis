# 写作全过程中会遇到的问题（自助手册）

> 用途：之后没有 Claude 时，遇到卡住的地方先来这里查。
> 按论文进展的顺序分成 13 个阶段，每个问题都写了：**为什么会遇到 → 怎么想 / 怎么做 → 去哪里看**。
> 相关文档：`LEARNING.md`（学习路线）、`MIGRATION.md`（代码细节）、`THESIS_OUTLINE.md`（章节结构）、`DEFENSE_QA.md`（被问到时怎么答）、`GIT_GUIDE.md`（git）。

## 目录

1. [定题与定位](#1-定题与定位)
2. [理论概念：最容易混淆的地方](#2-理论概念最容易混淆的地方)
3. [读文献与写 Related Work](#3-读文献与写-related-work)
4. [环境搭建与运行（尤其是在国内）](#4-环境搭建与运行尤其是在国内)
5. [读懂迁移后的代码](#5-读懂迁移后的代码)
6. [修改与扩展 prototype](#6-修改与扩展-prototype)
7. [实验设计](#7-实验设计)
8. [数据分析与作图](#8-数据分析与作图)
9. [解释结果（尤其是"意外"的结果）](#9-解释结果尤其是意外的结果)
10. [写作本身](#10-写作本身)
11. [与导师沟通](#11-与导师沟通)
12. [时间管理与风险](#12-时间管理与风险)
13. [学术诚信与 AI 使用](#13-学术诚信与-ai-使用)
14. [推荐阅读清单](#14-推荐阅读清单)

---

## 1. 定题与定位

### 1.1 研究问题写多宽才合适？
- **为什么会遇到**：写宽了做不完，写窄了显得没有贡献。
- **怎么做**：好的 RQ 满足三个条件：① 能被你的实验或分析**回答**；② 有明确的范围（单节点、证券场景）；③ 答案不是显而易见的。"区块链比数据库慢吗？"不合格，答案太明显；"在单一运营方场景下，哪些审计保证可以在数据库上补建，代价是多少？"合格。
- **自检**：把 RQ 读给一个不懂的人听，他能猜出你会做什么实验吗？
- **去看**：`THESIS_OUTLINE.md` 里的 RQ1–RQ3。

### 1.2 主线到底是"审计"，还是 A、B、C、D 四个维度？
- **为什么会遇到**：你跟老师说的是审计，但代码里有四个维度。
- **怎么想**：两种结构都可行：
  - **结构 1**：以审计为核心，B（授权）作为审计的前提来写（"没有签名，历史就可以被伪造"），C、D 作为补充维度写得短一些。
  - **结构 2**：四个维度并列，统一放在"保证的成本"这条主线下。
- **建议**：先用结构 1。授权和审计在逻辑上本来就连在一起：审计时要验证"每一笔转让都是 owner 本人授权的"，这一步依赖签名。等写到第 6 章，根据结果的分量再决定 C、D 写多少。
- **注意**：做这个决定要和 Prof. Malendorf 确认。

### 1.3 怎么表述"区块链在审计上更方便"，才不会说过头？
- **为什么会遇到**：你的实验结果是，加固后的数据库在单一运营方的场景下，审计能力接近单节点区块链。
- **怎么写**：区分**原生 vs 补建**、**单节点 vs 多节点**：
  - ✅ "In a blockchain, an append-only, signed history is a structural property; in a database it must be added at application level."
  - ✅ "With a single operator, a hardened database detects most of the same tampering; the remaining gaps (e.g. deletion of the latest record) can only be closed by external parties, which a multi-node blockchain provides structurally."
  - ❌ "Blockchains are more auditable than databases."（太绝对，会被你自己的 A1–A5 结果反驳）

### 1.4 我的贡献和 LedgerDB 这类可审计数据库有什么区别？
- **为什么会遇到**：LedgerDB 证明了"中心化数据库 + hash 结构 = 可审计"，看起来和你加固后的数据库是一回事。
- **怎么想**：区别在于：① LedgerDB 是一个具体的系统设计，你做的是**同一场景下三种架构的比较**；② 你逐项开关每一项保证，测量它的成本；③ 你用篡改实验测"哪种威胁模型下能检测到什么"；④ 你分析的是证券登记这个具体场景。
- **写法**：不要回避，正面引用它，并说明你的结果和它一致（中心化系统可以做到 tamper-evident），再说明你多了什么。

### 1.5 题目里要不要写 "blockchain"、"EVM" 还是 "distributed ledger"？
- 你实际用的是 EVM 节点（Anvil）。题目和正文里要用准确的词：比如 "an EVM-based ledger (single node)"。"distributed ledger" 暗示多节点，用在单节点 prototype 上不准确。

### 1.6 要不要把"大规模"写进论文？
- 可以写进**讨论**和**未来工作**，但不要写进结论里的事实陈述。见 `DEFENSE_QA.md` B1，以及我们讨论过的三层外推框架：机制层能外推，信任层靠推理，成本层不外推数字。

---

## 2. 理论概念：最容易混淆的地方

### 2.1 immutability（不可变）和 tamper-evidence（可检测篡改）有什么区别？
- **immutability**：数据**不能**被修改。严格来说，任何系统都做不到绝对不可变：单节点可以回滚（你的 A4），多节点也可能遭遇 51% 攻击。
- **tamper-evidence**：修改**会被发现**。hash chain、签名、checkpoint 提供的是这个性质。
- **写作建议**：论文里尽量用 tamper-evidence。说区块链 "immutable" 时，要加上条件，比如 "practically immutable under honest-majority assumptions"。

### 2.2 authentication 和 authorization 有什么区别？
- authentication = 证明"你是谁"（签名）；authorization = 判断"你有没有权"（是不是 owner）。B6 场景就是认证通过、授权失败。见 `MIGRATION.md` 3.7.2。

### 2.3 "信任模型"（trust model）具体指什么？
- 指**为了让系统正确运行，你必须信任谁、信任到什么程度**。数据库：信任运营方不会篡改数据、不会绕过检查。单节点区块链：同样要信任节点运营方，因为它可以回滚，dev 节点还能冒充账户。多节点区块链：只需要信任"多数节点诚实"。
- 第 3 章的概念比较表，第一行就应该是信任模型。

### 2.4 最终性（finality）和持久性（durability）有什么区别？
- durability（ACID 的 D）：事务提交后，即使断电也不会丢失。
- finality：交易被确认后不会再被撤销。在 PoW 链上是概率性的，要等若干个确认；在 BFT 类共识里是确定性的。Anvil 每笔交易立即出块，没有真正的最终性问题，这一点要写进局限。

### 2.5 ACID 的隔离级别和区块链的顺序执行，怎么对比？
- PostgreSQL 默认是 READ COMMITTED，允许并发事务交错执行，靠锁或者更高的隔离级别（SERIALIZABLE）防止异常。
- EVM 在一个区块内**按顺序**执行交易，相当于天然可串行化（serializable），代价是没有并行。
- 你的 `PG_LOCKING=none` 实验就展示了：READ COMMITTED 加上"先读后写"、不加锁，会产生 lost update，也就是双花。

### 2.6 hash chain 和 Merkle tree 有什么区别？要不要用 Merkle tree？
- hash chain：线性链接。验证某一条记录要从头算到尾，O(n)。
- Merkle tree：树状结构，可以用 O(log n) 的证明来验证单条记录是否在集合里。以太坊的状态（state trie）和区块里的交易都用 Merkle 结构。
- 你的 prototype 用 hash chain 就够了，因为目标是展示"可检测篡改"。可以在论文里说明 Merkle tree 能提高单条记录的验证效率，作为未来工作。

### 2.7 events（日志）和 state（状态）在以太坊里是什么关系？
- state 是合约 storage 里的当前值，比如 `securities[isin].owner`；events 是交易执行时写进 receipt 的日志。events **不能被合约读取**，但链下的人可以查询。
- 你的审计做法是：用 events 重放出历史，再和 state 比较（`blockchain_api/service.py: verify`）。`anvil_setStorageAt` 只改了 state、没有产生 event，所以这类篡改能被检测到。

### 2.8 许可链（permissioned）和公链（permissionless），哪个和我的场景相关？
- 证券登记在现实中更可能用许可链：参与者是已知的机构，比如 besu、Quorum、Fabric。EVM 两种都支持。你可以在讨论部分说明，结论更适用于许可链的场景。

### 2.9 为什么单节点上的签名仍然有意义？
- 因为签名是协议层的：只要节点不持有用户的私钥，它就无法伪造一笔由用户签名的交易。Anvil 恰好持有测试私钥，还提供 impersonate 接口，所以 A5 失败了。这是开发节点的特性，不是签名机制的问题。

### 2.10 2PC、saga、原子结算怎么区分？
- 2PC（两阶段提交）：一个协调者让所有参与方先"准备"再"提交"，保证原子性，但会阻塞，而且协调者本身是单点。
- saga：不保证原子性，只靠"正向操作 + 补偿操作"达到最终一致。
- 区块链的 DvP：两个资产在同一个账本上，一笔交易就完成了，**根本不需要协调**。
- 见 `MIGRATION.md` 3.12。

---

## 3. 读文献与写 Related Work

### 3.1 去哪里找文献？
- Google Scholar、DBLP、ACM Digital Library、IEEE Xplore、arXiv。大学图书馆通常有 VPN 或 Shibboleth 登录，可以免费下载付费论文。
- 搜索关键词：`blockchain database benchmark`、`ledger database`、`verifiable database`、`tamper-evident log`、`delivery versus payment blockchain`、`tokenized securities`、`security token`、`smart contract authorization`。
- **滚雪球法**：读一篇好文章，看它引用了谁（向后追溯），再在 Google Scholar 上看谁引用了它（向前追溯）。

### 3.2 要读多少篇？
- 硕士论文的 Related Work 一般引用 20–40 篇。精读 5–8 篇核心文献（比如 BLOCKBENCH、Ruan et al.、LedgerDB、VeriBench），其余的读摘要和结论就够了。

### 3.3 怎么记笔记才不会读完就忘？
- 每篇用同一个模板：① 比较了哪些系统；② 方法和指标；③ 主要结论；④ **没覆盖什么**（你的机会）；⑤ 可以引用的一两句原话，加上页码。
- 用 Zotero 管理文献，免费，有浏览器插件，能导出 BibTeX。

### 3.4 Related Work 是一篇篇列出来，还是按主题组织？
- **按主题组织**。比如分成 2.6.1 区块链 vs 数据库的 benchmark、2.6.2 可审计 / 账本数据库、2.6.3 证券的代币化与结算。每个主题写完，用一两句话说明你的工作处在什么位置。
- 不要写成"A 做了 X。B 做了 Y。C 做了 Z。"的流水账。

### 3.5 发现有一篇文章做得和我很像，怎么办？
- 先别慌。仔细比较场景、方法、比较对象、指标、结论，几乎总能找到区别。把它写进 Related Work，明确说明区别；如果你的结果和它一致，这反而是对你方法的验证。
- 如果真的几乎一样，尽早告诉导师，调整重点（比如把重心移到篡改实验或证券场景上）。

### 3.6 能引用网页、官方文档、GitHub 吗？
- 可以，但要分清用途：**技术事实**（比如 Anvil 有哪些 RPC、PostgreSQL 的隔离级别）引用官方文档；**学术观点**引用论文。网页引用要写访问日期。Medium 博客这类非正式来源尽量少用。

### 3.7 法律（比如 eWpG）怎么引用？
- 引用法律条文本身（法律名称、条款号，最好给出官方来源，比如 gesetze-im-internet.de），不要引用别人的二手解读。条文的具体措辞要自己核对原文，我之前给的概括只是大意。

### 3.8 引用格式用哪种？
- 查你们学院或导师的要求。计算机方向常用 IEEE（数字编号）或 ACM 格式。用 LaTeX + BibTeX 或者 Zotero 自动生成，不要手写。

---

## 4. 环境搭建与运行（尤其是在国内）

### 4.1 `pip install` 很慢或者失败
- 换成国内镜像：`pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple`
- 建议用虚拟环境：`python -m venv .venv`，然后 `source .venv/bin/activate`（Windows 上是 `.venv\Scripts\activate`）。

### 4.2 编译合约时 solc 下载失败
- `py-solc-x` 要从 `binaries.soliditylang.org` 下载编译器，在国内可能很慢或者连不上。
- 解决办法：从 GitHub release 手动下载 `solc-static-linux`（macOS 是 `solc-macos`，Windows 是 `solc-windows.exe`，版本 0.8.20），放到 `~/.solcx/solc-v0.8.20` 并加上可执行权限。`compile_contracts.py` 检测到已经安装，就不会再去下载。

### 4.3 安装 Anvil（Foundry）
- 官方方法：`curl -L https://foundry.paradigm.xyz | bash`，然后运行 `foundryup`。网络不通的话，从 GitHub 的 foundry-rs/foundry releases 页面直接下载对应系统的压缩包，解压后把 `anvil` 放进 PATH。
- **Windows**：建议在 WSL（Ubuntu）里运行整个项目，因为 `start_all.sh` 是 bash 脚本。

### 4.4 PostgreSQL 连不上
- 查看日志 `logs/postgresql.log`。常见原因：① PostgreSQL 服务没有启动；② 用户名或密码不对：设置环境变量 `PGUSER`、`PGPASSWORD`；③ 没有建库权限：需要允许你的用户 `CREATE DATABASE`，或者手动创建 `thesis_securities` 和 `thesis_cash` 两个库。
- `start_all.sh` 里的 `FRESH=1` 用 `PG_ADMIN_URL`（默认 `postgresql://postgres@127.0.0.1:5432/postgres`）来删库。如果你的用户名或密码不同，要改这个变量。

### 4.5 端口被占用（8000 / 8001 / 8002 / 8545 / 8501）
- 先运行 `scripts/stop_all.sh` 和 `pkill -f anvil`。查是谁占用了端口：macOS / Linux 用 `lsof -i :8000`，Windows 用 `netstat -ano | findstr 8000`。

### 4.6 `start_all.sh` 显示 "NOT RUNNING"
- 看 `logs/<名字>.log` 里的报错，最常见的是缺少依赖或者 PostgreSQL 连不上。blockchain API 依赖 `build/` 和 `deployments/` 目录，必须先编译、部署合约。

### 4.7 实验跑到一半卡住不动
- 大多数情况不是卡住，而是区块链部分本来就慢、而且没有输出。另开一个终端看 `logs/`，或者用 `top` 看 CPU 是否还在使用。确认真的卡住之后，再停掉、用 `FRESH=1` 重新启动。

### 4.8 Python 版本问题
- 推荐 Python 3.11 或 3.12。太旧的版本（低于 3.9）不支持代码里的一些写法，比如 `str.removeprefix`。

### 4.9 macOS 和 Linux 的差异
- `sed -i` 在 macOS 上的写法不同，但项目脚本里没有用到。如果你自己写脚本时用到了，要注意这一点。

---

## 5. 读懂迁移后的代码

### 5.1 不知道从哪个文件开始看
- 按一次请求经过的路径来读：`client/sdk.py: transfer()` → `routes.py` → `service.py: transfer()` → `repository.py`。先只看 SQLite，再对照 PostgreSQL 和区块链的同名函数。见 `MIGRATION.md` 第 2 部分。

### 5.2 为什么一次转让要发两个 HTTP 请求？
- 因为消息里要包含最新的 version 或 nonce，这些只有服务器知道。client 先问服务器"我要签什么"，在本地签好，再提交。私钥始终不离开 client。

### 5.3 `version` 和 `nonce` 有什么不同？
- version 属于**每只证券**：每转让一次加 1。nonce 属于**每个账户**：这个账户每发一笔交易加 1。两者的作用都是防重放。区别带来的后果是：在区块链上，同一个账户并发发送多笔交易会产生 nonce 冲突，即使这些交易涉及的是不同的证券（所以并发实验给每只证券分配了独立的 owner）。

### 5.4 SQLite 为什么从 `UPDATE ... WHERE owner=?` 改成了 `BEGIN IMMEDIATE`？
- 见 `MIGRATION.md` 3.7.1。一句话：现在要"先读 version、再验签、再写"，是多条语句，必须在事务一开始就拿到写锁。

### 5.5 为什么 PostgreSQL 的 hash chain 需要 advisory lock，SQLite 不需要？
- SQLite 全库只有一个写者，追加事件天然是串行的。PostgreSQL 允许多个事务并发写入，两个事务可能读到同一个"最后的 hash"，导致链分叉。见 `MIGRATION.md` 3.8。

### 5.6 `_check_signed_tx` 已经检查过签名了，节点为什么还要再验一次？
- API 检查是为了**给出明确的错误**，并且确认请求内容和签名内容一致。节点验签才是**真正的保证**：就算 API 有 bug，节点也不会执行签名无效的交易。

### 5.7 storage slot 的计算看不懂
- 先理解 Solidity 的规则：状态变量按声明顺序占用 slot 0、1、2……；mapping 的值存放在 `keccak256(key ++ slot)` 的位置；struct 的字段从这个位置开始依次往后排。所以 owner 在 +2 的位置。可以在 Anvil 上用 `cast storage <合约地址> <slot>` 实际查看，帮助理解。

### 5.8 `functional_matrix.py` 里的 `@scenario` 是什么写法？
- 这是 Python 的装饰器（decorator）。`scenario(group, expected)` 返回一个函数，这个函数把被装饰的场景函数登记到 `SCENARIOS` 列表里。效果就是：写一个函数，就自动多了一个测试场景。

### 5.9 为什么 `/health` 里区块链的 `audit_mode` 显示的是 'events'？
- 区块链总是有事件日志，`AUDIT_MODE` 这个开关只对数据库有效。显示成 'events' 是为了在结果文件里不产生误导。

### 5.10 改了代码却不生效
- FastAPI 服务是在后台启动的，改代码后必须重启（`scripts/start_all.sh` 会先停掉旧进程）。改了合约，还必须重新编译和部署。

### 5.11 `lru_cache` 有什么作用？
- 让 `get_client()` 只执行一次、之后复用连接和合约对象，避免每个请求都重新读文件、重新连接。副作用是：重新部署合约之后必须重启 API。

---

## 6. 修改与扩展 prototype

### 6.1 想新增一个比较维度，要改哪些地方？
1. `backend/config.py`：加一个开关，比如 `XXX_MODE`
2. 三个 backend 的 service 和 routes：实现这项保证，并且在 `modes()` 里返回这个开关的值
3. `client/sdk.py`：加上调用方法
4. `functional_matrix.py`：加场景（确定性的结果）
5. 如果需要统计性的结果，新建 `experiments/v2/xxx.py`（照着 `baseline.py` 的结构写）
6. `run_all_experiments.sh`：加进完整的实验计划

### 6.2 想给三个 backend 都加一个新 endpoint
- 先在 `centralized_api/schemas.py` 里定义请求和响应的类；然后依次写三个 backend 的 `service.py` 函数和 `routes.py` 路由。**三个 backend 的路径要完全一样**。最后在 `tests/test_v2_api.py` 里加测试。可以参照 `LEARNING.md` 的练习 1。

### 6.3 修改合约时要注意什么？
- **新的状态变量只能加在最后**，否则 slot 会移动，篡改实验就会改错位置。修改 event 会改变 ABI，必须重新编译、重新部署、重启 API。

### 6.4 想改成多节点区块链
- 方案：用 Docker 运行 4 个 besu 节点（IBFT2 或 QBFT 共识），或者用 geth 搭建私链。`blockchain_api/client.py` 读取的是 `ANVIL_RPC_URL`，把它改成其中一个节点的 RPC 地址即可。
- 注意：① 真实节点没有 unlocked 账户，`AUTH_MODE=none` 不能用；② 篡改接口（`anvil_*`）不能用，要改成"篡改一个节点的数据，看其他节点是否不一致"；③ 有出块间隔，延迟会大幅增加。

### 6.5 想模拟真实的出块时间
- `anvil --block-time 1`：每秒出一个块。实验时要把 receipt 等待的 timeout 调大，并且在结果里注明这个配置。

### 6.6 想让签名更快
- 可以换成 `coincurve`（基于 libsecp256k1 的 C 库）。但三个系统要用同一套签名实现，否则比较就不公平。

---

## 7. 实验设计

### 7.1 每组跑多少次才够？
- 延迟这类指标：每种配置至少 100–300 次（`run_all_experiments.sh` 的默认值是 300）。判断标准：再多跑几次，median 和 p95 基本不再变化。可以先跑两次、每次 100 个样本，看两次结果的差异有多大。
- 并发实验：每种组合至少 3–5 个 repeat，观察它们之间的离散程度。

### 7.2 为什么要做 warmup？
- 第一次请求要建立连接、加载缓存、编译 Python 字节码，速度会明显偏慢。warmup 的结果丢掉不用。

### 7.3 实验之间会互相影响吗？
- 会。比如数据库里的数据越来越多、Anvil 的链越来越长、篡改实验留下的问题数据。所以每块实验之前都要 `FRESH=1`。`run_all_experiments.sh` 已经这样做了。

### 7.4 要不要固定随机种子？
- 要。`dvp.py` 有 `--seed` 参数，而且三个系统用的是同一份随机计划。其他脚本里如果用到了随机，可以照这个方式加上 seed。

### 7.5 实验环境要记录哪些信息？
- CPU 型号和核数、内存、操作系统、Python / PostgreSQL / Anvil 的版本、各项配置开关。`metadata.json` 自动记录了一部分；硬件信息要你自己补进论文的第 5.2 节。

### 7.6 实验时电脑上还能做别的事吗？
- 最好不要。浏览器、视频这类后台程序会影响测量结果。正式实验要在空闲的电脑上跑，接上电源，关掉省电模式。

### 7.7 要不要测 CPU 和内存？
- 可以作为补充：用 `psutil` 或者 `docker stats` 采样。如果你要论证"签名开销主要是 CPU"，这类数据会很有说服力。

### 7.8 功能矩阵要跑几次？
- 每种配置跑一次就够了，因为结果是确定的。但正式写进论文之前，至少再跑一次，确认结果可以复现。

---

## 8. 数据分析与作图

### 8.1 报告 mean 还是 median？
- 延迟分布通常是右偏的（少数请求特别慢），所以主要报告 **median 和 p95**，mean 作为补充。论文里要说明你为什么这样选。

### 8.2 两组结果的差异，要不要做统计检验？
- 如果差异很大（比如 5 ms 对 40 ms），一张图就能说明问题。差异很小、又想下结论时，用非参数检验，比如 Mann–Whitney U（`scipy.stats.mannwhitneyu`），或者用 bootstrap 给出 median 的置信区间。
- 样本很大时，p 值几乎总是很小，所以更要报告**效应量**，也就是差多少毫秒、差多少倍。

### 8.3 用什么画图？
- matplotlib 或 seaborn，配合 pandas 读取 CSV。推荐的图：
  - 不同模式下延迟的**箱线图**（boxplot）：展示"保证的成本"
  - 并发：x 轴是 workers，y 轴是吞吐量，每个 backend 一条线，按冲突组 g 分成几个小图
  - DvP：各类 outcome 的**堆叠柱状图**
  - audit scaling：x 轴是历史长度，y 轴是验证时间（可以用对数坐标）
- 每张图都要标清坐标轴的单位、图例和说明文字（caption），并且在 caption 里写明实验配置。

### 8.4 多次运行的结果怎么合并？
- 把多个 `raw.csv` 用 pandas 拼接起来，加一列 `run_tag`。分析时可以按 run 分组，检查不同 run 之间是否一致。

### 8.5 失败的请求怎么处理？
- 不要直接删掉。延迟统计只用成功的请求，但成功率要单独报告。在冲突实验里，"被拒绝"本身就是期望的结果，应该分类统计（`error_class`）。

### 8.6 功能矩阵在论文里怎么呈现？
- 用表格：行是场景，列是 backend，单元格写结果，可以用 ✓ / ✗ 或颜色标注。表下面写说明，比如"✓ 表示与安全系统的期望行为一致"。不同配置分成几张表，或者在同一张表里分组。

---

## 9. 解释结果（尤其是"意外"的结果）

### 9.1 区块链几乎在所有性能指标上都最慢，论文还有意义吗？
- 有。性能本来就不是你的论点，你要回答的是"代价换来了什么"。把每一项成本和它对应的保证配对着写：比如"区块链的转让比数据库慢 X 倍，但这个代价里包含了协议层的验签和全局排序；在数据库上补建这两项，成本变成了 Y"。

### 9.2 B 组（授权）的结果三方完全一样，没什么好写的吧？
- 恰恰相反，这个结果本身就是发现：**结果相同，但保证的来源不同**。区块链的验签由协议强制执行，数据库的验签只是应用代码。再结合 A5 来写：运营方能不能绕过验签。

### 9.3 A5 上区块链"检测不到"，这算不算我的实验失败了？
- 不算。这说明你的实验**诚实地揭示了 dev 节点的局限**。写法：解释原因（Anvil 的 impersonate 接口和 unlocked 账户），说明在生产网络里为什么不会这样，再把它和"多节点才是关键"这个论点联系起来。审稿人和老师通常很欣赏这种诚实。

### 9.4 结果和我的假设相反，怎么办？
- 如实报告，然后分析原因：是测量问题（先排查 bug 和配置，比如那个 100 ms 的轮询陷阱）、是实现问题，还是假设本身就不对？最后一种情况，本身就是一个有价值的发现。

### 9.5 两次运行的结果差别很大
- 排查顺序：后台是否有其他程序在运行；有没有 `FRESH`；warmup 是否足够；电脑是否进入了省电模式；样本量是否太小。如果原因找不到，就增加 repeat 次数，并且报告结果的离散程度。

### 9.6 绝对数值和别人论文里的差很多
- 很正常。你是单机、Python 实现、单节点，别人用的是多节点和专门优化过的系统。所以只比较**相对关系和趋势**，并在第 5 章说明这一点。

### 9.7 怎么从结果写出"以小见大"的讨论？
- 用三层框架：机制层（实验直接证明）→ 信任层（推理：在多节点网络里由谁补上这个缺口）→ 成本层（只说明方向，比如共识会增加延迟）。每项推理都要标注依据：是实验、文献，还是你自己的推理。

### 9.8 "删除最新记录只能靠 checkpoint 发现"该怎么写？
- 这是全文最有价值的发现之一：它准确地定位了"单一运营方"模型的边界。写法："Neither backend can detect this internally; detection requires an independent party holding a checkpoint. In a multi-node ledger, every other node plays this role by construction."

---

## 10. 写作本身

### 10.1 实现细节要写多少？
- 写**设计决策和理由**，不要逐行解释代码。比如应该写"为什么要用 BEGIN IMMEDIATE"，不要写 `connect()` 函数的每一行。关键代码片段控制在 5–15 行，放进 listing 并加上说明；完整代码给出 GitHub 链接，或者放进附录。

### 10.2 论文里怎么提到我的 GitHub 仓库？
- 给出链接，最好再写上提交论文时对应的 commit hash 或者 tag（比如 `git tag thesis-submission`），这样别人能复现你当时的版本。如果仓库是 private，要先问清楚导师和考官能否访问，或者另外提交一份代码压缩包。

### 10.3 英文学术写作的常见问题
- 一个段落只讲一个观点，第一句就是这一段的结论（topic sentence）。
- 区分时态：描述系统用现在时（"The service verifies..."），描述实验过程用过去时（"We ran each configuration 300 times"）。
- 第一人称：用 "I" 还是 "we"，或者用被动语态，按导师的习惯来，全文保持一致。
- 避免绝对化的词，比如 "always"、"never"、"proves"；多用 "indicates"、"suggests"、"in our setup"。
- 术语第一次出现时给出定义，之后全文用法保持一致。比如 "tamper-evidence" 不要和 "immutability" 混用。

### 10.4 每一章开头和结尾写什么？
- 开头：用一两句话说明这一章要做什么、回答哪个 RQ。结尾：用一两句话总结，并引出下一章。这样读者在任何一章都不会迷失方向。

### 10.5 图和表放在哪里？
- 放在第一次被正文提到的位置附近。每张图或表都必须在正文里被引用（"as shown in Figure 3"），并且有完整的说明文字。

### 10.6 用 LaTeX 还是 Word？
- 问导师或者学院有没有模板。用 LaTeX 的话，推荐 Overleaf（在线编辑，自动保存，在国内一般能访问）。用 Word 的话，用 Zotero 插件管理引用。

### 10.7 摘要怎么写？
- 最后写。大约 200–300 词，依次写：背景（一句）、问题（一句）、方法（两三句）、主要结果（两三句，带关键数字）、结论或意义（一句）。

### 10.8 写不下去了
- 先写最容易的部分：第 4 章的实现部分，因为代码已经在那里了。或者先列提纲，每个要点写一句话，然后再扩展。不要追求第一稿就写得好，第一稿的目标只是"存在"。

### 10.9 篇幅超了或者不够
- 超了：把实现细节移到附录，删掉重复的解释，合并相似的图。不够：通常说明讨论部分太薄。每个结果都可以多问一句"为什么"，以及"对现实中的证券登记意味着什么"。

---

## 11. 与导师沟通

### 11.1 多久汇报一次？汇报什么？
- 按导师的习惯来，一般两到四周一次。每次准备：① 上次以来做了什么；② 遇到了什么问题，或者需要导师做什么决定；③ 下一步计划。附上一页提纲或者一张关键的图，比发长篇大论更有效。

### 11.2 两位老师的意见不一致
- 以第一导师（Prof. Malendorf）为准，但要把第二位老师的意见告诉他，让他来决定。不要私下选边站。

### 11.3 老师的反馈看不懂，或者太抽象
- 礼貌地请老师举个例子，或者先用自己的话复述一遍再确认："Do I understand correctly that you mean ...?" 这样做很正常，不会显得不专业。

### 11.4 要不要把半成品发给老师？
- 要，但要说明这是什么阶段的稿子，以及你希望老师重点看哪部分（比如"请重点看第 3 章的比较维度是否合理"）。越早得到方向上的反馈，后面的返工就越少。

### 11.5 怎么请老师确认研究范围？
- 发一份一页纸的说明：三个 RQ、每个 RQ 对应的实验、明确**不做**什么（比如多节点、生产环境的性能）。请老师回复同意或者提出修改。这份确认以后可以作为"范围依据"。

---

## 12. 时间管理与风险

### 12.1 不知道时间够不够
- 倒推：从截止日期往回排，先留出 2–3 周用于修改和校对，再留 1–2 周给正式实验和作图，剩下的时间分给各章。`THESIS_OUTLINE.md` 里的 9 个阶段可以直接当作时间表用。

### 12.2 哪些内容可以砍？
- 优先级从高到低：A（审计）、B（授权）> C（并发）> D（DvP）> UI。时间不够时，D 可以只保留功能矩阵 D1–D4，或者干脆移到 future work。

### 12.3 防止范围不断扩大（scope creep）
- 每次想加新东西时先问自己：它能帮我回答某个 RQ 吗？不能，就记进 future work 的清单，现在不做。

### 12.4 数据和代码的备份
- 代码：经常 `git push`。实验结果：`results/` 不在 git 里，要另外备份到网盘，或者推到一个单独的分支（参照 `example-results` 分支的做法）。论文稿：Overleaf 或网盘，再加上本地备份。

### 12.5 电脑坏了或者环境装不上
- 所有东西都在 GitHub 上，换一台电脑，照着 `README.md` 和本文第 4 部分就能重新搭起来。

---

## 13. 学术诚信与 AI 使用

### 13.1 代码和文档有很多是 AI 生成的，论文里要说明吗？
- **几乎一定要。**大多数大学现在都要求在论文里声明使用了哪些 AI 工具、用在了哪些地方。具体规则要查你们大学和学院的考试规定，或者 AI 使用指南，并且**问清楚导师**。
- 常见的声明写法：在前言或附录里说明，"The prototype was developed with the assistance of an AI coding assistant (Claude); all design decisions were reviewed, and the code was tested and is understood by the author."
- 不同学校的要求差别很大：有的要求列出具体用途，有的禁止 AI 撰写正文。**正文最好自己写**，AI 可以用来讨论问题、检查语法，前提是规定允许。

### 13.2 答辩时如果被问到代码细节怎么办？
- 这就是为什么要把 `MIGRATION.md` 和 `LEARNING.md` 的练习认真做一遍。考官默认你理解论文里出现的每一行关键代码。按"读一段 → 用自己的话写下来 → 合上文档复述"的方法，直到能脱稿讲清楚为止。

### 13.3 能直接用我们聊天里的英文句子吗？
- 要看学校的规定。一般来说，正文要用你自己的语言重新组织。邮件不受这个限制。

### 13.4 引用 AI 的说法
- 不要把 AI 当作文献来源引用。AI 提到的论文、数据、法律条文，**都要自己找到原文核实**之后，再引用原文。

### 13.5 示例数据能不能写进论文？
- 不能。`example-results` 分支里的是沙盒里快速运行的结果，只用来演示脚本可以运行。论文里的所有数字，都必须来自你自己在本地完整运行的实验，并且记录配置。

---

## 14. 推荐阅读清单

> 标记：★★★ 必须精读　★★ 重点读（摘要、方法、结论）　★ 需要时查阅
> 每条都写了**为什么读**和**对应论文哪一章**。2026 年 11 月我逐条查证过作者、出处和链接；引用前还是请打开原文，核对页码和版本。
> 付费论文可以先找 arXiv 版本，或者通过大学图书馆的 VPN / Shibboleth 下载。

### 14.1 区块链 vs 数据库：benchmark 与比较研究（第 2.6 节，回应导师的核心问题）

| 文献 | 级别 | 为什么读 |
|---|---|---|
| Dinh, Wang, Chen, Liu, Ooi, Tan. **BLOCKBENCH: A Framework for Analyzing Private Blockchains.** SIGMOD 2017. https://arxiv.org/abs/1703.04057 | ★★★ | 第一个许可链 benchmark，从吞吐量、延迟、可扩展性和容错几个维度测量。你要说明自己和它的区别：它比的是区块链之间的**性能**，你比的是区块链与数据库的**功能保证** |
| Dinh, Liu, Zhang, Chen, Ooi, Wang. **Untangling Blockchain: A Data Processing View of Blockchain Systems.** IEEE TKDE 2018. https://arxiv.org/abs/1708.05665 | ★★ | 把区块链拆成账本、密码学、共识、智能合约四层来分析，可以借鉴到第 3 章的维度划分 |
| Ruan, Dinh, Loghin, Zhang, Chen, Lin, Ooi. **Blockchains vs. Distributed Databases: Dichotomy and Fusion.** SIGMOD 2021. https://arxiv.org/abs/1910.01310 | ★★★ | **和你最接近的一篇**：从复制、并发、存储、分片四个维度解释设计差异怎样导致性能差异，这正是导师希望你做的思路。结论是区块链适合不可信的环境，数据库适合性能优先的场景 |
| Wüst, Gervais. **Do you need a Blockchain?** Crypto Valley Conference on Blockchain Technology (CVCBT) 2018. https://eprint.iacr.org/2017/375 | ★★★ | 一张决策流程图：是否有多个写者、写者之间是否互相信任、是否有可信第三方……可以直接作为第 7 章"决策框架"的理论依据 |
| Purbo et al. **Benchmark and comparison between Hyperledger and MySQL.** TELKOMNIKA. https://telkomnika.uad.ac.id/index.php/TELKOMNIKA/article/download/13743/8001 | ★ | 一个简单的"区块链 vs 关系数据库"实测例子，可以作为"已有比较大多停留在性能层面"的佐证 |

### 14.2 可审计 / 账本数据库（第 2.6 节和第 6.2 节，**你的审计论点必须正面回应这些**）

| 文献 | 级别 | 为什么读 |
|---|---|---|
| Yang et al. **LedgerDB: A Centralized Ledger Database for Universal Audit and Verification.** PVLDB 13(12), 2020. https://www.vldb.org/pvldb/vol13/p3138-yang.pdf | ★★★ | 蚂蚁集团的中心化账本数据库，用 hash 和 Merkle 结构实现防篡改和不可抵赖。它和你"加固后的数据库"是同一个思路，正好可以拿来对照你的 A1–A5 结果 |
| Antonopoulos et al. **SQL Ledger: Cryptographically Verifiable Data in Azure SQL Database.** SIGMOD 2021. https://azure.microsoft.com/en-us/resources/research/sql-ledger-cryptographically-verifiable-data-in-azure-sql-database | ★★ | 微软在关系数据库里加入账本功能。它的定位就是"不需要去中心化的成本，也能获得区块链的部分好处"，可以支撑你"单一运营方时数据库就够用"的结论 |
| Yue et al. **GlassDB: An Efficient Verifiable Ledger Database System Through Transparency.** PVLDB 16, 2023. https://arxiv.org/abs/2207.00944 | ★★ | 系统梳理了可验证账本数据库的设计空间（抽象层次、威胁模型、性能），并提出了评测方法 |
| **VeriBench: Analyzing the Performance of Database Systems with Verifiability.** PVLDB 16, 2023. https://www.vldb.org/pvldb/vol16/p2145-ooi.pdf | ★★ | 从威胁模型、认证数据结构、查询、验证和审计五个维度比较可验证数据库。**"威胁模型"这个维度可以直接借来组织你的篡改实验** |
| **LedgerBench**（Zhang 等）. https://zmeihui.github.io/files/ledgerbench.pdf | ★ | 指出现有 benchmark 没有覆盖验证和审计操作，可以佐证"审计成本"这个测量维度有价值 |
| Ruan, Chen, Dinh, Lin, Ooi, Zhang. **Fine-Grained, Secure and Efficient Data Provenance on Blockchain Systems.** VLDB 2019 | ★ | 区块链上的数据溯源（provenance），和你的"所有权历史查询"直接相关 |
| Peng et al. **FalconDB: Blockchain-Based Collaborative Database.** SIGMOD 2020 | ★ | 区块链和数据库融合的一个例子，讨论部分可以提到 |

### 14.3 防篡改日志与 hash chain（第 2.4 节和第 4.5 节，hash chain 的理论来源）

| 文献 | 级别 | 为什么读 |
|---|---|---|
| Schneier, Kelsey. **Secure Audit Logs to Support Computer Forensics.** ACM TISSEC 1(3), 1999, pp. 159–176. https://www.schneier.com/academic/archives/1999/05/secure_audit_logs_to.html | ★★ | hash chain 审计日志的经典来源：让攻击者无法在不被发现的情况下修改或删除被攻破之前写入的日志。引用 hash chain 时引这篇 |
| Crosby, Wallach. **Efficient Data Structures for Tamper-Evident Logging.** USENIX Security 2009. https://www.usenix.org/conference/usenixsecurity09/technical-sessions/presentation/efficient-data-structures-tamper-evident | ★★ | 用 Merkle 树（history tree）改进 hash chain，验证只需要 O(log n)。它的安全模型是"不可信的日志服务器 + 可信的审计员"，**和你的 checkpoint 思路完全一致**，可以直接引用 |

### 14.4 数据库并发与事务（第 2.2 节、第 4.6 节、第 6.3 节）

| 文献 | 级别 | 为什么读 |
|---|---|---|
| Berenson, Bernstein, Gray, Melton, O'Neil, O'Neil. **A Critique of ANSI SQL Isolation Levels.** SIGMOD 1995. https://arxiv.org/abs/cs/0701157 | ★★★ | 隔离级别和各种并发异常（包括 lost update）的标准参考文献。写 `PG_LOCKING=none` 出现双花的原理时引这篇 |
| Ports, Grittner. **Serializable Snapshot Isolation in PostgreSQL.** PVLDB 5(12), 2012. https://arxiv.org/abs/1208.4179 | ★★ | PostgreSQL 的 MVCC 和 SERIALIZABLE 是怎么实现的。如果你想讨论"为什么不用 SERIALIZABLE 而用 FOR UPDATE"，这篇是依据 |
| Garcia-Molina, Salem. **Sagas.** SIGMOD 1987, pp. 249–259. https://www.cs.princeton.edu/research/techreps/598 | ★★★ | saga 的原始论文：一组事务要么全部完成，要么执行补偿事务撤销已完成的部分。**DvP 数据库版本的理论依据** |
| PostgreSQL 官方文档：**Transaction Isolation** https://www.postgresql.org/docs/current/transaction-iso.html 和 **Explicit Locking**（包括 advisory locks） https://www.postgresql.org/docs/current/explicit-locking.html | ★★ | `FOR UPDATE` 和 `pg_advisory_xact_lock` 的权威说明，写实现章节时引用 |
| SQLite 官方文档：**File Locking And Concurrency** https://www.sqlite.org/lockingv3.html 和 **BEGIN TRANSACTION** https://www.sqlite.org/lang_transaction.html | ★★ | 单写者模型和 `BEGIN IMMEDIATE` 的权威说明 |

### 14.5 以太坊 / EVM（第 2.3 节和第 4 章）

| 文献 | 级别 | 为什么读 |
|---|---|---|
| Antonopoulos, Wood. **Mastering Ethereum.** O'Reilly 2018（可以在 GitHub 上免费阅读：https://github.com/ethereumbook/ethereumbook ）；第 2 版 2025 年出版（Parisi 等） | ★★★ | 最适合系统入门：账户、密钥与签名、交易与 nonce、gas、智能合约、events。建议精读讲 keys、transactions 和 smart contracts 的几章 |
| Wood. **Ethereum: A Secure Decentralised Generalised Transaction Ledger**（Yellow Paper）. https://ethereum.github.io/yellowpaper/paper.pdf | ★ | 形式化规范。需要严格定义（比如交易验证、状态转换）时查阅，不用通读 |
| Solidity 官方文档：**Layout of State Variables in Storage** https://docs.soliditylang.org/en/latest/internals/layout_in_storage.html | ★★ | storage slot 和 mapping 位置的计算规则，**篡改实验的依据** |
| **EIP-191: Signed Data Standard** https://eips.ethereum.org/EIPS/eip-191 | ★★ | 数据库签名用的消息格式 |
| Foundry 官方文档中的 Anvil 部分（getfoundry.sh） | ★ | automine、`--block-time`，以及 `anvil_setStorageAt`、`anvil_rollback`、`anvil_impersonateAccount` 这些作弊接口的说明。写局限部分时要引用 |
| Narayanan, Bonneau, Felten, Miller, Goldfeder. **Bitcoin and Cryptocurrency Technologies.** Princeton University Press 2016 | ★ | 区块链基础概念的教科书（hash 指针、共识、双花），在背景章节解释"区块链为什么能防篡改"时可以引用 |

### 14.6 共识与多节点（第 7 章讨论、"以小见大"的依据）

| 文献 | 级别 | 为什么读 |
|---|---|---|
| Castro, Liskov. **Practical Byzantine Fault Tolerance.** OSDI 1999 | ★★ | BFT 共识的经典论文。论证"多节点网络里，每个节点都相当于一个 checkpoint"和"共识的代价"时引用 |
| Hyperledger Besu 文档：**Create a private network using QBFT** https://besu.hyperledger.org/private-networks/tutorials/qbft | ★ | 如果要做多节点扩展实验，照这个教程搭建；QBFT 需要 4 个验证者才能容忍拜占庭故障 |

### 14.7 证券、代币化与 DvP（第 1 章动机、第 2.1 节、第 2.5 节、第 6.4 节）

| 文献 | 级别 | 为什么读 |
|---|---|---|
| **Gesetz über elektronische Wertpapiere (eWpG)**，尤其是 § 16. https://www.gesetze-im-internet.de/ewpg/__16.html | ★★★ | § 16 第 1 款要求 Kryptowertpapierregister 运行在防伪造的记录系统上，数据要按时间顺序记录，并防止未经授权的删除和事后修改。**这条法律要求可以直接对应到你的审计维度**，是很有力的动机 |
| **Verordnung über Anforderungen an elektronische Wertpapierregister (eWpRV)** https://www.gesetze-im-internet.de/ewprv/ | ★ | 对登记系统的具体要求，比如参与者的识别和认证。可以用来佐证授权维度 |
| Bech, Hancock, Wadsworth. **On the future of securities settlement.** BIS Quarterly Review, March 2020. https://www.bis.org/publ/qtrpdf/r_qt2003i.htm | ★★ | 代币化对证券清算结算的影响，以及中央证券存管机构（CSD）的作用 |
| BIS **Annual Economic Report 2023, Chapter III**（"unified ledger"） https://www.bis.org/publ/arpdf/ar2023e3.htm | ★★ | 提出把代币化的货币和资产放在同一个可编程平台上，也就是"统一账本"，这和你 DvP 结论里"同一账本"的成立条件直接对应 |
| BIS CPMI 报告 d225（包含 DvP 案例 Box 2） https://www.bis.org/cpmi/publ/d225.pdf | ★ | 从央行和监管的角度讨论代币化与 DvP |
| **ERC-3643: T-REX – Token for Regulated EXchanges** https://eips.ethereum.org/EIPS/eip-3643 | ★★ | 已经正式确定的证券型代币标准，转让前要检查身份和合规条件。可以拿来和你的 SecurityRegistry 对比，说明简化了哪些地方 |
| ERC-1400（Security Token Standard，草案，见 GitHub 上的 ethereum/EIPs 讨论） | ★ | 另一个常被提到的证券型代币方案。注意它**没有成为正式的 EIP**，引用时要说明是草案 |

### 14.8 benchmark 方法论（第 5 章，让你的测量经得起推敲）

| 文献 | 级别 | 为什么读 |
|---|---|---|
| Raasveldt, Holanda, Gubner, Mühleisen. **Fair Benchmarking Considered Difficult: Common Pitfalls in Database Performance Testing.** DBTest 2018. https://ir.cwi.nl/pub/27862 | ★★★ | 数据库 benchmark 常见陷阱的清单，比如冷启动、配置不对等、只测一次。**写第 5 章之前一定要读**，你那个 100 ms 轮询陷阱正好可以作为例子 |
| Dean, Barroso. **The Tail at Scale.** Communications of the ACM 56, 2013, pp. 74–80. https://research.google/pubs/pub40801/ | ★★ | 为什么要报告尾延迟（p95、p99），而不只是平均值 |
| Hoefler, Belli. **Scientific Benchmarking of Parallel Computing Systems.** SC 2015 | ★★ | benchmark 结果的统计报告规范：怎么报告分布、置信区间，以及需要多少次重复 |
| Jain. **The Art of Computer Systems Performance Analysis.** Wiley 1991 | ★ | 性能评估的经典教科书，实验设计和指标选择的问题都可以查 |

### 14.9 系统设计的综合参考

| 文献 | 级别 | 为什么读 |
|---|---|---|
| Kleppmann, Riccomini. **Designing Data-Intensive Applications, 2nd Edition.** O'Reilly 2026（第 1 版 2017） | ★★★ | 事务、隔离级别、一致性与共识、日志的系统讲解，写第 2 章时最好用的参考书。重点看 transactions 和 consistency & consensus 这两章 |

### 14.10 论文写作

| 文献 | 级别 | 为什么读 |
|---|---|---|
| Zobel. **Writing for Computer Science**, 3rd ed. Springer 2014 | ★★★ | 从提出研究问题到写作风格、图表、实验与统计，都有详细指导。很多大学图书馆可以免费下载电子版 |
| 你们学院或导师给的论文模板和写作指南 | ★★★ | 格式、篇幅和引用风格都以它为准 |
| 你们大学关于 AI 工具使用的规定 | ★★★ | 见本文第 13 部分 |

### 14.11 建议的阅读顺序

1. **现在就读**（写第 3 章用）：Ruan et al. 2021、Wüst & Gervais 2018、eWpG § 16、Mastering Ethereum 的相关章节
2. **写第 2、4 章时读**：BLOCKBENCH、LedgerDB、Schneier & Kelsey、Crosby & Wallach、Berenson et al.、Sagas、PostgreSQL 和 SQLite 的文档
3. **写第 5 章之前读**：Raasveldt et al.、The Tail at Scale
4. **写第 7 章时读**：VeriBench、GlassDB、SQL Ledger、PBFT、BIS 的报告
5. **贯穿全程**：Zobel、DDIA

每读完一篇，就按 3.3 的模板写一段笔记，放进仓库的 `notes/` 文件夹，然后 commit。这样你的 Related Work 会随着阅读一点点自然长出来。
