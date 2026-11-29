# 学习路线图：按顺序把所有东西串起来

> 这份文档把 6 份文档、代码的 7 个 Step、阅读清单和写作任务串成**一条学习顺序**。
> 每个阶段都包括：**学什么 → 读什么 → 动手做什么 → 写什么 → 自测**。自测都通过了，再进入下一阶段。
> 时间是按"每周 15–20 小时"估算的，请按你自己的截止日期伸缩。顺序比速度重要。

| 阶段 | 主题 | 建议时长 | 产出 |
|---|---|---|---|
| 0 | 准备环境 | 2–3 天 | 本地跑通全部系统 |
| 1 | 打地基：三种 backend 的原理 | 1–2 周 | 第 3 章草稿 |
| 2 | 统一测量路径（Step 1） | 3–4 天 | 4.1–4.3 节 |
| 3 | 授权（Step 2） | 1 周 | 4.4 节 |
| 4 | 审计（Step 3）**核心** | 1.5–2 周 | 4.5 节 + Related Work 的审计部分 |
| 5 | 并发（Step 4） | 1 周 | 4.6 节 |
| 6 | DvP（Step 5，可选） | 1 周 | 4.7 节 |
| 7 | 方法论与正式实验 | 1–2 周 | 第 5 章 + 原始数据 |
| 8 | 分析与结果 | 1–2 周 | 第 6 章 |
| 9 | 讨论、引言、收尾 | 2–3 周 | 完整初稿 |

---

## 阶段 0：准备环境（2–3 天）

**做**
1. 照 `GIT_GUIDE.md` 把仓库 clone 到本地。
2. 照 `WRITING_FAQ.md` 第 4 部分安装 Python 依赖、Anvil 和 PostgreSQL（在国内注意 4.1、4.2）。
3. 运行 `FRESH=1 scripts/start_all.sh`，三个端口都返回 `ok`。
4. 运行 `pytest -q tests/test_v2_api.py`，全部通过。
5. 运行 `streamlit run ui/app.py`，把四个 tab 都点一遍。
6. 安装 Zotero，建一个 `notes/` 文件夹，以后的读书笔记都放在这里。

**自测**
- [ ] 能独立重启整个系统
- [ ] 能用 UI 完成一次发行 → 转让 → 查看历史 → 审计

---

## 阶段 1：打地基——三种 backend 的原理（1–2 周）

> 目标：不看代码也能讲清楚三者在**设计上**有什么不同。这是导师最看重的部分。

**学**（概念，配合 `WRITING_FAQ.md` 第 2 部分）
- 关系数据库：ACID、事务、隔离级别、锁（2.5）
- 区块链：账户、私钥 / 签名、交易、nonce、区块、events 与 state（2.7、2.9）
- 信任模型（2.3），immutability 和 tamper-evidence（2.1），finality 和 durability（2.4）

**读**
1. ★★★ *Mastering Ethereum*：keys / addresses、transactions、smart contracts 这几章
2. ★★★ *DDIA*（Kleppmann）：transactions 一章
3. ★★★ Ruan et al. 2021 *Blockchains vs. Distributed Databases*
4. ★★★ Wüst & Gervais 2018 *Do you need a Blockchain?*
5. ★★★ eWpG § 16（原文只有几段）

**做**
- 每读完一篇，按 `WRITING_FAQ.md` 3.3 的模板写一份笔记，存到 `notes/`，然后 commit。
- 自己画一张"三种 backend 的信任模型"示意图（手画拍照也可以）。

**写**
- **第 3 章草稿**：比较维度和理由，加上概念比较表。可以参考 `THESIS_OUTLINE.md` 第 3 章和 `MIGRATION.md` 第 0 部分。
- 写好后发给 Prof. Malendorf，确认方向和 RQ。

**自测**
- [ ] 能用三句话解释：为什么 Anvil 上的 `transact({'from': alice})` 不能证明是 Alice 本人发起的
- [ ] 能说出数据库默认只保存什么、区块链天然保存什么
- [ ] 能解释"单节点区块链"和"多节点区块链"在信任模型上的区别
- [ ] 能回答 `DEFENSE_QA.md` 的 A1、A4、B1

---

## 阶段 2：统一测量路径（Step 1，3–4 天）

**读代码**
- `git show 718068a`（Step 1 的 commit）
- `MIGRATION.md` 第 1 部分（文件对照表）、3.1（合约变化 1、2）、3.3、3.13、3.14 的 baseline 部分
- 文件：`client/sdk.py` 的前半部分、`experiments/v2/common.py`、`baseline.py`、`analyze.py`

**做**
- 跑一次 `python experiments/v2/baseline.py --runs 20`，再用 `analyze.py` 汇总结果。
- 完成 `LEARNING.md` 的**练习 1**（`GET /securities?owner=`）。

**写**
- 4.1 总体架构（画架构图）、4.2 业务模型、4.3 模式开关的设计理由

