# Git 使用笔记：怎么在自己电脑上 commit / push

## 第一次：准备（只做一次）

### 1. 安装 Git
- Windows：https://git-scm.com/download/win （安装时全部用默认选项）
- Mac：在终端输入 `git --version`，系统会提示安装

### 2. 设置你的名字和邮箱（会显示在每个 commit 上）
```bash
git config --global user.name "你的名字"
git config --global user.email "你注册 GitHub 用的邮箱"
```

### 3. 准备 token（GitHub 不能用账号密码 push）
1. 打开 https://github.com/settings/tokens
2. 点 "Generate new token (classic)"
3. 勾选 `repo`，选一个有效期
4. 生成后**立刻复制保存**（只显示一次）

### 4. 把仓库下载到电脑
```bash
git clone https://github.com/tiankongxiamai/securities-backend-thesis.git
cd securities-backend-thesis
```

---

## 日常流程（每次改完）

```bash
git pull                 # 1. 开始工作前：先同步最新版本
# ... 修改代码 / 写文档 ...
git status               # 2. 看看改了哪些文件
git add .                # 3. 把改动放进"待提交"（也可以只 add 某个文件：git add docs/xxx.md）
git commit -m "Ch3: first draft of functional comparison table"   # 4. 提交，并写清楚做了什么
git push                 # 5. 上传到 GitHub
```

第一次 push 时会要求登录：
- Username：`tiankongxiamai`
- Password：**粘贴第 3 步的 token**（不是 GitHub 登录密码）

之后一般会记住，不用每次都输入。

---

## 常用命令速查

| 想做什么 | 命令 |
|---|---|
| 看提交历史 | `git log --oneline` |
| 看某个 commit 改了什么 | `git show <commit号>` |
| 看我还没提交的改动 | `git diff` |
| 放弃某个文件的修改（还没 add 的） | `git restore <文件>` |
| 把已经 add 的文件撤回 | `git restore --staged <文件>` |
| 回到某一步看看（只读） | `git checkout <commit号>`，看完用 `git checkout main` 回来 |
| 查看所有分支 | `git branch -a` |
| 切换到示例结果分支 | `git checkout example-results` |
| 新建一个分支做实验性修改 | `git checkout -b my-experiment` |
| 第一次 push 新分支 | `git push -u origin my-experiment` |

---

## 好习惯

- **commit 小而频繁**：写完一节、改完一个功能就 commit 一次。
- **message 写清楚**：`"Step 2 exercise: add expiry to signed message"` 比 `"update"` 有用得多。
- **开始前先 `git pull`**，避免和网页上或其他电脑上的修改冲突。
- **不要上传**：密码、token、`.env`、数据库文件、大的实验结果。`.gitignore` 已经排除了 `data/ logs/ results/ build/ deployments/`；以后新增这类文件记得加进去。
- **论文正文也可以放进仓库**，比如建一个 `thesis/` 文件夹放 LaTeX 或 Markdown，这样写作也有版本历史。

---

## 出问题时

| 现象 | 处理 |
|---|---|
| push 时 `Authentication failed` | 密码处要填 token；token 可能已过期，重新生成一个 |
| push 时 `rejected ... fetch first` | 远程有你本地没有的提交：先 `git pull`，再 `git push` |
| pull 后出现 `CONFLICT` | 打开冲突文件，找到 `<<<<<<<` `=======` `>>>>>>>` 标记，手动保留正确的内容，删掉标记，然后 `git add <文件>`、`git commit` |
| 在国内连接 GitHub 很慢或超时 | 等一会儿重试；仍不行可以换个网络环境 |
| commit message 写错了（还没 push） | `git commit --amend -m "新的 message"` |

---

## 不想用命令行？

可以用 **GitHub Desktop**（https://desktop.github.com ）：
- 用 GitHub 账号直接登录，不需要 token
- 左侧勾选要提交的文件 → 左下角写 message → Commit → 右上角 Push origin
