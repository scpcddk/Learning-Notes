# 01. PowerShell 命令大全

> 适用环境：Windows 10/11 + PowerShell 7（`pwsh`）。定位：Java 后端开发、Windows 本地开发环境管理与常见故障排查。不是完整的 Windows 运维手册。
>
> 阅读方法：按任务查找命令，先看作用与示例，再查参数；易错的命令另有输出解读与排查建议。示例中的路径、PID、服务名、端口、网址应替换为实际值。模拟输出不是本机检测结果。

---

## 0. 目录

1. 基础与命令查询
2. 文件与目录管理
3. 文本、日志与文件比较
4. 进程与系统资源
5. 网络通信、端口与 HTTP
6. 环境变量与开发工具
7. Windows 服务、权限与安全
8. 磁盘与系统信息
9. 对象管道与数据处理速查
10. WSL2、Docker 与外部命令
11. 综合故障排查索引
12. 官方参考与相关笔记

---

## 0.1 使用前说明

- 完整命令名比别名更适合笔记和脚本；`Verb-Noun` 的命名规律见 0.2。
- 下文语法是**常用写法摘要**，并非完整参数集；`<路径>` 等是占位符，方括号表示可选部分，不要原样输入。
- PowerShell cmdlet 常输出对象，外部程序（如 `git.exe`、`docker.exe`）通常输出文本。不要把终端列名当成所有命令的实际属性名。
- `-WhatIf` 仅适用于支持该参数的命令，用于预览拟执行操作，不代表已完成，也不是所有风险的保证。
- Windows 自带的 NetTCPIP、DnsClient、Storage 等模块依赖 Windows 版本与安装情况；在 Linux 版 PowerShell 中不能默认使用。通过 `Get-Command` 确认可用性。
- 涉及删除、结束进程、启动或停止服务、修改环境变量及权限的示例，应先确认目标，必要时备份；不要在生产环境直接照抄。

---

## 0.2 Verb-Noun 命名规则

PowerShell 的 cmdlet 采用 `Verb-Noun`（动词-名词）命名：动词表示执行什么操作，名词表示操作的目标或资源。例如 `Get-Process`（获取进程）、`Stop-Service`（停止服务）、`Remove-Item`（删除项）。即使第一次见到某个命令，也能从名称初步推测作用。

| 动词 | 含义 | 示例 |
| --- | --- | --- |
| Get | 获取信息 | `Get-Process` |
| Set | 修改或设置 | `Set-Location` |
| New | 创建 | `New-Item` |
| Remove | 删除 | `Remove-Item` |
| Add | 添加 | `Add-Content` |
| Start / Stop / Restart | 启动 / 停止 / 重启 | `Start-Service`、`Stop-Process` |
| Test | 测试 | `Test-Path` |
| Select | 选择 | `Select-Object` |
| ConvertTo / ConvertFrom | 转换为某格式 / 从某格式转换 | `ConvertTo-Json`、`ConvertFrom-Json` |

同一名词搭配不同动词，行为一目了然：`Get-Item` 获取、`New-Item` 创建、`Copy-Item` 复制、`Move-Item` 移动、`Remove-Item` 删除、`Rename-Item` 重命名。Bash 中对应的是 `ls`、`mkdir`、`cp`、`mv`、`rm` 等，命名并不统一。

查询推荐的标准动词：

```powershell
Get-Verb
Get-Verb -Verb Get
Get-Verb -Group Data
```

命名规则只约束 cmdlet 和遵循该规范的函数；`java`、`git`、`docker`、`wsl` 等是外部程序，不受约束。命令名只能帮助推测作用，不能保证命令存在，也不代表参数和行为与推测一致，仍应结合 `Get-Command`、`Get-Help` 确认。

---

## 0.3 如何阅读命令语法

`Get-Help`、`Get-Command -Syntax` 以及各类文档中的语法摘要使用同一套记法，先认识符号：

| 符号 | 含义 |
| --- | --- |
| `[ ]` | 可选内容；没有方括号的通常是必填项 |
| `<String>` / `<Int32>` | 参数值类型：字符串 / 32 位整数 |
| `<String[]>` / `<Int32[]>` | 对应类型的数组，多个值用逗号分隔 |
| `[-Module]` | 可选的开关参数，只表示开启或关闭，不需要值 |

以 `Get-Process` 的简化语法为例：

```powershell
Get-Process [[-Name] <String[]>] [-Module] [-FileVersionInfo]
Get-Process -Id <Int32[]> [-Module] [-FileVersionInfo]
```

`[[-Name] <String[]>]` 表示：整个名称参数可以省略；如果提供名称，参数名 `-Name` 也可以省略，因为它支持位置参数。因此下面两种写法等效：

```powershell
Get-Process -Name java
Get-Process java
```

类型是数组时，还可以一次查询多个名称：

```powershell
Get-Process -Name java,chrome
```

`Get-Command -Syntax` 或 `Get-Help` 可能列出多行语法，对应不同的**参数集（Parameter Set）**：每组允许一种参数组合。例如：

```powershell
Get-Process -Name java   # Name 参数集
Get-Process -Id 1024     # Id 参数集
```

不同参数集的参数不能随意混用，`Get-Process -Name java -Id 1024` 会因参数集冲突而报错。可以类比 Java 的方法重载：同一个名称有多种调用形式，但 PowerShell 的参数集由参数组合决定，实现机制不同。

参数前缀统一为单横线 `-`（如 `-Recurse`、`-Path`）。`--help`、`--version` 这类长选项是 Linux 命令和外部程序（如 `curl.exe`、`git`）的写法，套到 cmdlet 上不会得到参数帮助；查看 cmdlet 帮助用 `Get-Help`。

> [!TIP] **先读语法，再记参数**
> ==**学会阅读语法，比记住所有命令参数更重要。**== 语法会说明哪些参数必填、值是什么类型、参数名能否省略；具体用法再用 `Get-Help -Examples` 和 `-Parameter` 查询。

---

## 1. 基础与命令查询

先确认当前 Shell、命令类型和参数，解决“命令不存在”“同名命令行为不同”等问题。

### 1.1 `$PSVersionTable`

**作用：** 查看当前 PowerShell 版本和运行环境（自动变量，不是 cmdlet）。

**语法：**

```powershell
$PSVersionTable
```

**典型示例：**

```powershell
$PSVersionTable
$PSVersionTable.PSVersion
$PSVersionTable.PSEdition
```

> [!NOTE] **`pwsh.exe` 与 `powershell.exe`**
> `pwsh.exe` 通常是 PowerShell 7，`powershell.exe` 通常是 Windows PowerShell 5.1；Windows Terminal 是终端宿主，不等于 Shell。

---

### 1.2 `Get-Help`

**作用：** 查看命令帮助，包括用途、语法、参数、示例与注意事项；作用类似 Linux 的 `man`，但帮助机制不同。语法记法见 0.3。

**语法：**