**自测**
- [ ] 能解释为什么不再使用 `phase6/` 的数据
- [ ] 不看文档也能说出一次请求经过的路径：client → HTTP → FastAPI → 存储

---

## 阶段 3：授权（Step 2，1 周）

**学**
- authentication 和 authorization 的区别（`WRITING_FAQ.md` 2.2）
- 签名与恢复签名者、EIP-191、防重放（version / nonce）

**读代码**
- `git show 6e8dcab`
- `MIGRATION.md` 第 2 部分（**整节都要读**）、3.5、3.6、3.7.1、3.7.2、3.8 的 repository 部分、3.9
- 文件：`backend/auth.py`，三个 backend 的 `transfer()`，`client/sdk.py` 的 `sign()` 和 `transfer()`

**读**
- ★★ EIP-191（很短）
- 复习 *Mastering Ethereum* 讲 transactions 的那一章，重点看 nonce 和签名

**做**
- `AUTH_MODE=none` 和 `AUTH_MODE=signature` 两种模式下各跑一次 `functional_matrix.py --groups B`，对比结果。
- 在 UI 里试一次"Carol 冒充转让"。
- 完成 `LEARNING.md` 的**练习 2**（给签名消息加过期时间）。

**写**
- 4.4 节：授权机制，画"旧 vs 新"两张时序图

**自测**
- [ ] 能讲清楚 prepare → sign → submit 三步，以及私钥为什么从来不离开 client
- [ ] 能解释 SQLite 为什么必须改用 `BEGIN IMMEDIATE`
- [ ] 能逐一说明 B1–B6 每个场景在测什么
- [ ] 能回答 `DEFENSE_QA.md` 的 C1–C4

---

## 阶段 4：审计（Step 3，1.5–2 周）——**你论文的核心**

**学**
- hash chain，以及为什么运营方能够重算 hash
- 四项审计检查（`MIGRATION.md` 3.10），checkpoint 的作用
- Solidity 的 storage 布局（`WRITING_FAQ.md` 5.7）

**读代码**
- `git show c2aecbd`
- `MIGRATION.md` 3.1 的变化 3、3.7.1 的 `append_event`、3.8 的 advisory lock、3.10、3.11
- 文件：`backend/audit.py`（**逐行读**），各 backend 的 `history`、`verify`、`tamper`，`functional_matrix.py` 的 A 组

**读**
1. ★★★ LedgerDB（PVLDB 2020）
2. ★★ Schneier & Kelsey 1999（hash chain 审计日志的来源）
3. ★★ Crosby & Wallach 2009（checkpoint 和可信审计员的思路）
4. ★★ SQL Ledger（SIGMOD 2021）
5. ★★ Solidity 文档：Layout of State Variables in Storage

**做**
- 在 4 种配置下跑 `functional_matrix.py --groups A`，配置组合见 `LEARNING.md`。
- 在 UI 里手动做一遍：保存 checkpoint → 篡改 → 审计 → 带 checkpoint 再审计。
- 用 `cast storage` 查看一次合约 storage，验证 slot 的计算。
- 完成 `LEARNING.md` 的**练习 3**（只审计单只证券）。

**写**
- 4.5 节：审计机制
- 第 2 章的"防篡改日志"和"可审计数据库"两节的初稿（Related Work 的一部分）

**自测**
- [ ] 能解释 A3 为什么在数据库上能被检测到（提示：签名，不是 hash chain）
- [ ] 能解释 A4 为什么三方都只能靠 checkpoint 发现，以及多节点网络如何补上这个缺口
- [ ] 能解释 A5 在区块链上检测不到的原因，并说明在生产环境里为什么不会这样
- [ ] 能说清楚你的工作和 LedgerDB 的区别（`WRITING_FAQ.md` 1.4）
- [ ] 能回答 `DEFENSE_QA.md` 的 D1–D6

---

## 阶段 5：并发（Step 4，1 周）

**学**
- lost update / 双花，READ COMMITTED 和 SERIALIZABLE，EVM 的顺序执行

**读代码**
- `git show 11b53b1`
- `MIGRATION.md` 3.8 的 `PG_LOCKING`、3.14 的 concurrency 部分
- 文件：`experiments/v2/concurrency.py`（重点看 `run_batch` 和不变量检查）

**读**
1. ★★★ Berenson et al. 1995 *A Critique of ANSI SQL Isolation Levels*
2. ★★ PostgreSQL 文档：Transaction Isolation、Explicit Locking
3. ★★ SQLite 文档：File Locking and Concurrency
4. ★ Ports & Grittner 2012

**做**
- 先用默认配置、再用 `PG_LOCKING=none` 各跑一次小规模的 `concurrency.py`，亲眼看到双花，再看审计怎么报告它。
- 完成 `LEARNING.md` 的**练习 4**（画出拒绝原因的分布图）。

**写**
- 4.6 节：三种并发控制机制的对比

