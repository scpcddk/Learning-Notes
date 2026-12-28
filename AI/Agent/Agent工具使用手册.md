# Agent 工具使用手册

> 回答“Agent 工具如何安装、配置、启动、日常操作、管理会话、控制权限、排查问题”。任务设计见 [Agent工作流指南](./Agent实践案例/Agent工作流指南.md)，真实案例见 [Agent实践记录](./Agent实践案例/Agent实践记录.md)，工作原理见 [Agent原理与开发](./Agent原理与开发.md)。
>
> **更新时间**：2026-12-28。主要环境为 Windows + Windows Terminal + PowerShell，WSL2 按需使用。
>
> **内容范围**：工具用途、操作命令、参数说明、配置方法和故障排查。示例路径按实际项目替换，命令随版本变化，优先查看 `<工具> --help` 和交互菜单。

---

## 目录

1. [环境与工具定位](#1-环境与工具定位)
2. [终端和工作目录](#2-终端和工作目录)
3. [安全基线与 Git 检查](#3-安全基线与-git-检查)
4. [Codex CLI：安装到实际使用](#4-codex-cli安装到实际使用)
5. [Pi Coding Agent：安装、使用、扩展](#5-pi-coding-agent安装使用扩展)
6. [DSH：Web UI、配置、插件](#6-dshweb-ui配置插件)
7. [OpenCode：操作速查](#7-opencode操作速查)
8. [典型任务如何选择工具与操作](#8-典型任务如何选择工具与操作)
9. [通用故障排查](#9-通用故障排查)
10. [版本与配置维护](#10-版本与配置维护)
11. [官方资料入口](#11-官方资料入口)

---

## 1. 环境与工具定位

### 1.1 Agent 的定位

| 工具 | 适合做什么 | 常用入口 |
| --- | --- | --- |
| **Codex 桌面版** | 日常项目开发、代码修改与审查 | 桌面应用中的项目与对话 |
| **ChatGPT 桌面版 · Skydive** | 在屏幕上标注操作位置，经授权后可点击、输入和切换应用 | ChatGPT 桌面应用中的 Skydive 图标，示例见[第 8 节](#8-典型任务如何选择工具与操作) |
| **Codex CLI** | 在终端中读代码、执行命令、测试、代码审查 | 项目目录中执行 `codex` |
| **Pi Coding Agent** | 轻量 Agent、模型选择、扩展和执行循环 | 项目目录中执行 `pi` |
| **DeepSeek Harness（DSH）** | 插件化 Agent、Web UI、不同运行配置 | `dsh web`（全局安装后） |
| **OpenCode** | 多模型 Agent 与终端开发 | 项目目录中执行 `opencode` |

### 1.2 环境检查

只读检查：

```powershell
$PSVersionTable.PSVersion
node -v
npm -v
where.exe node
npm config get prefix
npm list -g --depth=0
codex --version
codex login status
```

> [!note] `(base)` 不代表 Node 来自 Conda
> 它只表示 Conda 的 `base` 环境已激活；Node 的实际路径通过 `where.exe node` 检查。

> [!warning] 检查结果先脱敏
> 不要将登录令牌、API Key、私钥、`auth.json`、`.env` 或账号敏感信息复制到公开笔记。

---

## 2. 终端和工作目录

### 2.1 四个概念不要混淆

- **Windows Terminal**：终端窗口，提供标签页、分屏，可打开不同 Shell。
- **PowerShell**：执行 `cd`、`node`、`git`、`codex` 等命令的 Shell；PowerShell 7 和 Windows PowerShell 5.1 是不同版本。
- **WSL2 Ubuntu**：Linux 系统环境；其 Node、npm、Agent 安装与 Windows 侧可相互独立。
- **Codex / Pi / DSH CLI**：在 Shell 中调用的程序；它们不是另一种终端软件。

一种常见组合是：**Windows Terminal → PowerShell → Agent CLI**。项目若位于 WSL 的 Linux 文件系统，可在 WSL 中安装对应工具。Windows 盘在 WSL 中通常通过 `/mnt/c`、`/mnt/d` 访问，但跨文件系统访问大型项目可能较慢。

### 2.2 进入工作目录，再启动 Agent

```powershell
# 检查当前目录
Get-Location

# 示例：进入项目目录（替换为实际路径）
cd 'D:\LearningNotes'

# 查看当前目录中的项目文件
Get-ChildItem
```

> [!important] 工作目录与权限边界
> 工作目录决定 Agent 从哪里开始查找项目与上下文；实际读写范围由工具权限、沙箱和操作系统限制。Git 用于追踪变更。

### 2.3 Windows 与 WSL 的常用路径示意

```text
Windows: D:\LearningNotes
WSL:     /mnt/d/LearningNotes
Linux 原生 WSL 项目（示例）: ~/projects/learning-notes
```

Windows 装好的 `codex` 不等于 WSL 里也装好了。需要时分别执行 `where.exe codex`（PowerShell）和 `command -v codex`（WSL）。

默认挂载下，从 WSL 编辑 `/mnt/d/LearningNotes` 会直接修改 Windows 的 `D:\LearningNotes`。以 Linux 工具运行、且涉及大量文件读写的项目，通常放在 WSL 的 `~/projects/` 能获得更好的 I/O 性能。[Microsoft Learn：跨文件系统工作](https://learn.microsoft.com/en-us/windows/wsl/filesystems)

### 2.4 在 PowerShell 中使用熟悉的命令

Windows 上的 PowerShell 提供 `cd`、`pwd`、`ls`、`cat`、`cp`、`mv`、`rm` 等兼容别名，分别对应 `Set-Location`、`Get-Location`、`Get-ChildItem`、`Get-Content`、`Copy-Item`、`Move-Item`、`Remove-Item`。创建目录可用 `mkdir` 或 `New-Item -ItemType Directory`。这些入口使用 PowerShell 参数，例如列出隐藏项可用 `Get-ChildItem -Force`。[Microsoft Learn：PowerShell 别名](https://learn.microsoft.com/en-us/powershell/scripting/learn/shell/using-aliases)

已安装 WSL 时，可在 PowerShell 用 `wsl` 进入默认发行版，或用 `wsl <命令>` 直接调用 Linux 程序。直接调用时，Linux 程序通常从 PowerShell 当前目录对应的挂载位置启动，显式传入的文件路径使用 WSL 路径格式。[Microsoft Learn：从 Windows 调用 Linux 工具](https://learn.microsoft.com/en-us/windows/wsl/filesystems#run-linux-tools-from-a-windows-command-line)

> [!Example]
>
> ```powershell
> Set-Location 'D:\LearningNotes'
> wsl ls -la
> wsl touch test.txt
> ```

如果只想在 PowerShell 里使用 `touch`，可选模块 `TouchCmd`。安装到当前用户后可在会话中导入。它在文件缺失时创建空文件，文件存在时更新最后写入时间。[TouchCmd 作者说明](https://github.com/ebdonato/touch-powershell#installation) · [PowerShell Gallery 1.0.1](https://www.powershellgallery.com/packages/TouchCmd/1.0.1)

```powershell
Install-Module -Name TouchCmd -Scope CurrentUser
Import-Module TouchCmd
touch test.txt
```

Windows Terminal 的背景色由所选配置文件的外观设置决定。可在「设置 → 对应的 Ubuntu 配置文件 → 外观」选择配色。排查 npm 安装时，结合报错、退出状态和实际命令路径判断，`npm notice` 中的版本提示只表示有可用更新。[Microsoft Learn：Windows Terminal 外观设置](https://learn.microsoft.com/en-us/windows/terminal/customize-settings/profile-appearance)

### 2.5 在 WSL2 中配置 Linux 版 Node.js 和 Agent

WSL 默认会把 Windows 的路径追加到 Linux 的 `PATH`。在 Ubuntu 的 Bash 中输入 `npm` 或 `codex` 时，可能找到 `/mnt/c/...` 或 `/mnt/d/...` 下的 Windows 安装。先检查当前命令解析结果和 npm 的全局前缀。[Microsoft Learn：WSL 互操作设置](https://learn.microsoft.com/en-us/windows/wsl/wsl-config#interop-settings)

```bash
type -a node npm codex
npm config get prefix
```

如果 `node` 找不到、`npm` 和 `codex` 指向 Windows 安装目录，且前缀为 Windows 路径，可用 nvm 在 Ubuntu 用户目录配置 Linux 版 Node.js。已有 Windows CLI 可继续从 PowerShell 使用。下面以 Node.js 24 系列为例，安装 nvm 后加载 Bash 配置，核对 `node`、`npm` 及全局前缀是否位于 Linux 用户目录。[nvm 安装与加载](https://github.com/nvm-sh/nvm#installing-and-updating) · [nvm 用法](https://github.com/nvm-sh/nvm#usage)

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.41.0/install.sh | bash
source ~/.bashrc
command -v nvm
nvm install 24
nvm alias default 24
node -v
npm -v
type -a node npm
npm config get prefix
```

`nvm` 是由 Shell 加载的函数，`command -v nvm` 输出 `nvm` 即可确认当前 Bash 已加载。默认配置下，Node.js 和 npm 的路径形如 `~/.nvm/versions/node/v24.x.x/bin/` 下的 `node` 和 `npm`，全局前缀对应该版本目录。

确认使用 Linux npm 后，可在 Bash 中按需要分别安装。Pi 的 npm 方式要求 Node.js `22.19` 或更新版本。DSH 安装前核对目标版本的 `engines`，当前官方 CLI 包定义要求 `>=24.9.0`。Codex 也提供独立的 Linux 安装器。[OpenAI Codex WSL 文档](https://learn.chatgpt.com/docs/windows/wsl#use-codex-cli-with-wsl) · [Pi Quickstart](https://pi.dev/docs/latest/quickstart) · [DSH CLI 包定义](https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/apps/cli/package.json)

```bash
npm install -g @openai/codex
npm install -g --ignore-scripts @earendil-works/pi-coding-agent
npm install -g @deepseek-ai/dsh
```

以 Codex 为例，安装后清除 Bash 的命令路径缓存，再核对实际入口、启动版本和登录状态。`type -a` 列出 Bash 能找到的候选，Linux 入口优先且 `codex --version` 成功时，即可确认当前 Shell 能启动 Linux 版。登录状态单独检查，未登录时再运行 `codex login`。[Codex CLI 登录命令参考](https://learn.chatgpt.com/docs/developer-commands?surface=cli#codex-login)

```bash
hash -r
type -a codex
codex --version
codex login status
```

实际排查与安装结果见[实践记录·WSL2 Agent 安装与验证](./Agent实践案例/Agent实践记录.md#wsl2-agent-安装与验证)。

---

## 3. 安全基线与 Git 检查

**这一节是本目录安全基线的统一维护位置**。其他笔记可直接链接到 `./Agent工具使用手册.md#3-安全基线与-git-检查`，无需全文重复。

1. **最小权限**：代码阅读优先只读；修改任务允许工作区写入；高风险操作单独确认。
2. **区分路径与权限**：工作目录只是任务上下文，不能替代沙箱。自然语言说“不要修改”也不能替代系统限制。
3. **保护凭据**：不用真实密码、生产 API Key、数据库生产数据练习；警惕仓库里的恶意提示词、脚本和扩展。
4. **追踪变更**：任务前后都执行 `git status`，验收时检查工作区和暂存区的差异及测试结果。保留已有的未提交修改。
5. **控制高风险动作**：删除、批量覆盖、数据库迁移、生产部署、对外发消息、下载执行不明脚本应核对实际影响。
6. **审查实际产物**：Agent 声称“已完成”不代表测试通过、文件存在或修改符合要求。
7. **第三方扩展更加谨慎**：插件、Skill、MCP 服务可能带来新的文件、网络和执行权限；读懂来源和权限后再启用。

> [!warning] Python 依赖的安装也会改变执行环境
> 2026-11-17，PyPI 上的 Microsoft Agent Framework 包 `agent-framework` 出现恶意版本 `1.26.1` 和 `1.26.2`。两个版本通过 `.pth` 钩子在 Python 启动时执行代码，可窃取环境变量、凭据文件和 CI 密钥。公告将 `1.26.0` 列为当时最后一个干净版本。若曾安装受影响版本，应隔离环境并轮换其可访问的凭据，包括 CI 密钥。重要项目使用锁定文件，并在升级前检查来源及依赖变更。[GitHub 安全公告 GHSA-764m-3ppc-5m73](https://github.com/advisories/GHSA-764m-3ppc-5m73)

**常用 Git 检查：**

```powershell
git status
git diff
git diff --cached
git diff --check
git diff --cached --check
git log -5 --oneline
```

`git diff` 查看已跟踪文件的未暂存差异，`git diff --cached` 查看已暂存的差异。用 `git status --short --untracked-files=all` 列出未跟踪的新文件，再单独查看其内容。[Git diff 文档](https://git-scm.com/docs/git-diff)

如果不是 Git 仓库，`git status` 会报 `not a git repository`；这表示当前目录不属于 Git 仓库，不代表 Codex 修改代码失败。临时练习可对比修改前后代码与实际运行结果；正式项目建议使用 Git。对于真实仓库，先保存自己的改动，不要直接运行 `git reset --hard` 或 `git clean -fd` 试图“清理环境”。

> [!warning] Pi 默认不逐次审批工具调用
> 在宿主系统上运行时，其执行能力受启动用户的权限约束。初次使用选择无真实凭据的隔离测试目录，必要时使用容器、虚拟机或低权限用户。参见 [Pi Security](https://pi.dev/docs/latest/security)。

---

## 4. Codex CLI：安装到实际使用

### 4.1 安装、更新与卸载

```powershell
npm install -g @openai/codex
codex --version
```

**更新命令**：

```powershell
npm install -g @openai/codex@latest
codex --version
```

如果不再使用 npm 版本，可通过 `npm uninstall -g @openai/codex` 卸载 npm 包；这不保证自动清理认证与会话文件。版本更新前可查看 [Codex 官方仓库](https://github.com/openai/codex) 和 `codex --help`。

### 4.2 登录和身份验证

```powershell
codex login status
# 通过 ChatGPT 登录时的输出示例：Logged in using ChatGPT
```

登录或切换账号时，根据当前版本提示使用：

```powershell
codex login
```

通过 ChatGPT 账号登录并不等于使用 API Key；两者认证及计费规则可能不同。认证文件属于敏感信息，**不要上传、截图公开或写入仓库**。

### 4.3 启动：最常使用的四种方式

以下命令应在 **PowerShell** 中运行，不是在 Codex 输入框里运行。

```powershell
# ① 最常用：进入项目目录后启动（使用当前默认权限配置）
cd "$HOME\codex-test"
codex

# ② 只读代码分析
codex --sandbox read-only

# ③ 开发与修改：允许在受控工作区内写入
codex --sandbox workspace-write

# ④ 查看当前版本所支持的所有参数
codex --help
```

**三种启动方式的区别：**

| 命令 | 沙盒设置 | 适用场景 |
| --- | --- | --- |
| `codex` | 使用当前默认配置；能否修改文件取决于实际权限 | 已了解默认权限后的日常使用 |
| `codex --sandbox read-only` | 本次启动明确指定只读 | 阅读、分析代码 |
| `codex --sandbox workspace-write` | 本次启动明确指定工作区可写 | 修改代码或文档 |

> [!important] Sandbox 与 Approval 分别控制什么？
> - **沙盒（Sandbox）**：限制工具能访问、修改哪些资源。
> - **审批（Approval）**：决定哪些操作需要先获得批准。
>
> `workspace-write` 允许工作区及其他获授权目录内的受控写入，**不会自动关闭审批，也不代表所有命令都能执行**。提示词中的“只修改某个文件”是任务约束，不能替代系统级权限限制。

> [!tip] 启动后先检查权限
> 用 `/status` 查看实际权限，**不要假设直接 `codex` 默认只读**。不要为了省事使用 `--dangerously-bypass-approvals-and-sandbox`。

依据：[官方命令参考](https://learn.chatgpt.com/docs/developer-commands?surface=cli)（2026-11-04 核对）；具体支持的参数以安装版本的 `codex --help` 为准。

### 4.4 交互界面的基础使用

Codex CLI 启动后，底部输入框可直接输入自然语言任务，例如：

```text
分析当前目录中的项目结构，列出主要模块与入口文件。
只分析，不修改文件；遇到无法确认的地方请标明。
```

Codex 会根据任务读取文件、选择工具、返回分析结果。**是否运行 Shell、能否写文件、是否需要审批，受会话当前权限控制**。

在 Codex 交互界面内输入的命令：

| 命令 | 用途 | 使用说明 |
| --- | --- | --- |
| `/status` | 查看会话信息 | 重点检查工作目录、模型、沙盒与审批配置；字段以当前版本为准 |
| `/permissions` | 调整权限方案 | 选择只读、可编辑等适合当前任务的模式；以界面选项为准 |
| `/model` | 选择模型和推理强度 | 按当前订阅及工具提供的列表选择 |
| `/review` | 代码审查 | 查看是否有行为变化、遗漏测试等 |
| `/diff` | 在界面中查看 Git 差异 | 有文件变更时使用 |
| `/init` | 创建 `AGENTS.md` 项目指令文件 | 先理解内容，不建议在陌生仓库里盲目初始化 |
| `/exit` | 退出当前会话 | 也可按界面提示退出 |

每次启动或切换会话后，用 `/status` 重新核对工作目录和权限，不沿用上一次会话的判断。

**并排审查（0.174.0）**：侧栏可用时，`/diff` 在对话旁打开 Git 差异，否则进入全屏差异视图。打开代码引用会高亮完整引用行段，`/status` 可查看当前会话实际生效的权限。[Codex CLI 0.174.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.174.0)

**全工作树差异（0.175.0–0.177.3）**：`/diff` 覆盖已暂存、未暂存和未跟踪文件；从项目子目录（如 `src`）启动也能看到仓库根目录的配置改动和新增测试。主会话与侧栏切换时会保留正在输出的内容和编辑状态。可在 `tests/` 等子目录打开 `/diff`，核对能否看到根目录改动来验证该行为。[0.175.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.175.0) · [0.177.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.177.0) · [0.177.3 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.177.3)

小技巧：在交互界面输入 `/` 查看当前可用命令；使用 `@` 查找并引用工作区文件；部分版本允许使用 `!` 前缀执行本地命令，命令仍受当前审批与沙箱限制。详细快捷键以 `?` 或官方界面帮助为准。

**TUI Workspace（0.171.0）** 从该版本起默认启用。可搜索和预览文档、预览图片，并在侧栏打开子 Agent 的对话记录。非 Vim 输入模式支持自定义撤销和重做快捷键。该版也修复了切换工作目录时丢失权限配置、迟到的完成事件取消新一轮审批的问题，并加强了 Linux 下对 x32 系统调用的 seccomp 限制。[Codex CLI 0.171.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.171.0)

**默认模型（0.177.3）**：内置模型目录的默认模型改为 GPT-6.3 Astra。复跑自己的工具对比评测时，记录实际使用的模型与推理档位，避免版本升级悄悄改变对比基准。[Codex CLI 0.177.3 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.177.3)

**核对命令与沙箱外重试**　[Codex CLI 0.179.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.179.0)

- **查执行范围**。在终端会话记录中展开成组的命令。以 Maven 测试为例，先看命令中的模块和 `-Dtest` 选择器，再对照测试报告中的类名、执行数和跳过数，确认目标用例确实运行。
- **查权限变化**。同一条命令从沙箱内改到沙箱外重试时，需要单独审批。先核对失败原因、工作目录和读写范围。若失败来自测试断言，扩大权限无法解决问题。

**默认自动审批审查（0.180.0）**：满足条件的 `workspace-write` 会话（如使用 OpenAI 端点、审批策略为 `on-request` 或 `granular` 且未显式指定审查方）默认改由自动审批审查处理。若仍希望逐条由本人确认，可在 `~/.codex/config.toml` 中显式设置 `approvals_reviewer = "user"`；升级后先用 `/status` 核对当前审批策略。[Codex CLI 0.180.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.180.0)

### 4.5 三种常见任务怎么操作

**A. 只读分析**

1. 先进入一个**存在真实源文件**且不含凭据的目录（空目录只能验证启动，无法有效分析代码）。
2. 执行 `codex --sandbox read-only`。
3. 在 Codex 输入框提交：

```text
阅读当前项目，识别入口、主要模块和关键调用关系。
请为每项结论标注文件路径；不修改文件，不安装依赖。
```

4. 对照源文件核验；如为 Git 仓库，退出后执行 `git status`，确认没有异常改动。

**B. 在受控范围内修改代码【示例】**

```powershell
cd 'D:\LearningNotes' # 仅当该路径确实存在
git status
codex --sandbox workspace-write
```

在交互框说明：任务目标、允许修改范围、验证方式。比如“只修改指定 Markdown 文档中的错别字，保留原有章节，不修改构建脚本；完成后列出 diff”。有现存未提交修改时先自行保护它们。

**C. 审查代码变更【示例】**

在 Git 仓库中进入 Codex，使用 `/review` 或 `/diff`，也可以在 PowerShell 中使用 `git diff`。从 CLI 外部执行的审查命令示例（以当前版本 `codex review --help` 为准）：

```powershell
codex review --uncommitted
```

这类审查只提供建议，不能替代自己读 diff 和运行测试。

### 4.6 继续会话和非交互执行

#### 用 `codex resume` 恢复会话

`codex resume` 重新打开已保存的 CLI 会话，可以接着原来的对话历史继续讨论，无需手动保存整段聊天。默认按终端的当前工作目录查找会话。[Codex CLI 命令参考](https://learn.chatgpt.com/docs/developer-commands?surface=cli#codex-resume)

| 想做什么 | 在终端运行 |
| --- | --- |
| 直接继续当前目录最近的会话 | `codex resume --last` |
| 当前目录有多个会话，想从列表里选 | `codex resume` |
| 已知会话 ID 或名称，想直接打开 | `codex resume <会话 ID 或名称>` |
| 当前目录的列表找不到目标，想查看其他目录的会话 | `codex resume --all` |

例如，昨天在 `D:\学生选课系统` 讨论到选课接口的校验逻辑，今天重新打开 PowerShell，可以这样接着聊。

```powershell
Set-Location -LiteralPath 'D:\学生选课系统'
codex resume --last
```

恢复后直接输入「接着检查昨天讨论的选课接口校验」。如果从其他目录选中会话时出现工作目录提示，选择原会话的目录即可回到原项目。项目文件以所选目录里的实际状态为准。[Codex CLI 命令参考](https://learn.chatgpt.com/docs/developer-commands?surface=cli#codex-resume)

- **会话链接（0.172.0）**：在终端打开搜索结果或对话记录里的会话链接，可跳到已保存的会话或对应子 Agent。侧栏进不去时，可以从已有链接回看审查记录。[Codex CLI 0.172.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.172.0)
- **只读恢复（0.174.0）**：修复反复恢复只读会话时可能回退到可写默认配置的问题。恢复后用 `/status` 核对实际权限。[Codex CLI 0.174.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.174.0)

#### 让新会话接手项目

把长期协作约定写进 `AGENTS.md`，把项目进度、已确认的设计决定和验证结果记在仓库文档中，例如 `notes/开发记录.md`。从项目目录启动 Codex 时，它会读取适用的项目指令。可在 `AGENTS.md` 中注明开发记录的位置，方便新会话按任务查阅。这种交接方式无需开启 `memories`。[项目指令说明](https://learn.chatgpt.com/docs/agent-configuration/agents-md)

#### 用 `codex exec` 非交互执行

用 `codex exec` 可以非交互地执行单次任务。

```powershell
# 查看非交互执行帮助
codex exec --help

# 示例：只读地一次性询问项目结构
codex exec --sandbox read-only "概括当前项目目录和主要文件，不要修改任何文件。"
```

非交互模式适合脚本化检查，但**不要在不了解权限、网络和费用影响时直接用于无人值守写入任务**。接入脚本或 CI 前，先用只读命令确认行为和输出。

从 0.171.0 起，`codex exec --remote <ADDR>` 可在已运行的 App Server 上启动或恢复非交互会话。执行位置和权限以该服务器的环境及配置为准。[Codex CLI 0.171.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.171.0)

从 0.172.0 起，`codex exec resume` 默认沿用会话保存的沙箱权限、工作目录与工作区根目录。显式传入的设置可以覆盖保存值。[Codex CLI 0.172.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.172.0)

从 0.180.0 起，`codex exec` 与 `codex review` 新增 `--effort` 控制推理强度（优先于 `-c model_reasoning_effort=...`）；`codex exec` 另增 `--approvals-reviewer` 与 `--web-search`，便于在脚本中显式控制审批审查方与联网搜索行为。[Codex CLI 0.180.0 发布说明](https://github.com/openai/codex/releases/tag/rust-v0.180.0)

#### 会话分叉与子 Agent

以下命令按 **2026-11-05 官方文档**整理。不同版本支持的命令可能不同，在交互框输入 `/` 或在 PowerShell 查看 `codex fork --help`，核对安装版本。

| 输入位置 | 命令 | 用途 |
| --- | --- | --- |
| Codex 输入框 | `/fork` | 将当前对话复制成具有新 ID 的对话，保留原对话历史，尝试另一条路线 |
| PowerShell | `codex fork` | 打开选择器，从已保存的会话创建分叉 |
| PowerShell | `codex fork --last` | 从当前目录最近的会话创建分叉 |
| Codex 输入框 | `/side` | 发起临时侧边对话，继承当前对话背景，单独记录这次讨论 |
| Codex 输入框 | `/subagents` | 查看并切换子 Agent 线程；该命令本身不是创建子 Agent 的指令 |

任务委派示例：“使用两个子 Agent 并行只读分析，一个负责 Controller / Service，另一个负责 Mapper / SQL；等待结果后汇总，不修改文件。”子 Agent 侧重分工与结果汇总，会话分叉侧重另开路线。

分叉对话不会自动隔离项目文件；若界面提供工作目录或 worktree 选择，应核对实际目录。共用目录时，不同对话仍会看到彼此的文件改动。

**官方依据（2026-11-05）**：[OpenAI 官方命令参考](https://learn.chatgpt.com/docs/developer-commands?surface=cli) · [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)。

### 4.7 `AGENTS.md` 的使用

`AGENTS.md` 是帮助 Agent 理解项目约定的指令文件，可写项目结构、测试命令、编码规范和不得触碰的范围。

> [!important] 项目指令的作用边界
> `AGENTS.md` 提供行为约定，不能强制隔离文件系统，也不能写入密钥。

最小示例：

```markdown
# 项目约定

- 这是 Spring Boot + MyBatis 的学习项目。
- 修改前先阅读相关 Controller、Service 和 Mapper。
- 优先做最小改动；不要主动修改数据库真实数据。
- 代码变更后说明改动文件、验证命令及实际验证结果。
```

首次使用前阅读现有项目指令，避免把互相冲突的指令重复放入多个位置。

### 4.8 Codex 常见故障

| 现象 | 先做什么 | 说明 |
| --- | --- | --- |
| `codex` 找不到 | `codex --version`、`npm list -g --depth=0`、重开终端 | 可能是 PATH 或 npm 全局目录问题 |
| 已安装但未登录 | `codex login status`，必要时 `codex login` | 不要公开认证信息 |
| 意外在桌面目录启动 | `/exit` → `cd` 到目标目录 → 重新启动 | 启动后用 `/status` 核对工作目录 |
| 权限不符合预期 | 在交互中执行 `/status`、`/permissions` | 不要默认当前权限和上次一致 |
| 只读模式无法写入文件 | 这是预期保护；确认任务需求后另启可写会话 | 不要为此直接关闭全部沙箱 |
| 工具说成功但没改好 | 查看文件、`git diff`、执行测试 | 优先相信实际结果 |
| 使用额度不足 | 查看 `/status` 和账号用量页面 | 不要把一次性截图数字当长期规则 |

**WSL2 启动时提示找不到 `bubblewrap`**

Codex 在 WSL2 中使用 Linux 沙箱。它优先使用 `PATH` 上找到的 `bwrap`，缺失时回退到内置版本。内置版本依赖系统允许创建非特权用户命名空间。启动警告说明选择了回退路径，实际工具执行还需单独验证。OpenAI 建议在 Ubuntu 或 Debian 中通过系统包管理器安装 `bubblewrap`（`sudo apt install bubblewrap`）。若已安装仍出现用户命名空间相关错误，按官方文档核对对应发行版的 AppArmor 配置。[OpenAI 沙箱文档（2026-11-13 核对）](https://learn.chatgpt.com/docs/sandboxing#prerequisites)

**官方来源（2026-11-04）**：[Codex GitHub](https://github.com/openai/codex) · [Codex CLI](https://learn.chatgpt.com/docs/codex/cli) · [开发命令与参数参考](https://learn.chatgpt.com/docs/developer-commands?surface=cli)。

---

## 5. Pi Coding Agent：安装、使用、扩展

### 5.1 安装与版本要求

按 2026-11-04 核对的官方要求，Pi 的 npm 安装需要 Node.js **22.19 或更新版本**。应在运行 Pi 的同一环境中检查 `node -v`；Windows 与 WSL 中的 Node 安装可能不同。

```powershell
npm install -g --ignore-scripts @earendil-works/pi-coding-agent
pi --version
pi --help
```

使用 npm 安装时，更新/卸载可参考：

```powershell
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@latest
npm uninstall -g @earendil-works/pi-coding-agent
```

官方另提供安装脚本，选择一种可信安装方式即可。不要在未经核对时复制陌生网站的 `curl | shell` 或 `irm | iex` 脚本。

### 5.2 启动、模型认证与首次任务

```powershell
# 独立测试目录：避免触达真实项目和凭据
New-Item -ItemType Directory -Force -Path "$HOME\pi-test"
cd "$HOME\pi-test"

# 启动 Pi
pi
```

进入 Pi 后：

1. 输入 `/login`，按屏幕提示选择受支持的模型提供商与认证方式。
2. 输入 `/model`，选择已授权且可用的模型。
3. 输入 `/settings`，查看基础偏好。
4. 先做文件阅读与分析，不从真实开发目录开始。

在新环境中可先做一次纯文本对话验证模型连接，收到预期回复后再验证文件工具。Windows 与 WSL2 各自核对 Pi 的模型与认证状态。[Pi Quickstart](https://pi.dev/docs/latest/quickstart#3-choose-a-model)

**Pi 1.6.0** 在 `openai`、`azure`、`openai-codex` 三个提供商中新增 GPT-6.2 Astra 和 Sol，并将 Sol 设为默认。该版本修复了提供商报 `Connection closed.` 时未触发自动重试的问题，也将 `undici` 更新到 8.12.4 以修复依赖安全问题。HTTP 429、5xx 和其他连接错误仍需按各自的重试规则判断。[Pi 1.6.0 发布说明](https://github.com/earendil-works/pi/releases/tag/v1.6.0)

**Pi 1.11.0** 支持在 `models.json` 中通过 `"type": "classifier"` 或 `"type": "image"` 声明决策/分类与图像模型（可用 `classifierModelOverrides` / `imageModelOverrides` 覆盖内置默认），并新增 Claude 5.6 与 Gemini Helium；状态栏对 Radius 显示 `(sub)` / `(payg)` 计费状态，切至按量计费时会给出预警。[Pi 1.11.0 发布说明](https://pi.dev/changelog/releases/1.11.0)

Pi 1.5.2 找不到可用的 `fd` 或 `rg`（ripgrep）时，会在支持的平台上尝试自动下载，默认放在 `~/.pi/agent/bin/`。遇到 `not found` 后先看是否接着显示安装路径，再用实际的文件搜索任务检查工具能否运行。[Pi 1.5.2 工具管理源码](https://raw.githubusercontent.com/earendil-works/pi/v1.5.2/packages/coding-agent/src/utils/tools-manager.ts) · [路径定义](https://raw.githubusercontent.com/earendil-works/pi/v1.5.2/packages/coding-agent/src/config.ts)

**只读任务示例（自然语言要求不能代替系统权限）**：

```text
请说明当前目录包含哪些文件，以及你需要调用哪些工具才能完成分析。
不要执行写入或删除操作。
```

> [!important] “不要写入”只是任务要求
> Pi 默认不逐次审批工具调用。严格只读需要由操作系统、容器或虚拟机限制写权限；测试目录中不要放真实凭据。详见[安全基线](#3-安全基线与-git-检查)。

### 5.3 Pi 交互命令与实际用途

| 命令 | 功能 | 适用场景 |
| --- | --- | --- |
| `/login` / `/logout` | 配置/移除提供商登录 | 第一次接入模型或切换账号 |
| `/model` | 选模型 | 对比不同模型的表现 |
| `/thinking` | 调整推理级别 | 任务简单或复杂时切换 |
| `/settings` | 查看与修改常见设置 | 初次配置 |
| `/new` | 新建会话 | 新的独立任务 |
| `/resume` | 恢复其他保存的会话 | 继续旧任务 |
| `/session` | 查看当前会话 ID、用量等 | 核对会话信息 |
| `/name` | 为当前会话命名 | 便于之后查找 |
| `/compact` | 压缩当前上下文 | 长会话变得冗长时 |
| `/tree` / `/fork` / `/clone` | 浏览会话树／从历史节点或当前位置创建新会话 | 比较不同解决路径；区别见 5.4 节 |
| `/reload` | 重载扩展等资源 | 安装/修改扩展后 |
| `/copy` / `/export` | 复制回答/导出会话 | 保存经检查的资料 |
| `/mcp` | 管理 MCP 连接 | 连接外部工具和服务 |
| `/quit` | 退出 Pi | 结束会话 |

在 Pi 输入框输入 `/` 可以查看当前安装版本实际提供的命令。插件可能增添命令，因此**不能把表格当作每个安装版本的完整清单**。

### 5.4 操作文件、终端命令与会话

- `@文件名`：在输入框搜索并附加文件路径，使任务范围更明确。
- `!git status`：在 Pi 内执行终端命令，并将输出加入模型上下文。
- `!!`：用于执行命令但不把输出送回模型（详情以当前版本内置说明为准）。
- 任务进行中可按 `Escape` 停止，具体按键与 Windows Terminal 的冲突以文档为准。
- `/resume`：从已有会话中选择；退出后在相同目录用 `pi --continue` 继续最近会话。

**`find` 路径匹配（1.6.0）** 含 `/` 的模式相对于搜索目录匹配。例如 `src/*.ts` 匹配 `src/a.ts`，搜索任意深度的 `src` 目录用 `**/src/*.ts`。不含 `/` 的模式仍在任意深度按文件名匹配。[Pi 1.6.0 发布说明](https://github.com/earendil-works/pi/releases/tag/v1.6.0)

**`@` 补全与长会话渲染（1.11.0）**：输入框的 `@` 文件补全改为直接插入纯路径（不含前导 `@`），同时优化了长会话的流式渲染与滚动响应。[Pi 1.11.0 发布说明](https://pi.dev/changelog/releases/1.11.0)

> [!warning] `!` 会执行真实命令
> 从 Pi 内执行 `!` 会调用真实 Shell，运行权限取决于进程与隔离环境。

#### Pi 会话管理与分支操作

**终端恢复（1.7.0）**：终端通过 OSC 7577 恢复 Pi 时，会带回原启动命令的 `--tools`、`--no-extensions` 等选项。先在 Windows Terminal + WSL 核对终端是否支持。手动恢复时，显式带上原限制参数。[Pi 1.7.0 发布说明](https://github.com/earendil-works/pi/releases/tag/v1.7.0)

**查看会话信息：** 在 Pi 输入框执行 `/session`，可核对会话文件、ID、消息与工具调用统计、Token 用量及费用等信息，具体字段以版本为准。默认会话目录为 `~/.pi/agent/sessions/`，按工作目录组织 `.jsonl` 文件；Windows 下通常对应 `%USERPROFILE%\.pi\agent\sessions\`。`/session` 只查看信息，不会创建分支。

| 命令（Pi 输入框） | 作用与适用情况 |
| --- | --- |
| `/session` | 查看会话文件、ID、消息数量和用量；切换前后可用来核对会话 |
| `/tree` | 在同一会话文件中浏览和切换历史节点；让相关的不同路线保留在同一棵树中 |
| `/fork` | 从较早的用户消息创建新会话；适合把另一条路线独立保存 |
| `/clone` | 从当前位置复制活动分支到新会话；适合保留当前状态后另开路线，不等于复制整棵会话树 |
| `/resume` | 打开已保存会话的选择器，继续其中一个会话；本身不创建分支 |
| `/name [名称]` | 为当前会话命名，方便恢复时辨认 |
| `/compact [指令]` | 压缩当前上下文，可指定需保留的信息；本身不创建分支 |

**浏览会话树：** 输入 `/tree` 进入会话树界面，浏览用户消息、助手消息与工具记录。显示哪些节点可能受界面筛选条件影响。

| 按键 | 用途 |
| --- | --- |
| `↑` / `↓` | 选择上一个或下一个节点 |
| `PageUp` / `PageDown` | 列表翻页，具体按键以当前界面提示为准 |
| `Enter` | 确认节点，进入从该位置继续对话的流程 |
| `Shift+L` | 编辑选中节点的标签，便于辨认共同起点和各方案结论 |
| `Escape` | 取消当前选择或退出界面 |

快捷键可以自定义，版本间也可能不同，以当前界面提示为准。参见 [Pi 官方按键参考](https://pi.dev/docs/latest/keybindings)（2026-11-05 核对）。

节点标签可命名为“共同起点”“方案 A 结论”等；标签用于标识树中的节点，不会创建新会话或独立工作目录。多分支探索与方案决策方法见[会话分支工作流](./Agent方法指南/会话分支工作流.md)。

**分支操作步骤：**

1. 用 `/session` 核对当前会话信息；可先用 `/name` 给原会话命名。
2. 输入 `/tree`，选择希望返回的历史节点并按 `Enter`。
3. 若出现 `Summarize branch?` 提示，根据需要选择是否携带离开分支的摘要。
4. 选择历史用户消息时，文本会放回输入框，修改并提交后形成另一条路线；选择助手消息等其他节点时，从该节点之后继续输入新消息。
5. 再次输入 `/tree`，检查新旧路径是否同时保留，并辨认当前活动位置。返回旧分支时仍通过 `/tree` 选择节点。
6. 希望另一条路线成为独立会话时，用 `/fork`；希望从当前位置复制活动分支时，用 `/clone`。用 `/session` 核对会话 ID，并通过 `/resume` 找回原会话。

可用以下消息观察新分支的回复与树形记录：

```text
请只回复：这是 Pi 的新会话分支。
不要调用工具或修改文件。
```

**分支摘要选项：** 菜单名称以当前版本为准。

| 选项 | 作用 |
| --- | --- |
| `No summary` | 不生成离开分支的摘要，沿目标节点对应的历史路径继续 |
| `Summarize` | 总结离开的分支，将相关信息带入目标活动路径 |
| `Summarize with custom prompt` | 按自定义要求生成分支摘要，例如只保留已确认的结论和文件路径 |

若想从共同历史重新尝试，且不需要带入离开分支的工作，可选择 `No summary`；需要保留其中的有效发现时，可选择生成摘要。分支摘要与 `/compact` 的区别是：前者用于切换路线时携带信息，后者用于缩减当前上下文。参见 [Pi 官方摘要机制说明](https://pi.dev/docs/latest/compaction)（2026-11-05 核对）。

Pi 根据活动分支组织下一次模型请求，共享的早期历史会保留，其他分支在分叉点之后的全部消息不会自动一起发送。具体导航行为见 [Pi 会话与上下文官方说明](https://pi.dev/docs/latest/sessions)（2026-11-05 核对）。

**会话树操作只改变对话路径，不会撤销文件修改，也不会自动并行运行多个 Agent。** 在同一项目目录使用不同分支或会话时，磁盘文件状态仍然共享。概念区别见[原理笔记 6.1 节](./Agent原理与开发.md#61-子-agent会话分支与会话分叉)。

**命令依据（2026-11-05）**：[Pi 斜杠命令](https://pi.dev/docs/latest/slash-commands)。

### 5.5 非交互与自动化（选读）

```powershell
# 一次性文字任务（只作参考，需有模型凭据）
pi --print "解释当前仓库的大致用途，不修改文件"

# 继续本目录最近会话
pi --continue
```

正式用于脚本和 CI 前先用 `pi --help` 核对参数和输出形式。严禁直接把不可信内容作为可执行命令传入。

### 5.6 Pi 的扩展机制

| 机制 | 本质 | 建议何时使用 |
| --- | --- | --- |
| `AGENTS.md` | 项目约定与持续性指令 | 需要统一项目工作方式时 |
| Prompt Template | 可重复调用的提示词 | 常见的非执行性任务 |
| Skill | 任务特定指引与辅助资源 | 需要规范操作步骤时 |
| Extension | TypeScript 扩展，可提供工具、命令和事件处理 | 确有自定义能力需求时 |
| MCP | 对外部工具/服务的标准化连接 | 需要连接额外系统时 |

扩展可以读取上下文、注册工具、拦截工具调用；同样也可能访问你的文件和凭据。**不要运行不明来源的 Pi 扩展**。可通过 `pi -e ./my-extension.ts` 在隔离环境临时测试受信扩展；正式目录与自动加载规则见官方 Extensions 文档。

- **子任务用量（1.8.0）**：扩展可主动调用 `pi.appendUsage()` 上报子 Agent 的模型用量，计入状态栏费用和 `/session` 统计。现有扩展是否计入取决于实现。[Pi 1.8.0 发布说明](https://github.com/earendil-works/pi/releases/tag/v1.8.0)
- **Windows MCP 配置（1.8.0）**：如果旧配置把启动命令和参数写在同一个 `command` 字符串里，把可执行文件留在 `command`，参数拆到 `args` 数组。[Pi 1.8.0 发布说明](https://github.com/earendil-works/pi/releases/tag/v1.8.0)
- **Codemode 按需查工具（1.9.0–1.10.0）**：Codemode 脚本可用 `api()` 查询工具签名；MCP 仍在连接时脚本可以先运行，调用或查找该服务的工具时才等待。慢启动的 MCP 不会拖住只读本地代码的任务；收益主要出现在启用 Codemode 且有慢启动服务的场景。[Pi 更新日志](https://pi.dev/changelog)

**官方来源（2026-11-04）**：[Quickstart](https://pi.dev/docs/latest/quickstart) · [终端操作](https://pi.dev/docs/latest/usage) · [命令行参考](https://pi.dev/docs/latest/cli) · [斜杠命令](https://pi.dev/docs/latest/slash-commands) · [安全](https://pi.dev/docs/latest/security) · [扩展](https://pi.dev/docs/latest/extensions)。

### 5.7 Pi Skills：创建、加载与管理

> [!note] Skill 的作用与按需加载
> Skill 是可复用的任务操作说明，通常由 `SKILL.md` 定义。Pi 启动时将可用 Skill 的名称、描述与路径提供给模型，需要使用时再加载完整说明；详细流程不必在每次任务中重复输入。

#### 项目级与用户级目录

| 范围 | 默认位置 | 用途 |
| --- | --- | --- |
| 项目级 | `<项目目录>/.pi/skills/<技能名>/SKILL.md` | 随对应项目组织任务指导 |
| 用户级 | `~/.pi/agent/skills/<技能名>/SKILL.md` | 在不同项目中复用；用户目录可由配置调整 |

Pi 支持这些目录及配置中的其他发现位置。创建前先核对会话实际工作目录，避免将项目级 Skill 写进另一个项目。目录规则见 [Pi 官方配置说明](https://pi.dev/docs/latest/configuration)。

#### 创建项目级 Skill

以只读 Python 代码审查为例，在目标项目中创建以下结构：

```text
.pi/
└── skills/
    └── python-review/
        └── SKILL.md
```

`SKILL.md` 示例：

```markdown
---
name: python-review
description: Review Python source code for correctness, readability, and common mistakes. Use when the user asks for a read-only Python code review.
---

# Python Review

1. 先读取用户指定的 Python 文件。
2. 检查变量作用域、异常处理和基本代码逻辑。
3. 按“发现的问题、对应代码位置、改进建议”组织结果。
4. 仅提供分析与建议，不修改代码、不执行程序。
5. 没有足够证据时，明确说明不确定之处。
```

`name` 用于标识技能；`description` 说明用途和适用条件，帮助模型判断何时加载；Markdown 正文规定具体执行流程。创建后重新读取文件，检查路径、头部字段和正文是否正确。

#### 重新加载与显式调用

在 Pi 交互输入框中依次执行：

```text
/reload
/skill:python-review test1.py
```

`/reload` 重新加载 Skills、扩展等资源。`/skill:python-review` 显式加载指定技能，其后的 `test1.py` 作为用户请求传给技能；也可以使用其他明确的文件路径。

可以直接用自然语言提出只读 Python 审查，由模型根据描述选择 Skill；自动选择可能遗漏，明确需要某个 Skill 时使用 `/skill:技能名`。命令与加载机制见 [Pi 官方 Skills 说明](https://pi.dev/docs/latest/skills)。

> [!tip] 通过真实任务检查执行效果
> 核对实际读取了哪个文件、输出是否包含问题与代码位置、是否区分事实与疑点，以及是否遵守不修改、不运行程序的要求。文件存在或出现技能名称提示，不能单独证明审查行为符合技能说明。

> [!important] Skill 指令与权限边界
> Skill 提供任务指导，不会自动增加底层工具权限；正文中的“只读”也不能代替系统级只读限制。需要严格控制写入或执行时，仍应配置相应权限与隔离环境。

**官方依据（2026-11-05）**：[Skills](https://pi.dev/docs/latest/skills) · [配置与目录](https://pi.dev/docs/latest/configuration) · [斜杠命令](https://pi.dev/docs/latest/slash-commands)。

### 5.8 Pi Extensions：自定义交互命令

> [!note] 从任务指导到程序扩展
> Skill 用 Markdown 提供任务流程；Extension 是可执行模块，可以注册交互命令、模型可调用的工具及运行时事件处理。具体职责见[原理笔记 2.1 节](./Agent原理与开发.md#21-extension扩展-agent-的程序能力)。

#### 创建项目级扩展

在目标项目中创建 `.pi/extensions/hello-agent.ts`：

```typescript
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

export default function (pi: ExtensionAPI) {
  pi.registerCommand("hello-agent", {
    description: "Display a greeting notification",
    handler: async (_args, ctx) => {
      ctx.ui.notify("Hello from Pi Extension!", "info");
    },
  });
}
```

文件导出扩展入口函数，Pi 加载时向它传入 API 对象。项目级 `.pi/extensions/` 用于发现该项目的扩展；用户级扩展默认位于 `~/.pi/agent/extensions/`，加载行为需符合对应版本的项目信任配置。

#### 核心 API 与调用过程

| 项目 | 作用 |
| --- | --- |
| `ExtensionAPI` | 描述 Pi 扩展 API 的 TypeScript 类型 |
| `pi.registerCommand("hello-agent", ...)` | 注册名为 `hello-agent` 的交互命令，注册名称不含 `/` |
| `description` | 描述命令用途 |
| `handler` | 用户执行命令时运行的处理函数 |
| `_args` | 接收命令参数；此示例未使用 |
| `ctx.ui.notify(..., "info")` | 在 Pi 界面显示一条信息级通知 |

```text
Pi 加载扩展 → 注册 hello-agent
用户输入 /hello-agent → 执行 handler → 显示通知
```

> [!important] 交互命令与模型工具调用
> `registerCommand()` 注册交互命令；`registerTool()` 注册供模型选择调用的工具。上面的处理函数只显示固定通知，不需要模型先选择工具，也不包含 Shell 或其他项目代码的执行。

#### 重新加载与检查

在 Pi 交互输入框中执行：

```text
/reload
/hello-agent
```

预期显示通知：`Hello from Pi Extension!`。检查时应同时确认扩展加载是否报错、命令是否被识别，以及通知内容是否符合处理函数。创建文件后可重新读取，核对保存路径和代码。

#### 自定义 `/my-status` 状态查询命令

命令处理函数也可以读取 Pi 提供的运行上下文，再通过通知展示。参考实现保存为 `.pi/extensions/my-status.ts`，保留已有的其他扩展文件：

```typescript
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

export default function (pi: ExtensionAPI) {
  pi.registerCommand("my-status", {
    description: "Show working directory, model, and session entry count",
    handler: async (_args, ctx) => {
      const model = ctx.model
        ? `${ctx.model.provider}/${ctx.model.id}`
        : "未选择模型";
      const entryCount = ctx.sessionManager.getEntries().length;

      ctx.ui.notify(
        [
          `当前工作目录：${ctx.cwd}`,
          `当前模型：${model}`,
          `会话记录数量：${entryCount}`,
        ].join("\n"),
        "info"
      );
    },
  });
}
```

| API | 用途 |
| --- | --- |
| `ctx.cwd` | 获取当前工作目录 |
| `ctx.model` | 获取当前模型；需处理未选择模型的情况 |
| `ctx.model.provider` / `ctx.model.id` | 取得提供商与模型 ID |
| `ctx.sessionManager.getEntries().length` | 统计当前会话的记录条目 |
| `ctx.ui.notify()` | 在交互界面显示结果 |

在 Pi 输入框执行 `/reload`，再执行 `/my-status`，核对目录、模型与记录数量。此处理函数直接读取状态并显示结果，不包含模型请求。

> [!important] 会话条目数量不等于对话轮次
> `getEntries()` 返回会话中的全部条目，可能包含消息、模型设置、摘要等记录，也不等于仅统计当前活动分支。`getBranch()` 用于取得当前分支。数量会随会话发展变化，不能把某次结果作为固定值。

这些字段由 Pi 的 API 提供。自定义命令只展示实际可读取的信息，不会因此获得其他 Agent 的全部状态或底层权限能力。参见 [Pi 官方 ExtensionContext 说明](https://pi.dev/docs/latest/extensions#extensioncontext)及[会话记录格式](https://pi.dev/docs/latest/session-format)。

> [!warning] 扩展的执行权限
> Extension 在 Pi 进程内运行，具有该进程的操作系统权限。只加载经过审查或来源可信的代码；示例中的简单通知不能代表所有扩展都只有界面操作能力。

**官方依据（2026-11-05）**：[Pi Extensions：目录、命令与 API](https://pi.dev/docs/latest/extensions)。命令名称与接口以所用版本为准。

### 5.9 Pi Extensions：注册模型可调用的工具

#### 定义工具与输入参数

在项目目录中创建 `.pi/extensions/greet-tool.ts`，保留现有扩展：

```typescript
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";

export default function (pi: ExtensionAPI) {
  pi.registerTool({
    name: "greet_user",
    label: "Greet User",
    description: "Return a greeting for a specified name",
    parameters: Type.Object({
      name: Type.String(),
    }),
    async execute(_toolCallId, params) {
      return {
        content: [
          { type: "text", text: `Hello, ${params.name}!` },
        ],
        details: {},
      };
    },
  });
}
```

`Type` 用于定义参数 Schema，`execute()` 接收参数并返回结果。此示例使用 Pi 提供的扩展 API 和 TypeBox 模块；结构与执行分工见[原理笔记 2.2 节](./Agent原理与开发.md#22-pi-extension注册模型可调用的自定义工具)。

#### 加载并验证工具调用

在 Pi 输入框执行 `/reload`，随后提交自然语言任务：

```text
请调用 greet_user 工具，参数 name 设置为 Alice。
根据工具的实际返回结果回复。
```

预期观察到模型发起 `greet_user` 调用、提供 `name="Alice"`，工具返回 `Hello, Alice!`，随后模型根据结果回复。这里通过自然语言请求工具调用，不是输入 `/greet_user` 执行交互命令。

> [!tip] 检查工具调用与回复之间的证据
> 同时核对工具名称、实际参数、工具返回和最终回复。仅看到模型输出问候语，不能证明工具执行过；需要看到对应的工具调用与结果记录。

**官方依据（2026-11-05）**：[Pi Extensions：自定义工具与参数定义](https://pi.dev/docs/latest/extensions)。具体接口和模块导入以安装版本为准。

---

## 6. DSH：Web UI、配置、插件

> [!note] DSH 版本兼容性
> DeepSeek Harness 处于开发者预览。升级前查看目标版本的变更说明，确认插件和配置的兼容性。[DSH 官方说明](https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/README.zh.md)

### 6.1 全局安装、启动与更新

#### 全局安装

在实际运行 DSH 的终端中检查 Node.js。npm 包 `@deepseek-ai/dsh` 提供 `dsh` 命令，Node.js 要求按目标版本核对。实践所用的 `0.2.2-rc.1` 要求 **24.9.0 或更高版本**。[0.2.2-rc.1 包定义](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.2-rc.1/apps/cli/package.json#L177-L179)

> [!warning] DSH 0.2.3 Alpha 的升级条件
> `0.2.3-alpha.2` 的 Node.js 要求为 `^24.22.3 || >=26.13.1`。按历史环境记录，Windows 的 `24.22.2` 低于要求，WSL2 的 `24.22.3` 满足版本门槛。升级前在目标终端重新执行 `node -v`。
>
> `0.2.3-alpha.1` 已移除 Python PTC 支持，依赖该功能的工作流需要迁移到 Node PTC。Alpha 功能和插件迁移应在独立环境验证。[Alpha 1 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1) · [Alpha 2 包定义](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.3-alpha.2/apps/cli/package.json#L189-L191) · [历史环境记录](./Agent实践案例/Agent实践记录.md#一环境准备与历史快照)

```powershell
node -v
npm install -g @deepseek-ai/dsh
dsh --version
npm list -g @deepseek-ai/dsh --depth=0
```

> [!note] 处理 `npm warn install-scripts`
> npm 可以在跳过未获准的依赖安装脚本后完成安装。先用 `dsh --version` 检查 CLI，再用 `dsh web` 检查启动，并在测试目录验证 Shell 执行和文件修改。若遇到原生模块加载或终端启动报错，再按实际报错定位依赖。
>
> npm 11.19.1 支持在全局安装时用 `--allow-scripts` 对本次调用放行指定包的生命周期脚本。DSH `0.2.2-rc.1` 的 pnpm 源码构建配置允许 `node-pty`、`koffi` 和本地 subprocess 包的构建或安装脚本，跳过 `@google/genai` 和 `protobufjs` 的脚本。WSL2 上的 npm 安装是否需要运行某个脚本，取决于目标平台、预构建包和实际报错。[npm 11.19.1 安装脚本文档](https://github.com/npm/cli/blob/v11.19.1/docs/lib/content/commands/npm-install-scripts.md) · [DSH 0.2.2-rc.1 构建配置](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.2-rc.1/pnpm-workspace.yaml#L28-L46)

> [!Example]
> 如果已确认需要重新安装并放行这三个包的脚本，可在 Ubuntu Bash 使用以下命令。列表按包名授权，执行前核对实际解析的依赖版本。
>
> ```bash
> npm install -g @deepseek-ai/dsh@0.2.2-rc.1 --allow-scripts=@deepseek-ai/dsh-subprocess-local,koffi,node-pty
> ```

#### 启动和停止 Web UI

进入已创建的工作目录，再启动 Web UI。

```powershell
Set-Location 'D:\demo\dsh-sandbox'
dsh web
```

默认地址为 `http://127.0.0.1:3080`，以终端实际输出为准；服务启动后会尝试自动打开默认浏览器，不希望自动打开时使用 `dsh web --no-open`。在启动终端中按 `Ctrl+C` 停止前台 Web 服务，下次使用时重新执行 `dsh web`。带令牌的启动链接应仅供本机使用。[DSH CLI 说明](https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/apps/cli/README.md) · [DSH Web UI 启动说明](https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/README.zh.md)

| 启动方式 | 包的来源 |
| --- | --- |
| `dsh web` | 运行通过 PATH 找到的全局 CLI，适合日常使用 |
| `npx @deepseek-ai/dsh web` | npm 按需解析包，可复用本地包或缓存，适合临时运行 |

关于临时安装和缓存，见 [npm exec 文档](https://docs.npmjs.com/cli/v11/commands/npm-exec/)。

#### 查看版本与手动更新

在安装 DSH 的环境中检查版本并按需更新。通用的 npm 全局包管理见[第 10.1 节](#101-更新与切换环境时的检查)。

```powershell
# 对照本机版本与发布标签
dsh --version
npm view @deepseek-ai/dsh@latest version
npm view @deepseek-ai/dsh dist-tags --json

# 决定更新后，指定 DSH 包并核对结果
npm update -g @deepseek-ai/dsh
dsh --version
```

`latest` 是发布者维护的标签，可以指向预发布版本。要明确安装该标签对应的版本，执行 `npm install -g @deepseek-ai/dsh@latest`。复现实验时，可用 `npm install -g '@deepseek-ai/dsh@<版本号>'` 指定已确认的版本。全局更新可能把较新的预发布版本换回标签指向的较低版本，更新前应先对照版本。[npm update 文档](https://docs.npmjs.com/cli/v11/commands/npm-update/#updating-globally-installed-packages) · [npm 发布标签文档](https://docs.npmjs.com/cli/v11/commands/npm-dist-tag/)

> [!warning] 升级到 `0.4.0-rc.1` 前先备份工作区存储与配置
> `0.4.0-rc.1` 启动时会将 `<DSH_HOME>/storages/workspace.json` 从 schema v2 **不可逆**升级到 v3（降级后旧版无法读取），并移除多处旧插件 API、加强插件 schema 校验。升级前先备份 `<DSH_HOME>/storages/` 与自定义配置，再在独立环境核对旧插件兼容性。[0.4.0-rc.1 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.4.0-rc.1)

### 6.2 DSH Web UI 第一次应该怎样用

按上一节启动服务后，参考官方指南配置模型和选择工作区。步骤 4～6 用于验证本地环境和核对任务结果。[DSH 官方 Web UI 指南](https://deepseek-harness.github.io/deepseek-harness/) · [中文指南原文](https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/docs/user/guide/index.zh.md)

1. 全局安装后运行 `dsh web`，查看终端输出的访问地址及报错。
2. 在 Web UI 中打开 **Settings → Models**，配置受支持的模型和提供商。使用 DeepSeek API Key 时，妥善保存密钥；保存后模型路由立即可用，不需要重启服务器。
3. 首次使用且界面尚未选中工作区时，点击 **Choose workspace**，添加并选择专门创建的测试工作区。选中工作区前，会话输入框不可用。
4. 先发送一条不调用工具的简单消息，确认模型能返回内容；界面能看到模型列表，不代表调用已通过认证。
5. 在会话输入框提交只读分析任务；观察 Agent 的文件读取、计划、工具调用、审批提示，工具执行过程可在「轨迹」标签查看（具体字段以当前版本为准）。
6. 任务结束后用系统文件检查与 Git 检查核对结果；别把“模型回答已完成”等同于任务成功。

**第一次建议任务（示例）**：

```text
概括工作区有哪些文件，列出你为完成分析实际使用过的工具。
不需要创建、修改、删除文件或联网下载程序。
```

**注意**：Web UI 的权限审批取决于启用的策略与操作类型；在所有情况下都不能把自然语言请求当成系统级强制隔离。

**DSH 预发布版本的工作流变化**

- `0.2.2-rc.4` 改善了异常模型响应处理，并修复桌面端 LiveShare 创建分享失败的问题。`0.2.2-rc.5` 将 DeepSeek 模型的搜索切换到服务端，其他模型默认使用 DeepSeek Search API。[rc.4 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.2-rc.4) · [rc.5 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.2-rc.5)
- `0.2.3-alpha.1` 新增实验性 Timeline，展示任务树、阻塞和进展。会话状态区显示工作目录、子 Agent 和插件等状态。代码审查页可查看与自己相关的 GitHub PR 及 diff，支持页内协作审查，也支持 GitLab MR 的审查和合并。[Alpha 1 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1)
- 同版的 worktree 支持自定义分支名、选择远程基分支，并在发送首条消息后创建。核对会话实际工作目录，再结合 Timeline 跟进任务，最后以 diff 和测试结果验收。MCP 支持 OAuth 与凭据自动刷新，可选用按需加载工具以减少上下文占用。[Alpha 1 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1)
- `0.2.3-alpha.3` 的重试记录可通过检查入口直接打开「轨迹」中的对应模型请求。排查项目内 `httpx` 请求时，查看项目客户端日志。[Alpha 3 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.3)
- `0.3.0-alpha.1` 让评审评论可定位到对应代码行，审查改动时可直接回到评论位置，减少手动搜索；该功能先出现在 Alpha 1，随后汇入 `0.3.0-rc.1`。[0.3.0 Alpha 1 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.3.0-alpha.1)
- `0.4.0-rc.1` 新增会话全文搜索（覆盖标题、消息、思考内容与工具调用）、按任务配置辅助模型（标题生成、翻译、Timeline、自动审查等）、多目录工作区，以及从 Antigravity 等来源导入 MCP；Windows 侧修复了多进程创建会话失败与 Python SDK 在非系统盘运行时定位内置模块的问题。涉及不可逆存储格式迁移与旧插件 API 移除，升级前注意见[第 6.1 节](#61-全局安装启动与更新)。[0.4.0-rc.1 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.4.0-rc.1)

### 6.3 DSH CLI / 运行配置（Profile）基础

DSH 的 `dsh` 启动器按 **Profile** 组合插件与配置。通过 `npx` 启动时，可将参数追加在包名后；全局安装并配置 PATH 后，可直接使用下表的 `dsh` 命令。

| 命令（已具备 `dsh` 可执行程序时） | 作用 | 适用场景 |
| --- | --- | --- |
| `dsh --help` | 查看启动器命令 | 学习 CLI、核对参数 |
| `dsh --version` | 查看版本 | 环境检查、版本核对 |
| `dsh web` | 启动 Web UI（等效于启动 web Profile） | 日常交互使用 |
| `dsh web --help` | 查看 Web UI 专属参数 | 排查启动参数 |
| `dsh web --no-open` | 启动服务器但不自动打开浏览器 | 服务器或远程环境 |
| `dsh web --port 8080` | 换用指定端口 | 默认端口被占用 |
| `dsh headless "任务"` | 执行一次任务后退出 | 终端任务、脚本自动化 |
| `dsh acp` | 通过标准输入和输出提供 Agent Client Protocol（ACP）接口 | 由兼容客户端提供交互界面 |
| `dsh sdk` / `dsh sdk-minimal` | 通过标准输入和输出提供 JSON-RPC 接口 | 程序化集成，两者加载的组件不同 |
| `dsh plugin --profile web ...` | 管理指定 Profile 的插件 | 插件管理；具体参数见官方帮助 |

在 `0.2.2-rc.1` 中，`tui` 是官方文档中配置额外界面插件时使用的自定义 Profile 名称。仅命名或创建 Profile 并不会生成终端交互界面。该版本随附的交互界面可通过 `dsh web` 使用。[DSH 0.2.2-rc.1 CLI 行为参考](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.2-rc.1/apps/cli/reference/README.md#profile-boot) · [TUI 配置示例来源](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.2-rc.1/apps/cli/reference/README.md#plugin-management)

**无需全局安装也可以查询 Web 帮助**。本地没有所需包时，`npx` 可能从 registry 下载并安装到 npm 缓存。[npm exec 文档](https://docs.npmjs.com/cli/v11/commands/npm-exec/)

```powershell
npx @deepseek-ai/dsh web --help
```

> [!warning] 首次体验保持本机访问
> 不要使用对外网卡监听参数或向其他设备暴露 Web UI。服务器部署还需考虑网络边界、认证、TLS、Host/Origin 信任和代理配置。

**Headless：一次性任务模式**

`dsh headless "<任务>"` 等价于启动 `headless` Profile：运行一个一次性会话，输出最终结果后退出；首次使用会从随附模板自动初始化。它不是 Codex、Pi 那样的持续聊天终端。

> [!Example]
> 在 Ubuntu Bash 中验证模型连接。先为当前 WSL2 环境配置可用的模型凭据，再进入独立测试目录运行一次纯文本任务。依据最终回复和退出状态判断本次模型调用结果，Shell 与文件操作另行测试。[DSH 0.2.2-rc.1 CLI 行为参考](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.2-rc.1/apps/cli/reference/README.md#app-arguments)
>
> ```bash
> mkdir -p ~/dsh-sandbox && cd ~/dsh-sandbox
> dsh headless '请只回复：DSH WSL2 连接成功。不要调用工具或修改文件。'
> ```

参数（本机 `dsh headless --help`，`0.2.2-rc.1`）：

| 参数 | 作用 |
| --- | --- |
| `--json` | 输出按行分隔的运行事件，而不是最终消息 |
| `--session-id <id>` | 恢复指定会话；未知 id 会报错 |
| `--permission-mode <preset>` | 选择已配置的权限预设，恢复会话时同样生效 |
| `--approval-policy <policy>` | 选择权限预设后的审批行为，可选 `ask` 或 `never` |
| `--add-dir <path>` | 在 `workspace-write` 下额外允许一个物理绝对目录，可重复 |
| `-` | 从标准输入读取任务 |

```powershell
dsh --profile headless "run the tests"
'run the tests' | dsh --profile headless
dsh --profile headless --json "run the tests"
dsh --profile headless --session-id <id> "继续"
```

- 需要多轮修改时用 `--session-id` 恢复会话，否则每次调用都是独立任务。
- `--approval-policy ask` 只设定审批行为；非交互模式没有可点击的审批界面，需要审批的操作可能无法完成（行为细节待实测）。
- `--add-dir` 会扩大可写范围，只在确有需要时使用；不要为绕过 `Win32 5` 而额外授权目录或切到完全权限。
- 提示词里的"不要修改文件"只是任务约束；只读或写入范围应由权限预设控制。
- Windows 沙箱的 `SetNamedSecurityInfoW failed (Win32 5)` 不会因改用 Headless 而消失。

依据：本机 `dsh headless --help`（`0.2.2-rc.1`）· [dsh README（0.2.2-rc.1）](https://cdn.jsdelivr.net/npm/@deepseek-ai/dsh@0.2.2-rc.1/README.zh.md)（2026-11-10 核对）。

**在笔记目录中使用 Headless（建议流程，未实测）**

1. `git status` 确认没有未提交改动；备份目标文件。
2. 任务里只指定一个文件，要求保留原有结构与内容，并说明改了哪些部分。
3. 执行 `dsh headless --permission-mode <preset> "<任务>"`；预设名称以本机配置为准（示例中为 `workspace-write`）。
4. 用 `git diff` 或 `code --diff 文件.bak 文件` 核对，只保留预期改动。
5. 不接受整篇重写；遇到权限错误时不提高权限，先记录报错。

> [!warning] 非交互模式不适合逐项审批
> Headless 没有可交互的审批界面；需要逐条确认写入时，用 Web UI 更合适。

**Headless 的适用边界**

| 需求 | 更适合的方式 |
| --- | --- |
| 持续对话、边讨论边改文件 | Codex CLI、Pi，或 DSH Web UI |
| 一次性任务、脚本自动化 | `dsh headless` |
| 查看工具调用与执行过程 | Web UI 的「轨迹」 |

Headless 的流程是"提交任务 → 执行 → 输出结果 → 退出"，中途调整通常要重新发起；维护需要反复核对 diff 的 Markdown 笔记时，交互式 CLI 或 Web UI 更顺手。

### 6.4 DSH 插件：先理解使用概念

- **Profile**：组合某一套运行功能及插件的配置。
- **插件**：可提供工具、服务、能力与 UI 部分；具体接口因版本变化应以官方文档为准。
- **插件管理**：通过 `dsh plugin --profile <name> ...` 将包操作应用于对应 Profile；`...` 不是实际可直接执行的命令。
- **开发插件**：为运行时提供自定义能力，具体接口见对应版本的开发文档。

**SSH 远端执行（0.2.3-alpha.4）**：实验性 Environment 插件可让文件、搜索和 Shell 工具通过 SSH 在远端按沙箱策略运行。可先在已配好 JDK 和构建工具的测试机上验证 Spring Boot 构建。[Alpha 4 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.4)

**插件的添加入口（0.2.2-rc.1 界面观察）**

「插件 → 添加插件」提供两种方式：

| 入口 | 用途 | 适用场景 |
| --- | --- | --- |
| 安装第三方插件 | 从 npm 包、Git 仓库或本地目录安装 | 使用已有功能 |
| 让 Agent 创建插件 | 进入插件创建模式，由 Agent 协助编写与配置 | 学习插件结构、开发自定义功能 |

三个概念需要分开（依据 [dsh README（0.2.2-rc.1）](https://cdn.jsdelivr.net/npm/@deepseek-ai/dsh@0.2.2-rc.1/README.zh.md) 与 [dsh-base 包说明](https://cdn.jsdelivr.net/npm/@deepseek-ai/dsh-base/README.zh.md)，后者未锁定版本）：

- **插件实现（Plugin）**：真正提供工具、服务或运行行为的代码。
- **Bundle（插件组合包）**：manifest 通过 `dsh.bundle.patch` 指向 patch 文件（如 `cordis.patch.yml`），由 profile 组合器按 `dsh.profile.bundles` 顺序叠加；包本身没有运行时 API，可来自 dsh 安装目录或 profile 的 `node_modules`（pnpm 安装的树外插件）。
- **Profile**：由多个 bundle 的 patch 层按顺序叠加，再应用用户覆盖配置得到的运行组合，例如 `web`。

组合顺序为：各 bundle 的 patch → profile 的 `cordis.patch.yml` → `$DSH_HOME/cordis.patch.yml` → `--patch` 覆盖层。

把插件依赖装进 `node_modules`，不等于它已经生效；只有被列入 `dsh.profile.bundles` 并参与组合后才会运行。

**安装后如何验证**

1. 确认插件出现在对应 Profile 的配置中，而不是只看到安装成功的提示。
2. 重新加载或重启，检查启动日志中是否有插件加载错误。
3. 实际触发插件提供的工具或界面，确认行为符合预期；未运行的验证不能算生效。

> [!warning] 第三方插件是可执行代码
> 安装前检查来源、依赖与所需权限；先在隔离测试目录或独立工作区试用，不要直接装进重要项目。日常安全规范见[第 3 节](#3-安全基线与-git-检查)。

**终端插件的资源限制（0.2.2-rc.1 界面观察）**

「插件 → 终端」中可见两个参数：

| 配置项 | 观察值 | 控制什么 |
| --- | --- | --- |
| 命令超时 | `120000` 毫秒（约 120 秒） | 单条终端命令的最长运行时间 |
| 单流输出上限 | `64000` 字节（约 62.5 KiB） | 单个输出流直接保留的内容大小；界面说明超出部分转存临时文件 |

需要区分：

- 命令超时 ≠ 整个 Agent 任务的超时，一次任务可能包含多条命令。
- 输出上限 ≠ 模型上下文长度，也不等于 Token 数量。
- 超出部分转存的临时文件，可能另有独立的大小限制（官方文档有说明，本次未核对原文）。
- 资源限制属于执行约束，不是权限控制，不能阻止工具访问工作区外的路径。

减少 Token 消耗应控制工具调用次数、文件读取范围与会话上下文，而不是只调小单条命令的输出上限。

建议观察的内容：Web UI 中一次任务从输入到工具调用、审批、结果返回的路径；一个 Profile 下启用的能力来自哪里；失败时在哪里查看日志。具体源码分析放入 [Agent原理与开发.md](./Agent原理与开发.md)。

### 6.5 DSH 典型故障

| 情况 | 优先检查 |
| --- | --- |
| 提示 Node 版本过低 | 在**启动 DSH 的同一个终端**运行 `node -v`；需 Node ≥ 24.9.0 |
| 全局安装后找不到 `dsh` | 用 `npm list -g @deepseek-ai/dsh --depth=0` 核对安装结果，用 `npm prefix -g` 核对 Windows 全局命令目录是否在 PATH 中 |
| `npx` 下载失败 | npm registry、网络代理、包名、认证/缓存日志 |
| 页面打不开 | 启动终端是否仍运行、实际监听 URL、端口是否被占用、浏览器错误 |
| 页面可开但不能聊天 | 是否选定 Workspace、Settings → Models 是否配置有效模型 |
| API Key 无效 / 调用失败 | 提供商选择、密钥有效性、余额/限流、请求错误；不要公开密钥 |
| 首次要求权限 | 查看操作内容与影响范围；对不确定的请求拒绝并缩小任务范围 |
| 插件或 Profile 不兼容 | 记录 `dsh` 版本、配置、错误日志，参考对应版本升级指南 |

**官方来源（2026-11-04）**：[DSH 中文 README](https://github.com/deepseek-ai/deepseek-harness/blob/master/README.zh.md) · [Web UI 使用说明](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/index.md) · [CLI 帮助](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/cli-help.md) · [Node 24 迁移](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/upgrade-guide/v0.2.1-rc.2/node-24/guide.md)。

---

## 7. OpenCode：操作速查

> [!note] OpenCode 版本差异
> OpenCode 1 / OpenCode 2 的文档、配置与命令有差异，安装前先选择明确版本并查看对应文档。

作为对比工具，主要观察多模型提供商配置、终端 UI、命令与权限策略。若选择 OpenCode 1，官方文档曾提供 npm 安装方式（**先确认仍使用该版本，再执行**）：

```powershell
npm install -g opencode-ai
opencode --version
opencode
```

进入应用后按照当前 TUI 的提示登录模型提供商并选择模型。部分官方版本支持 `/connect`、`/models` 等命令，但实际名称以所安装版本为准。第一次实验使用独立目录，不让多个 Agent 同时修改同一份真实项目。

**官方入口（2026-11-04）**：[OpenCode 文档](https://opencode.ai/docs/) · [命令行参考](https://opencode.ai/docs/cli/) · [提供商](https://opencode.ai/docs/providers/)。

---

## 8. 典型任务如何选择工具与操作

这里提供**操作入口速查**。任务委托模板、探索/执行/审批模式与验收规则见 [Agent工作流指南](./Agent实践案例/Agent工作流指南.md)，实践复盘见 [Agent实践记录](./Agent实践案例/Agent实践记录.md)。

| 需求 | 首选工具 | 建议操作 | 必要的确认 |
| --- | --- | --- | --- |
| 阅读陌生 Java 项目 | Codex CLI | 进入项目 → `codex --sandbox read-only` → 说明分析范围 | 核对源码路径与结论 |
| 理解 Spring / MyBatis 调用链 | Codex CLI | 提供入口类/方法，让工具梳理实际调用关系 | 查阅关键源码、验证事务边界 |
| 小范围修改 Markdown / Java | Codex CLI | Git 状态检查 → 工作区可写会话 → 提交明确范围 | `git diff` 与测试 |
| 审查未提交代码 | Codex CLI | `/review` 或 `codex review --uncommitted` | 独立检查问题是否真实 |
| 研究 Agent Loop | Pi | 隔离目录 → `/login` → `/model` → 观察每次工具调用 | 不在真实文件中随意试验 |
| 对比上下文管理 | Pi | `/session`、`/resume`、`/compact` | 对照实际上下文变化 |
| 研究插件式 Agent | DSH | `dsh web`（全局安装后）→ 选模型和工作区 | 检查 Profile 与权限 |
| 对比不同模型提供商 | OpenCode | 选择明确产品版本，再配置提供商 | 记录模型、任务与结果，避免混淆变量 |

**Windows 桌面排查示例**　[Skydive 已支持 Windows](https://openai.com/index/meet-skydive/)。如果只想知道从哪里查看容器状态，可明确限定操作范围。

> 请在 Docker Desktop 中标出目标容器的端口映射和日志入口。只做屏幕标注，点击和命令由我操作。

确认浏览器访问的是映射到宿主机的端口，再结合应用启动日志判断服务是否监听。需要核对 WSL 内的运行状态时，回到终端检查。

**按任务发起方式选择入口**

- **人工交互**适合反复讨论范围、查看差异和调整方案。按工作环境选择 IDE、桌面或 Web 客户端，也可在终端使用交互式 CLI。通过 SSH 且只有终端可用时，可优先核对所用工具是否提供交互式 TUI。
- **非交互式 CLI**适合由 Shell、Git 或 CI 触发的重复任务，例如批量汇总项目依赖、生成变更摘要，或在 Maven 测试失败后读取现成日志并给出诊断报告。接入时明确工作目录、输入、权限、退出状态和结果去向。Codex 的调用方式见[第 4.6 节](#46-继续会话和非交互执行)。[Codex 非交互模式](https://learn.chatgpt.com/docs/non-interactive-mode)
- **程序化接口**适合由应用管理任务、会话和结果。可以由脚本串联非交互命令，也可以根据产品支持的接口选用 SDK 或协议。例如，脚本可以把实现产生的 diff 交给另一个 Agent 只读审查，再将差异、测试结果和审查意见交给人验收。

> [!tip] 每次任务记住四个动作
> **进入正确目录 → 核对权限 → 检查 diff 和测试 → 记录可复用经验**。普通成功对话无需逐条存档。

---

## 9. 通用故障排查

### 9.1 一套通用诊断顺序

1. **明确环境**：Windows PowerShell、PowerShell 7 还是 WSL2？是否启用了 Conda？
2. **检查命令来源**：PowerShell 用 `Get-Command <命令> -All`，Ubuntu Bash 用 `type -a <命令>`。遇到 WSL 调用了 Windows 的 npm 或 Agent，见[第 2.5 节](#25-在-wsl2-中配置-linux-版-nodejs-和-agent)。
3. **检查版本和帮助**：`node -v`、`npm -v`、`codex --version`、`pi --version`、`<工具> --help`。
4. **核对工作目录**：`Get-Location`、项目根目录是否正确。
5. **核对认证与模型**：登录状态、模型提供商、API Key 是否有效（不要打印密钥）。
6. **核对权限**：操作是否被只读沙箱/审批策略拒绝？
7. **查看原始错误**：保留错误码、必要日志和时间；先脱敏再分享。
8. **一次只改一个因素**：不同时升级 Node、换网络、改沙箱、重装所有工具。

### 9.2 常见故障的处理方法

**npm 全局目录缺失**

报错可能包含 `ENOENT: no such file or directory, lstat`，并指向 npm 全局目录。先用 `npm config get prefix` 核对路径；如果缺失的是默认的 `%APPDATA%\npm`，可创建该目录后重试：

```powershell
New-Item -ItemType Directory -Force -Path "$env:APPDATA\npm"
npm list -g --depth=0
```

`npm list -g --depth=0` 显示 `(empty)` 表示本次查询的全局包列表为空，不是目录访问错误；安装包后应重新查询。

**Codex 工作目录不正确**

用 `/status` 检查实际目录。若目录错误，用 `/exit` 退出，执行 `cd` 进入目标项目，再启动 Codex 并核对目录与权限。

> [!important] 环境检查与任务验收
> 登录状态和 `/status` 用于检查认证与配置；任务结果还需通过文件内容、diff、测试输出等证据验收。

### 9.3 典型错误类型速查

| 错误类别 | 常见表现 | 一般处理方向 |
| --- | --- | --- |
| PATH / 命令不存在 | `command not found`、`not recognized` | 路径、npm 全局目录、重开终端 |
| npm 权限/目录 | `EACCES`、`EPERM`、`ENOENT` | 原始路径、权限、目录存在性；勿盲目提权 |
| PowerShell 脚本策略 | `running scripts is disabled` | 先辨认是 `npm.ps1` 还是程序本身；不要默认关闭系统限制 |
| 模型认证 | `401`、`unauthorized` | 认证方式、模型提供商、密钥有效性 |
| 限流/配额 | `429`、quota exceeded | 用量、重试机制、服务端返回信息 |
| 服务端/网络 | 超时、无法解析域名 | 代理、网络、端点、服务器状态 |
| 文件权限 | `permission denied`、只读拒绝 | 沙箱与 OS 权限；确认任务是否需要写入 |
| Git 冲突/变更 | 非预期 diff、无法合并 | 保存原有改动、检查差异、缩小任务范围 |
| DSH Web UI | 页面打不开或没工作区 | 进程、URL、端口、Workspace、模型配置 |

---

## 10. 版本与配置维护

### 10.1 更新与切换环境时的检查

1. 在实际运行工具的终端查看版本与帮助，区分 Windows、WSL 和不同 Shell 中的安装。
2. 更新前查看 Release Notes，确认命令、配置字段、插件和认证方式是否变化。
3. 保留必要的配置备份；备份包含凭据时应妥善保管，不提交仓库。
4. 更新后检查版本、命令路径、模型连接、工作目录与权限，再执行范围明确的小任务验证。

历史版本的行为不能直接推定到新版本，命令说明应与对应版本的帮助和官方文档核对。

通过 npm 全局安装的工具由当前 npm 的全局前缀管理。npm 默认不会在后台升级这些包，工具自身的更新提示或机制按各自安装方式判断。更新前可用 `npm config get prefix` 核对操作的是 Windows 还是 WSL 中的安装。

| 用途 | 命令 |
| --- | --- |
| 列出当前前缀的全局包 | `npm list -g --depth=0` |
| 检查当前前缀的过期全局包 | `npm outdated -g --depth=0` |
| 按发布标签更新一个包 | `npm install -g @openai/codex@latest`（以 Codex 为例） |
| 批量更新当前前缀的全局包 | `npm update -g` |

`latest` 是发布标签。批量更新可能把高于该标签的预发布版本降回 `latest`，更新前先对照当前版本与发布说明。[npm outdated](https://docs.npmjs.com/cli/v11/commands/npm-outdated/) · [npm update：全局包](https://docs.npmjs.com/cli/v11/commands/npm-update/#updating-globally-installed-packages)

nvm 切换 Node.js 版本时，npm 的全局包通常也随版本目录切换。切换后先查看全局包列表，再按需重装或用 nvm 的迁移功能重新安装旧版本目录中的包。[nvm：迁移全局包](https://github.com/nvm-sh/nvm#migrating-global-packages-between-installed-versions)

### 10.2 操作笔记的维护格式

```markdown
### 功能：<名称>
- 用途与适用场景：
- 适用工具、版本与环境：
- 命令或操作步骤：
- 参数与输出说明：
- 常见问题和注意事项：
- 官方依据（链接 + 核对日期）：
```

本手册按功能维护可复用的操作说明。个人环境快照、操作结果与复盘放入[Agent实践记录](./Agent实践案例/Agent实践记录.md)，集中学习的进度与验收见[已归档的学习计划](../../学习计划/已结束或舍弃/Agent%20工具使用与架构学习计划.md)，执行循环与上下文等机理放入[Agent原理与开发](./Agent原理与开发.md)。

---

## 11. 官方资料入口

> 以下链接均于 **2026-11-04** 核对。官网内容可能随时间改变，遇到版本差异请以对应版本 `--help` 和 Release Notes 为准。

### Codex

- [GitHub — openai/codex](https://github.com/openai/codex)
- [Codex CLI 使用说明](https://learn.chatgpt.com/docs/codex/cli)
- [开发命令、参数与交互操作](https://learn.chatgpt.com/docs/developer-commands?surface=cli)

### Pi

- [Pi Quickstart](https://pi.dev/docs/latest/quickstart)
- [Pi 终端交互](https://pi.dev/docs/latest/usage)
- [Pi CLI 命令行](https://pi.dev/docs/latest/cli)
- [Pi 斜杠命令](https://pi.dev/docs/latest/slash-commands)
- [Pi Extensions](https://pi.dev/docs/latest/extensions)
- [Pi Security](https://pi.dev/docs/latest/security)

### DeepSeek Harness

- [DSH 中文 README](https://github.com/deepseek-ai/deepseek-harness/blob/master/README.zh.md)
- [DSH Web UI 指南](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/index.md)
- [DSH CLI Help](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/cli-help.md)
- [DSH Node.js 24 迁移说明](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/upgrade-guide/v0.2.1-rc.2/node-24/guide.md)

### OpenCode

- [OpenCode Documentation](https://opencode.ai/docs/)
- [OpenCode CLI](https://opencode.ai/docs/cli/)

---