```powershell
Get-Help <命令> [-Detailed | -Full | -Examples | -Parameter <名称> | -Online]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| `-Detailed` | 详细说明，含**参数描述与示例** |
| `-Full` | 完整帮助，含**全部参数元数据** |
| **`-Examples`** | 只查看使用示例 |
| **`-Parameter`** | 查询**指定参数**的说明 |
| **`-Online`** | 在浏览器中打开官方在线帮助 |
| `-ShowWindow` | 在独立窗口显示帮助（**仅 Windows**） |

**典型示例：**

```powershell
Get-Help Get-Process
Get-Help Get-Process -Detailed
Get-Help Get-Process -Examples
Get-Help Get-Process -Parameter Id
Get-Help Get-Process -Online
```

日常排查通常只需要 `-Examples` 和 `-Parameter`：先看示例怎么用，再确认某个参数的含义，不必通读整份文档。

#### 1.2.1 使用参数与查询参数

| 场景 | 写法 | 原因 |
| --- | --- | --- |
| 执行命令 | `Get-ChildItem -Recurse` | 直接使用 `Recurse` 参数 |
| 查询参数帮助 | `Get-Help Get-ChildItem -Parameter Recurse` | `Recurse` 是 `-Parameter` 的字符串值 |

`-Parameter <String>` 接收的是参数名称本身，不要带前导 `-`。写成 `-Parameter -Recurse` 会被当作名为 `-Recurse` 的参数，查不到结果；需要引号时写成 `-Parameter "Recurse"`，效果相同。

**注意事项：** 本地帮助可能不完整；可以用 `Update-Help` 更新（例如 `Update-Help -UICulture en-US`，可能需要联网或管理员权限）。部分模块可能因权限、网络或帮助资源不可用而更新失败，此时直接用 `-Online` 查看官方文档。

---

### 1.3 `Get-Command`

**作用：** 查询命令是否存在、类型、来源模块和实际路径，以及是否存在同名冲突；部分功能类似 Linux 的 `which`、`type`、`command -v`。

**语法：**

```powershell
Get-Command [<名称>] [-All] [-CommandType <类型>] [-Module <模块>] [-Syntax]
Get-Command -Verb <动词> -Noun <名词>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Name`** | 按名称查询，**支持通配符** |
| `-CommandType` | 按 Alias、Function、Cmdlet、ExternalScript、Application 等过滤 |
| `-Module` | 查询**指定模块**中的命令 |
| `-Verb` | 按动词过滤，如 `Get` |
| `-Noun` | 按名词过滤，如 `Process` |
| **`-All`** | 列出所有同名匹配（**包括被遮蔽者**） |
| **`-Syntax`** | 只显示**命令语法** |

**典型示例：**

```powershell
Get-Command Get-Process
Get-Command -Name Get-*
Get-Command -Noun Process
Get-Command java -All
Get-Command -Module NetTCPIP
Get-Command Get-Process -Syntax
```

#### 1.3.1 命令类型（CommandType）

| 类型 | 含义 | 示例 |
| --- | --- | --- |
| `Alias` | 命令别名 | `ls` |
| `Function` | PowerShell 函数 | 自定义函数 |
| `Cmdlet` | PowerShell 命令组件 | `Get-Process` |
| `ExternalScript` | 外部 `.ps1` 脚本 | `check-env.ps1` |
| `Application` | 外部可执行程序 | `java.exe` |

示例输出：

```text
CommandType  Name                 Version    Source
-----------  ----                 -------    ------
Alias        ls -> Get-ChildItem
Cmdlet       Get-Process          7.0.0.0    Microsoft.PowerShell.Management
Application  java.exe             21.0.0.0   C:\Java\jdk-21\bin\java.exe
```

需要完整路径时用 `(Get-Command java).Source`：先取出命令对象，再访问它的 `Source` 属性，不受表格列宽截断影响。

#### 1.3.2 同名命令与查找顺序

同名命令通常按别名 → 函数 → cmdlet → 外部脚本/程序的顺序解析，所以别名或函数可能遮蔽同名程序，`-All` 可以列出全部匹配。PATH 如何参与外部程序查找见 [Windows开发环境](../补充理解/Windows开发环境.md) 的 4.1。

**注意事项：** 同名函数或别名可能遮蔽可执行文件。排查版本冲突时要结合实际路径及版本输出。

> [!EXAMPLE] **查清同名命令来自哪里**
> `Get-Command java -All | Select-Object CommandType,Name,Source` 可列出命令类型和来源。看到多个 JDK 时，直接调用预期 JDK 下的 `java.exe` 并加上 `-version`，核对实际版本。

#### 1.3.3 三个查询命令的分工

| 需求 | 使用命令 |
| --- | --- |
| 查询命令如何使用 | `Get-Help` |
| 查询命令是否存在、属于什么类型、来自哪里 | `Get-Command` |
| 查询参数列表 | `Get-Help` 或 `Get-Command -Syntax` |
| 查询程序安装路径 | `Get-Command` |
| 排查同名命令冲突 | `Get-Command -All` |
| 别名实际指向哪个命令 | `Get-Alias` |

---

### 1.4 `Get-Alias`

**作用：** 查询别名对应的完整命令。

**语法：**

```powershell
Get-Alias [-Name <名称>] [-Definition <命令>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Name`** | 查询指定别名 |
| **`-Definition`** | **反查**指定命令的别名 |
| `-Scope` | 查询指定**作用域**中的别名 |

**典型示例：**

```powershell
Get-Alias
Get-Alias ls
Get-Alias -Name g*
Get-Alias -Definition Get-ChildItem
Get-Alias -Definition Remove-Item
```

#### 1.4.1 常见默认别名

| 别名 | 实际命令 | 作用 |
| --- | --- | --- |
| `ls`、`dir`、`gci` | `Get-ChildItem` | 查看目录内容 |
| `cd` | `Set-Location` | 切换目录 |
| `pwd` | `Get-Location` | 查看当前位置 |
| `cat`、`gc` | `Get-Content` | 查看文件内容 |
| `cp`、`copy` | `Copy-Item` | 复制文件 |
| `mv`、`move` | `Move-Item` | 移动文件 |
| `rm`、`del` | `Remove-Item` | 删除文件 |
| `ps` | `Get-Process` | 查看进程 |
| `kill` | `Stop-Process` | 结束进程 |
| `cls`、`clear` | `Clear-Host` | 清空屏幕 |
| `echo` | `Write-Output` | 输出对象 |
| `?` | `Where-Object` | 筛选对象 |
| `%` | `ForEach-Object` | 逐个处理对象 |

默认别名随平台、版本和用户配置不同，必要时以 `Get-Alias` 的实际结果为准。

#### 1.4.2 同名不代表同用法

> [!WARNING] **别名不会翻译 Linux 参数**
> 别名只改变调用名称，不会改变原命令的参数规则。`ls -la` 在 PowerShell 中实际执行的是 `Get-ChildItem -la`，而 `Get-ChildItem` 没有 `la` 参数；查看含隐藏项的目录应使用 `Get-ChildItem -Force` 或 `ls -Force`。

#### 1.4.3 输出解读

模拟输出：

```text
CommandType     Name                         Version    Source
-----------     ----                         -------    ------
Alias           ls -> Get-ChildItem
```

`Alias` 表示命令类型，`ls` 是别名名称，`Get-ChildItem` 是它指向的命令。需要创建自定义别名时见 1.7 `Set-Alias`；三个查询命令的分工见 1.3。

---

### 1.5 `Clear-Host`

**作用：** 清理当前终端显示。

**语法：**

```powershell
Clear-Host
```

**典型示例：**

```powershell
Clear-Host # 常见别名 cls
```

**注意事项：** 不清除命令历史，也不停止后台进程。

---

### 1.6 `Get-History`

**作用：** 查询当前会话的命令历史。

**语法：**

```powershell
Get-History [-Count <数量>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Count`** | 获取**最近**指定数量的历史 |
| `-Id` | 按历史编号查询 |

**典型示例：**

```powershell
Get-History -Count 10
```

**注意事项：** 与 PSReadLine 的跨会话持久历史不是同一份记录；不要随意分享可能包含凭据的历史。

---

### 1.7 `Set-Alias`

**作用：** 为命令创建当前会话可用的别名。

**语法：**

```powershell
Set-Alias [-Name] <别名> [-Value] <命令>
```

**典型示例：**

```powershell
Set-Alias -Name gp1 -Value Get-Process
gp1
```

**注意事项：**

- 自定义别名默认只在当前会话有效；需要每次启动都可用时，写入 `$PROFILE`。
- 别名不能预绑定固定参数；需要固定参数组合时，改用函数封装（见 [对象管道与脚本](./对象管道与脚本.md)）。
- 日常交互可以使用熟悉的别名；学习、写脚本、技术笔记和团队共享脚本优先写完整命令，减少环境差异与兼容问题。

---

## 2. 文件与目录管理

### 2.1 `Get-Location`

**作用：** 查看当前 PowerShell 位置。

**语法：**

```powershell
Get-Location
```

**典型示例：**

```powershell
Get-Location
(Get-Location).Path
```

> [!NOTE] **位置不一定是磁盘目录**
> 类似 `pwd`，但 PowerShell 位置也可以是 `Env:` 等非文件系统驱动器。

---

### 2.2 `Set-Location`

**作用：** 切换当前目录。

**语法：**

```powershell
Set-Location [-Path] <路径>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-LiteralPath`** | 按字面路径解析，**不展开通配符** |

**典型示例：**

```powershell
Set-Location D:/Projects
Set-Location ..
Set-Location $HOME
Set-Location -LiteralPath 'D:/My Projects' 
```

**注意事项：** PowerShell 可直接跨盘符切换，不需要 CMD 的 `cd /d`。

#### 2.2.1 位置不局限于文件系统

PowerShell 通过 Provider（提供程序）把不同类型的存储映射成类似文件系统的驱动器。

```powershell
Set-Location Env:
Get-ChildItem
Get-PSDrive      # 查看当前可用的驱动器
Get-PSProvider   # 查看已注册的提供程序
```

同一套命令在不同驱动器上的效果：

| 操作对象 | 传统做法 | PowerShell 做法 |
| --- | --- | --- |
| 硬盘文件 | `cd` 进入目录后 `ls` 或 `dir` | `Set-Location C:\Users` 后 `Get-ChildItem` |
| 环境变量 | `env` 或 `printenv` | `Set-Location Env:` 后 `Get-ChildItem` |
| 注册表 | 用 `regedit` 图形界面逐层展开 | `Set-Location HKCU:` 后 `Get-ChildItem` |

常见驱动器与 Provider 的对应关系：

| 驱动器 | 实际访问对象 | Provider |
| --- | --- | --- |
| `C:`、`D:` | 文件和目录 | `FileSystem` |
| `Env:` | 环境变量 | `Environment` |
| `HKCU:`、`HKLM:` | Windows 注册表 | `Registry` |
| `Alias:` | 命令别名 | `Alias` |
| `Function:` | PowerShell 函数 | `Function` |
| `Variable:` | PowerShell 变量 | `Variable` |

并非所有 Provider 都支持多级目录，例如 `Env:` 是平面的。

这些位置并不都是磁盘中的真实目录，而是 Provider 提供的访问空间。命令使用 `Location`、`Item` 而不是 `Directory`、`File`，正是为了让同一套命令适用于多种数据源；具体支持哪些操作取决于对应的 Provider。

---

### 2.3 `Get-ChildItem`

**作用：** 列出目录内容，也用于递归查找文件；常见别名 `ls`、`dir`、`gci`。

**语法：**

```powershell
Get-ChildItem [-Path <路径>] [-Filter <模式>] [-Include <模式>] [-Exclude <模式>] [-Recurse] [-File | -Directory] [-Force]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Recurse`** | **递归**遍历子目录 |
| `-Depth` | 限制递归深度 |
| **`-File`** | **只返回文件** |
| `-Directory` | 只返回目录 |
| **`-Filter`** | 由文件系统 Provider 执行过滤，通常**性能较好**，只接受一个模式 |
| `-Include` | 包含指定名称模式，可多个；常与 `-Recurse` 搭配 |
| `-Exclude` | 排除指定名称模式，可多个 |
| **`-Force`** | 包含隐藏项等，**不绕过访问权限** |
| `-LiteralPath` | **不展开**路径中的通配符 |
| `-Name` | **只返回名称**，不返回对象 |

**典型示例：**

```powershell
# 列出当前目录的内容，包括隐藏项
Get-ChildItem -Force
# 查找项目中的 Java 文件
Get-ChildItem -Path ./src -Recurse -File -Filter '*.java'
# 只查看最近修改的 5 个日志文件
Get-ChildItem ./logs -File | Sort-Object LastWriteTime -Descending | Select-Object -First 5
# 查找指定名称的配置文件
Get-ChildItem . -Recurse -File -Filter 'application.yml' 
```

**注意事项：** 对应 Linux 的 `ls` 和部分 `find` 场景。递归整个磁盘可能较慢并产生权限错误；优先限制搜索根目录。

#### 2.3.1 输出字段与 Mode

| 字段 | 含义 |
| --- | --- |
| Mode | 项目类型与属性简写 |
| LastWriteTime | 最后修改时间 |
| Length | 文件大小，字节；目录通常为空，不代表占用空间为零 |
| Name | 文件或目录名 |
| FullName | 完整路径（可用 `Select-Object FullName` 查看） |

Mode 常见标记：

| 标记 | 含义 |
| --- | --- |
| `d` | 目录（Directory） |
| `a` | 存档属性（Archive） |
| `r` | 只读属性（ReadOnly） |
| `h` | 隐藏属性（Hidden） |
| `s` | 系统属性（System） |
| `l` | 链接或其他重解析点 |

> [!WARNING] **Mode 不是 Linux 的 `rwx` 权限**
> Windows 文件属性与访问控制权限是两套不同的机制，不能直接类比。目录的 `Length` 通常为空，也不代表该目录占用空间为零。

#### 2.3.2 -Filter 与 -Include

`-Filter` 由 Provider 执行筛选，文件系统中通常**性能更好**，但只接受一个筛选字符串：

```powershell
Get-ChildItem -Recurse -File -Filter '*.java'
```

`-Include` 可以接受多个模式，使用时通常配合 `-Recurse`：

```powershell
Get-ChildItem -Recurse -File -Include *.java,*.xml
```

日常查找单一类型优先用 `-Filter`；需要多种模式时再用 `-Include`，复杂条件交给 `Where-Object`。

> [!TIP] **路径里有方括号时用 `-LiteralPath`**
> 例如先用 `Get-ChildItem -LiteralPath './logs/[old]' -File` 查看文件。引号让路径作为一个参数传入，但 `-Path` 仍可能把 `[old]` 当作通配符。

---

### 2.4 `Get-Item`

**作用：** 获取一个已知路径的文件或目录对象。

**语法：**

```powershell
Get-Item [-Path] <路径> [-Force]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-LiteralPath`** | 按字面路径解析 |
| `-Force` | 包含隐藏项等 |

**典型示例：**

```powershell
Get-Item ./pom.xml
Get-Item ./pom.xml | Select-Object FullName,Length,LastWriteTime
```

> [!NOTE] **Get-Item 与 Get-ChildItem 的分工**
> `Get-Item` 看目标本身，`Get-ChildItem` 看目标下的内容。

---

### 2.5 `New-Item`

**作用：** 创建文件、目录、符号链接等项目；通过其他 Provider 也可以创建注册表项等。对应 Linux 中 `mkdir`、`touch` 的部分功能。

**语法：**

```powershell
New-Item [-Path] <路径> [-Name <名称>] -ItemType <类型> [-Value <内容>] [-Force] [-WhatIf]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Path`** | 指定创建位置或目标路径 |
| `-Name` | 在 `-Path` 指定的目录下创建项目时指定名称 |
| **`-ItemType`** | 项目类型，如 File、Directory |
| **`-Value`** | 创建文件时写入初始内容；链接类型中表示目标 |
| `-Force` | 允许创建多级目录或处理已有项，文件可能被**覆盖** |
| `-WhatIf` | 预览操作，不实际执行 |

**典型示例：**

```powershell
New-Item -Path ./logs -ItemType Directory
New-Item -Path ./logs/app.log -ItemType File
New-Item -Path ./project -Name app.txt -ItemType File
New-Item -Path ./hello.txt -ItemType File -Value 'Hello PowerShell'
New-Item -Path ./src, ./logs, ./config -ItemType Directory
```

#### 2.5.1 常见 ItemType

| 类型 | 含义 |
| --- | --- |
| `File` | 文件 |
| `Directory` | 目录 |
| `SymbolicLink` | 符号链接 |
| `HardLink` | 硬链接 |
| `Junction` | 目录联接 |

后三种用于链接场景，初学阶段了解即可。

#### 2.5.2 `-Force`：多级目录与覆盖风险

`-Force` 的行为取决于命令和项目类型，不能简单类比 Linux 的 `-f`。创建多级目录时，父目录不存在也能成功：

```powershell
New-Item -Path ./project/src/main -ItemType Directory -Force
```

相当于 Linux 的 `mkdir -p project/src/main`。但目标已存在时需要区分：

| 操作 | 目标已存在时的行为 |
| --- | --- |
| 创建目录 | 默认通常报错 |
| 创建目录并使用 `-Force` | 保留已有目录及其内容 |
| 创建文件 | 默认报错 |
| 创建文件并使用 `-Force` | **可能覆盖已有文件内容** |

> [!WARNING] **不要习惯性添加 `-Force`**
> 特别是 `New-Item -ItemType File -Force`，可能导致已有文件内容丢失。执行前先确认目标是新建还是替换；`-Force` 也不绕过操作系统的访问控制权限。

#### 2.5.3 与 Linux 命令的区别

`mkdir`、`mkdir -p`、`touch` 与 `New-Item` 的完整对应见 [Linux 与 PowerShell 命令对照表](../../Linux与PowerShell命令对照表.md)。其中 `touch` 还能更新已有文件的时间戳，`New-Item` 不用于更新时间戳，两者并不完全等价。

---

### 2.6 `Copy-Item`

**作用：** 复制文件或目录。

**语法：**

```powershell
Copy-Item -Path <源> -Destination <目标> [-Recurse] [-Force] [-WhatIf] [-Confirm]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Path`** | 源路径，支持通配符 |
| `-LiteralPath` | 源路径按字面处理，**不展开通配符** |
| **`-Destination`** | 目标路径 |
| **`-Recurse`** | **递归复制**目录内容 |
| `-Force` | 允许操作某些隐藏或只读项，**不绕过 ACL** |
| `-WhatIf` | 预览操作 |
| `-Confirm` | 执行前请求确认 |
| `-PassThru` | 返回复制后的项目对象 |

**典型示例：**

```powershell
Copy-Item ./app.txt ./backup.txt
# 目标目录已存在时，文件会复制到目录内
Copy-Item ./app.txt ./backup/
Copy-Item ./*.md ./backup/
Copy-Item ./application.yml ./application.yml.bak
# 将 src 复制到备份路径，先预览
Copy-Item ./src ./src-backup -Recurse -WhatIf
```

> [!WARNING] **先确认目标目录的层级**
> 目标目录是否已存在会影响复制后的层级；复制默认就可能覆盖目标位置的同名普通文件，并不是只有 `-Force` 才会覆盖。不要在未确认目的地时使用递归覆盖。

> [!EXAMPLE] **先看目录复制后落在哪一层**
> 如果 `./src-backup` 已存在，复制 `./src` 会在里面再创建一层 `src`。若只要复制内容，可先用 `Copy-Item -Path './src/*' -Destination './src-backup' -Recurse -WhatIf` 预览。用 `*` 复制内容时，隐藏项可能不会复制，需要时加 `-Force`。

---

### 2.7 `Move-Item`

**作用：** 移动文件或目录。

**语法：**

```powershell
Move-Item -Path <源> -Destination <目标> [-Force] [-WhatIf] [-Confirm]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Path`** | 源路径 |
| `-LiteralPath` | 按原始路径处理，**不展开通配符** |
| **`-Destination`** | 目标路径 |
| `-Force` | 允许某些受限制的移动，**不绕过 ACL** |
| `-WhatIf` | 预览操作 |
| `-Confirm` | 执行前请求确认 |
| `-PassThru` | 返回移动后的项目对象 |

**典型示例：**

```powershell
Move-Item ./app.txt ./backup/
Move-Item ./project ./backup/
Move-Item ./old.txt ./new.txt
Move-Item ./*.log ./backup/
Move-Item ./app.log ./logs/app.log -WhatIf
```

> [!NOTE] **移动不是复制**
> 实际执行后源路径可能不存在。

> [!IMPORTANT] **移动目录不需要 `-Recurse`**
> `Move-Item` 没有 `-Recurse` 参数，移动目录会连同内容一起移动。目标位置存在同名普通文件时默认通常报错；`-Force` 的行为取决于命令与对象，也不绕过访问控制权限。

---

### 2.8 `Rename-Item`

**作用：** 在原目录中重命名文件或目录。

**语法：**

```powershell
Rename-Item -Path <路径> -NewName <新名称>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-NewName`** | 新名称，**而不是其他目录的路径** |
| `-WhatIf` | 预览重命名 |

**典型示例：**

```powershell
Rename-Item ./demo.txt -NewName demo-old.txt -WhatIf
```

> [!TIP] **改名用 Rename-Item，换目录用 Move-Item**
> `Rename-Item` 只改名称；需要改变所在目录时使用 `Move-Item`。

---

### 2.9 `Remove-Item`

**作用：** 删除文件、目录或其他提供程序项；对应 Linux 的 `rm`，常见别名 `rm`、`del`、`ri`。

**语法：**

```powershell
Remove-Item -Path <路径> [-Recurse] [-Force] [-WhatIf] [-Confirm]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Path`** | 删除路径，**支持通配符** |
| `-LiteralPath` | 按原始路径处理，**不展开通配符** |
| **`-Recurse`** | **递归删除**目录及内部内容 |
| **`-Force`** | 允许删除隐藏或只读项，**不绕过 ACL** |
| `-WhatIf` | 预览删除 |
| `-Confirm` | 显式请求确认 |
| `-Filter` | 按名称筛选项目 |
| `-Include` | 包含指定名称模式 |
| `-Exclude` | 排除指定名称模式 |

**典型示例：**

```powershell
Remove-Item ./test.txt
Remove-Item ./test -Recurse
Remove-Item ./*.log
Remove-Item ./test.txt -Force
Remove-Item ./test -Recurse -WhatIf
Remove-Item ./test.txt -Confirm
```

#### 2.9.1 `-Path` 与 `-LiteralPath`：`[]` 也是通配符

PowerShell 的通配符不只 `*` 和 `?`，`[]` 也会被当作字符集合。若目录中有 `report[1].txt`：

```powershell
# 可能匹配并删除 report1.txt，而不是 report[1].txt
Remove-Item -Path 'report[1].txt'

# 按字面名称删除
Remove-Item -LiteralPath 'report[1].txt'
```

| 参数 | 是否解析通配符 |
| --- | --- |
| `-Path` | 是 |
| `-LiteralPath` | 否 |

> [!WARNING] **引号不会关闭通配符**
> 单引号或双引号只影响字符串插值，不会让 `-Path` 停止解析通配符。这一区别同样适用于 `Get-ChildItem`、`Copy-Item`、`Move-Item` 等支持 `-LiteralPath` 的命令。

#### 2.9.2 与 Linux 命令对照

`rm`、`rm -r`、`rm -f`、`rm -rf`、`rm -i` 与 `Remove-Item` 的对应关系见 [Linux 与 PowerShell 命令对照表](../../Linux与PowerShell命令对照表.md)。其中 `-Force` 与 `-f` 并不完全等价：它不绕过访问权限，也不保证能删除被占用的文件。

#### 2.9.3 删除前的检查

- 非空目录未加 `-Recurse` 时，可能先出现删除确认提示。
- 文件被其他程序锁定时，`-Force` 也可能失败，需要先释放占用。
- 批量删除前先用 `-WhatIf` 查看范围，必要时先备份。
- `-Filter` 配合 `-Recurse` 会扩大匹配范围。只删当前层日志可直接用 `Remove-Item ./logs/*.log`；需要限定为文件时用 `Get-ChildItem ./logs -File -Filter *.log | Remove-Item`。

> [!CAUTION] **删除范围**
> 一般不会进入回收站。`-Recurse -Force` 可能造成不可恢复的删除；避免对根目录、空变量生成的路径或不明通配符直接执行。

---

### 2.10 `Test-Path`

**作用：** 判断路径是否存在，或是否为文件/目录。

**语法：**

```powershell
Test-Path [-Path] <路径> [-PathType Leaf|Container|Any]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-PathType Leaf`** | 文件等叶子项 |
| **`-PathType Container`** | 目录等容器项 |
| `-LiteralPath` | 按字面路径检查 |

**典型示例：**

```powershell
Test-Path ./pom.xml -PathType Leaf
Test-Path ./logs -PathType Container
```

**注意事项：** 返回布尔值；`True` 不意味着文件可读、可写或内容有效。

> [!NOTE] **`Test-Path` 适合做哪一步检查**
> 构建脚本可以用 `Test-Path ./pom.xml -PathType Leaf` 检查路径上是否有项目文件。返回 `$true` 后，仍需要由 Maven 读取并验证 `pom.xml`。

---

### 2.11 `Join-Path`

**作用：** 安全、清晰地拼接路径。

**语法：**

```powershell
Join-Path -Path <父路径> -ChildPath <子路径>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Resolve`** | 尝试解析为**现有路径** |

**典型示例：**

```powershell
Join-Path $HOME 'projects'
Join-Path (Get-Location).Path 'logs/app.log' 
```

**注意事项：** 默认只拼接路径，不保证文件存在；不要用手工字符串拼接代替所有路径处理。

---

### 2.12 `Resolve-Path`

**作用：** 解析现有路径为完整位置。

**语法：**

```powershell
Resolve-Path [-Path] <路径>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-LiteralPath`** | **不展开通配符** |

**典型示例：**

```powershell
Resolve-Path ./pom.xml
(Resolve-Path ./pom.xml).Path
```

**注意事项：** 通常要求目标存在。若仅需为未来文件生成路径，可用 `Join-Path`。

---

### 2.13 `Split-Path`

**作用：** 获取路径的父目录或最后一段。

**语法：**

```powershell
Split-Path -Path <路径> [-Parent | -Leaf]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Parent`** | 父路径 |
| **`-Leaf`** | **最后一段**名称 |

**典型示例：**

```powershell
Split-Path 'D:/Projects/demo/pom.xml' -Parent
Split-Path 'D:/Projects/demo/pom.xml' -Leaf
```

---

### 2.14 `-WhatIf` 与 `-Confirm`

修改类命令常用的两个安全参数：

| 参数 | 行为 |
| --- | --- |
| `-WhatIf` | 显示将要执行的操作，**不实际执行** |
| `-Confirm` | 执行前**请求确认**，确认后才执行 |

```powershell
Copy-Item ./project ./backup -Recurse -WhatIf
Remove-Item ./logs/old -Recurse -Confirm
```

批量复制、移动和删除前，先用 `-WhatIf` 检查操作范围。并非所有命令都支持这两个参数，以 `Get-Help` 或参数表为准；它们也不能替代备份和权限检查。

---

## 3. 文本、日志与文件比较

### 3.1 `Get-Content`

**作用：** 读取文本文件及实时追踪日志；常见别名 `cat`、`gc`、`type`，可覆盖 Linux `cat`、`head`、`tail` 的部分功能。

**语法：**

```powershell
Get-Content -Path <文件> [-TotalCount <数量>] [-Tail <数量>] [-Wait] [-Raw] [-Encoding <编码>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Path`** | 指定文件路径，**支持通配符** |
| `-LiteralPath` | 按字面路径处理，**不展开通配符** |
| `-TotalCount` | 读取前 N 行 |
| **`-Tail`** | 读取**最后 N 行** |
| **`-Wait`** | **持续等待**追加内容，Ctrl+C 结束 |
| **`-Raw`** | 将整个文件读为**一个字符串** |
| `-Encoding` | 指定文本编码，如 utf8 |
| `-AsByteStream` | 以**字节**形式读取，适合二进制文件 |

**典型示例：**

```powershell
Get-Content ./application.yml
Get-Content ./logs/app.log -TotalCount 20
Get-Content ./logs/app.log -Tail 50 -Wait
Get-Content ./config.json -Raw -Encoding utf8
```

Linux 的 `cat`、`head`、`tail` 对应写法见 [Linux 与 PowerShell 命令对照表](../../Linux与PowerShell命令对照表.md)。

#### 3.1.1 默认读取与 `-Raw` 的结构差异

默认读取按行返回**字符串数组**，`-Raw` 返回**一个完整字符串**。终端里看起来相似，后续处理方式不同：

| 写法 | 返回结构 | 适合场景 |
| --- | --- | --- |
| `Get-Content ./hello.txt` | 字符串数组，每个元素一行 | 逐行筛选、统计 |
| `Get-Content ./hello.txt -Raw` | 单个字符串，保留原有换行 | JSON、完整文本、跨行匹配 |

可类比 Java 的 `Files.readAllLines()` 与 `Files.readString()`。读取 JSON 配置时使用 `-Raw`，否则逐行数组不会自动拼成完整 JSON：

```powershell
Get-Content ./config.json -Raw | ConvertFrom-Json
```

**注意事项：** `-Wait` 跟踪当前文件的追加，不保证处理所有日志轮转、替换或截断场景；`-Raw` 对大文件会增加内存占用。

> [!TIP] **故障刚发生时从最近的日志查起**
> 如果故障刚刚发生，先读 `Get-Content ./logs/app.log -Tail 200`，再按时间或请求 ID 缩小范围。已有轮转时，一并查看故障时间对应的归档日志。

---

### 3.2 `Select-String`

**作用：** 按文本或正则表达式搜索文件内容，类似 Linux 的 `grep`；返回包含文件、行号和行内容的 `MatchInfo` 对象，而不是纯文本。

**语法：**

```powershell
Select-String -Path <路径> -Pattern <模式> [-SimpleMatch] [-CaseSensitive] [-NotMatch] [-Context <前>,<后>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Path`** | 搜索的文件路径，**支持通配符** |
| **`-Pattern`** | 匹配模式，**默认按正则表达式** |
| **`-SimpleMatch`** | 按**字面字符串**搜索 |
| **`-CaseSensitive`** | 区分大小写，默认不区分 |
| **`-Context`** | 展示命中行**前后指定行数** |
| `-NotMatch` | 返回**不匹配**的行 |
| `-List` | 每个输入文件只返回第一条匹配 |
| `-AllMatches` | 获取每行中的**全部正则匹配** |
| `-Quiet` | 只返回**布尔值**，表示是否存在匹配 |

**典型示例：**

```powershell
Select-String -Path ./logs/app.log -Pattern 'ERROR|Exception' -Context 2,5
Select-String 'ERROR' ./logs/app.log -CaseSensitive
Select-String -Path ./logs/*.log -Pattern '[ERROR]' -SimpleMatch
Select-String -Path ./logs/app.log -Pattern 'INFO' -NotMatch
# 递归搜索 Java 源代码
Get-ChildItem ./src -Recurse -File -Filter '*.java' | Select-String -Pattern '@Transactional' -SimpleMatch
```

> [!NOTE] **默认按正则匹配，字面搜索要用 `-SimpleMatch`**
> 默认不区分大小写。`[ERROR]` 作为正则会匹配字符集合，而非完整标记；按字面查找时使用 `-SimpleMatch`。

模拟输出：

```text
logs/app.log:128: ERROR Failed to bind port 8080
```

含义：文件路径、行号、命中的文本。

#### 3.2.1 `MatchInfo` 对象

每条结果都是对象，可直接读取属性：

| 属性 | 含义 |
| --- | --- |
| `Path` | 文件完整路径 |
| `Filename` | 文件名称 |
| `LineNumber` | 匹配内容所在行号 |
| `Line` | 匹配行的完整内容 |
| `Pattern` | 使用的匹配模式 |
| `Matches` | 正则匹配结果集合 |

```powershell
(Select-String -Path ./logs/app.log -Pattern 'ERROR').Line
(Select-String -Path ./logs/app.log -Pattern 'ERROR').LineNumber
```

发现异常后应结合上下文、时间戳和堆栈根因，不只搜索单个 ERROR。

#### 3.2.2 `-Context` 与 grep 的差异

`-Context 2,3` 表示命中行之前 2 行、之后 3 行；只写一个数字时前后行数相同，如 `-Context 5`。grep 的 `-C 5` 也是前后各 5 行。

`grep` 默认**区分大小写**，`Select-String` 默认**不区分**；需要与 grep 一致时加 `-CaseSensitive`。更多对应写法见 [Linux 与 PowerShell 命令对照表](../../Linux与PowerShell命令对照表.md)。

#### 3.2.3 字面匹配与正则表达式

`-SimpleMatch` 把每个字符都当作普通字符；默认正则会把部分符号当作指令。以 `[ERROR]` 为例：字面匹配要求连续出现完整的 `[ERROR]`，正则则理解为“`E`、`R`、`O` 中任意一个字符”。

| `-Pattern` | `-SimpleMatch` 查找 | 默认正则查找 |
| --- | --- | --- |
| `[ERROR]` | 完整的 `[ERROR]` | 任意一个 `E`、`R`、`O` |
| `1.5` | 精确的 `1.5` | `1` + 任意一个字符 + `5`，如 `1a5` |
| `file*` | 带星号的 `file*` | `fil` 后跟 0 个或多个 `e` |
| `^admin` | 带尖号的 `^admin` | 出现在行首的 `admin` |

固定词、代码片段、报错原文（尤其含 `[`、`.`、`*`、`$` 等符号）优先用 `-SimpleMatch`；需要按规律匹配 IP、日期，或用 `ERROR|FATAL` 同时匹配多种内容时使用正则。

这与 `-LiteralPath` 的思路一致：都是让 PowerShell 不把特殊符号当作指令，只是一个作用于路径通配符，一个作用于正则表达式。

---

### 3.3 `Set-Content`

**作用：** 写入文本并替换原内容。

**语法：**

```powershell
Set-Content -Path <文件> -Value <内容> [-Encoding <编码>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Value`** | 待写入内容 |
| **`-Encoding`** | 指定字符编码 |
| `-NoNewline` | **不追加换行** |

**典型示例：**

```powershell
Set-Content ./demo.txt -Value 'hello' -Encoding utf8
```

**注意事项：** 会覆盖已有内容；不要直接用于重要配置文件，先备份。PowerShell 7 的常见文本默认编码是 UTF-8 无 BOM，旧版 Windows PowerShell 的默认行为不完全相同。

> [!CAUTION] **写入前确认要替换还是追加**
> `Set-Content` 会替换目标文件的内容。临时记录排查结果时可以写入新文件，或用 `Add-Content` 追加一行，避免把已有日志或配置覆盖掉。

---

### 3.4 `Add-Content`

**作用：** 向文件末尾追加文本。

**语法：**

```powershell
Add-Content -Path <文件> -Value <内容>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Encoding`** | 指定文本编码 |
| `-NoNewline` | **不追加换行** |

**典型示例：**

```powershell
Add-Content ./demo.txt -Value 'next line' -Encoding utf8
```

**注意事项：** 追加不是替换；对已有文件应确认编码，避免混用。

---

### 3.5 `Out-File`

**作用：** 将命令的文本化显示结果输出到文件。

**语法：**

```powershell
<命令> | Out-File -FilePath <文件> [-Append]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Append`** | **追加**而非覆盖 |
| `-Encoding` | 输出编码 |
| `-Width` | 控制格式化输出宽度 |

**典型示例：**

```powershell
Get-Process | Out-File ./processes.txt -Encoding utf8
Get-Date | Out-File ./check.log -Append
```

**注意事项：** 面向人阅读的格式化文本不适合后续结构化处理。保存对象数据用 `Export-Csv` 或 `ConvertTo-Json`。

---

### 3.6 `Compare-Object`

**作用：** 比较两个对象集合或文本行集合。

**语法：**

```powershell
Compare-Object -ReferenceObject <集合A> -DifferenceObject <集合B>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Property`** | 指定对象比较属性 |
| **`-IncludeEqual`** | **显示相同项** |

**典型示例：**

```powershell
Compare-Object (Get-Content ./old.txt) (Get-Content ./new.txt)
```

**注意事项：** `<=` 表示只在参考集合中，`=>` 表示只在差异集合中；不是保留全部上下文、逐字符对比的 diff 工具。空文件等边界需处理空集合。

---

### 3.7 `Get-FileHash`

**作用：** 计算文件哈希以验证内容一致性。

**语法：**

```powershell
Get-FileHash -Path <文件> [-Algorithm SHA256]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Algorithm`** | 哈希算法，**默认 SHA256** |

**典型示例：**

```powershell
Get-FileHash ./app.jar -Algorithm SHA256
```

**注意事项：** 比较可信来源提供的哈希可以检查完整性；哈希本身不证明文件来源可信。

> [!EXAMPLE] **核对两份 JAR 的内容是否一致**
> 在 PowerShell 中比较 `(Get-FileHash ./app.jar).Hash -eq (Get-FileHash ./backup/app.jar).Hash`。返回 `$true` 表示两个文件的 SHA-256 相同，适合核对复制前后的产物。

---

## 4. 进程与系统资源

### 4.1 `Get-Process`

**作用：** 查看当前进程快照及其资源信息。

**语法：**

```powershell
Get-Process [-Name <名称>] [-Id <PID>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Name`** | 按进程名匹配，**可用通配符** |
| **`-Id`** | 按 PID **精确查找** |
| `-IncludeUserName` | 显示进程所属用户，**可能需要管理员权限** |

**典型示例：**

```powershell
Get-Process
Get-Process -Name java
Get-Process -Id $PID
Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 Id,ProcessName,CPU,WorkingSet64
Get-Process -Name java | Select-Object Id,ProcessName,Path,StartTime
```

**注意事项：** 访问部分系统进程的详细属性可能需要更高权限。没有匹配进程时可能报错，不表示 Get-Process 本身损坏。

#### 4.1.1 如何解读进程输出

```text
 Id ProcessName CPU WorkingSet64
 -- ----------- --- ------------
8420 java        92    536870912
9136 pwsh         5     94371840
```

| 字段 | 含义 | 常见误区 |
| --- | --- | --- |
| Id | 进程 PID | PID 会被系统复用 |
| CPU | 进程累计 CPU 时间（秒） | 不是当前 CPU 使用率百分比 |
| WorkingSet64 | 当前驻留物理内存的工作集大小（字节） | 包含可能共享的页面，不等于独占内存 |
| PrivateMemorySize64 | 进程私有内存分配量（字节） | 不等于实际驻留 RAM |
| Handles | 进程持有的句柄数 | 不是线程数 |

> [!EXAMPLE]
> 示例中 java 的 CPU=92 意味着累计使用约 92 秒 CPU 时间，而不是占用率 92%。工作集约 512 MiB。查看实时变化使用任务管理器或性能计数器；不能仅凭累计 CPU 时间判断当前负载。

---

### 4.2 `Stop-Process`

**作用：** 结束指定进程。

**语法：**

```powershell
Stop-Process -Id <PID> [-WhatIf] [-Confirm]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Id`** | 指定 PID，**优先使用** |
| `-Name` | 按名称，**可能同时匹配多个进程** |
| **`-Force`** | 抑制某些确认，**不提升权限** |
| **`-WhatIf`** | 预览 |

**典型示例：**

```powershell
# 示例 PID，实际使用前重新确认
Get-Process -Id 8420
Stop-Process -Id 8420 -WhatIf
# 如果确认可以终止，再执行实际停止命令
```

> [!WARNING] **停止 Java 进程**
> 不是 Java 应用的优雅关闭机制。优先通过 IDE、服务管理器或前台 Ctrl+C 停止；强制结束可能丢失数据或中断事务。

---

### 4.3 `Start-Process`

**作用：** 启动程序或新的进程。

**语法：**

```powershell
Start-Process -FilePath <程序> [-ArgumentList <参数>] [-WorkingDirectory <目录>] [-Wait]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-ArgumentList`** | 传递启动参数 |
| `-WorkingDirectory` | 设置工作目录 |
| **`-Wait`** | **等待进程退出** |
| `-PassThru` | 返回进程对象 |
| `-Verb RunAs` | 请求以**管理员身份**启动（Windows） |

**典型示例：**

```powershell
Start-Process notepad.exe
Start-Process -FilePath java.exe -ArgumentList '-version' -NoNewWindow -Wait
```

> [!TIP] **能直接运行就不必用 Start-Process**
> 直接运行 `java -version` 通常更简单。`Start-Process` 的参数字符串涉及引号转义；不要将未经验证的用户输入拼成命令。

---

### 4.4 `Get-CimInstance`

**作用：** 查询 Windows 系统、硬件或进程的管理信息。

**语法：**

```powershell
Get-CimInstance -ClassName <CIM类> [-Filter <WQL条件>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-ClassName`** | CIM 类名 |
| **`-Filter`** | **WQL 筛选条件** |
| `-Property` | 指定要获取的属性 |

**典型示例：**

```powershell
# 查询进程启动命令和父 PID（可能包含敏感参数）
Get-CimInstance Win32_Process -Filter "Name = 'java.exe'" | Select-Object ProcessId,ParentProcessId,CommandLine
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,LastBootUpTime
```

> [!NOTE]
> 命令行参数可能包含密码或令牌，分享结果前脱敏。部分属性受权限影响。

> [!EXAMPLE] **同名 Java 进程可按启动参数区分**
> `Get-CimInstance Win32_Process -Filter "Name = 'java.exe'" | Select-Object ProcessId,CommandLine` 可按 PID 对照 JAR 或端口参数。命令行若带凭据，分享排查记录前先遮盖。

---

### 4.5 `Get-Counter`

**作用：** 采集 Windows 性能计数器，观察 CPU 等实时变化。

**语法：**

```powershell
Get-Counter -Counter <计数器路径> [-SampleInterval <秒>] [-MaxSamples <次数>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-ListSet`** | 列出计数器集合 |
| **`-SampleInterval`** | 采样间隔（秒） |
| `-MaxSamples` | 采样次数 |
| **`-Continuous`** | **持续采样**，Ctrl+C 停止 |

**典型示例：**

```powershell
# 以下计数器路径为英文 Windows 示例
Get-Counter -Counter '\Processor(_Total)\% Processor Time' -SampleInterval 2 -MaxSamples 5
Get-Counter -ListSet *
```

**注意事项：** 计数器名称可能随系统语言变化。若报找不到计数器，应先查询本机集合及路径。简单实时监控也可用 `taskmgr.exe`。

---

## 5. 网络通信、端口与 HTTP

### 5.1 `Get-NetTCPConnection`

**作用：** 查看本机 TCP 监听端口与连接状态。

**语法：**

```powershell
Get-NetTCPConnection [-LocalPort <端口>] [-State <状态>] [-OwningProcess <PID>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-LocalPort`** | **本机**端口 |
| `-RemotePort` | **对端**端口 |
| `-LocalAddress` | 本地地址 |
| **`-State`** | Listen、Established、TimeWait 等 |
| **`-OwningProcess`** | 所属进程 PID |

**典型示例：**

```powershell
# 查看监听中的 TCP 端口
Get-NetTCPConnection -State Listen
# 查询 8080 是否存在监听
Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue
# 查询 java 进程对应连接（示例 PID）
Get-NetTCPConnection -OwningProcess 8420
```

**注意事项：** 对应 Linux `ss -lntp` 的部分用途。它查看的是 Windows 网络栈；WSL2 内部和容器内部的监听情况需要在相应环境检查。无匹配时可能产生查询错误；权限或模块问题也需单独排除。

#### 5.1.1 监听地址与连接状态

```text
LocalAddress LocalPort RemoteAddress RemotePort State       OwningProcess
------------ --------- ------------- ---------- -----       -------------
127.0.0.1         8080 0.0.0.0                0 Listen               8420
0.0.0.0           8081 0.0.0.0                0 Listen               9136
::                8082 ::                     0 Listen              10432
127.0.0.1         8080 127.0.0.1          52135 Established          8420
```

| 地址或状态 | 解释 |
| --- | --- |
| `127.0.0.1` | IPv4 回环地址，只绑定本机回环接口 |
| `0.0.0.0` | IPv4 通配绑定，监听所有本地 IPv4 接口 |
| `::` | IPv6 通配绑定，是否同时接受 IPv4 取决于套接字配置 |
| `Listen` | 等待连接 |
| `Established` | 已建立 TCP 连接 |
| `TimeWait` | TCP 关闭后的等待状态，不等于应用仍在监听 |

监听所有地址不等于任何网络都能访问：防火墙、路由、WSL 网络模式、容器端口发布等都会影响可达性。

#### 5.1.2 根据端口反查进程

```powershell
Get-NetTCPConnection -LocalPort 8080 -State Listen |
    Select-Object LocalAddress,LocalPort,OwningProcess
# 使用上一步查到的 PID，而不是固定照抄示例值
Get-Process -Id 8420
```

若同一端口出现多条记录，应区分 IPv4/IPv6、绑定地址和状态，不要假定每条记录代表不同的应用。

> [!NOTE] **本地端口和远端端口是两列**
> 排查「本机 8080 被谁占用」时，以 `LocalPort` 和 `Listen` 为筛选条件。若 8080 只出现在 `RemotePort`，这条记录表示本机连接的对端使用了 8080。

---

### 5.2 `Get-NetUDPEndpoint`

**作用：** 查看 UDP 端点及所属进程。

**语法：**

```powershell
Get-NetUDPEndpoint [-LocalPort <端口>] [-OwningProcess <PID>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-LocalPort`** | 按本地端口过滤 |
| `-OwningProcess` | 按 PID 过滤 |

**典型示例：**

```powershell
Get-NetUDPEndpoint -LocalPort 53
```

> [!NOTE] **UDP 没有连接状态**
> UDP 没有 TCP 的 `Listen`、`Established` 等连接状态。

---

### 5.3 `netstat.exe`

**作用：** 用 Windows 原生命令查看网络连接与 PID。

**语法：**

```powershell
netstat.exe -ano
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-a`** | 显示连接及监听端口 |
| **`-n`** | 以**数字**显示地址与端口 |
| **`-o`** | 显示 PID |
| `-b` | 显示关联可执行文件，**通常需要管理员权限**且可能较慢 |

**典型示例：**

```powershell
netstat.exe -ano
netstat.exe -ano | Select-String ':8080\s' 
```

> [!NOTE] **文本搜索会命中远端端口**
> 应检查 Local Address、Foreign Address 和 State 列。TCP 精确过滤优先使用 `Get-NetTCPConnection`。

---

### 5.4 `Test-NetConnection`

**作用：** 检查到目标地址的网络连通性及 TCP 端口。

**语法：**

```powershell
Test-NetConnection -ComputerName <主机> [-Port <端口>] [-InformationLevel Detailed|Quiet]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| `-ComputerName` | 主机名或 IP |
| **`-Port`** | 测试 **TCP 端口** |
| **`-InformationLevel`** | 详细输出或**仅布尔结果** |

**典型示例：**

```powershell
Test-NetConnection localhost -Port 8080
Test-NetConnection example.com -Port 443 -InformationLevel Detailed
Test-NetConnection 127.0.0.1 -Port 3306 -InformationLevel Quiet
```

> [!IMPORTANT]
> 端口测试只证明 TCP 连接能否建立，不证明 HTTP、MySQL 或其他应用协议正常。此命令不是通用 UDP 探测工具。

#### 5.4.1 输出解读

模拟输出：

```text
ComputerName     : localhost
RemoteAddress    : 127.0.0.1
RemotePort       : 8080
TcpTestSucceeded : True
```

- 返回 `True` 表示 TCP 连接成功，下一步可用 `curl.exe` 等工具检查应用协议。Ping 不通但 TCP 通也可能是正常现象。
- 返回 `False` 时，可排查监听、目标地址、路由和防火墙。单凭这个结果无法判断应用是否崩溃。

---

### 5.5 `Get-NetIPConfiguration`

**作用：** 查看网络接口、IP、默认网关和 DNS 配置。

**语法：**

```powershell
Get-NetIPConfiguration [-All] [-Detailed]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-All`** | 包含更多接口，**包括部分虚拟或断开接口** |
| `-Detailed` | 显示详细信息 |

**典型示例：**

```powershell
Get-NetIPConfiguration
Get-NetIPConfiguration -All
```

**注意事项：** 存在 WSL、Docker、VPN 虚拟网卡时，应根据接口及实际路由判断，不要随意选择第一个 IP。

---

### 5.6 `ipconfig.exe`

**作用：** 查看 Windows 网络配置。

**语法：**

```powershell
ipconfig.exe [/all]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`/all`** | 详细网卡、DNS、DHCP 等信息 |
| `/displaydns` | 查看 DNS 客户端缓存 |
| **`/flushdns`** | 清除 DNS 客户端缓存，**可能需要权限** |

**典型示例：**

```powershell
ipconfig.exe
ipconfig.exe /all
ipconfig.exe /displaydns
```

**注意事项：** 清除 DNS 缓存不是通用修复手段；它不会改变 DNS 服务器配置。

---

### 5.7 `Get-NetRoute`

**作用：** 查看路由表。

**语法：**

```powershell
Get-NetRoute [-AddressFamily IPv4|IPv6]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-DestinationPrefix`** | 按目标网络前缀过滤 |
| `-InterfaceIndex` | 按接口索引过滤 |
| **`-AddressFamily`** | IPv4 或 IPv6 |

**典型示例：**

```powershell
Get-NetRoute -AddressFamily IPv4
Get-NetRoute -DestinationPrefix '0.0.0.0/0' 
```

**注意事项：** 存在多条默认路由时，实际路由选择还与目标前缀匹配、路由和接口 metric 有关。

---

### 5.8 `Resolve-DnsName`

**作用：** 查询 DNS 记录。

**语法：**

```powershell
Resolve-DnsName -Name <域名> [-Type A|AAAA|CNAME|MX] [-Server <DNS服务器>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Type`** | 记录类型 |
| **`-Server`** | **指定 DNS 服务器** |
| `-DnsOnly` | 只使用 DNS 查询 |

**典型示例：**

```powershell
Resolve-DnsName example.com -Type A
Resolve-DnsName example.com -Type AAAA
```

**注意事项：** DNS 成功不等于服务可达；解析失败时比较域名拼写、DNS 配置和网络状态。

---

### 5.9 `ping.exe`

**作用：** 通过 ICMP Echo 检查对端是否回应。

**语法：**

```powershell
ping.exe [-n <次数>] <地址>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-n`** | 发送次数 |
| **`-t`** | **持续发送**，Ctrl+C 停止 |
| `-4` | 使用 IPv4 |
| `-6` | 使用 IPv6 |

**典型示例：**

```powershell
ping.exe -n 4 127.0.0.1
ping.exe -n 4 example.com
```

> [!WARNING] **ICMP 不通不等于 TCP 不可用**
> Windows 参数也不同于 Linux 的 `ping -c`；ICMP 被过滤时不能据此判断 TCP 不可用。

---

### 5.10 `tracert.exe`

**作用：** 观察到目标地址的部分网络路径。

**语法：**

```powershell
tracert.exe [-d] <地址>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-d`** | **不反向解析**路由节点名称 |
| `-h` | 最大跃点数 |

**典型示例：**

```powershell
tracert.exe -d example.com
```

**注意事项：** 中间节点出现星号可能只是没有回复探测，不必然表示该节点丢弃正常业务流量。

---

### 5.11 `Invoke-WebRequest`

**作用：** 发送 HTTP 请求并查看响应对象或下载文件。

**语法：**

```powershell
Invoke-WebRequest -Uri <URL> [-Method Get|Head|Post] [-OutFile <路径>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Method`** | HTTP 方法 |
| **`-Headers`** | 请求头哈希表 |
| `-Body` | 请求体 |
| `-ContentType` | 请求体媒体类型 |
| `-OutFile` | 保存响应内容 |
| **`-SkipHttpErrorCheck`** | 允许返回 HTTP 错误响应供检查（**PowerShell 7**） |

**典型示例：**

```powershell
$r = Invoke-WebRequest -Uri 'http://localhost:8080/' -SkipHttpErrorCheck
$r.StatusCode
$r.Headers
$r.Content
# 仅请求响应头（服务必须支持 HEAD）
Invoke-WebRequest -Uri 'http://localhost:8080/' -Method Head -SkipHttpErrorCheck
```

**注意事项：** 默认 HTTP 4xx/5xx 会触发错误；`-SkipHttpErrorCheck` 不会跳过 DNS、TCP 或 TLS 错误。不要把 HTTP 状态码当作网络连通性测试的唯一依据。

> [!TIP] **同时记录状态码、响应头和响应体**
> 使用本节示例中的 `$r` 分别读取 `StatusCode`、`Headers` 和 `Content`。例如看到 `301` 或 `302` 且希望检查第一跳时，可用 `curl.exe -i` 发出请求，省略 `-L` 后查看 `Location`。

---

### 5.12 `Invoke-RestMethod`

**作用：** 调用 REST API，自动反序列化常见 JSON/XML 响应。

**语法：**

```powershell
Invoke-RestMethod -Uri <URL> [-Method <方法>] [-Body <内容>] [-ContentType <类型>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| `-Headers` | 设置请求头 |
| **`-Method`** | GET、POST 等 |
| **`-Body`** | 请求体 |
| `-ContentType` | 媒体类型 |

**典型示例：**

```powershell
# GET 示例：需实际应用提供此接口
Invoke-RestMethod -Uri 'http://localhost:8080/api/students'
# POST 示例：在测试环境、确认接口可写之后使用
$body = @{ name = 'demo'; age = 20 } | ConvertTo-Json
# Invoke-RestMethod -Uri 'http://localhost:8080/api/students' -Method Post -Body $body -ContentType 'application/json' 
```

**注意事项：** JSON 请求体建议显式 `ConvertTo-Json` 并声明类型。接口路径是示例；不要将真实令牌写入笔记或命令历史。

---

### 5.13 `curl.exe`

**作用：** 调用原生 curl，快速检查 HTTP 请求与响应。

**语法：**

```powershell
curl.exe [选项] <URL>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-I`** | 发送 HEAD 请求 |
| **`-i`** | 在响应体前显示 HTTP 状态行和响应头 |
| `-X` | 显式指定请求方法，如 `POST` 或 `PATCH` |
| `-H` | 设置请求头。发送普通 JSON 时可按接口约定设置 `Content-Type: application/json` |
| `--data-binary` | 发送请求体。值为 `@-` 时从标准输入读取数据 |
| **`-v`** | 详细连接与协议**调试信息** |
| `--connect-timeout` | 连接阶段超时（秒） |
| `--max-time` | 整个请求最大时长（秒） |
| `-o` | 保存响应内容 |
| `-f` | HTTP 400 及以上状态通常作为**失败处理** |

只加 `-i` 时，curl 仍默认发送 `GET`。使用 `--data-binary` 时默认发送 `POST`，需要用 `PATCH` 时可加 `-X PATCH`。[curl 手册](https://curl.se/docs/manpage.html)

**典型示例：**

```powershell
curl.exe -i http://localhost:8080/
curl.exe -v --connect-timeout 5 --max-time 15 http://localhost:8080/
curl.exe -I https://example.com
```

> [!TIP]
> 显式使用 `curl.exe` 可避免 Windows PowerShell 5.1 中的 curl 别名问题。`-v` 可能输出敏感请求头，分享日志前脱敏；不要为了证书错误习惯性使用 `-k`。

---

## 6. 环境变量与开发工具

### 6.1 `Get-ChildItem Env:`

**作用：** 枚举当前进程的环境变量。

**语法：**

```powershell
Get-ChildItem Env:
```

**典型示例：**

```powershell
Get-ChildItem Env:
$env:JAVA_HOME
$env:PATH -split ';' 
```

> [!WARNING] **环境变量是进程视角**
> 不等于注册表中的最新设置；全量输出可能含秘密，避免直接分享。

---

### 6.2 `$env:`

**作用：** 读取、设置当前 PowerShell 进程的环境变量（变量语法）。

**语法：**

```powershell
$env:<名称> = <字符串>
```

**典型示例：**

```powershell
# 临时测试变量，仅影响当前进程及之后启动的子进程
$env:MY_APP_ENV = 'dev'
$env:MY_APP_ENV
Remove-Item Env:MY_APP_ENV
```

**注意事项：** 不会直接改变用户或系统持久配置。已启动的其他终端、IDE、服务不随之自动更新。

#### 6.2.1 持久环境变量与生效范围

| 范围 | 作用 | 生效 |
| --- | --- | --- |
| Process | 当前进程环境块 | 当前进程及后续继承它的子进程 |
| User | 当前用户持久配置 | 通常新启动、获得更新环境的应用进程 |
| Machine | 系统级持久配置 | 通常新启动、获得更新环境的应用进程；修改一般需要管理员权限 |

```powershell
# 分别读取三个范围内的值
[Environment]::GetEnvironmentVariable('JAVA_HOME', 'Process')
[Environment]::GetEnvironmentVariable('JAVA_HOME', 'User')
[Environment]::GetEnvironmentVariable('JAVA_HOME', 'Machine')
# 示例：持久写入自定义用户变量，不覆盖 PATH
[Environment]::SetEnvironmentVariable('MY_APP_ENV', 'dev', 'User')
# 当前终端需要立即使用时，单独设置进程变量
$env:MY_APP_ENV = 'dev'
# 删除示例持久变量（如确实不再需要）
[Environment]::SetEnvironmentVariable('MY_APP_ENV', $null, 'User')
```

环境变量修改后，已运行 IDE/终端宿主的子进程可能仍继承旧值，应完整重启相关应用再验证。不要直接把整个 `$env:PATH` 写入 User 或 Machine 范围，会混入其他范围的路径并可能破坏配置。

> [!WARNING] **改了环境变量后从实际启动位置验证**
> 在启动项目的同一个终端查看 `$env:JAVA_HOME` 和 `(Get-Command java).Source`。终端结果正确但 IDE 仍运行旧版本时，还要检查 IDE 的项目 JDK 与运行配置。

---

### 6.3 `where.exe`

**作用：** 在当前目录及 PATH 等搜索范围查找可执行文件。

**语法：**

```powershell
where.exe <程序名称>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`/R`** | 从指定目录**递归查找**，可能较慢 |

**典型示例：**

```powershell
where.exe java
where.exe mvn
where.exe python
```

> [!WARNING] **`where` 不是 `where.exe`**
> 在 PowerShell 中，`where` 通常是 `Where-Object` 的别名，查找可执行文件需写 `where.exe`。它不能完整表示 PowerShell 的别名和函数解析规则；优先结合 `Get-Command -All`。

#### 6.3.1 JAVA_HOME 正确但 Java 版本错误

```powershell
$env:JAVA_HOME
$env:PATH -split ';'
Get-Command java -All
where.exe java
java -version
# 直接验证 JAVA_HOME 所指 JDK（前提：路径有效）
& (Join-Path $env:JAVA_HOME 'bin/java.exe') -version
```

`JAVA_HOME` 是许多开发工具使用的变量；执行 `java` 并不保证自动使用它。应比较命令的解析结果、PATH 优先顺序及 IDE/Maven 自己的 JDK 配置。不要先卸载所有 JDK，也不要盲目重置 PATH。

---

## 7. Windows 服务、权限与安全

### 7.1 `Get-Service`

**作用：** 查询 Windows 服务及其运行状态。

**语法：**

```powershell
Get-Service [-Name <服务名>] [-DisplayName <显示名>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Name`** | 内部服务名，**可通配** |
| `-DisplayName` | 显示名称 |
| `-DependentServices` | 依赖该服务的服务 |
| `-RequiredServices` | 该服务依赖的服务 |

**典型示例：**

```powershell
Get-Service
Get-Service -Name '*mysql*'
Get-Service | Where-Object Status -eq Running
```

**注意事项：** 服务名不一定等于进程名或显示名；服务停止也不一定表示应用没有以其他方式运行。

---

### 7.2 `Start-Service`

**作用：** 请求启动指定 Windows 服务。

**语法：**

```powershell
Start-Service -Name <服务名> [-WhatIf]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Name`** | 内部服务名 |
| **`-WhatIf`** | 预览操作 |

**典型示例：**

```powershell
# 示例名，以实际查询结果为准
Get-Service -Name MySQL80
Start-Service -Name MySQL80 -WhatIf
```

**注意事项：** 一般需相应服务控制权限；启动服务不等于应用已经准备好接收业务请求。

---

### 7.3 `Stop-Service`

**作用：** 请求停止 Windows 服务。

**语法：**

```powershell
Stop-Service -Name <服务名> [-WhatIf]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Force`** | 可能停止**存在依赖服务**的目标，需谨慎 |
| **`-WhatIf`** | 预览 |

**典型示例：**

```powershell
Get-Service -Name MySQL80 -DependentServices
Stop-Service -Name MySQL80 -WhatIf
```

**注意事项：** 停止数据库、网络或系统关键服务会影响其他应用。优先确认依赖和影响范围。

---

### 7.4 `Restart-Service`

**作用：** 请求停止并重新启动服务。

**语法：**

```powershell
Restart-Service -Name <服务名> [-WhatIf]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-WhatIf`** | 预览重启 |
| **`-Force`** | 某些依赖情形下**强制操作**，谨慎使用 |

**典型示例：**

```powershell
Restart-Service -Name MySQL80 -WhatIf
```

**注意事项：** 重启会中断连接，不能替代定位根因。Docker 容器使用 Docker 的生命周期命令，而不是按名称猜测 Windows 服务。

> [!WARNING] **重启服务前先保留故障线索**
> 先记录 `Get-Service -Name MySQL80` 的状态和故障时间，再查看相应应用日志或 Windows 事件日志。重启可能中断连接，也会改变用于判断根因的现场状态。

---

### 7.5 `Get-WinEvent`

**作用：** 读取 Windows 事件日志。

**语法：**

```powershell
Get-WinEvent -FilterHashtable <筛选条件> [-MaxEvents <数量>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| `-LogName` | 日志名称，如 System、Application |
| **`-FilterHashtable`** | 按日志、级别、时间等在**查询时筛选** |
| **`-MaxEvents`** | 最多返回的事件数 |

**典型示例：**

```powershell
Get-WinEvent -FilterHashtable @{ LogName='System'; Level=2; StartTime=(Get-Date).AddHours(-2) } -MaxEvents 20 |
    Select-Object TimeCreated,Id,ProviderName,Message
```

**注意事项：** Level=2 表示 Error；日志可能没有匹配项或需要权限。Windows 事件日志与应用自己的 app.log 是不同来源。

> [!TIP] **事件日志先按时间和来源缩小范围**
> 记下故障的发生时间，先用 `StartTime` 缩小查询窗口，再结合 `ProviderName`、`Id` 和 `Message` 判断事件是否与目标服务有关。

---

### 7.6 `whoami.exe`

**作用：** 确认当前 Windows 用户、组及令牌信息。

**语法：**

```powershell
whoami.exe [/user | /groups | /priv]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`/user`** | 当前用户及 **SID** |
| **`/groups`** | 当前令牌中的组信息 |
| `/priv` | 当前令牌的权限信息 |

**典型示例：**

```powershell
whoami.exe
whoami.exe /groups
```

> [!IMPORTANT] **在 Administrators 组不等于已提权**
> 属于 Administrators 组不一定表示当前进程已经通过 UAC 提权。不要只根据用户名判断权限。

---

### 7.7 `Get-Acl`

**作用：** 查看文件或目录的访问控制列表及所有者。

**语法：**

```powershell
Get-Acl -Path <路径>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-LiteralPath`** | 按字面路径解析 |

**典型示例：**

```powershell
Get-Acl ./application.yml
(Get-Acl ./application.yml).Access | Format-Table IdentityReference,FileSystemRights,AccessControlType,IsInherited
```

**注意事项：** Windows ACL 按用户/组、允许/拒绝、继承等规则表达权限，不是 Linux chmod 的简单数字映射。列表不是对所有实际访问场景的最终有效权限计算。

---

### 7.8 `icacls.exe`

**作用：** 查看 Windows 文件系统 ACL，也可以修改权限。

**语法：**

```powershell
icacls.exe <路径>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`/T`** | **递归处理**子项，可能很慢 |
| **`/save`** | 保存 ACL 供后续恢复（**需配合路径和文件参数**） |

**典型示例：**

```powershell
icacls.exe .
icacls.exe ./application.yml
```

**注意事项：** 此笔记仅推荐查询用法。不要为了解决 Access Denied 就对项目或系统目录授予 Everyone 完全控制；先确认运行身份、目标路径和继承权限。

---

### 7.9 `Get-NetFirewallProfile`

**作用：** 查看 Windows 防火墙配置文件状态。

**语法：**

```powershell
Get-NetFirewallProfile [-Name Domain|Private|Public]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Name`** | 指定**网络配置文件** |

**典型示例：**

```powershell
Get-NetFirewallProfile | Select-Object Name,Enabled,DefaultInboundAction,DefaultOutboundAction
```

**注意事项：** 仅查看配置不改变防火墙。防火墙开启不等于某端口被阻止，仍需查具体规则及网络配置文件。

---

### 7.10 `Get-NetFirewallRule`

**作用：** 查询防火墙规则。

**语法：**

```powershell
Get-NetFirewallRule [-Enabled True|False] [-Direction Inbound|Outbound]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-DisplayName`** | 按显示名匹配 |
| **`-Enabled`** | 筛选启用状态 |
| **`-Direction`** | **入站或出站** |
| `-PolicyStore` | 指定规则策略存储 |

**典型示例：**

```powershell
Get-NetFirewallRule -Enabled True -Direction Inbound -PolicyStore ActiveStore |
    Select-Object -First 20 DisplayName,Action,Profile
# 查看一个示例规则关联的端口过滤条件
Get-NetFirewallRule -DisplayName 'My App' | Get-NetFirewallPortFilter
```

**注意事项：** 规则显示名不一定含端口，查询端口要结合端口过滤器、应用、地址和网络配置文件；不要通过全局关闭防火墙来解决访问问题。

---

### 7.11 `Get-ExecutionPolicy`

**作用：** 查询 PowerShell 脚本执行策略。

**语法：**

```powershell
Get-ExecutionPolicy [-List] [-Scope <范围>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-List`** | 列出**各范围策略** |
| `-Scope` | 查看指定范围 |

**典型示例：**

```powershell
Get-ExecutionPolicy
Get-ExecutionPolicy -List
```

**注意事项：** 执行策略不是安全边界，也不等于 NTFS 权限或管理员权限。组策略优先级更高。

> [!IMPORTANT] **先确认是哪一级策略生效**
> `Get-ExecutionPolicy -List` 显示每个范围的设置，直接执行 `Get-ExecutionPolicy` 会显示有效策略。若 `MachinePolicy` 或 `UserPolicy` 已配置，应以组织组策略为准。

---

### 7.12 `Set-ExecutionPolicy`

**作用：** 修改指定范围内的执行策略。

**语法：**

```powershell
Set-ExecutionPolicy -ExecutionPolicy <策略> -Scope <范围>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Scope Process`** | **仅当前会话** |
| `-Scope CurrentUser` | 当前用户持久配置 |
| **`-Scope LocalMachine`** | 系统范围，**通常需要管理员权限** |

**典型示例：**

```powershell
# 示例：仅在确认脚本可信且本机策略允许时按需设置
# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
Get-ExecutionPolicy -List
```

> [!WARNING] **执行策略不是安全边界**
> RemoteSigned 对标记为来自互联网的脚本要求可信签名等条件；它不是代码安全检查。不要默认设置 Bypass/Unrestricted，更不要违反组织策略。

---

## 8. 磁盘与系统信息

### 8.1 `Get-PSDrive`

**作用：** 查看 PowerShell 驱动器与文件系统空间。

**语法：**

```powershell
Get-PSDrive [-PSProvider FileSystem]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-PSProvider`** | 筛选提供程序 |
| **`-Name`** | 指定驱动器名称 |

**典型示例：**

```powershell
Get-PSDrive -PSProvider FileSystem
Get-PSDrive -Name C
```

> [!NOTE] **驱动器不等于物理磁盘**
> 文件系统驱动器的 Used、Free 用于了解盘空间；`Env:`、`Registry` 等非文件系统驱动器不是物理磁盘。

---

### 8.2 `Get-Volume`

**作用：** 查询 Windows 卷、容量和剩余空间。

**语法：**

```powershell
Get-Volume [-DriveLetter <盘符>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-DriveLetter`** | 盘符，**不带冒号** |
| `-FileSystemLabel` | 按卷标过滤 |

**典型示例：**

```powershell
Get-Volume
Get-Volume -DriveLetter C | Select-Object DriveLetter,FileSystem,Size,SizeRemaining,HealthStatus
```

> [!NOTE] **卷容量不等于磁盘容量**
> 卷容量不等于整个物理磁盘容量；也不等于 WSL2 文件系统内部可用空间。

> [!EXAMPLE] **把剩余空间换算为 GiB**
> `[math]::Round((Get-Volume -DriveLetter C).SizeRemaining / 1GB, 2)` 会把 C 盘剩余字节换算成 GiB，便于记录清理前后的变化。

---

### 8.3 `Get-Disk`

**作用：** 查看 Windows 识别的磁盘。

**语法：**

```powershell
Get-Disk [-Number <编号>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Number`** | 磁盘编号 |

**典型示例：**

```powershell
Get-Disk | Select-Object Number,FriendlyName,PartitionStyle,Size,HealthStatus
```

**注意事项：** 仅查询。不要随意初始化、清除或格式化磁盘。

---

### 8.4 `Get-ComputerInfo`

**作用：** 查询 Windows 版本及系统信息。

**语法：**

```powershell
Get-ComputerInfo [-Property <属性>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Property`** | 指定属性，**减少输出** |

**典型示例：**

```powershell
Get-ComputerInfo -Property WindowsProductName,OsName,OsVersion,OsArchitecture
```

**注意事项：** 全面查询可能较慢；仅需某一属性时指定 Property。

#### 8.4.1 查看目录文件大小与内存

`Get-Volume` 看卷空间，`Get-ChildItem + Measure-Object` 统计目录中可枚举的文件长度：

```powershell
$sum = (Get-ChildItem ./target -Recurse -File -Force | Measure-Object Length -Sum).Sum
'{0:N2} MiB' -f ($sum / 1MB)
```

这不是精确磁盘占用：权限导致漏计、压缩、稀疏文件、硬链接等都会造成差异。`1MB` 在 PowerShell 数值后缀中是 1,048,576 字节，即 MiB。

```powershell
Get-CimInstance Win32_OperatingSystem |
    Select-Object @{n='TotalGiB';e={[math]::Round($_.TotalVisibleMemorySize / 1MB,2)}},
                  @{n='FreeGiB';e={[math]::Round($_.FreePhysicalMemory / 1MB,2)}}
```

这里 CIM 原始内存值以 KiB 计，除以 1,048,576 得 GiB；FreePhysicalMemory 不能代替所有内存压力指标，也不能直接与 Linux `free` 的 available 列划等号。Windows 与 WSL2 的内存视图不同。

---

## 9. 对象管道与数据处理速查

详细原理、脚本、函数、异常处理见同目录 [对象管道与脚本.md](./对象管道与脚本.md)，本章只保留常用写法。

### 9.1 `Get-Member`

**作用：** 检查对象的类型、属性和方法。

**语法：**

```powershell
<命令> | Get-Member
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-MemberType`** | 按成员类型过滤 |
| `-Name` | 按成员名称过滤 |

**典型示例：**

```powershell
Get-Process -Id $PID | Get-Member
Get-Process -Id $PID | Get-Member -MemberType Property
```

---

### 9.2 `Where-Object`

**作用：** 根据条件筛选对象。

**语法：**

```powershell
<命令> | Where-Object { <条件> }
```

**典型示例：**

```powershell
Get-Process | Where-Object { $_.WorkingSet64 -gt 500MB }
Get-Service | Where-Object Status -eq Running
```

> [!TIP] **`$_` 与 `MB` 的含义**
> `$_` 表示当前管道对象；`500MB` 为 500 MiB。

---

### 9.3 `Select-Object`

**作用：** 选择对象属性或限制数量。

**语法：**

```powershell
<命令> | Select-Object <属性> [-First <数量>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-First`** | 前 N 个 |
| `-Last` | 后 N 个 |
| **`-ExpandProperty`** | **展开**一个属性值 |
| `-Unique` | **去重** |

**典型示例：**

```powershell
Get-Process | Select-Object -First 5 Id,ProcessName
Get-ChildItem -File | Select-Object -ExpandProperty FullName
```

---

### 9.4 `Sort-Object`

**作用：** 根据属性排序。

**语法：**

```powershell
<命令> | Sort-Object <属性> [-Descending]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Descending`** | 降序 |
| `-Unique` | 排序并**去重** |

**典型示例：**

```powershell
Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 5 ProcessName,WorkingSet64
```

---

### 9.5 `Measure-Object`

**作用：** 统计对象数量或数值属性。

**语法：**

```powershell
<命令> | Measure-Object [-Property <属性>] [-Sum] [-Average]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Sum`** | 求和 |
| **`-Average`** | 平均值 |
| **`-Maximum`** | 最大值 |
| `-Minimum` | 最小值 |

**典型示例：**

```powershell
Get-ChildItem -File | Measure-Object
Get-ChildItem -File | Measure-Object Length -Sum -Average -Maximum
```

---

### 9.6 `Group-Object`

**作用：** 根据属性分组统计。

**语法：**

```powershell
<命令> | Group-Object <属性>
```

**典型示例：**

```powershell
Get-Process | Group-Object ProcessName | Sort-Object Count -Descending | Select-Object -First 10 Count,Name
```

---

### 9.7 `Format-Table`

**作用：** 将对象格式化为适合终端阅读的表格。

**语法：**

```powershell
<命令> | Format-Table <属性> [-AutoSize]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-AutoSize`** | 根据内容调整列宽，**可能需要缓冲** |
| `-Wrap` | 允许**长内容换行** |

**典型示例：**

```powershell
Get-Process | Select-Object -First 10 | Format-Table Id,ProcessName,CPU -AutoSize
```

**注意事项：** 放在管道末尾。Format-Table 生成格式化记录而非原对象，不应放在 Export-Csv 或后续对象筛选之前。

> [!IMPORTANT] **在格式化前决定保留哪些字段**
> 先用 `Select-Object Id,ProcessName,CPU` 选属性。要在终端查看时接 `Format-Table`，要保存数据时直接接 `Export-Csv`。

---

### 9.8 `Export-Csv`

**作用：** 将对象属性导出为 CSV。

**语法：**

```powershell
<命令> | Export-Csv -Path <文件>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-NoTypeInformation`** | 不写类型信息，**PowerShell 7 默认如此** |
| **`-Encoding`** | 文件编码 |
| `-Append` | **追加** |

**典型示例：**

```powershell
Get-Process | Select-Object Id,ProcessName,CPU | Export-Csv ./processes.csv -NoTypeInformation -Encoding utf8
```

**注意事项：** 导出前选好属性，不要先 Format-Table。导出文件可能含敏感系统信息。

---

### 9.9 `Import-Csv`

**作用：** 读取 CSV 并将各行转换为对象。

**语法：**

```powershell
Import-Csv -Path <文件>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Delimiter`** | 指定分隔符 |
| `-Encoding` | 指定字符编码 |

**典型示例：**

```powershell
Import-Csv ./processes.csv | Select-Object -First 5
```

**注意事项：** CSV 导入属性通常为字符串，数值比较或排序前应显式转换类型。

> [!EXAMPLE] **导入 CSV 后按数值排序**
> `Import-Csv ./usage.csv | Sort-Object { [long]$_.Bytes } -Descending` 可按字节数排列包含整数 `Bytes` 列的 CSV。直接按字符串排序时，`100` 会排在 `20` 前面（升序）。

---

### 9.10 `ConvertTo-Json`

**作用：** 将 PowerShell 对象序列化为 JSON。

**语法：**

```powershell
<对象> | ConvertTo-Json [-Depth <深度>]
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-Depth`** | 控制嵌套序列化深度（**默认 2**） |
| `-Compress` | 压缩格式，**省略不必要空白** |

**典型示例：**

```powershell
@{name='demo'; settings=@{port=8080}} | ConvertTo-Json -Depth 5
```

**注意事项：** 嵌套过深可能导致内容不能完整表达；根据实际结构指定合理深度。

---

### 9.11 `ConvertFrom-Json`

**作用：** 将 JSON 文本解析成 PowerShell 对象。

**语法：**

```powershell
<JSON字符串> | ConvertFrom-Json
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`-AsHashtable`** | 转换为哈希表形式，**便于键访问** |

**典型示例：**

```powershell
$cfg = Get-Content ./config.json -Raw | ConvertFrom-Json
$cfg
```

**注意事项：** 应先获取完整 JSON 字符串；无效 JSON 会报错。

---

## 10. WSL2、Docker 与外部命令

这些是从 PowerShell 调用的外部程序，不是 PowerShell cmdlet。Docker 的镜像、容器、卷、网络原理仍在 Docker 专项笔记中学习。

### 10.1 `wsl.exe`

**作用：** 管理 WSL 发行版及运行状态。

**语法：**

```powershell
wsl.exe <选项>
```

**常用参数：**

| 参数 | 说明 |
| --- | --- |
| **`--list --verbose`** | 列出发行版、状态和 **WSL 版本** |
| **`--status`** | 查看 WSL 状态 |
| `--version` | 查看 WSL 组件版本（**取决于安装版本**） |
| **`-d`** | 指定发行版 |
| `--shutdown` | **关闭所有**运行的 WSL 发行版及 WSL 2 轻量虚拟机 |

**典型示例：**

```powershell
wsl.exe --list --verbose
wsl.exe --status
wsl.exe -d Ubuntu -- uname -a
wsl.exe -d Ubuntu -- ss -lnt
# 仅确认影响范围后再考虑执行：wsl.exe --shutdown
```

**注意事项：** shutdown 会中断 WSL 内的任务，也可能影响使用 WSL2 后端的 Docker Desktop；不要作为常规第一步。发行版名称以列表实际输出为准。

> [!CAUTION] **只需要停止一个 WSL 发行版时先确认名称**
> 用 `wsl.exe --list --verbose` 核对发行版。确认其中的任务可以中断后，可用 `wsl.exe --terminate Ubuntu` 停止指定发行版。`wsl.exe --shutdown` 会停止所有正在运行的发行版。

---

### 10.2 `docker`

**作用：** 检查 Docker CLI、Engine、容器和端口映射。

**语法：**

```powershell
docker <子命令> [选项]
```

**典型示例：**

```powershell
docker version
docker info
docker context show
docker ps
docker ps -a
docker port my-app
docker logs --tail 50 my-app
```

**注意事项：** 容器名 my-app 为示例。Docker CLI 可能连接其他 context 的 Engine；确认目标后再操作。Docker 端口发布与容器内部监听是两件事。

---

### 10.3 `java / mvn / git / python`

**作用：** 检查开发工具是否可调用、版本是否符合预期。

**语法：**

```powershell
<工具> <版本选项>
```

**典型示例：**

```powershell
java -version
javac -version
mvn -v
git --version
python --version
Get-Command java,mvn,git,python -All
```

**注意事项：** 版本输出可能来自 stderr（例如 Java），并不一定表示执行失败；外部程序退出码可用 `$LASTEXITCODE` 判断。

#### 10.3.1 调用外部程序常见问题

```powershell
# 路径包含空格时，用调用运算符执行
& 'C:/Program Files/Java/jdk-21/bin/java.exe' -version
# 当前目录的脚本或程序通常需要显式路径
# .\mvnw.cmd -v
# 外部程序退出后立即记录退出码
 git --version
$code = $LASTEXITCODE
$code
```

`$LASTEXITCODE` 主要记录原生命令等的退出码，不是所有 cmdlet 的统一错误码。PowerShell 错误处理细节见《对象管道与脚本》。不要执行从网络复制而未检查的脚本。

---

## 11. 综合故障排查索引

以下为快速选择命令的顺序，不是每个故障的固定答案；更完整的案例可另放《常见故障排查.md》。

### 11.1 Spring Boot 无法启动：端口已被占用

```powershell
Get-NetTCPConnection -LocalPort 8080 -State Listen
# 将示例 PID 替换为查到的 OwningProcess
Get-Process -Id 8420
```

> [!CAUTION] **先确认再结束进程**
> 确认进程身份、用途及是否可以停止，再决定优雅关闭旧应用或更改本应用端口。不要直接结束未知进程。

---

### 11.2 浏览器访问失败：区分 TCP 与 HTTP

```powershell
Get-NetTCPConnection -LocalPort 8080 -State Listen
Test-NetConnection 127.0.0.1 -Port 8080
curl.exe -i --max-time 10 http://127.0.0.1:8080/
```

| 结果 | 下一步 |
| --- | --- |
| 无监听 | 检查应用是否启动、实际端口与绑定地址、所在环境 |
| 有监听但 TCP 失败 | 检查目标地址、网络栈、路由及防火墙 |
| TCP 成功但 HTTP 404 | 检查 URL、上下文路径及路由 |
| TCP 成功但 HTTP 401/403 | 检查身份验证、授权或网关策略 |
| HTTP 502/504 | 查看代理及上游日志、地址、连通性和超时 |
| HTTP 500 | 查看应用日志和实际异常 |

> [!NOTE] **状态码不一定来自目标应用**
> HTTP 响应也可能来自代理，需确认返回者，不能据状态码直接断言根因。

---

### 11.3 Docker / WSL2 服务访问异常

```powershell
docker context show
docker ps
docker port my-app
wsl.exe -d Ubuntu -- ss -lnt
Test-NetConnection localhost -Port 8080
```

先确定应用运行在 Windows、WSL2 还是容器中，再检查其内部监听、端口发布/转发、宿主机访问路径。不同 WSL 网络模式下行为可能不同。

> [!NOTE] **先判断问题发生在哪一侧**
> 容器内请求失败时，先查应用监听、请求路径和应用日志。容器内访问成功但 Windows 侧失败时，优先检查端口发布、绑定地址或转发路径。

---

### 11.4 日志出现异常

```powershell
Get-Content ./logs/app.log -Tail 100
Select-String -Path ./logs/app.log -Pattern 'Exception|Caused by:|ERROR' -Context 2,8
```

按时间、请求标识及异常链定位根因，不要只保留第一条异常消息。

---

### 11.5 容量不足或进程占用资源

```powershell
Get-Volume -DriveLetter C
Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 Id,ProcessName,WorkingSet64
docker system df
```

先区分 Windows 卷空间、Docker 占用、进程工作集；三个指标不能相互替代。不要为了清空间盲目执行 Docker prune 或删除 WSL 虚拟磁盘。

---

### 11.6 相近命令的选择

| 任务 | 优先命令 | 区别 |
| --- | --- | --- |
| 看目录与找文件 | Get-ChildItem | 通过 Recurse、Filter 实现递归查找 |
| 看某文件属性 | Get-Item | 查询目标本身 |
| 看日志内容 / 搜日志 | Get-Content / Select-String | 读取与搜索 |
| 看进程 / 看服务 | Get-Process / Get-Service | 运行进程与服务控制管理对象 |
| 看本机端口 / 测远端端口 | Get-NetTCPConnection / Test-NetConnection | 本机状态与 TCP 实际连通性 |
| 查 DNS / 查 HTTP | Resolve-DnsName / curl.exe | 域名解析与应用协议 |
| 看磁盘空间 / 统计文件长度 | Get-Volume / Get-ChildItem + Measure-Object | 卷容量与目录文件长度之和 |
| 查看命令来源 | Get-Command / where.exe | PowerShell 命令解析与 Windows 文件搜索 |
| 导出可读文本 / 结构化数据 | Out-File / Export-Csv | 显示文本与对象属性 |

---

## 12. 官方参考与相关笔记

以下 Microsoft Learn 文档作为参数与机制的进一步核对入口：

- [PowerShell 文档](https://learn.microsoft.com/zh-cn/powershell/)
- [Microsoft.PowerShell.Management](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/)
- [Microsoft.PowerShell.Utility](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/)
- [Get-ChildItem](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/get-childitem?view=powershell-7)
- [Get-Process](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/get-process?view=powershell-7)
- [NetTCPIP 模块](https://learn.microsoft.com/en-us/powershell/module/nettcpip/)
- [Get-NetTCPConnection](https://learn.microsoft.com/en-us/powershell/module/nettcpip/get-nettcpconnection?view=windowsserver2025-ps)
- [Test-NetConnection](https://learn.microsoft.com/en-us/powershell/module/nettcpip/test-netconnection?view=windowsserver2025-ps)
- [环境变量](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_environment_variables?view=powershell-7)
- [执行策略](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_execution_policies?view=powershell-7)
- [Invoke-RestMethod](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/invoke-restmethod?view=powershell-7)
- [WSL 基本命令](https://learn.microsoft.com/zh-cn/windows/wsl/basic-commands)

相关本地笔记（按已约定目录）：

- [对象管道与脚本](./对象管道与脚本.md)：对象机制、语法与脚本设计。
- [Linux 与 PowerShell 命令对照表](../../Linux与PowerShell命令对照表.md)：跨平台快速对照。
- [Linux 命令大全](../../Linux/核心知识/Linux命令大全.md)：Linux 命令与相关原理。