**自测**
- [ ] 能解释为什么每只证券要分配独立的 owner
- [ ] 能解释加上 hash chain 后，PostgreSQL 的吞吐量为什么会下降
- [ ] 能回答 `DEFENSE_QA.md` 的 E1–E4

---

## 阶段 6：DvP（Step 5，1 周；时间紧可以跳过或压缩）

**读代码**
- `git show 77a3785`
- `MIGRATION.md` 3.1 的变化 4、3.2、3.12
- 文件：`contracts/CashToken.sol`、`SecurityRegistry.acceptOffer`、`backend/dvp_flow.py`

**读**
1. ★★★ Garcia-Molina & Salem 1987 *Sagas*
2. ★★ BIS Quarterly Review 2020 *On the future of securities settlement*
3. ★★ BIS Annual Economic Report 2023, Chapter III（unified ledger）
4. ★★ ERC-3643

**做**
- 跑 `functional_matrix.py --groups D` 和一次小规模的 `dvp.py`。
- 可选：**练习 5**（崩溃恢复）。

**写**
- 4.7 节：两种结算流程的对比图

**自测**
- [ ] 能解释 saga 能处理哪类失败、处理不了哪类失败
- [ ] 能说明"同一账本"这个成立条件
- [ ] 能回答 `DEFENSE_QA.md` 的 F1–F3

---

## 阶段 7：方法论与正式实验（1–2 周）

**读**
1. ★★★ Raasveldt et al. 2018 *Fair Benchmarking Considered Difficult*
2. ★★ Dean & Barroso 2013 *The Tail at Scale*
3. ★★ Hoefler & Belli 2015（结果的统计报告规范）

**做**
1. 对照 `WRITING_FAQ.md` 第 7 部分检查实验设计：次数、warmup、FRESH、种子、要记录的环境信息。
2. 找一个空闲时段，先运行 `QUICK=1 scripts/run_all_experiments.sh` 确认能跑通，再运行完整版 `scripts/run_all_experiments.sh`。
3. **把 `results/` 备份**（网盘，或者推到一个单独的分支）。
4. 记录硬件和软件版本。

**写**
- 第 5 章：两类结果的区别、实验环境、配置矩阵、指标、公平性措施（可以把 100 ms 轮询陷阱作为例子写进去）、threats to validity

**自测**
- [ ] 能说明为什么功能矩阵只需要跑一次
- [ ] 能列出至少 4 条 threats to validity

---

## 阶段 8：分析与结果（1–2 周）

**做**
- 照 `WRITING_FAQ.md` 第 8 部分画图：箱线图、并发折线图、DvP 堆叠柱状图、audit scaling 曲线。
- 把画图脚本也放进仓库（比如 `experiments/v2/plots.py`），然后 commit。

**写**
- 第 6 章：每一节都按"问题 → 设置 → 结果 → 解释"来写
- 6.5 节"保证的成本"汇总图，这是全文最重要的一张图

**自测**
- [ ] 每张图的 caption 都写明了实验配置
- [ ] 遇到"意外结果"时，按 `WRITING_FAQ.md` 第 9 部分的思路处理过

---

## 阶段 9：讨论、引言、收尾（2–3 周）

**读**
- ★★ VeriBench、GlassDB（完善 Related Work）
- ★★ Castro & Liskov 1999 PBFT（为"以小见大"的讨论提供依据）
- ★★★ Zobel *Writing for Computer Science*：写作风格和修改相关的章节

**写**（按这个顺序）
1. 第 7 章 Discussion：回答 RQ，用三层框架做外推，给出决策框架
2. 完成第 2 章
3. 第 8 章 Conclusion
4. 第 1 章 Introduction
5. 摘要（`WRITING_FAQ.md` 10.7）
6. AI 使用声明（`WRITING_FAQ.md` 第 13 部分，**提前问清楚学校的规定**）

**收尾**
- 通读全文，检查术语是否统一（`WRITING_FAQ.md` 10.3）
- 给代码打 tag：`git tag thesis-submission && git push --tags`
- 按 `DEFENSE_QA.md` 准备答辩

---

## 每周的固定节奏（建议）

| 时间 | 做什么 |
|---|---|
| 每次开始前 | `git pull`；花 5 分钟回顾上次写的笔记 |
| 学习时 | 按"读一段 → 合上文档用自己的话写下来 → 再对照检查"的方式 |
| 每次结束时 | 把笔记和草稿 commit 并 push |
| 每周一次 | 回到当前阶段的"自测"清单，逐项勾选；没通过的列入下周计划 |
| 每 2–4 周 | 给导师发一页进度：做了什么、遇到什么问题、下一步计划（`WRITING_FAQ.md` 11.1） |

## 卡住的时候

1. 先查 `WRITING_FAQ.md`（96 个问题）
2. 代码问题查 `MIGRATION.md` 的对应小节和第 7 部分的排错表
3. 概念问题回到对应的 ★★★ 文献
4. 还是不行，就把问题写成一段话记下来，下次和导师见面时问。很多时候，把问题写清楚，答案自己就出来了
