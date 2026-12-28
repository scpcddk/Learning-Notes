# Git 常用操作笔记

---

## 零、工程流程导航

| 任务场景 | 对应章节 |
| :--- | :--- |
| 接手项目、确认仓库边界、配置身份和远程 | [一、仓库接入与基础](#一仓库接入与基础) |
| 修改代码、检查差异、拆分和提交变更 | [二、日常开发与提交](#二日常开发与提交) |
| 同步分支、审查 PR/MR、整合变更和解决冲突 | [三、分支协作与代码审查](#三分支协作与代码审查) |
| 创建发布版本、交付产物和处理生产故障 | [四、版本发布与生产回滚](#四版本发布与生产回滚) |
| 撤销变更、找回提交、定位回归和排查错误 | [五、撤销恢复与故障排查](#五撤销恢复与故障排查) |
| 统一文件规则、管理敏感信息、优化仓库体积和备份 | [六、仓库规范与长期维护](#六仓库规范与长期维护) |

---

## 一、仓库接入与基础

### 1.1 初始化 Git 仓库

#### 1.1.1 确认位置并初始化

- **`git --version`**：检查 Git 是否可用。
- **`git rev-parse --show-toplevel`**：只读查询，**显示当前工作树的根目录**。
  - 返回上级目录时，说明当前命令作用于上级仓库，文件的跟踪状态需另查。
  - `rev-parse` 是 Git 的底层解析命令，用于解析引用或查询仓库信息；`--show-toplevel` 指定输出工作区顶层目录。
  - 若提示 `not a git repository`，可在确认目录后为需要独立版本管理的项目初始化仓库。[Git rev-parse 文档](https://git-scm.com/docs/git-rev-parse)

父子目录都已初始化时，以当前目录实际找到的仓库为准，见[嵌套仓库与项目组织](#14-嵌套仓库与项目组织)。

`git init` 创建本地仓库；普通仓库的对象、引用及其他管理数据通常保存在 `.git/` 目录中。

| 命令 | 新仓库的初始分支名 |
| :--- | :--- |
| `git init` | 取 `init.defaultBranch` 设置的值；未设置时使用当前 Git 版本的内置默认名 |
| `git init -b main` | 明确指定为 `main`（`-b` 是 `--initial-branch` 的简写，完整写法为 `git init --initial-branch=main`） |

##### 1.1.1.1 设置或查询默认初始分支

显式 `-b` 指定优先于 `init.defaultBranch`。`main` 和 `master` 都是普通的分支名，按项目约定选用即可。

| 命令 | 作用 |
| :--- | :--- |
| `git config --global init.defaultBranch main` | 设置当前用户级默认初始分支为 `main`，影响此后所有 `git init` |
| `git config --global init.defaultBranch` | 查询用户级配置值；无输出表示未设置，Git 回退到内置默认名 |
| `git config --show-origin --get init.defaultBranch` | 跨 system / global / local 三层查询，并显示实际生效值及其来源文件 |

> [!warning] 全局配置的边界
>
> - `init.defaultBranch` **只影响新建仓库**，不会重命名任何已有仓库的初始分支。
> - Windows Git 与 WSL Ubuntu Git 各自读取自己的全局配置路径，同一项配置在两端独立存储，不会互相同步（详见[配置来源](#1141-windows-git-与-wsl-ubuntu-的配置来源)）。

**边界验证：已有仓库 vs 新建仓库**

假设已有仓库当前分支是 `master`，此时执行 `git config --global init.defaultBranch develop`：

1. 已有仓库的 `master` **保持不变**，全局配置不会反向改写任何已有仓库的分支名；
2. 以后直接 `git init` 的新仓库，初始分支为 `develop`；
3. 以后执行 `git init -b main` 的新仓库，初始分支为 **`main`**（显式 `-b` 优先）。

若 `git config --global init.defaultBranch` 无输出，说明用户级未设置；先用 `git config --show-origin --get init.defaultBranch` 跨层核对，仍无输出则回退到 Git 内置默认名。

`-b` 也可指定 `dev`、`develop` 等其他名称。[Git init 文档](https://git-scm.com/docs/git-init)

```bash
# 在需要建立独立仓库的目录中执行。
git init -b main
git status
```

首次提交前，`git status` 的英文输出开头通常如下：

```text
On branch main

No commits yet
```

> [!note] 首次提交建立分支引用
>
> 此时 `HEAD` 已指向 `main` 分支名，但 `main` 尚未指向任何提交；首次成功提交后，`main` 才真正指向新的根提交。

文件经暂存和提交后进入本地历史，推送是独立的远程操作。[首次提交的输出](#251-读懂首次提交的输出) · [Git 术语表](https://git-scm.com/docs/gitglossary)

#### 1.1.2 克隆已有工程

- 接手已有工程时从远程克隆：`git clone` 通常自动配置 `origin` 并检出远程默认分支。
- 若项目包含子模块，见[嵌套仓库与项目组织](#14-嵌套仓库与项目组织)。
- 已有本地提交且远程也有提交时，先 `fetch` 查清双方历史再决定如何整合。[Git clone 文档](https://git-scm.com/docs/git-clone)

---

#### 1.1.3 配置提交身份

##### 1.1.3.1 配置范围与覆盖顺序

| 参数 | 作用范围 | 常见配置文件 |
|---|---|---|
| `--system` | 读取这份系统配置的 Git 安装环境中的各用户和仓库。写入通常需要管理员权限。 | `$(prefix)/etc/gitconfig`，例如 Ubuntu 的 `/etc/gitconfig`。 |
| `--global` | 当前用户在该 Git 环境下的默认设置。 | `~/.gitconfig` 或 XDG 配置目录中的 `git/config`。 |
| `--local` | 当前仓库。查询和写入都需要在 Git 仓库上下文中执行。 | 普通仓库中的 `.git/config`。 |

指定范围时，查询只读对应层，设置只写对应层。在仓库中写入配置时，默认写入仓库级配置。查询时省略范围，Git 会读取各层并按优先级选择值。[Git config](https://git-scm.com/docs/git-config)

例如，在多用户共用的 Linux 开发服务器上，管理员可以在 `/etc/gitconfig` 预设公共默认值，如 HTTP 代理（`http.proxy`）和编辑器（`core.editor`）。

每位开发者再通过 `--global` 设置自己的 `user.name` 和 `user.email`，项目有专用身份时再用 `--local` 覆盖。[Git config](https://git-scm.com/docs/git-config)

> [!important] 按配置项逐个判断优先级
>
> 对 `user.name`、`user.email` 等单值配置，这三个范围的优先级从高到低是 **`local` → `global` → `system`**。仓库级只设置用户名时，邮箱仍可使用用户级的值。

假设这三个范围的配置如下，并且没有更高优先级的覆盖。

| 配置项 | 系统级 | 用户级 | 仓库级 | 当前仓库查询结果 |
|---|---|---|---|---|
| `user.name` | `SystemDev` | `Developer` | `ProjectDev` | `ProjectDev`（`local`） |
| `user.email` | `system@example.com` | `dev@example.com` | 未设置 | `dev@example.com`（`global`） |

启用了独立工作树配置时，`worktree` 层优先于 `local`。`git -c` 提供的命令级配置还可覆盖这些文件中的值。[Git config](https://git-scm.com/docs/git-config)

**（1）用 `--list` 查看全量配置**

`git config --list` **逐层展开读取到的所有配置键值对，不去重**；配合范围参数可过滤单层。

| 命令 | 输出 |
| :--- | :--- |
| `git config --list` | 展开 system → global → local（→ worktree）各层全部配置；单值键在多层出现时会重复列出 |
| `git config --system --list` | 只展开系统层 |
| `git config --global --list` | 只展开用户层 |
| `git config --local --list` | 只展开仓库层（需位于 Git 仓库中） |

> [!warning] `--list` 不去重，重复出现是正常现象
>
> 三层都配置了 `user.name` 时，`git config --list` 会三行全列出来，这不是配置异常。查某键**实际生效的值**请直接用 `git config user.name`，不要在 `--list` 里手动数哪行排最下。

**（2）用 `--show-origin` 看来源文件**

`--show-origin` 可与 `--list` 组合，**每行前缀 `file:<路径>`**，直接定位配置来自哪个文件：

| 命令 | 输出 |
| :--- | :--- |
| `git config --show-origin --list` | 每行带 `file:` 路径前缀，覆盖 system → global → local 全部配置 |
| `git config --global --show-origin --list` | 只展开用户层及其来源文件 |

典型的 Windows 输出示例：

```text
file:C:/Program Files/Git/etc/gitconfig  core.autocrlf=true
file:C:/Users/用户名/.gitconfig          user.name=Developer
file:C:/Users/用户名/.gitconfig          user.email=dev@example.com
file:.git/config                          user.name=Student
```

**路径 → 配置级别速查（Windows）**

| 路径模式 | 配置级别 | 说明 |
| :--- | :--- | :--- |
| `file:C:/Program Files/Git/etc/gitconfig` | `system` | 整台机器的 Git 默认配置 |
| `file:C:/Users/用户名/.gitconfig` | `global` | 当前用户的默认配置 |
| `file:.git/config` | `local` | 当前仓库（上例中 `user.name` 最终生效为 `Student`） |

> [!example] 排查场景：全局正确但某仓库作者不对
>
> 运行 `git config --show-origin --list`，第一眼检查 `file:.git/config` 那行是否覆盖了 `user.name` 或 `user.email`；删除或改对仓库级配置即可恢复全局生效。

分页界面按 `q` 退出；输出中若含令牌、密码等敏感信息，分享前先遮盖。

**（3）用 `--show-origin --get <键>` 查单键来源**

`--list` 是全量展开，`--get` 则**只取指定键实际生效的那一条**，搭配 `--show-origin` 可一行定位值与来源文件：

| 命令 | 输出 |
| :--- | :--- |
| `git config --get user.email` | 只输出生效值，不带来源 |
| `git config --show-origin --get user.email` | 输出一行：`file:<来源路径> 生效值` |
| `git config --global --show-origin --get user.email` | 范围参数叠加：只在 global 层查该键，忽略 local / system |

> [!tip] `--list` vs `--get` 怎么选
>
> - **全面排查配置**：用 `--show-origin --list`，一眼看清所有层级及其来源。
> - **只核对单个键**（如 `user.name` / `user.email`）：用 `--show-origin --get <键>`，Git 直接按优先级给出最终生效值。

**常见排查：双环境作者不一致**

Windows PowerShell 与 WSL Ubuntu 各自读取自己的 `~/.gitconfig`。发现同一份代码在两端提交邮箱不同时，分别在两个终端执行 `git config --show-origin --get user.email`，核对 `file:` 路径是否指向同一文件。

##### 1.1.3.2 设置和核对提交身份

公司和个人项目需要不同身份时，可在相应仓库设置 `--local` 值。例如，团队项目需要指定邮箱时，只在该项目中设置 `user.email` 就够了。同一用户的其他仓库仍会按各自的配置取值。

```bash
git config --local user.name "你的提交名"
git config --local user.email "your-name@example.com"
```

**分层查询**

在仓库中运行以下只读命令，分别查看系统级、用户级和仓库级的用户名。`--includes` 会读取该层引入的配置文件。

```bash
git config --system --includes --show-origin --get user.name
git config --global --includes --show-origin --get user.name
git config --local --includes --show-origin --get user.name
```

**查询当前仓库取值**

`--show-scope` 显示 Git 选中值的作用域，`--show-origin` 显示来源。[Git config 查询选项](https://git-scm.com/docs/git-config)

```bash
git config --show-scope --show-origin --get user.name
git config --show-scope --show-origin --get user.email
```

查询系统级的 `user.name` 时，如果无输出、无报错且退出码为 `1`，表示这次查询没有找到该键。要查看系统级还设置了什么，可用 `git config --system --includes --name-only --list`，只列配置键名。[Git config](https://git-scm.com/docs/git-config)

##### 1.1.3.3 提交作者与 GitHub 账号

> [!note] 提交身份与远程认证
>
> **提交作者信息会写入历史**。推送时用 SSH 密钥或 HTTPS 凭证验证推送者的身份，凭证助手可管理平台令牌等凭证。同一个有推送权限的账号可以推送包含多位作者的提交。[Git config](https://git-scm.com/docs/git-config) · [Git 凭证](https://git-scm.com/docs/gitcredentials)

GitHub 根据**提交作者邮箱**关联 GitHub 账号。可以使用与账号关联的邮箱，也可以使用 GitHub 为该账号提供的 `noreply` 地址。[GitHub 提交邮箱](https://docs.github.com/en/account-and-profile/concepts/email-addresses#commit-email-addresses)

| 提交中的作者邮箱 | GitHub 账号归属 |
|---|---|
| 邮箱相同或不同，均关联到同一个账号 | 同一个账号，提交中的作者名可以不同。 |
| 两个邮箱分别关联到不同账号 | 分别归到对应账号。 |
| 某次提交的邮箱未关联任何账号 | 该提交仍有 Git 作者信息，GitHub 上可能显示为未关联作者。 |

---

#### 1.1.4 选择 Git 命令行环境

- **Git Bash** 随 Git for Windows 提供，使用 Bash 作为命令行 Shell，可运行 Git 和常用 Unix 命令。[Git for Windows](https://gitforwindows.org/)

- **PowerShell** 是跨平台 Shell。[PowerShell](https://learn.microsoft.com/powershell/scripting/overview)

- **WSL** 可在 Windows 上运行 Ubuntu 等 Linux 发行版。[WSL](https://learn.microsoft.com/en-us/windows/wsl/faq)

| 环境 | 同一个 D 盘目录的写法 | 列出目录内容 |
|---|---|---|
| PowerShell（Windows） | `D:\demo` | `Get-ChildItem` |
| [Git Bash](https://gitforwindows.org/file-names-branch-names-path-quotation-executable-bit-and-file-modes-core-filemode.html) | `/d/demo` | `ls` |
| [WSL Ubuntu（默认挂载）](https://learn.microsoft.com/en-us/windows/dev-environment/wsl-interop#access-windows-files-from-linux) | `/mnt/d/demo` | `ls` |

Windows 上的 PowerShell 把 `ls` 和 `rm` 分别设为 `Get-ChildItem` 和 `Remove-Item` 的别名，参数按 PowerShell 语法解释。[PowerShell 别名](https://learn.microsoft.com/en-us/powershell/scripting/learn/shell/using-aliases)

PowerShell 和 Git Bash 可以调用同一套 Git for Windows。

##### 1.1.4.1 Windows Git 与 WSL Ubuntu 的配置来源

Windows 和 WSL Ubuntu 分别安装 Git 时，两套 Git 默认各自读取用户全局配置。[Microsoft Learn 的 WSL Git 指南](https://learn.microsoft.com/en-us/windows/wsl/tutorials/wsl-git)

- **Windows PowerShell** 通常调用 `git.exe`，常见的全局配置路径是 `C:\Users\用户名\.gitconfig`。

- **WSL Ubuntu** 通常调用 `/usr/bin/git`，常见的全局配置路径是 `/home/用户名/.gitconfig`。

Git 还可读取 XDG 配置目录中的 `git/config`，也可通过 `GIT_CONFIG_GLOBAL` 指定全局配置文件。[Git 配置文件](https://git-scm.com/docs/git-config)

> [!note] 同一个工作树共用仓库数据
>
> 在 WSL 默认挂载下，`D:\LearningNotes` 和 `/mnt/d/LearningNotes` 指向同一个目录。如果两边操作的是同一个工作树，就共用工作区文件、暂存区、提交历史和仓库级配置（普通仓库中的 `.git/config`）。[WSL 文件系统](https://learn.microsoft.com/en-us/windows/wsl/filesystems) · [Git 仓库结构](https://git-scm.com/docs/gitrepository-layout)
>
> 同一工作树若已设置仓库级 `user.email`，且没有更高优先级的设置或身份覆盖，两端提交时都会使用这个邮箱。只有回退到各自的全局配置时，两端全局邮箱的差异才会影响提交身份。[Git config](https://git-scm.com/docs/git-config)

只读核对时，在 PowerShell 用 `Get-Command git`，在 WSL Ubuntu 的 Bash 用 `command -v git`，先确认各自调用的 Git。随后在两个终端进入同一个工作树，分别查询两端全局范围内的用户名、邮箱及来源。

```bash
git config --global --includes --show-origin --get-regexp '^user\.(name|email)$'
```

两端的值相同时，仍要看来源路径才能判断各自读取了哪份配置。要确认当前仓库最终选中的值，见[设置和核对提交身份](#1132-设置和核对提交身份)中带 `--show-scope` 的查询。

---

### 1.2 关联远程仓库

#### 1.2.1 Git 与托管平台

Git 是**分布式版本控制系统**，可以在本地离线提交、比较差异和管理分支。GitHub、Gitee、GitLab 提供**远程 Git 仓库托管和团队协作**。[Pro Git](https://git-scm.com/book/en/v2/Getting-Started-What-is-Git%3F)

| 平台 | 协作功能 |
|---|---|
| GitHub | 通过 Pull Request 审查改动，用 GitHub Actions 自动构建、测试和部署。[Pull Request](https://docs.github.com/en/pull-requests/reference/pull-requests) · [GitHub Actions](https://docs.github.com/en/actions/get-started/understand-github-actions) |
| Gitee | 托管 Git 仓库，通过 Pull Request 组织代码审查与合并。[Gitee 代码审查](https://help.gitee.com/%E5%BC%80%E5%8F%91%E5%8D%8F%E4%BD%9C/%E4%BD%BF%E7%94%A8PullRequest%E5%8A%9F%E8%83%BD%E8%BF%9B%E8%A1%8C%E4%BB%A3%E7%A0%81%E5%AE%A1%E6%9F%A5) |
| GitLab | 通过 Merge Request 协作，集成 CI/CD。可使用 GitLab.com 托管服务或自行部署。[GitLab CI/CD](https://docs.gitlab.com/ci/pipelines/) · [GitLab 部署方式](https://docs.gitlab.com/subscriptions/choosing_subscription/) |

本地仓库与远程仓库**各自保存提交、分支等 Git 数据**。本地 Git 仓库可以独立使用，也可以连接一个或多个远程。远程还可以是自行搭建的 Git 服务器。[Pro Git 搭建服务器](https://git-scm.com/book/en/v2/Git-on-the-Server-Setting-Up-the-Server)

#### 1.2.2 查看远程配置

| 命令 | 输出 |
|---|---|
| `git remote` | 仅列出远程名称（如 `origin`、`upstream`）。 |
| `git remote -v` | 列出远程名称及对应的 fetch、push URL。 |

命令成功且无输出时，表示当前仓库还没有配置远程。[Git remote](https://git-scm.com/docs/git-remote)

```text
origin  https://gitee.com/example/demo.git (fetch)
origin  https://gitee.com/example/demo.git (push)
```

`origin` 是惯用的远程名称，也可使用其他名称。示例中的 URL 指向 Gitee。`(fetch)` 表示获取地址，`(push)` 表示推送地址。[Pro Git 远程仓库](https://git-scm.com/book/en/v2/Git-Basics-Working-with-Remotes)

#### 1.2.3 添加或修改远程

已有本地历史想直接推送到新远程时，可在托管平台创建空仓库，接着关联地址。若已有同名远程，先用 `git remote -v` 或 `git remote get-url origin` 核对地址，确需迁移时使用 `git remote set-url`。

```bash
# 核对仓库地址、目标分支或配置作用范围，区分本地与远端操作。
git remote add origin https://github.com/你的用户名/你的仓库名.git
```

上面的 `git remote add` 命令**只写入本地远程配置**；将本地提交发送到远程需要另行执行 `git push`。

- **HTTPS 认证**：使用受支持的凭证助手管理令牌，远程 URL 保持普通仓库地址即可；
- **SSH 认证**：在托管平台登记公钥，并验证服务端主机身份，私钥交由本地凭证系统保管。[Git remote](https://git-scm.com/docs/git-remote) · [Git 凭证](https://git-scm.com/docs/gitcredentials) · [GitHub SSH](https://docs.github.com/en/authentication/connecting-to-github-with-ssh)

---

### 1.3 推送到远程仓库

```bash
# 核对仓库地址、目标分支或配置作用范围，区分本地与远端操作。
git push -u origin main
```

> [!tip] 设置上游分支
>
> `-u` **设置本地 `main` 的上游为 `origin/main`**。常见的同名分支配置下，后续可以省略远程名和分支名。[Git push](https://git-scm.com/docs/git-push)

团队主分支通常通过 PR/MR 合入，见[分支协作与代码审查](#三分支协作与代码审查)。

---

### 1.4 嵌套仓库与项目组织

#### 1.4.1 命令作用于哪个仓库

普通工作树中，Git 从当前目录向上查找最近的仓库入口。假设上级 `python-practice/` 与子项目 `AI_API/` 都有自己的 `.git/`，它们各自保存对象库、暂存区、分支、历史和远程配置。

| 运行 `git rev-parse --show-toplevel` 的位置 | 返回路径的末尾 |
|---|---|
| `python-practice/` | `python-practice` |
| `python-practice/AI_API/` | `python-practice/AI_API` |

- 两个独立本地仓库可分别推送到不同平台（如 GitHub、Gitee）；
- 单个本地仓库也可配置多个远程名（例如 `origin` 指向 GitHub、`gitee` 指向 Gitee），用 `git remote -v` 核对并在推送时显式指定目标。[Git rev-parse](https://git-scm.com/docs/git-rev-parse) · [Git remote](https://git-scm.com/docs/git-remote)

#### 1.4.2 Commit ID 指定一个版本

Git 对**对象头和完整的提交内容**计算哈希，得到十六进制的 Commit ID。对象头包含对象类型和内容长度。使用 SHA-1 对象格式时，完整 ID 有 40 个十六进制字符。[Git 对象哈希](https://git-scm.com/docs/hash-function-transition#_object_names)

| 提交对象中的字段 | 含义 |
|---|---|
| `tree` | 根目录树的对象 ID，关联该次提交的文件快照。 |
| `parent` | **直接父提交的 ID**。根提交没有父提交，普通后续提交通常有一个，合并提交可以有多个。 |
| `author` | 原始改动的作者身份和作者时间。 |
| `committer` | 创建当前提交对象的身份和提交时间。 |
| 提交说明 | 记录该次提交的改动或原因。 |

沿一个或多个父引用可达的提交称为**祖先提交**。在线性历史的父引用链 `C → B → A` 中，B 是 C 的直接父提交，B 和 A 都是 C 的祖先。`git log` 默认从 `HEAD` 沿父引用遍历历史。[Git log](https://git-scm.com/docs/git-log)

两个提交引用同一棵根 Tree 时，父提交、提交说明或其他元数据的差异通常会产生不同的 Commit ID。哈希值理论上存在碰撞的可能。

- `git show` 可**查看提交等 Git 对象**。
- `git show <commit-id>` 显示相应的提交说明和改动。若使用缩写，当前仓库必须能唯一解析它。[Pro Git 对象模型](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects) · [Git show](https://git-scm.com/docs/git-show)

#### 1.4.3 上级仓库如何暂存嵌套目录

假设上级尚未跟踪 `AI_API/` 及其中的文件，且该路径未被忽略。在上级执行 `git add -- AI_API/`，三种情况的结果不同。

| 子目录的状态 | 上级索引中的结果 |
|---|---|
| 普通目录 | 逐个添加未被忽略的文件。 |
| 独立仓库，`HEAD` 指向提交 | 通常警告 `adding embedded git repository`，添加模式 `160000` 的 gitlink，保存当前检出的 commit ID。 |
| 独立仓库，`HEAD` 尚无提交 | 报错 `does not have a commit checked out`，该路径的暂存失败。 |

- **首次提交前无法生成 gitlink**：子仓库即使已有文件和暂存内容，只要尚未创建提交，仍缺少 gitlink 所需的 commit ID。遇此报错时，Git 会保留仓库边界，不会自动暂存子目录里的普通文件。
- **核对上级索引**：在上级运行 `git ls-files --stage -- AI_API`：
  - 仅出现**单条 `160000` 记录** → 上级只保存了对子仓库的提交引用（gitlink）；
  - 逐个列出普通文件 → 上级索引直接跟踪了子目录文件（即使后来在子目录 `git init`，上级原有跟踪记录仍会保留）。[Git add](https://git-scm.com/docs/git-add) · [Git 子模块](https://git-scm.com/docs/gitsubmodules) · [Git ls-files](https://git-scm.com/docs/git-ls-files)

> [!important] 公开前核对上级仓库
>
> 即使子仓库是私有的，上级仓库一旦跟踪了子目录中的普通文件，推送上级仓库也可能公开这些文件。检查上级将推送的提交及其历史记录。

#### 1.4.4 按目标选择组织方式

| 目标 | 组织方式 | 上级保存的内容 |
|---|---|---|
| 用同一仓库统一提交和查看历史 | 单仓库（Monorepo） | 子项目作为普通目录，源代码直接进入上级仓库。 |
| 保留独立历史，同时固定依赖的项目版本 | 子模块（Submodule） | gitlink 固定子仓库提交，`.gitmodules` 配置路径和 URL。 |
| 集中展示独立项目 | 项目索引 | README 中的项目说明和链接。 |

#### 1.4.5 子模块的版本与来源

gitlink 指定**要哪个版本**。用 `git submodule add` 登记标准子模块时，`.gitmodules` 记录路径和 URL，提供**从哪里获取**的信息。`git clone --recurse-submodules <上级仓库地址>` 会按配置获取子模块，前提是子仓库和所指提交可访问。[Git 子模块](https://git-scm.com/docs/gitsubmodules) · [Git clone](https://git-scm.com/docs/git-clone)

> [!example] 提交引用固定到具体版本
>
> 上级记录 `AI_API → A2`。子仓库新增提交 `A3` 后，上级当前提交仍指向 `A2`。要记录 `A3`，确认子仓库当前检出的是 `A3`，再从上级暂存并提交更新后的 gitlink。

目录压缩遵循压缩工具的选项。直接打包 ZIP 可能包含子项目文件和 `.git/` 历史，发布压缩包前要按实际打包范围检查密钥、缓存及隐私文件。

---

## 二、日常开发与提交

### 2.1 理解三个区域并选择暂存范围

#### 2.1.1 从工作区到仓库

```mermaid
%%{init: {"theme":"base","htmlLabels":true,"themeVariables":{"fontFamily":"Microsoft YaHei, PingFang SC, Arial, sans-serif","fontSize":"16px","lineColor":"#755d50","edgeLabelBackground":"#fff8f2"},"flowchart":{"curve":"linear","rankSpacing":60,"nodeSpacing":24,"diagramPadding":12,"padding":14}}}%%
flowchart TB
    W("<div style='width:320px;text-align:center;line-height:1.6'><b>工作区（Working Directory）</b><br/>正在编辑的文件</div>")
    S("<div style='width:320px;text-align:center;line-height:1.6'><b>暂存区（Staging Area / Index）</b><br/>下一次提交的文件快照</div>")
    R("<div style='width:320px;text-align:center;line-height:1.6'><b>本地版本库（Local Repository）</b><br/>已保存的提交和历史</div>")
    O("<div style='width:320px;text-align:center;line-height:1.6'><b>远程仓库（Remote Repository）</b><br/>已推送的版本可用于同步和协作</div>")

    W -->|"git add"| S
    S -->|"git commit"| R
    R -->|"git push（可选）"| O

    classDef workspace fill:#fff4e9,stroke:#d5a58b,color:#382820;
    classDef staged fill:#ffe2cc,stroke:#bd7f5d,color:#382820;
    classDef local fill:#e7eac6,stroke:#838b50,color:#382820;
    classDef remote fill:#f5ddea,stroke:#af7897,color:#382820;
    class W workspace;
    class S staged;
    class R local;
    class O remote;
```

`git add` **读取工作区文件当时的内容**，用它**更新暂存区**。

> [!tip] 暂存后再次编辑
>
> 继续编辑同一个文件时，工作区和暂存区可以有不同版本。要让新修改进入下一次提交，需要再次暂存。[Git add 文档](https://git-scm.com/docs/git-add)

通常 `.git/index` **记录待提交路径及其内容对象**。暂存时 Git 就会按需将新内容写入对象库。`git commit` 才**将索引对应的快照写入提交历史**，之后可用 `git log` 找到它。[Pro Git 对象模型](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)

#### 2.1.2 按文件或目录暂存

##### 2.1.2.1 指定文件

```bash
# 只暂存列出的路径。
git add -- .gitignore config.py main.py
git status
git diff --cached --stat
```

`--` 要作为**独立参数**，后面用空格接路径。路径含空格时，用引号括住整个路径，例如 `git add -- "docs/API 接口设计.md"`。把 `--` 和路径连写时，Git 可能将其当成选项并报 `unknown option`。

##### 2.1.2.2 选择暂存路径范围

在现代 Git 中，按目录暂存和使用 `-A` 都会更新所选范围内的新增、修改和删除。`.` 表示当前目录，`-A` 是 `--all` 的简写。[Git add 路径规则](https://git-scm.com/docs/git-add)

| 命令 | 暂存范围 |
|---|---|
| `git add -- B.java` | 明确指定的文件。 |
| `git add -- src/service/` | 指定目录及其子目录。例子中的路径从仓库根目录算起。 |
| `git add .` | 当前目录及其子目录。 |
| `git add -A` | 不带路径参数时，暂存当前工作树中的全部改动，所在子目录不缩小范围。 |

在仓库根目录执行 `git add .` 时，暂存范围与不带路径的 `git add -A` 相同。从仓库根目录也可以一次指定多个目录。

```bash
git add -- src/service/ src/mapper/
```

批量暂存会默认跳过匹配忽略规则的未跟踪文件，例如未跟踪的 `.env` 和 `target/` 中的生成文件。范围内的已跟踪文件仍会按当前改动更新索引，见[忽略文件](#61-忽略文件gitignore)。

##### 2.1.2.3 从子目录执行的示例

假设以下改动起初均未暂存，新增文件也未被忽略。从仓库根目录执行 `git add -- src/service/`，与进入 `src/service/` 后执行 `git add .`，会选中同样的路径。留在 `src/service/` 执行不带路径的 `git add -A`，则会选中整棵工作树。

| 路径 | 改动 | 只暂存 `src/service/` | 暂存整棵工作树 |
|---|---|---|---|
| `src/service/StudentService.java` | 修改 | 暂存 | 暂存 |
| `src/service/UserService.java` | 新增 | 暂存 | 暂存 |
| `src/service/impl/StudentServiceImpl.java` | 删除 | 暂存 | 暂存 |
| `src/mapper/StudentMapper.java` | 修改 | 未暂存 | 暂存 |
| `README.md` | 修改 | 未暂存 | 暂存 |

暂存后可用 `git diff --cached --name-status` 核对 `A`（新增）、`M`（修改）和 `D`（删除），见[状态、差异和历史](#22-查看状态差异和历史)。

#### 2.1.3 文件的跟踪与改动状态

**Tracked 和 Untracked 描述 Git 是否跟踪该路径**。Modified 和 Staged 分别描述工作区中的改动和暂存区中的待提交改动。[Pro Git 文件状态](https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository)

| 状态 | 含义 |
|---|---|
| **Untracked**（未跟踪） | 工作区中尚未纳入 Git 跟踪的文件。 |
| **Tracked**（已跟踪） | 索引中已有该路径的记录，刚暂存的新文件也属于这一类。 |
| **Unmodified**（未修改） | 已跟踪文件在工作区、索引和当前提交中的版本一致。`git status` 默认省略这类文件。 |
| **Modified**（工作区已修改） | 工作区中的文件与索引中记录的版本存在差异。 |
| **Staged**（已暂存） | 索引已记录准备提交的新增、修改或删除。 |

已有提交时，是否为 **Staged** 取决于索引与 `HEAD` 的差异。若 `main.py` 在工作区、索引和 `HEAD` 中的版本一致，执行 `git add -- main.py` 后仍是 **Tracked + Unmodified**。

图中标注了 [`git status -sb` 的状态码](#2224-简略状态的文件列)，其中 `□` 代表实际输出中的空格。

```mermaid
%%{init: {"theme":"base","htmlLabels":true,"themeVariables":{"fontFamily":"Microsoft YaHei, PingFang SC, Arial, sans-serif","fontSize":"16px","lineColor":"#755d50","edgeLabelBackground":"#fff8f2"},"flowchart":{"curve":"linear","rankSpacing":60,"nodeSpacing":24,"diagramPadding":12,"padding":14}}}%%
flowchart TB
    U("<div style='width:420px;text-align:center;line-height:1.6'><b>Untracked（未跟踪）</b><br/>新建未被忽略的 agent.py（??）</div>")
    A("<div style='width:420px;text-align:center;line-height:1.6'><b>Tracked + Staged</b><br/>新文件开始被跟踪，内容已暂存（A□）</div>")
    C("<div style='width:420px;text-align:center;line-height:1.6'><b>Tracked + Unmodified</b><br/>工作区、索引和提交中的版本一致<br/>简略状态省略该文件</div>")
    M("<div style='width:420px;text-align:center;line-height:1.6'><b>Tracked + Modified</b><br/>工作区有未暂存修改（□M）</div>")
    S("<div style='width:420px;text-align:center;line-height:1.6'><b>Tracked + Staged</b><br/>本次修改已暂存（M□）</div>")

    U -->|"git add -- agent.py"| A
    A -->|"git commit"| C
    C -->|"再次编辑 agent.py"| M
    M -->|"git add -- agent.py"| S

    classDef workspace fill:#fff4e9,stroke:#d5a58b,color:#382820;
    classDef staged fill:#ffe2cc,stroke:#bd7f5d,color:#382820;
    classDef local fill:#e7eac6,stroke:#838b50,color:#382820;
    class U,M workspace;
    class A,S staged;
    class C local;
```

已跟踪的文件再次编辑后仍被跟踪，改动暂时留在工作区。

暂存后继续编辑时，同一文件可以同时是 **Tracked + Staged + Modified**。例如，新文件的状态可以从 `??` 变为 `A□`，首次提交前再次修改则显示 `AM`。

已跟踪文件从工作区删除且删除尚未暂存时，`git status` 会报告未暂存的 `deleted`。

---

### 2.2 查看状态、差异和历史

#### 2.2.1 常用查看命令

##### 2.2.1.1 状态与差异

```bash
git status                    # 详细状态
git status -s                 # 简略模式
git status -sb                # 简略模式，同时显示分支和上游信息
```

`git status -sb` 等价于 `git status -s -b` 和 `git status --short --branch`。`-s` 将文件状态压缩成两列，`-b` 加上分支和上游摘要，见[简略状态的分支行](#2223-简略状态的分支行)和[文件列](#2224-简略状态的文件列)。[Git status](https://git-scm.com/docs/git-status)

```bash
git diff                      # 工作区相对暂存区的改动
git diff --stat               # 未暂存改动的文件及增删行数摘要
git diff --cached --stat      # 已暂存改动的文件及增删行数摘要
git diff --cached             # 暂存区相对当前提交的改动
git diff --cached --check     # 检查暂存改动中的空白错误和冲突标记
```

`git diff` 加上 `--stat` 时**只显示改动摘要**。

- 对文本文件，路径后的数字是新增与删除行数之和，`+` 和 `-` 表示两者的相对规模。
- 末行汇总本次比较的改动文件数、新增行数和删除行数。

要判断大量增删是否涉及换行符变化，需要查看具体差异。

##### 2.2.1.2 中文路径显示

中文路径显示为 `\346\216\245` 这类八进制转义时，可用以下命令直接显示中文路径。`-c` 指定的配置**只对本次命令生效**。

```bash
git -c core.quotePath=false status
git -c core.quotePath=false diff --stat
```

##### 2.2.1.3 提交历史

```bash
git log                           # 只读查看详细提交历史
git log --oneline                 # 一行一条
git log --oneline -5              # 从 HEAD 开始，最多显示 5 条提交
git log --graph --all --oneline   # 图形化显示所有分支历史
git show 提交哈希                  # 查看某次提交的详细内容
git show --stat HEAD              # 只读查看当前提交的信息和文件改动统计
```

---

#### 2.2.2 先确认在比较哪两层

##### 2.2.2.1 差异输出

`git diff` 是**只读查询**。`--` 将选项或版本与文件路径分开，普通相对路径以当前目录为起点。

| 想看什么 | 命令 | 比较范围 |
|---|---|---|
| 文件刚改了什么 | `git diff -- main.py` | **索引与工作区**，只显示该文件的未暂存改动。 |
| 下一次准备提交什么 | `git diff --cached` | **当前提交与索引**。 |
| 相对当前提交文件的总体变化 | `git diff HEAD -- main.py` | **当前提交与工作区**。 |

为文件增加一行注释但尚未暂存时，`git diff -- main.py` 中以 `+` 开头的行表示新增内容，提交与索引仍处于原来的状态。

若差异段头是 `@@ -10,3 +10,4 @@`，旧侧从第 10 行起有 3 行，新侧有 4 行，行数包含上下文。[Git diff](https://git-scm.com/docs/git-diff)

##### 2.2.2.2 详细状态输出

| `git status` 输出 | 含义 |
|---|---|
| `On branch main` | 当前位于 `main` 分支。 |
| `Changes to be committed` | 已暂存的改动。 |
| `Changes not staged for commit` | 已跟踪文件还有未暂存改动，包括修改（`modified`）和删除（`deleted`）。 |
| `Untracked files` | 尚未跟踪的文件。被忽略的未跟踪文件默认省略。 |

同一文件暂存后又修改时，可以**同时出现在已暂存和未暂存分组中**。末尾显示 `no changes added to commit` 时，表示当前没有已暂存的改动。[Git status 文档](https://git-scm.com/docs/git-status)

##### 2.2.2.3 简略状态的分支行

`git status -sb` 的首行以 `##` 开头。以 `## main...origin/main [ahead 2]` 为例，当前分支是 `main`，上游是 `origin/main`。

- `ahead 2` 表示本地分支独有 2 个提交。
- `behind 3` 表示上游分支独有 3 个提交。
- 两者同时出现表示双方都有独有提交。

当上游是 `origin/main` 这类远程跟踪引用时，计数来自 Git 在本地保存的引用。需要按远端的最新状态比较时，先 `fetch`。见[获取远程状态并开始任务](#32-获取远程状态并开始任务)。

##### 2.2.2.4 简略状态的文件列

对已跟踪且无冲突的文件，两列各比较一组内容。[Git status 简略格式](https://git-scm.com/docs/git-status#_short_format)

- 左列 `X` 比较**索引与 `HEAD`**，表示已暂存改动。
- 右列 `Y` 比较**工作区与索引**，表示未暂存改动。

表中用 `□` 标出空格。

| `XY` | 含义 |
|---|---|
| `M□` | 修改已暂存。 |
| `□M` | 修改尚未暂存。 |
| `MM` | 有已暂存的修改，工作区还有后续修改。 |
| `MD` | 修改已暂存，随后在工作区删除了文件。此时直接提交仍会保留修改后的文件。 |
| `A□` | 新文件已暂存。 |
| `AM` | 新文件已暂存，工作区还有后续修改。 |
| `□D` | 工作区文件已删除，删除尚未暂存。 |
| `D□` | 删除已暂存。 |
| `??` | 未跟踪路径。 |

未解决的冲突有专门的两列编码，见[解决冲突并验证](#35-解决冲突并验证)。

`□A` 可出现在 `git add -N`（`--intent-to-add`）之后，表示已在索引登记添加意图，文件内容仍待暂存。普通新建且未被忽略的文件在纳入索引前显示 `??`。[Git add](https://git-scm.com/docs/git-add)

> [!example] 从简略状态判断提交内容
>
> **提交前**
>
> 假设运行 `git status -sb` 得到以下输出。
>
> ```text
> ## main...origin/main [ahead 2]
> M  config.py
> MM main.py
>  M service.py
> A  tests/test_main.py
> ?? scratch.txt
> ```
>
> 执行 `git commit -m "更新代码"`，本次提交的改动来自 `config.py`、`main.py` 和 `tests/test_main.py` 的**索引版本**。
>
> 以 `main.py` 为例，它在暂存异常处理后又加了日志。提交前可以分两次查看改动。
>
> - `git diff --cached -- main.py` 看已暂存的异常处理。
> - `git diff -- main.py` 看还在工作区的日志。
>
> 若要一起提交两次改动，可以先用 `git add -- main.py` 更新索引。
>
> **提交后**
>
> 假设只提交原来已暂存的改动，且上游引用的位置未变，预期状态如下。
>
> ```text
> ## main...origin/main [ahead 3]
>  M main.py
>  M service.py
> ?? scratch.txt
> ```
>
> `main.py` 由 `MM` 变为 `□M`，因为暂存的异常处理已提交，后加的日志仍留在工作区。`config.py` 和 `tests/test_main.py` 已无改动，简略状态省略这两行。

##### 2.2.2.5 IDEA 项目树的文件状态颜色

- **常见默认配色**（随主题变化，可在「设置 → 版本控制 → 文件状态颜色」核对）：棕色/柔红色表示**未跟踪（Unversioned）**，蓝色表示**已修改（Modified）**，绿色表示**已添加（Added）**。[IDEA 文件状态](https://www.jetbrains.com/help/idea/adding-files-to-version-control.html)
- **终端核对**：若新建工程 `src/` 下文件变色，用 `git status --short --untracked-files=all -- src/` 核对，`??` 表示尚未跟踪。
- **构建与 Git 区分**：Maven 依赖解析看 `pom.xml` 报错与 IDEA 的 Maven 同步结果；终端的 `BUILD SUCCESS` 仅对应该次命令行构建。[Git 状态输出](https://git-scm.com/docs/git-status#_short_format) · [IDEA Maven 排查](./Maven.md#idea-和终端使用同一份-maven-配置)

---

#### 2.2.3 读懂暂存差异

**`git diff --cached` 与 `git diff --staged` 等价**。
首次提交前没有当前提交，此时显示全部暂存内容。追加 `-- .gitignore` 可将比较限定到该文件。下面是新文件的暂存差异示意。[Git diff 文档](https://git-scm.com/docs/git-diff)

```diff
diff --git a/.gitignore b/.gitignore
new file mode 100644
index 0000000..7a60b85
--- /dev/null
+++ b/.gitignore
@@ -0,0 +1,2 @@
+__pycache__/
+*.pyc
```

| 差异中的字段 | 含义 |
|---|---|
| `diff --git a/... b/...` | 标明比较的前后路径。 |
| `new file mode 100644` | 新增普通非可执行文件。 |
| `index 0000000..7a60b85` | 旧、新文件内容的对象标识。旧侧全零表示没有旧对象。 |
| `--- /dev/null`、`+++ b/.gitignore` | 旧侧无文件，新侧为 `.gitignore`。`/dev/null` 在此是占位符。 |
| `@@ -0,0 +1,2 @@` | 旧侧没有行，新侧从第 1 行开始，共 2 行。 |
| 正文行首 `+`、`-` | 本次新增的行、本次删除的行。 |
| 正文行首的空格 | 未改动的上下文行，用于定位改动。 |

一行由 `A` 改成 `B` 时，差异通常显示为 `-A` 和 `+B`。

> [!tip] 顺着三条命令审查
>
> `git status` 核对路径和状态，`git diff --cached --stat` 看改动规模，`git diff --cached` 审查具体内容。

#### 2.2.4 检查暂存改动的格式

`git diff --cached --check` **检查新增的合并冲突标记和空白错误**，例如行尾空格与文件末尾新增空行。空白判定取决于 `core.whitespace`。

检查通过时通常无输出，发现问题会提示位置并返回非零退出码。修正后重新暂存再检查。敏感内容仍要在具体差异中审查。[Git diff 文档](https://git-scm.com/docs/git-diff#Documentation/git-diff.txt---check)

#### 2.2.5 审查配置与认证代码

- **配置与调用代码**：分别用 `git diff --cached -- config.py` 和 `git diff --cached -- main.py` 核对改动；公开地址、模型名、超时值属普通配置，**真实凭证一律由运行环境注入**。
- **测试目录**：用 `git diff --cached -- tests/` 排查测试数据、调试打印和失败输出是否带入真实凭证或隐私信息，模拟测试统一用 `"mock-test-key"` 等虚构值。
- **暂存区凭证兜底**：`.gitignore` 仅按路径过滤未跟踪文件；若代码正文硬编码了真实 API Key、Token 或密码，必须在本地审 diff 时发现并移除，外发差异前先脱敏。
- **读取暂存版全文**：差异输出被截断时只按可见范围判断；如需查看完整暂存内容，本地执行 `git show :config.py` 读取索引中的整份文件。[Git 差异格式](https://git-scm.com/docs/diff-format) · [Git 索引路径语法](https://git-scm.com/docs/gitrevisions)

---

### 2.3 实现、选择性暂存和审查

每次提交围绕一个能独立审查的改动。同一文件混有多个任务的修改时，可以用 `git add -p` 逐块选择。

#### 2.3.1 核对 Agent 动手前后的改动

**动手前**，用 `git status -sb -uall` 确认当前分支，记下已有的暂存、未暂存和未跟踪文件。如果 Agent 要改的文件已有修改，先保留两份差异输出，方便事后逐块对照。仅凭文件名和状态码无法区分同一文件里谁改了哪几行。

**动手后**，在暂存或提交前按下表复查。即使第一份差异为空，也要检查其余两项。

| 命令 | 审查重点 |
|---|---|
| `git diff` | 工作区还有哪些未暂存的修改或删除？ |
| `git diff --staged` | 哪些内容已进入索引？原先暂存的改动是否还在？ |
| `git status -sb -uall` | 有无任务范围外的路径？`-uall` 会逐个列出未忽略的未跟踪文件，需另行打开检查内容。 |

> [!tip] 两份差异都为空，也可能有新文件
>
> 例如，Agent 新建了未被忽略的 `tests/test_api.py`，尚未暂存。两条 `diff` 都不会展示它，简略状态会显示 `?? tests/test_api.py`。[Git status](https://git-scm.com/docs/git-status) · [差异输出](#2221-差异输出)

#### 2.3.2 选择性暂存与提交

确认改动符合预期并运行相关测试后，选择要提交的部分。示例中的 `--cached` 与 `--staged` 等价。

```bash
git status --short
git diff -- main.py
git add -p -- main.py
git diff --cached --check
git diff --cached
git commit -m "fix: handle empty model response"
```

> [!important] 批量暂存前核对范围
>
> 同一工作树有多个任务的改动时，先用 `git status` 核对本次要提交的文件，再用 `git add -- 路径` 明确指定。需要批量暂存时，先确认[所选路径范围](#2122-选择暂存路径范围)包含哪些改动。

准备协作时，推送当前任务分支并开 PR/MR。

---

### 2.4 提交说明（Conventional Commits）

使用统一的提交标签能让项目历史清晰可读，也便于自动生成更新日志。[Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/)

- **标准格式**：`type(scope): summary`（例如 `fix(api): handle empty model response`）；
- **正文补充**：说明改动原因、验证方式与兼容影响；
- **破坏性变更**：在类型后加 `!` 或在脚注写 `BREAKING CHANGE:`（版本递增规则见[版本发布与生产回滚](#四版本发布与生产回滚)）。

#### 2.4.1 常用类型

| 标签 | 全称 | 适用场景 | 举个例子 |
|---|---|---|---|
| `feat` | feature | 开发**新功能**。只要是系统里以前没有、现在刚写完的功能，都用它 | `feat: 编写GourmetCoffee的购物车商品添加功能` |
| `fix` | fix | **修复 Bug**。代码报错、逻辑漏洞、死循环，只要是改错都用它 | `fix: 修复咖啡数量输入负数时导致金额计算错误的Bug` |
| `docs` | documentation | 仅仅**修改了文档**。比如改了 README.md、写了注释、改了脑图 | `docs: 更新W4阶段Python测试接口脑图说明` |
| `style` | style | 不影响代码逻辑的**格式调整**。比如对齐空格、删掉多余空行、格式化代码 | `style: 格式化GourmetCoffee主类的缩进和空格` |
| `refactor` | refactor | **重构代码**。既不是新功能，也不是修 Bug，而是把烂代码写得更优雅、更健壮 | `refactor: 提取公共咖啡属性到基类以优化代码结构` |
| `test` | test | **增加或修改测试用例**。比如你在写 Java 时用的 JUnit 测试代码 | `test: 增加购物车结算逻辑的单元测试` |
| `chore` | chore | **杂务/日常构建维护**。比如修改了 pom.xml 引入了新依赖、改了 .gitignore、配置了 IntelliJ IDEA 的环境 | `chore: 导入老师提供的GourmetCoffee第三方类库` |

#### 2.4.2 其他类型

| 标签 | 全称 | 适用场景 | 举个例子 |
|---|---|---|---|
| `perf` | performance | **性能优化**相关的改动 | `perf: 优化图片加载策略减少首页白屏时间` |
| `build` | build | 影响**构建系统或外部依赖**的改动（如 Maven/Gradle 配置） | `build: 升级Spring Boot版本至2.7.0` |
| `ci` | continuous integration | 修改 **CI 配置或脚本**（如 GitHub Actions、Jenkins） | `ci: 添加自动化测试流水线` |
| `revert` | revert | **撤销**之前的某次提交 | `revert: 回退feat(购物车)因为发现性能瓶颈` |

---

### 2.5 提交到本地仓库

审查暂存内容后，不带路径执行 `git commit -m`，Git 会**根据索引创建本地提交快照**，并生成对应的 commit ID。`-m` 指定提交说明。远程同步由后面的推送步骤完成。[Git commit 文档](https://git-scm.com/docs/git-commit)

```bash
git commit -m "Initial commit: CLI AI Chat"
git log --oneline -1
git status
```

#### 2.5.1 读懂首次提交的输出

##### 2.5.1.1 提交记录与工作区状态

- **提交摘要**：形如 `[main (root-commit) a1b2c3d] Initial commit: CLI AI Chat`——`main` 为当前分支，`root-commit` 表示首个无父提交的根提交，`a1b2c3d` 为提交 ID 缩写。
- **引用关系**：分支是指向提交的可移动引用，`HEAD` 表示当前检出位置；新建普通提交 D 后，引用链推进为 **`HEAD` → `main` → D**。
- **单行查看**：`git log --oneline -1` 显示最近提交缩写与说明（`HEAD -> main` 表示指针归属，可加 `--decorate` 显式展示）。
- **干净工作区**：`git status` 显示 `working tree clean` 时，说明索引与 `HEAD` 一致，且无未暂存修改或未忽略的未跟踪文件。[Git log](https://git-scm.com/docs/git-log) · [Git status](https://git-scm.com/docs/git-status)

> [!tip] 遇到 `Author identity unknown`
> 先核对当前仓库生效的 `user.name` 和 `user.email`，确认身份后再按[设置和核对提交身份](#1132-设置和核对提交身份)配置。

##### 2.5.1.2 文件统计与大小

- `files changed` 是本次涉及的文件数。`create mode 100644` 表示新增普通非可执行文件。
- `git show --stat HEAD` 对单父提交统计相对父提交的改动。首次提交没有父提交，统计的是相对空树的改动。

```bash
git ls-tree -r -l HEAD -- main.py
```

这条命令只读查询 `HEAD` 中的文件条目。`-r` 递归列出条目，`-l` 显示文件对象的字节数。

```text
100644 blob e69de29bb2d1d6434b8b29ae775ad8c2e48c5391       0    main.py
```

| 字段示例 | 含义 |
|---|---|
| `100644` | 普通非可执行文件的模式。 |
| `blob` | 保存文件内容的 Git 对象类型。 |
| `e69de29…` | **文件内容对象的 ID**（Blob ID）。 |
| `0` | 文件大小为 0 字节，表示该历史版本中的文件为空。 |
| `main.py` | 文件在该提交中的路径。 |

使用 SHA-1 对象格式时，空文件的 Blob ID 固定为示例中的值。

#### 2.5.2 本地提交的用途

- 比较代码改动。`git diff` 查看工作区相对暂存区的变化，`git diff --cached` 审查准备提交的变化。
- 用 `git log --oneline` 查看项目历史，从已知正常的提交定位或恢复旧版本。

这些操作可以离线完成。GitHub 等远程仓库用于多设备同步、协作和保存异机副本。磁盘损坏后，远程仓库可恢复的是已经同步的版本，本机独有的提交和未提交改动还需要独立备份。[Pro Git 的本地操作与快照](https://git-scm.com/book/en/v2/Getting-Started-What-is-Git%3F)

#### 2.5.3 提交快照与对象复用

普通 `git commit` 根据整个索引生成**完整的版本快照**。假设提交 A 已包含三个文件，提交 B 前只修改并暂存 `main.py`，为它加入 429 重试逻辑。

| 文件 | 提交 A | 提交 B |
|---|---|---|
| `main.py` | 版本 1 | 版本 2 |
| `config.py` | 版本 1 | 版本 1 |
| `requirements.txt` | 版本 1 | 版本 1 |

目录树中的普通文件条目引用对应的 Blob，子目录条目引用子 Tree。两次提交中的 `config.py` 和 `requirements.txt` **分别复用各自原有的 Blob**。[Pro Git 对象模型](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)

```mermaid
%%{init: {"theme":"base","htmlLabels":true,"themeVariables":{"fontFamily":"Microsoft YaHei, PingFang SC, Arial, sans-serif","fontSize":"16px","lineColor":"#755d50","edgeLabelBackground":"#fff8f2"},"flowchart":{"curve":"linear","rankSpacing":60,"nodeSpacing":24,"diagramPadding":12,"padding":14}}}%%
flowchart LR
    B("<div style='width:148px;text-align:center;line-height:1.6'><b>提交 B</b><br/>添加 429 重试</div>")
    A("<div style='width:148px;text-align:center;line-height:1.6'><b>提交 A</b><br/>完成基础 API 调用</div>")
    T("<div style='width:148px;text-align:center;line-height:1.6'><b>根 Tree</b><br/>提交 B 的文件快照</div>")
    F("<div style='width:148px;text-align:center;line-height:1.6'><b>Blob</b><br/>main.py 的版本 2</div>")

    B -->|"parent"| A
    B -->|"tree"| T
    T -->|"普通文件条目"| F

    classDef local fill:#e7eac6,stroke:#838b50,color:#382820;
    classDef tree fill:#ffe2cc,stroke:#bd7f5d,color:#382820;
    classDef blob fill:#fff4e9,stroke:#d5a58b,color:#382820;
    class A,B local;
    class T tree;
    class F blob;
```

> [!note] 创建与父提交快照相同的提交
>
> 普通的单父提交默认要求索引相对 `HEAD` 有改动。索引与 `HEAD` 一致时，可以用 `git commit --allow-empty -m "记录验证完成"` 显式创建新提交，复用父提交的根 Tree。[Git commit 文档](https://git-scm.com/docs/git-commit#Documentation/git-commit.txt---allow-empty)

---

### 2.6 暂存工作现场（stash）

临时保存当前修改，以便切换分支处理急事：

```bash
git stash                 # 保存已跟踪文件的工作区和暂存区修改
git stash push -u          # 同时保存未跟踪文件（不含被忽略的文件）
git stash pop             # 恢复最近一次保存；成功后删除记录，冲突时保留记录
git stash list            # 查看暂存列表
```

> [!tip] 恢复现场时保留 stash 记录
>
> 想先预览可用 `git stash show -p 'stash@{0}'`。用 `git stash apply 'stash@{0}'` **恢复并保留备份项**，加 `--index` 会尝试一并恢复原有暂存状态。验收工作区和暂存区后再删除已用完的记录。[Git stash](https://git-scm.com/docs/git-stash)

---

## 三、分支协作与代码审查

### 3.1 选择分支模型

| 团队场景 | 常见组织方式 |
|---|---|
| 频繁交付到同一产品线 | 保护 `main`，使用短任务分支，改动通过 PR/MR 和 CI 后合入。 |
| 同时维护多个已发布版本 | 由 `release/*` 或维护分支承载对应版本的补丁，同步修复到仍受支持的分支。 |
| 外部贡献或缺少上游写权限 | Fork 后向上游提 PR。通常 `origin` 指自己的 Fork，另设 `upstream` 指原仓库。 |

---

### 3.2 获取远程状态并开始任务

`origin/main` 是**本地的远程跟踪引用**，在 `fetch` 时更新。Fork 协作时，查看上游原仓库的最新状态应从 `upstream` 获取。[Git fetch](https://git-scm.com/docs/git-fetch)

- `git branch -r` 列出远程跟踪引用。
- `git branch -a` 同时列出本地分支。
- `git branch -vv` 显示各本地分支和上游的关系。[Git branch](https://git-scm.com/docs/git-branch)

`git fetch` 把获取的提交及所需对象写入**本地 Git 对象库**，普通仓库中通常位于 `.git/objects`。[Git 仓库结构](https://git-scm.com/docs/gitrepository-layout)

> [!example] 获取后查看两个分支引用
>
> 本地 `main` 在 C，远程 `main` 已到 D。按默认跟踪配置获取后，本地 `origin/main` 指向 D，本地 `main` 仍指向 C。

```bash
git fetch origin
git switch -c feature/chat-retry origin/main
# 完成开发、审查差异并提交后，推送任务分支。
git push -u origin feature/chat-retry
```

`git switch -c` 的 `-c` 表示 `--create`，可用 `git checkout -b` 完成同样的建分支操作。

已有分支直接用 `git switch 分支名` 或 `git checkout 分支名` 切换。已有未提交修改时，先明确它们应归哪个分支，必要时用[暂存工作现场](#26-暂存工作现场stash)。[Git switch](https://git-scm.com/docs/git-switch)

---

### 3.3 同步已有分支

#### 3.3.1 选择获取或整合

`git pull` **先获取远程更新，再尝试整合到当前分支**。当前 [Git pull 文档](https://git-scm.com/docs/git-pull) 将仅快进列为默认行为。双方已分叉时，仅快进会停止。`pull.rebase`、`pull.ff` 等配置和命令行选项会影响整合方式。

![采用合并策略时，git pull 先获取远程提交，再合入当前分支](./image/git-fetch-merge.png)

图中红色箭头展示 **`git pull --no-rebase` 的两个步骤**。先用 `fetch` 将远程提交取到本地仓库，再用 `merge` 将获取的提交合入当前分支。指向工作区的箭头表示合并结果会反映到文件中，合并过程也会更新暂存区。

例如，在 `feature/chat-retry` 上执行 `git pull origin main`，会从远程 `origin` 获取 `main` 分支，并尝试整合到**当前的 `feature/chat-retry` 分支**。

##### 3.3.1.1 获取后判断是否分叉

只想查看更新时，先用 `git fetch origin`。它按远程配置更新远程跟踪引用，保留当前分支、索引和工作区。以下示例假设当前分支与 `origin/main` 有共同历史。

```bash
git fetch origin
git log --left-right --oneline HEAD...origin/main
```

`<` 表示只有当前分支可达的提交，`>` 表示只有 `origin/main` 可达的提交。以下判断以两条命令都成功为前提。

| 日志输出 | 分支关系 | 整合判断 |
|---|---|---|
| 无输出 | 两端指向同一提交 | 无需更新 |
| 只有 `<` | 本地领先 | 没有需要拉取的新提交 |
| 只有 `>` | 本地落后 | 通常可直接快进，无需创建新提交 |
| 同时有 `<` 和 `>` | 双方已分叉 | 无法快进，按协作约定选择合并或变基 |

`git diff HEAD origin/main` 比较两个快照的内容。即使文件内容完全相同，两条提交历史也可能已经分叉。

##### 3.3.1.2 选择拉取策略与核对配置

**`pull.rebase` 选择合并或变基，`pull.ff` 控制快进策略**。两者都是配置键，写入配置文件后持续生效。单独执行 `git pull` 时，先判断[双方是否分叉](#3311-获取后判断是否分叉)，再按下表查结果。

下表按 [Git 的拉取实现](https://github.com/git/git/blob/master/builtin/pull.c#L1084-L1125) 整理，假设只拉取一个上游，未传策略参数，没有分支专用配置、`merge.ff` 等其他设置干预，且整合过程无冲突。**可快进**指本地严格落后于上游。

| `pull.ff` | `pull.rebase` | 可快进 | 已分叉 |
|---|---|---|---|
| 未设置 | 未设置 | 快进 | 停止，要求指定整合方式 |
| 未设置 | `false` | 快进 | 创建合并提交 |
| 未设置 | `true` | 快进 | 变基 |
| `true` | 未设置或 `false` | 快进 | 创建合并提交 |
| `true` | `true` | 快进 | 变基 |
| `false` | 未设置或 `false` | 创建合并提交 | 创建合并提交 |
| `false` | `true` | 快进 | 变基 |
| `only` | 未设置、`false` 或 `true` | 快进 | 停止，拒绝非快进整合 |

> [!tip] 两组容易混淆的配置
>
> - **`pull.ff = false` 只在合并时强制创建合并提交**。若选择变基且本地没有独有提交，Git 会直接快进。
> - **`pull.ff = only` 限制整合结果**。即使配置了变基，分叉时也会停止。当前分支不动，获取阶段仍可能已更新 `origin/main`。

**按写法区分配置键与命令行选项**

- **配置键里的 `.` 分隔各部分**。`pull.rebase` 是 `[pull]` 节中的 `rebase` 项，适用于拉取操作。`branch.main.rebase` 是 `[branch "main"]` 节中的同名项，只在当前分支为 `main` 时优先于通用设置。
- **长选项以 `--` 开头**。`git pull` 后的 `--rebase` 和 `--no-rebase` 分别为本次拉取开启和关闭变基，优先于分支设置，不改写配置文件。

例如，希望当前仓库平时用变基，偶尔用合并。假设没有其他策略限制，两次操作的区别如下。

| 操作 | 示例命令 | 生效范围 |
|---|---|---|
| 保存默认值 | `git config --local pull.rebase true` | 写入当前仓库的 `.git/config`，==影响后续拉取==。该命令本身不拉取代码。 |
| 临时改用合并 | `git pull --no-rebase` | ==只影响本次拉取==。下次直接执行 `git pull` 仍按配置选择变基。 |

> [!tip] 点号本身不决定设置是否持久
>
> `git -c pull.rebase=true pull` 也使用带点的配置键，但 `-c` 只为本次调用提供配置。另一个常见写法 `git add -- .` 中，独立的 `--` 分隔选项与路径，`.` 表示当前目录。

**其他拉取选项**见 [Git pull](https://git-scm.com/docs/git-pull) 和 [Git config](https://git-scm.com/docs/git-config)。

- `pull.ff` 的 `true`、`false`、`only` 分别对应 `--ff`、`--no-ff`、`--ff-only`。其中 `--ff` 允许快进，也允许分叉后继续整合。
- 若变基时需要尝试重建本地合并结构，可用 `pull.rebase = merges`，单次写法为 `git pull --rebase=merges`。

##### 3.3.1.3 判读多行配置与仅快进报错

在 Bash 或 PowerShell 中可只读列出相关配置及来源。示例同时检查各分支的变基设置。

```bash
git branch --show-current
git config --show-scope --show-origin --get-regexp '^(pull\.|branch\..*\.rebase$)'
```

示例输出（路径简写）：

```text
system  file:/etc/gitconfig          pull.rebase false
global  file:/home/user/.gitconfig   pull.ff only
```

**先看键名，再看作用域**。`--get-regexp` 列出匹配的记录。同一个单值键出现多次时，按[配置范围与覆盖顺序](#1131-配置范围与覆盖顺序)判断。这里两个键不同，各自控制一个条件。

- `pull.rebase = false` 选择合并方式。
- `pull.ff = only` 限制整合只能快进。本地落后时直接快进，双方分叉时停止，不创建合并提交。即使将配置中的 `pull.rebase` 改为 `true`，仅快进限制仍然有效。

以上假设没有其他覆盖项。若输出包含多个分支的设置，只核对当前分支对应的 `branch.<name>.rebase`。无匹配记录时，还需结合 Git 版本和本次参数判断。

> [!important] 区分配置中的 `only` 与命令行的 `--ff-only`
>
> 按 [Git 拉取选项的处理逻辑](https://github.com/git/git/blob/master/builtin/pull.c)，若仅快进限制来自配置，单次 `git pull --rebase` 或 `git pull --no-rebase` 可覆盖该限制，无需修改配置文件。若命令行同时显式指定 `--ff-only`，分叉时仍会停止。

例如，平时配置了 `pull.ff = only`，本次想显式放开限制时，可按需选择一条命令。先确认当前分支和上游正确，变基前还要确认本地独有提交可以重写。

```bash
git pull --ff --no-rebase   # 能快进就快进，分叉时合并
git pull --ff --rebase      # 能快进就快进，分叉时变基
```

遇到 `Not possible to fast-forward, aborting.` 时，先[核对双方独有的提交](#3311-获取后判断是否分叉)。若确定要整合，可拆开操作。以下示例假设已确认当前分支和要整合的 `origin/main`，并已妥善保存未提交改动。

```bash
git fetch origin
# 以下两条按需选一条
git merge origin/main    # 保留双方历史
git rebase origin/main   # 仅在允许重写本地提交时选择
```

单独执行 `git merge` 不读取 `pull.ff`，但仍受 `merge.ff` 等合并设置影响。[Git 合并配置](https://git-scm.com/docs/git-config)

临时收起改动后，可在确认更新成功时用 `git stash apply` 恢复并检查。[Git pull](https://git-scm.com/docs/git-pull) · [Git diff](https://git-scm.com/docs/git-diff) · [Git log](https://git-scm.com/docs/git-log)

---

#### 3.3.2 快进与三方合并

本地 `main` 的顶端 C 是待整合提交 D 的祖先时，允许快进的合并会**直接将 `main` 移到已有提交 D**，并更新索引和工作区。[Git 快进合并](https://git-scm.com/docs/git-merge#_fast_forward_merge)

获取 D 后，也可以继续在 C 上创建本地提交 E。此时 `main` 指向 E，`origin/main` 指向 D，两条历史从 C 分叉。

> [!note] 分叉后的推送与冲突
>
> 直接推送 E 到远程 `main` 通常会收到 `non-fast-forward` 拒绝。**文件冲突在整合时才可能发生**。[Git push](https://git-scm.com/docs/git-push#_note_about_fast_forwards)

在 `main` 上执行 `git merge origin/main`，Git 以**共同祖先 C、本地 E 和待合入的 D** 为依据进行三方合并。合并完成后，本地 `main` 指向新的合并提交 M，M 的两个父提交是 E 和 D。[Pro Git 分支与合并](https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging)

```mermaid
%%{init: {"theme":"base","htmlLabels":true,"themeVariables":{"fontFamily":"Microsoft YaHei, PingFang SC, Arial, sans-serif","fontSize":"16px","lineColor":"#755d50","edgeLabelBackground":"#fff8f2"},"flowchart":{"curve":"linear","rankSpacing":60,"nodeSpacing":24,"diagramPadding":12,"padding":14}}}%%
flowchart LR
    C("<div style='width:112px;text-align:center;line-height:1.6'><b>提交 C</b><br/>共同祖先</div>")
    E("<div style='width:112px;text-align:center;line-height:1.6'><b>提交 E</b><br/>合并前的 main</div>")
    D("<div style='width:112px;text-align:center;line-height:1.6'><b>提交 D</b><br/>origin/main</div>")
    M("<div style='width:112px;text-align:center;line-height:1.6'><b>提交 M</b><br/>合并后的 main</div>")

    C --> E --> M
    C --> D --> M

    classDef ancestor fill:#fff4e9,stroke:#d5a58b,color:#382820;
    classDef local fill:#e7eac6,stroke:#838b50,color:#382820;
    classDef remote fill:#f5ddea,stroke:#af7897,color:#382820;
    class C ancestor;
    class E,M local;
    class D remote;
```

不同文件或同一文件不同位置的改动通常可以自动合并。同一处的不同改动无法自动协调时，按[解决冲突并验证](#35-解决冲突并验证)处理。[Git 合并冲突](https://git-scm.com/docs/git-merge#_how_conflicts_are_presented)

远程 `main` 仍指向 D 时，推送合并提交 M 满足快进条件。[Git push](https://git-scm.com/docs/git-push#_note_about_fast_forwards)

> [!important] 拉取前检查未提交改动
>
> - **合并拉取**：不重叠的未暂存改动通常可保留；若更新会覆盖本地未提交内容（或存在冲突的已暂存改动），Git 会中止整合。[Git 合并前检查](https://git-scm.com/docs/git-merge#_pre_merge_checks)
> - **变基拉取**：通常要求索引和工作区干净；拉取前先 `git status`，必要时[暂存工作现场](#26-暂存工作现场stash)。[Git rebase](https://git-scm.com/docs/git-rebase)

---

#### 3.3.3 合并与变基后的分支指向

图中，`main` 和 `feature` 从 B 分叉。中图和底图**分别从顶部的初始状态出发**。连接提交的实线箭头从旧提交指向新提交，分支名旁的虚线箭头标出分支位置。

![Git 合并与变基对比（据 ByteByteGo 原图中文改绘）](./image/git-merge-rebase-zh.png)

| 对比项 | 中图：合并 | 底图：变基 |
|---|---|---|
| 操作 | 在 `main` 上执行 `git merge feature` | 在 `feature` 上执行 `git rebase main` |
| 提交历史 | 以 B 为共同祖先，合并 D 和 G，生成双父提交 M。原提交 ID 不变。 | 将 E、F、G 的改动依次重放到 D 之后，生成 E′、F′、G′。 |
| 分支指向 | `main` 指向 M，`feature` 仍指向 G。 | `feature` 指向 G′，`main` 仍指向 D。 |
| 冲突处理 | 通常集中解决本次合并的冲突，再完成合并。 | 每次重放都可能暂停，需逐次[解决冲突并验证](#35-解决冲突并验证)。 |

**为什么改动相同，提交 ID 却变了？** 提交对象记录了父提交。E 的父提交是 B，E′ 的父提交是 D。即使重放的是同一处修改，父提交的变化也会产生新的 ID，后续重放的 F′、G′ 同理。

**比较最终文件内容时，应看 M 和 G′**。两边改动互不干扰时，两条路径通常得到相同的文件快照。若冲突解决方式不同，最终内容也可能不同。[Pro Git：变基](https://git-scm.com/book/en/v2/Git-Branching-Rebasing)

底图保留旧的 E、F、G 供对照。**变基只更新了任务分支**。若要让 `main` 也前进到 G′，在图示状态下可切回 `main`，再执行 `git merge --ff-only feature`。

> [!tip] 用这张图理解拉取方向
>
> 假设获取后 `origin/main` 指向 D，当前本地分支指向 G。两种拉取都更新**当前本地分支**（`origin/main` 均留在 D）：选择合并时当前分支指向新提交 M（第一父提交为 G，第二父提交为 D，与中图方向相反）；选择变基时指向 G′。

**合并 vs 变基怎么选**

- **个人任务分支尚未共享**：想跟上主分支并保持线性历史时用变基；整理零碎提交见[重写个人分支历史](#361-重写个人分支历史)。
- **已有队友基于旧提交开发**：优先合并。本地独有仅表示当前上游没有这些提交，不能据此判断是否已共享。
- **需要保留功能合入边界**：选择合并提交，后续可相对主线父提交[撤销整次合入](#55-撤销已推送到远程的提交)。

**为什么 `git pull --rebase` 通常安全，而严禁变基已共享提交？**

Git 识别提交**只认哈希（ID），不看代码内容是否相同**。对照上图 `E、F、G → E′、F′、G′`：

| 场景 | 被改写哈希的提交 | 队友手里是否有旧提交 | 后果 |
| :--- | :--- | :--- | :--- |
| **`git pull --rebase`** | 仅本机尚未 `push` 的提交（`E、F、G`）；远程提交（`D` 及之前）不动 | 没有（从未离开本机） | 安全，重放成 `E′、F′、G′` 后可直接正常 `git push` |
| **对已 `push` 共享分支做 `rebase`** | 已推送给团队的公共提交（`E、F、G`） | 有（队友已基于 `G` 继续开发） | 强推后队友同步时，Git 将哈希不同的 `E、F、G` 与 `E′、F′、G′` 视为两拨无关提交，引发重复冲突；若队友以默认合并解冲突并推送，旧提交会被**重新带回远程**，导致两份内容重复的提交并存 |

> [!warning] 一句话红线
> 未 `push` 的提交只属于本机，怎么 `rebase` 改哈希都安全；一旦 `push` 到多人共享分支，就成了团队的公共地基，绝不能再去改写它的哈希。

---

### 3.4 PR/MR 审查与合入

#### 3.4.1 审查流程

1. **选对目标与来源**。目标是希望合入的分支，来源是任务分支。关联需求或缺陷，说明改动原因、验证方法、兼容影响与迁移要求。

2. **检查实际差异**。可以用 `git diff origin/main...HEAD` 查看从共同祖先到当前任务分支的改动。审查时重点核对权限、数据迁移、依赖、异常路径和测试覆盖。

3. **通过合并条件**。保护分支可要求审查通过、必需 CI 检查通过、限制直接推送。按仓库规则配置代码所有者和必要审批。主分支频繁接收 PR 时，可用合并队列对实际合入顺序进行验证。

4. **选用团队约定的合并方式**。合并后同步本地目标分支，核对任务分支已完成再清理。[GitHub 保护分支](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

#### 3.4.2 选择合入方式

| 方式 | 结果 | 适合情形 |
|---|---|---|
| 快进 | 只把目标分支指针移到新的后代提交 | 提交已经线性，团队允许保留原提交。 |
| Merge commit | 合并提交记录多个父节点 | 需要保留分支汇合及原提交历史。 |
| Squash merge | 把任务改动形成一条目标分支提交 | 关注任务整体，分支上有较多细碎提交。 |
| Rebase and merge | 将提交逐个放到目标分支，形成线性历史 | 需要保留提交粒度，接受生成新的提交 ID。 |

在本地执行普通 merge 时，先切到**目标**分支，如 `git switch main`，再 `git merge feature/chat-retry`。合并方向由当前分支决定。[Git merge](https://git-scm.com/docs/git-merge) · [GitHub 合并方式](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/about-merge-methods-on-github)

---

### 3.5 解决冲突并验证

**两个本地分支合并时也可能发生冲突**。Git 对照共同祖先比较双方的改动。同一文件中互不重叠的文本修改通常能自动合并。双方对同一区域作出不兼容的修改，或一方删除文件、另一方修改它时，通常需要人工决定结果。

> [!example] 选课人数上限冲突
>
> `数据库设计.md` 的选课人数上限在共同祖先 C 中为 50 人。本地提交 E 将它改为 40 人，`origin/main` 指向的提交 D 将它改为 60 人。
>
> `git merge origin/main` 无法自动协调双方对同一行的改动时，会**暂停合并**。默认冲突标记如下。
>
> ```text
> <<<<<<< HEAD
> 学生选课最大人数：40人
> =======
> 学生选课最大人数：60人
> >>>>>>> origin/main
> ```
>
> 普通合并的默认标记以 `=======` 为界。**上半块来自当前分支**（`HEAD`，40 人），**下半块来自待合入的一方**（`origin/main`，60 人）。
>
> **最终内容以业务需求为准**。如果核对后确认上限应为 50 人，就将包含冲突标记的整段替换为 `学生选课最大人数：50人`，再暂存解决后的文件。

若在 `main` 上执行 `git merge issue3`，两个分支都在本地。发生同类冲突时，上半块来自 `main`，下半块来自 `issue3`，结束标记为 `>>>>>>> issue3`。[Git 合并冲突标记](https://git-scm.com/docs/git-merge#_how_conflicts_are_presented)

**标准解冲突四步流程**

1. **盘点冲突文件**：先执行 `git status` 查看当前阶段与 `Unmerged paths`（`both modified` 表示双方均修改）；只看未解决文件清单用 `git diff --name-only --diff-filter=U`（`U` 表示未合并）。[Git diff](https://git-scm.com/docs/git-diff)
   - 一方删除、另一方修改时文件中可能无文本标记，是否解决一律以索引状态为准。
2. **编辑并清理标记**：按业务需求保留目标内容，彻底清理 `<<<<<<<`、`=======`、`>>>>>>>` 冲突标记，并处理新增、删除、重命名等路径冲突。
3. **标记已解决并自检**：编辑后用 `git add -- 路径` 标记已解决（确认删除用 `git rm -- 路径`），再用 `git status`、`git diff --cached --check` 复核并运行受影响的测试。
4. **继续或中止整合**：当提示 `All conflicts fixed but you are still merging.` 时，按当前操作收尾：
   - 合并：`git merge --continue`（或 `git commit`）；放弃合并用 `git merge --abort`。
   - 变基：`git rebase --continue`；放弃用 `git rebase --abort`。
   - 拣选：`git cherry-pick --continue`；放弃用 `git cherry-pick --abort`。
   - **提醒**：`--abort` 会尝试回到操作前状态；在干净工作区开始整合最容易安全回退。[Git merge](https://git-scm.com/docs/git-merge) · [Git rebase](https://git-scm.com/docs/git-rebase) · [Git cherry-pick](https://git-scm.com/docs/git-cherry-pick)

> [!note] 按改动内容解决冲突
>
> rebase 正在把旧任务提交逐个重放到新基线，`ours`、`theirs` 的视角与常见的普通 merge 不同。先读实际改动，再决定保留哪些代码。

---

### 3.6 已发布分支的历史与清理

#### 3.6.1 重写个人分支历史

`git rebase -i` 可在个人分支上调整提交顺序、合并细碎提交或修改说明。`rebase` 和 `commit --amend` 会产生新 ID。已被团队使用的历史通常通过新提交修复。

若团队允许重写某个个人 PR 分支，**核对远端预期的旧 ID** 后使用 `--force-with-lease=<远端引用>:<预期旧ID>`，只更新明确的目标分支。远端与预期不符时，先重新检查差异和他人提交。[Git rebase](https://git-scm.com/docs/git-rebase) · [Git push](https://git-scm.com/docs/git-push)

#### 3.6.2 清理已完成的分支

合入并确认无后续工作后，从其他分支执行 `git branch -d feature/chat-retry`。`-d` 按配置的上游判断是否已合并，未设上游才按当前 `HEAD` 判断。

需要确认原提交在目标历史中时，可用 `git branch --merged origin/main`。Squash merge 后应以 PR/MR 合并记录与实际改动为依据。确认本地分支可以舍弃时才用 `-D`。

远程分支是否删除按团队约定，可用 `git push origin --delete feature/chat-retry`。[Git branch](https://git-scm.com/docs/git-branch)

---

## 四、版本发布与生产回滚

发布流程在流水线里如何串起来见 [CI/CD 十二、Docker Compose 部署与回滚](CI-CD.md#十二docker-compose-部署与回滚)。

### 4.1 确定版本与可追溯的产物

| 阶段 | 需要固定什么 |
|---|---|
| 合入与候选验证 | 合并后的 Git SHA、依赖锁文件、测试结果和必要的接口或数据库兼容性检查。 |
| 打标签与发布说明 | 版本名、精确的提交、变更清单、升级和回滚条件。 |
| 构建、分发与部署 | 将 Git SHA 和版本记录到产物及部署信息。产生制品的构建、校验值或容器镜像 digest 能对应到同一版本。 |
| 生产验收 | 记录部署到哪个环境、使用哪个制品及结果。用关键功能与运行指标判断是否需要恢复。 |

> [!tip] 语义化版本怎么递增
>
> - 公共 API 有不兼容改动时，**升主版本**。
> - 增加向后兼容的功能时，**升次版本**。
> - 修复问题且保持向后兼容时，**升补丁版本**。[SemVer 2.0.0](https://semver.org/spec/v2.0.0.html)

`1.4.0-rc.1` 表示预发布候选。已发布版本的内容应保持稳定，修复通过下一版本交付。

---

### 4.2 建立标签并触发发布

确认当前 `HEAD` 是已验证的发布提交后，可创建带说明的附注标签。附注标签包含标签创建者、时间、说明和可选签名，轻量标签是指向对象的引用。

需要签名时，用已配置的密钥以 `git tag -s` 创建，并用 `git verify-tag` 验证。[Git tag](https://git-scm.com/docs/git-tag) · [Git verify-tag](https://git-scm.com/docs/git-verify-tag)

```bash
git tag -a v1.4.0 -m "Release 1.4.0"
git show --no-patch v1.4.0
git push origin refs/tags/v1.4.0
```

平台的 Release 可以绑定标签，附发布说明和构建产物。团队可让 PR 跑检查，让已批准的主分支提交或发布标签触发交付。[GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)

> [!important] 验证和部署使用同一个制品
>
> CI 记录源码 SHA，构建一次并在验证与生产阶段使用**同一个已校验制品**。

部署所需凭证由对应环境提供，外部贡献的 PR 检查按最小权限配置。参见 [CI/CD 笔记](CI-CD.md) 和 [GitHub Actions 安全使用](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)。

---

### 4.3 回滚发布与修复代码

> [!note] 生产回滚与代码撤销
>
> 回滚部署与生成撤销提交是两个独立动作。

- **恢复服务**。识别事故对应的制品和配置版本，确认旧制品还能读取当前数据和配置，再部署上一个已验证版本并检查监控。

  数据库迁移涉及数据状态时，按迁移方案执行兼容修复、回迁或恢复。只回滚应用制品覆盖不了数据变化。

- **修复代码历史**。在受保护分支上用 `git revert` 或修复提交，经审查和测试后走发布。

  需要紧急补丁时，从实际生产标签创建修复分支，交付后把补丁合入仍受支持的开发与发布分支。[Git revert](https://git-scm.com/docs/git-revert)

---

## 五、撤销恢复与故障排查

> [!important] 撤销操作的两道分水岭：有没有 `commit` + 有没有 `push` 共享
>
> - **第一道（未 `commit` → 文件级撤销，不动 `HEAD`）**：`git restore` 只把内容复制到暂存区或工作区，**绝不会移动 `HEAD` 与分支指针**。先 `git restore --staged` 再 `git restore`（Git 2.25+ 可合写为 `git restore -SW -- main.py`）只能放弃未提交的本地修改、退回当前 `HEAD`，不能把仓库回退到更早的历史提交。
> - **第二道（已 `commit` → 历史级撤销，按是否共享二选一）**：仅本地未共享的提交可用 **`git reset`**（移动分支指针改写历史）；已推送到多人共享分支的提交必须用 **`git revert`**（新增反向提交，历史继续向前）。

| 撤销场景 | 改动阶段 | 对应命令 | 风险与可恢复性 | 验证方式 |
| :--- | :--- | :--- | :--- | :--- |
| 撤销工作区修改 | 已改，未 `add` | `git restore -- main.py` | **高风险**：未提交修改一旦覆盖，Git 无法找回 | `git diff -- main.py` 为空 |
| 取消暂存 | 已 `add`，未 `commit` | `git restore --staged -- main.py` | **极低风险**：仅撤出暂存区，工作区代码完好无损 | `git diff --cached` 为空 |
| 同时放弃暂存与工作区修改 | 已 `add`/改，未 `commit` | `git restore -SW -- main.py`（或先 `--staged` 再 `restore`） | **高风险**：暂存区与工作区同时退回当前 `HEAD`，未提交改动丢失 | `git status` 显示工作区干净 |
| 不动历史，仅找回单文件旧版 | 任意阶段 | `git restore --source=<commit-id> -- main.py` | **中风险**：仅覆写该文件工作区，分支历史不变，核对后再提交 | `git diff -- main.py` 核对差异 |
| 撤销本地提交 | 已 `commit`，未 `push` | `git reset --soft / --mixed / --hard <目标提交>` | **中/高风险**：改写历史；旧提交常可凭 `git reflog` 找回，但 `--hard` 会清掉未提交改动 | `git log --oneline -n 5` 核对 `HEAD` |
| 撤销已共享提交 | 已 `commit` 且已 `push` | `git revert <目标提交>` | **最安全**：不删旧历史，新增反向提交抵消，可直接正常 `git push` | `git log --oneline -n 3` 顶部新增 `Revert` |

---

### 5.1 恢复工作区文件

`git restore -- main.py` 默认用**索引**中的版本覆盖工作区中的 `main.py`。索引与 `HEAD` 一致时，结果才等同于恢复到当前提交。若文件已有暂存改动，这些改动会保留在索引中，并反映到恢复后的文件。[Git restore](https://git-scm.com/docs/git-restore)

#### 5.1.1 执行恢复并核对结果

```bash
git diff -- main.py
# 核对差异并确认可以舍弃后，再恢复文件。
git restore -- main.py
git status
git diff -- main.py
git diff --cached -- main.py
```

- 两条差异都为空时，该文件在工作区、索引和 `HEAD` 中一致。
- 仅 `git diff -- main.py` 为空时，仍可能保留已暂存的改动。[Git diff](https://git-scm.com/docs/git-diff)
- 默认的 `git status` 显示 `working tree clean` 时，整个工作树也没有其他待处理的改动。[Git status](https://git-scm.com/docs/git-status)

> [!important] 恢复前先看差异
>
> 整文件恢复会覆盖该文件的全部未暂存改动。只想撤销部分改动，用 `git restore -p -- main.py` 逐块选择。索引与提交历史保持原状。

旧式 `git checkout -- main.py` 也可从索引恢复工作区。`git restore -- .` 或旧式 `git checkout .` 将范围扩展到当前目录及子目录下的已跟踪文件。**注意**：`git restore` 只作用于**已跟踪文件**；新建且从未 `add` 过的未跟踪文件需手动删除或使用 `git clean`（见 [5.6 找回提交与清理未跟踪文件](#56-找回提交与清理未跟踪文件)）。

若想**不动分支历史，仅把某个文件找回历史提交里的版本**，可用 `--source` 指定来源提交（同样只写入工作区，需确认后再 `git add` 与 `git commit`）：

```bash
git restore --source=<commit-id> -- main.py
git diff -- main.py
```

---

### 5.2 撤销暂存区的文件（已 add 未 commit）

#### 5.2.1 已有提交时取消暂存

用 `HEAD` 恢复指定路径的索引内容。**工作区文件仍保留编辑后的内容**。[Git restore 文档](https://git-scm.com/docs/git-restore)

以 `main.py` 中的一行新注释为例。`HEAD` 始终保留旧版本。

| 操作 | 索引 | 工作区 |
|---|---|---|
| 刚加入一行注释 | 与 `HEAD` 一致 | 有注释 |
| 暂存注释后 | 有注释 | 有注释 |
| `git restore --staged -- main.py` | 恢复到 `HEAD` | 仍有注释，可继续编辑 |
| 核对差异后再用 `git restore -- main.py` | 仍与 `HEAD` 一致 | 从索引恢复，舍弃注释 |

取消暂存后，`git status` 会把这处改动重新归到 `Changes not staged for commit`。`git diff --cached -- main.py` 为空，`git diff -- main.py` 仍显示注释。

> [!warning] 同一文件有两批改动时，先确认要保留哪一批
>
> 假设 `main.py` 已暂存异常处理，随后又在工作区添加了调试日志。此时[简略状态](#2224-简略状态的文件列)为 `MM`。以下两种操作都从这一状态出发，`□` 代表空格。
>
> - **只舍弃日志**。确认未暂存的只有日志后，执行 `git restore -- main.py`，状态变为 `M□`，异常处理仍已暂存。
> - **取消暂存**。执行 `git restore --staged -- main.py`，状态变为 `□M`。工作区仍有异常处理和日志，两者都未暂存。此时再执行普通的 `git restore -- main.py` 会把两批改动一起舍弃。

```bash
git restore --staged -- .gitignore
# 也可显式指定 HEAD 作为来源。
git reset HEAD -- .gitignore
```

#### 5.2.2 首次提交前移出索引

新文件的暂存内容与磁盘一致时，可直接从索引移除它。

```powershell
git rm --cached -- .gitignore
git status
Test-Path -LiteralPath .gitignore  # True 表示文件仍在磁盘上。
```

若该路径未被忽略，`git status` 会将它重新列为 `Untracked files`。普通 `git rm` 同时从索引和工作区移除已跟踪文件。[Git rm 文档](https://git-scm.com/docs/git-rm)

> [!important] 已跟踪文件的处理
>
> 对旧提交已跟踪的文件执行 `git rm --cached` 会**暂存一项删除**。只想取消普通修改的暂存时，用 `git restore --staged`。停止跟踪含密钥的文件见[敏感文件误入 Git 的处理](#62-敏感文件误入-git-的处理)。

---

### 5.3 修改最近一次提交信息（未 push）

`git commit --amend` 的本质不是“原地编辑”，而是基于**同一个父提交**与当前暂存区（Index）快照**生成一个全新提交（新哈希）**，再把当前分支与 `HEAD` 挪过去替换旧提交，因此总提交数不会增加。[Git commit --amend](https://git-scm.com/docs/git-commit#Documentation/git-commit.txt---amend)

| 修正目的 | 命令 | 验证方式 |
| :--- | :--- | :--- |
| 只改提交说明 | `git commit --amend -m "新的提交信息"`（省略 `-m` 会打开编辑器） | `git log --oneline -n 2`：说明更新、哈希变化、条数不变 |
| 只补漏文件/微调代码，保留原说明 | 先 `git add -- main.py`，再 `git commit --amend --no-edit` | `git show --stat HEAD`：确认补交文件已进入最新提交 |
| 既补漏文件又改说明 | 先 `git add -- main.py`，再 `git commit --amend -m "新的提交信息"` | `git show --stat HEAD`：同时核对顶部说明与文件清单 |

> [!warning] 使用 `--amend` 前的三条边界
>
> 1. **防暂存区“夹带私货”**：`--amend` 会把暂存区里**所有已暂存改动**一并打包进新提交；只想改说明时，先用 `git status -sb` 确认索引没有额外改动。
> 2. **仅限最近一次提交（`HEAD`）**：修改更早的历史提交（如 `HEAD~2`）需用交互式变基 `git rebase -i`（见 [3.6.1 重写个人分支历史](#361-重写个人分支历史)）。
> 3. **禁止用于已推送到共享分支的提交**：修订会改变提交哈希，对已共享提交执行 `--amend` 会导致本地与远端分叉并触发 `non-fast-forward` 拒推；已共享提交漏交内容应直接新增一条提交。若本地刚 `--amend` 改错，被替换的旧提交短期内仍留在对象库中，可用 `git reflog` 找回（见 [5.6 找回提交与清理未跟踪文件](#56-找回提交与清理未跟踪文件)）。

---

### 5.4 撤销本地提交（已 commit 未 push）

分支尚未共享且已有父提交时，可以把分支指针退回更早的提交。先用 `git status` 和 `git log --oneline -n 5` 确认影响范围。

#### 5.4.1 相对引用（`HEAD~n` 与 `HEAD^`）

- **`HEAD~n`**：沿当前提交链（第一父提交）往前倒退 `n` 步。`HEAD` 相当于退 0 步，`HEAD~1`（可简写为 `HEAD~`）是上一个提交，`HEAD~2` 是再往前一个提交。
- **回退多步别硬数**：退 1～2 步用 `HEAD~1`、`HEAD~2` 很顺手；步数多时先用 `git log --oneline` 查目标短哈希，直接写 `git reset <目标哈希>` 更稳妥。
- **`HEAD~` vs `HEAD^`**：在普通单线提交里 `HEAD~1` 与 `HEAD^` 等价；遇到有两个父提交的合并提交时，`~n` 一直沿**第一父提交**回溯 `n` 步，而 `^2` 表示切换到该合并提交的**第二父提交**。[Git revisions](https://git-scm.com/docs/gitrevisions)

#### 5.4.2 三种模式与覆盖层级

`git reset` 的三种模式区别在于**从提交历史往回覆盖到哪一层**：`--soft` 只移动 `HEAD`/分支指针（第 1 层）；`--mixed` 再把暂存区 `Index` 同步为目标提交（第 1 + 2 层）；`--hard` 则三层一起强制覆盖回目标提交。

| 命令 | 覆盖层级 | 暂存区（Index） | 工作区（Working Directory） | 典型用途 |
| :--- | :--- | :--- | :--- | :--- |
| `git reset --soft HEAD~1` | 仅 `HEAD` | 保留 | 保留 | 重新修改提交说明，或把多次零散提交合并 |
| `git reset --mixed HEAD~1` | `HEAD` + 暂存区（默认） | 改成目标提交 | 保留（退回未暂存） | 拆散上次提交，重新挑选部分改动分批提交 |
| `git reset --hard HEAD~1` | `HEAD` + 暂存区 + 工作区 | 改成目标提交 | 改成目标提交，覆盖不一致的已跟踪内容 | 彻底放弃本地未推送的提交及全部改动 |

> [!warning] 硬重置前检查覆盖范围
>
> `--hard` 还可能**覆盖阻挡目标路径的未跟踪文件**。需要保留现有提交时，先为它建立一个临时分支。[Git reset](https://git-scm.com/docs/git-reset)

首个提交没有 `HEAD~1`，应按具体目标选择操作。

#### 5.4.3 安全边界：为什么 `reset` 只用于尚未共享的提交

`git reset` 的本质是**把分支指针往回搬、改写分支历史**。只要某次提交 `C3` 已经推送到共享分支并被他人基于它开发出 `C4`，此时本地 `git reset HEAD~1` 退回 `C2` 会导致两重问题：

1. 直接 `git push` 会因本地历史少了一截而被远程以 `non-fast-forward` 拒绝；
2. 若强行覆盖远程，他人下次合并或推送时不仅会引发冲突，旧提交 `C3` 甚至会被重新带回分支。

| 提交共享状态 | 能否用 `git reset` | 推荐做法 |
| :--- | :--- | :--- |
| 仅本地提交，尚未 `push` | ✅ 放心使用 | 仅补文件或改说明用 `git commit --amend`（5.3）；拆散重整用 `git reset` |
| 已 `push` 到个人私有分支（确认无人拉取） | ⚠️ 谨慎可用 | 退回后推送改用 `--force-with-lease`（见 [3.6.1 重写个人分支历史](#361-重写个人分支历史)），避免裸 `--force` |
| 已 `push` 到多人共享分支（如 `main`） | ❌ 禁止使用 | 改用 `git revert <commit-id>` 追加反向提交，让历史只向前推进（见 5.5） |

---

### 5.5 撤销已推送到远程的提交

使用 `git revert <commit-id>` **创建反向提交**，再按团队流程审查和合入。若要撤销的恰是当前提交，可写 `git revert HEAD`。

> [!important] 撤销合并提交前确认主线
>
> 以[合并与变基对比图](#333-合并与变基后的分支指向)的中图为例，M 的第一父提交是 D，第二父提交是 G。确认父提交顺序后，`git revert -m 1 <M的提交ID>` 会创建反向提交，撤销 M 相对于 D 引入的改动。
>
> 原合并记录仍在历史中。以后再次合并同一分支时，Git 不会自动重新引入已撤销的旧改动。[Git revert](https://git-scm.com/docs/git-revert)

---

### 5.6 找回提交与清理未跟踪文件

误用 `reset`、`rebase` 或删除本地分支后，**先查 `git reflog`**。找到旧提交后用 `git branch recovery/old-work <commit-id>` 在该处建立分支，再比较差异。

处于 detached HEAD 且刚提交时，可以立即用 `git switch -c recovery/old-work` 保存当前位置。

Reflog 记录的是本地引用（`HEAD` 与分支指针）的历史指向，会定期过期，且**只能恢复曾经 `commit` 过的提交**；被 `git reset --hard` 或 `git restore` 覆盖的、从未 `commit` 过的工作区修改无法通过 `git reflog` 找回。[Git reflog](https://git-scm.com/docs/git-reflog) · [Git switch](https://git-scm.com/docs/git-switch)

> [!important] 清理未跟踪文件先预览
>
> `git clean -nd -- 路径` 预览该范围将删除的未跟踪文件和目录。核对无须保留后，才考虑对应的 `git clean -fd -- 路径`。`-x` 会把匹配忽略规则的内容也纳入，可能涉及本地配置和环境目录。[Git clean](https://git-scm.com/docs/git-clean)

---

### 5.7 定位回归与跨分支修复

| 问题 | 入口 |
|---|---|
| 哪次提交最后修改了这一段 | `git blame -L 20,45 -- main.py` 后用 `git show` 看上下文。 |
| 某个字符串何时被引入或移除 | `git log -S '目标文本' -- main.py` 追踪出现次数变化。要匹配补丁行的正则表达式可用 `-G`。 |
| 大范围提交里何时开始出现故障 | 用 `git bisect` 在已知正常和故障版本之间二分，逐个运行同一验收用例。 |
| 只把一个修复带到维护分支 | 切到目标分支，使用 `git cherry-pick -x <commit-id>`，再验证目标版本的依赖、测试和行为。 |

二分排查可以按下面的顺序进行。

1. 用 `git bisect start` 开始，标记已知 `bad` 和 `good`。
2. 每次检查当前版本后继续标记，无法判断的版本用 `git bisect skip`。
3. 找到可疑提交后验证其与前一版本的行为。
4. 用 `git bisect reset` 回到起点。

[Git bisect](https://git-scm.com/docs/git-bisect) · [Git log](https://git-scm.com/docs/git-log) · [Git cherry-pick](https://git-scm.com/docs/git-cherry-pick)

---

### 5.8 常见错误速查

| 现象 | 先检查什么 |
|---|---|
| `not a git repository` | 先确认位置。项目在独立仓库时进入相应根目录。 |
| `Author identity unknown` | 看本地及全局的提交身份配置，按第一章核对。 |
| `Permission denied`、认证失败或仓库找不到 | 用 `git remote -v` 核对 URL、平台账户和读写权限，再检查 SSH 或 HTTPS 凭证。 |
| 推送被拒绝，提示 `non-fast-forward` | 先 `fetch`，比较双方独有提交，再按约定 merge 或 rebase。 |
| 分支保护拒绝推送或合并 | 看目标分支规则、审批和必需的 CI 状态。 |
| `You have divergent branches` 或 `Need to specify how to reconcile divergent branches` | 双方各有独有提交，Git 要求指定整合方式。先[查看双方提交](#3311-获取后判断是否分叉)，再[选择拉取策略](#3312-选择拉取策略与核对配置)。 |
| `Not possible to fast-forward, aborting.` | 当前操作要求快进，但无法直接推进分支。检查命令行的 `--ff-only` 和[仅快进配置](#3313-判读多行配置与仅快进报错)。 |
| Pull 提示历史无共同祖先 | 确认远程是否选错，或两边是否分别初始化。先判断要保留哪份历史，再设计迁移。 |
| `dubious ownership` | 核对仓库及上级目录的所有权。确实可信且须共享时，只为对应的具体路径配置例外。 |

[Git 配置与仓库信任](https://git-scm.com/docs/git-config) · [Git push](https://git-scm.com/docs/git-push)

---

## 六、仓库规范与长期维护

### 6.1 忽略文件（.gitignore）

在仓库根目录创建 `.gitignore` 文件，示例内容：

```gitignore
# 编译产物
target/
*.class

# Python 本地环境与字节码缓存
.venv/
__pycache__/
*.pyc

# 系统文件
.DS_Store
Thumbs.db

# 日志
*.log

# 本地敏感配置
.env
.env.*
!.env.example
```

Python 在导入源码模块时通常把编译后的字节码缓存为 `__pycache__/` 中的 `.pyc`。解释器会按需生成或更新缓存，Git 通常跟踪的是源代码、非敏感配置和测试代码。[Python 3.11 字节码缓存](https://docs.python.org/3.11/tutorial/modules.html#compiled-python-files)

`#` 开头的行是注释，`__pycache__/` 的尾部斜杠限定为目录。`.env.*` 匹配 `.env.local` 等本地配置，靠后的 `!.env.example` 为无真实密钥的模板保留例外。

已有 `.gitignore` 时，先核对原有规则，再合并新增项。

> [!note] 忽略规则何时适用
>
> **忽略规则适用于匹配的未跟踪文件**。`git status` 默认省略这类文件，`git add .` 也会跳过它们。
>
> 新文件经 `git add` 写入本地索引时就进入跟踪状态，这一步发生在提交和推送之前。后来补写规则，Git 仍会报告该文件的改动。[文件的跟踪与改动状态](#213-文件的跟踪与改动状态) · [Git `.gitignore` 文档](https://git-scm.com/docs/gitignore)

- **文件刚作为新增项暂存**。已有 `HEAD` 时，用 `git restore --staged -- 文件名` 将其移出索引。

  首次提交前，若暂存内容与磁盘一致，用 `git rm --cached -- 文件名`。移出索引后，匹配的忽略规则立即适用。[撤销暂存区的文件](#52-撤销暂存区的文件已-add-未-commit)

- **当前提交里已有该文件**。用 `git rm --cached -- 文件名` 将其移出索引并保留本地文件。规则随即可以忽略磁盘上的文件。

  再将暂存的删除与新增的忽略规则一起提交，把删除记录到新版本中。普通 `git rm` 会同时移除索引条目和工作区文件。[Git rm 文档](https://git-scm.com/docs/git-rm)

例如，`target/` 中的构建产物已经提交过，在仓库根目录的 `.gitignore` 加入 `target/` 后，可用 `-r` 递归移除该目录下的索引条目。

```bash
git rm -r --cached -- target/
git add -- .gitignore
git diff --cached --name-status
```

预期看到原先被跟踪的产物标为 `D`，这是下一次提交要记录的删除，本地文件仍在。核对待提交内容后再提交。

历史提交仍可能包含旧文件，若涉及凭证，按[敏感文件误入 Git 的处理](#62-敏感文件误入-git-的处理)判断影响。

---

### 6.2 敏感文件误入 Git 的处理

如果真实 API Key 已经泄露，或无法确认暴露范围，先在服务商处**撤销旧 Key 或轮换凭证**，再处理仓库记录。[GitHub 敏感数据清理指南](https://docs.github.com/zh/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

#### 6.2.1 按泄露阶段判断影响

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#755d50","edgeLabelBackground":"#fff8f2","darkMode":false,"background":"#ffffff","primaryColor":"#ffe2cc","primaryTextColor":"#382820","primaryBorderColor":"#bd7f5d","secondaryColor":"#e7eac6","tertiaryColor":"#f5ddea","textColor":"#382820","actorBkg":"#e7eac6","actorBorder":"#838b50","actorTextColor":"#382820","signalColor":"#755d50","signalTextColor":"#382820","labelBoxBkgColor":"#ffe2cc","activationBkgColor":"#f5ddea","noteBkgColor":"#f5ddea","noteBorderColor":"#af7897","noteTextColor":"#382820","clusterBkg":"#fff6ed","clusterBorder":"#d5b49d"},"flowchart":{"curve":"linear","diagramPadding":12,"rankSpacing":28,"padding":16,"wrappingWidth":680},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    W("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>工作区（Working Directory）</b><br/>创建或修改 .env 文件</div>")
    S("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>① 暂存区（Staging Area）</b><br/>已暂存，尚未提交<br/>已有 HEAD 时可用 git restore --staged -- .env 撤销暂存</div>")
    L("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>② 本地仓库（Local Repository）</b><br/>已提交，尚未推送<br/>按需修订或清理本地提交历史</div>")
    R("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>③ 远程仓库（Remote Repository）</b><br/>已推送到 GitHub 等平台<br/>考虑远程历史及其他副本</div>")

    W -->|"git add ."| S
    S -->|"git commit"| L
    L -->|"git push（可选）"| R

    classDef workspace fill:#fff4e9,stroke:#d5a58b,color:#382820,stroke-width:1px;
    classDef staged fill:#ffe2cc,stroke:#bd7f5d,color:#382820,stroke-width:1px;
    classDef local fill:#e7eac6,stroke:#838b50,color:#382820,stroke-width:1px;
    classDef remote fill:#f5ddea,stroke:#af7897,color:#382820,stroke-width:1px;
    class W workspace;
    class S staged;
    class L local;
    class R remote;
```

图中以 `.env` 实际被加入暂存区为例。匹配忽略规则的未跟踪 `.env` 会被 `git add .` 默认跳过。

| `.env` 的状态 | 处理方式 |
|---|---|
| 仅暂存，尚未提交 | 撤销暂存，检查忽略规则和待提交列表。 |
| 已提交到本地，尚未推送 | 先暂停推送。若仅最近一次本地提交包含密钥，可以修订该提交。若更早的提交也包含密钥，需要清理相应的历史范围。 |
| 已推送到远程 | 处理凭证后，再评估是否需要重写并更新远程历史，以及如何处理协作者和平台保留的副本。 |

#### 6.2.2 撤销刚加入暂存区的 .env

已有提交且 `.env` 只作为新文件进入暂存区时，下面的命令从 `HEAD` 恢复索引，磁盘上的 `.env` 仍可供本地程序使用。随后确认 `.gitignore` 含有 `.env`，并检查待提交列表。[Git `restore` 文档](https://git-scm.com/docs/git-restore)

```bash
git restore --staged -- .env
git status
```

首次提交前还没有可供恢复的 `HEAD`。如果暂存的 `.env` 与磁盘上的文件一致，可用 `git rm --cached -- .env` 把它移出索引，再用 `git status` 检查。[Git `rm` 文档](https://git-scm.com/docs/git-rm)

#### 6.2.3 让后续版本排除已跟踪的 .env

在 `.gitignore` 中加入 `.env`，然后从索引移除该文件并暂存忽略规则。`--cached` 只操作索引，本地文件可继续使用。核对暂存内容后提交这两项变更。[Git `rm` 文档](https://git-scm.com/docs/git-rm)

```bash
git rm --cached -- .env
git add -- .gitignore
git status
```

> [!example] 旧提交仍保留原文件
>
> 在提交 A 中加入 `.env`，在提交 B 中记录删除。提交 B 的文件快照已经排除 `.env`，**从提交 A 仍可读取旧文件**。`git revert` 同样会创建一个新提交并保留原提交。

如果发现时当前分支仍停在提交 A，而且 A 尚未推送、只有该次提交包含密钥，可以先暂存正确的内容，再用[修改最近一次提交信息](#53-修改最近一次提交信息未-push)中的 `git commit --amend` 替换分支顶端的提交。

如果已创建提交 B，直接推送仍可能把包含密钥的提交 A 一并上传。[Git `commit` 文档](https://git-scm.com/docs/git-commit#Documentation/git-commit.txt---amend)

#### 6.2.4 清理已发布的历史

`git-filter-repo` 可按指定路径或内容重写历史。改写会改变受影响的提交 ID，更新远程可能需要强制推送，并与协作者协调分支和克隆。

旧数据仍可能保留在克隆、Fork、Pull Request 引用或平台缓存中。根据暴露范围核对这些副本，再决定是否需要协调清理或联系平台支持。[GitHub 敏感数据清理指南](https://docs.github.com/zh/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

---

### 6.3 查看 Git 对象占用

Git 用哈希标识内容对象，提交通过树对象引用项目快照。相同的文件内容可以复用已有对象，打包还可压缩对象及相似版本之间的差异。

普通文本项目的额外磁盘占用通常较小。视频、模型权重或数据集即使已从工作区删除，旧提交也可能继续引用它们。

CPU 和内存主要在运行 Git 命令时使用，本地比较与提交无需联网。[Pro Git 对象模型](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects) · [打包机制](https://git-scm.com/book/en/v2/Git-Internals-Packfiles)

#### 6.3.1 统计松散对象与包文件

`git count-objects -vH` 报告松散对象与已打包对象的数量和占用，以易读的单位显示大小。

| 字段 | 含义 |
|---|---|
| `count` / `size` | 松散对象数量、松散对象占用空间。 |
| `in-pack` / `packs` | 已打包对象数量、包文件数量。 |
| `size-pack` | 包文件占用空间。 |

`count` 统计松散对象，暂存时新写入的松散文件内容对象也计入其中。提交次数应从提交历史中查看。

这些字段反映对象库占用。要查看普通仓库的全部磁盘开销，还要计入 `.git/` 内的索引、配置、引用和日志。[Git count-objects 文档](https://git-scm.com/docs/git-count-objects)

#### 6.3.2 汇总 .git 目录的文件大小

普通仓库的 `.git` 为目录时，可以用 PowerShell 汇总文件逻辑大小。输出单位是 KiB，实际磁盘分配还取决于文件系统。[PowerShell Measure-Object](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/measure-object)

```powershell
$bytes = (Get-ChildItem -LiteralPath .git -Recurse -Force -File |
    Measure-Object -Property Length -Sum).Sum
$bytes / 1KB
```

---

### 6.4 跨平台文件规则与提交检查

- **应跟踪什么**：源码、自动化测试、README（含启动与验证入口）、随代码更新的配置模板及依赖锁文件；公开项目还需包含许可证与第三方依赖授权。编译产物交由流水线按版本生成。
- **三层忽略规则**：项目共享规则放 `.gitignore`；个人本地临时忽略写 `.git/info/exclude`；跨项目个人规则通过 `core.excludesFile` 配置。
- **定位生效规则**：`git check-ignore -v -- 路径` 查哪条规则命中；文件已被跟踪但想单独测试规则匹配时加 `--no-index`。[Git ignore](https://git-scm.com/docs/gitignore) · [Git check-ignore](https://git-scm.com/docs/git-check-ignore)

#### 6.4.1 用 .gitattributes 描述文件

LF（`\n`）常见于 Linux，CRLF（`\r\n`）常见于 Windows。`LF will be replaced by CRLF the next time Git touches it` 是**换行转换提示**，表示 Git 下次按当前规则写入该工作区文件时会使用 CRLF。

在 Windows 和 Linux 共用工程时，用版本化的 `.gitattributes` 明确脚本换行和二进制类型。下面的规则让脚本检出时使用 LF：

```gitattributes
* text=auto
*.sh text eol=lf
*.ps1 text eol=lf
*.png binary
```

> [!tip] 单独提交换行归一化
>
> 为已有项目引入规则时，把换行归一化放在单独提交中。可用 `git add --renormalize .` 重新按规则处理已跟踪文件，再审查暂存差异。

脚本需要在 Linux 直接执行时，可核对索引中的执行位，例如用 `git update-index --chmod=+x -- scripts/deploy.sh` 设置。[Git attributes](https://git-scm.com/docs/gitattributes) · [Git update-index](https://git-scm.com/docs/git-update-index)

#### 6.4.2 本地 Hook 与仓库门禁

本地 Hook 可运行格式检查或提交说明检查。`.git/hooks` 里的脚本通常由各工作环境安装，也可通过 `core.hooksPath` 指向项目提供的受控脚本。

团队共同依赖的检查应在 CI 或服务端规则中执行，并由目标分支保护来要求通过。

签名提交或标签前要确认使用的密钥和团队信任规则。[Git hooks](https://git-scm.com/docs/githooks) · [GitHub 提交签名](https://docs.github.com/en/authentication/managing-commit-signature-verification/signing-commits)

---

### 6.5 并行开发与大型仓库

#### 6.5.1 用 worktree 并行处理任务

`git worktree` 可在同一个本地仓库下维护多个独立工作目录，**各有自己的工作区、索引和 `HEAD`**。例如当前任务未完成、又需要从已同步的 `origin/main` 开始修复，可单独建立目录：

```bash
git worktree add -b hotfix/session ../hotfix-session origin/main
git worktree list
```

通常同一分支只在一个工作树中检出。

> [!important] 关闭工作树前检查状态
>
> 任务结束后，先确认新工作树干净，再用 `git worktree remove ../hotfix-session` 关闭它。[Git worktree](https://git-scm.com/docs/git-worktree)

#### 6.5.2 根据瓶颈选择方案

| 瓶颈 | 机制 | 影响 |
|---|---|---|
| 需要版本化的大型二进制 | Git LFS | 仓库保存指针，文件由 LFS 存储提供。`git lfs track "*.psd"` 后将 `.gitattributes` 与适用文件一同提交。 |
| 只改大仓库中的少量目录 | Sparse checkout | 缩小工作区。`git sparse-checkout set services/api docs` 选择检出范围。 |
| 完整克隆内容对象成本高 | Partial clone | 服务端支持时用 `--filter=blob:none` 延迟下载文件内容，访问缺失对象时可能需要网络。 |
| CI 只需验证当前版本 | Shallow clone | 用 `--depth` 缩短初始提交历史。需要比较祖先、查旧标签或计算版本时，按需补齐历史。 |

大型权重、数据集和构建产物也可以保存在产物仓库、对象存储或模型库，Git 跟踪其版本和校验值。启用 LFS 后，已有历史中的大对象仍需要单独治理。[Git LFS](https://git-lfs.com/) · [Git clone](https://git-scm.com/docs/git-clone) · [Git sparse-checkout](https://git-scm.com/docs/git-sparse-checkout)

---

### 6.6 导出、备份与长期维护

| 目的 | 方式 |
|---|---|
| 交付某个版本的源码快照 | `git archive --format=zip --output=source.zip v1.4.0` 从指定树生成包。包中只含该树要导出的版本化内容。 |
| 离线备份或传输提交历史 | `git bundle create backup.bundle --all` 保存引用可达的 Git 对象，用 `git bundle verify backup.bundle` 检查，并在恢复测试中核对关键分支和标签。 |
| 维护普通对象库 | 用 `git count-objects -vH` 手工观察。大量松散对象可由常规仓库维护打包。 |

> [!important] 备份覆盖范围
>
> Bundle 保存 Git 引用及其可达对象。工作区改动、仓库配置、LFS 实体和独立子仓库按各自的备份方式保留。关键项目还要检查备份恢复后的历史、构建依赖和访问权限。

[Git archive](https://git-scm.com/docs/git-archive) · [Git bundle](https://git-scm.com/docs/git-bundle) · [Git gc](https://git-scm.com/docs/git-gc)

#### 6.6.1 迁移托管平台

1. **盘点基线**：梳理默认分支、受保护分支、标签与 LFS 对象，明确迁移起点并保留旧仓库备份。
2. **同步引用并独立验证**：推送所需分支与标签后，在两端用 `git ls-remote --heads --tags <仓库地址>` 核对引用，再从新地址独立克隆验证检出与构建。
   - **注意**：`git push --mirror` 会按本地引用**覆盖或删除远程引用**，仅适用于明确接受镜像覆盖的目标仓库。
3. **补建平台协作配置**：单独迁移或重建 PR/MR、议题、发布附件、权限、分支规则、CI 凭证和 Webhook；若子模块地址变动，同步更新 `.gitmodules` 并验证子仓库可访问。
4. **切换与留存**：验收通过后切换协作者与流水线远程地址，按项目安排保留旧仓库用于回查。[Git push](https://git-scm.com/docs/git-push) · [Git ls-remote](https://git-scm.com/docs/git-ls-remote)
