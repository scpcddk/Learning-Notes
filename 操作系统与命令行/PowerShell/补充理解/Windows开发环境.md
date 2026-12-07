# 03. Windows 开发环境

> 适用环境：Windows 10/11、PowerShell 7、WSL2（Ubuntu）、Docker Desktop；以 Java 21、Spring Boot 后端开发为主要场景，同时兼顾 Python、Git 和 AI 工具。
>
> 本篇定位：理解本地开发环境如何组织、配置如何生效、工具如何选择及常见环境问题如何定位。命令参数查阅 [PowerShell 命令大全](../核心知识/PowerShell命令大全.md)，对象管道和脚本语法查阅 [对象管道与脚本](../核心知识/对象管道与脚本.md)。示例路径、版本、端口均为示意，不代表本机检测结果。

---

## 0. 目录

1. Windows 开发环境的整体结构
2. 终端、Shell 与程序执行
3. 环境变量与作用域
4. PATH 与命令查找
5. Java 与 Maven 开发环境
6. Python、uv 与虚拟环境
7. Git、IDE 与项目配置
8. 权限、执行策略与敏感配置
9. Windows 与 WSL2 协同
10. Docker Desktop 与 WSL2 集成
11. 本地开发网络与端口
12. 开发环境检查与维护
13. 官方参考资料

---

## 1. Windows 开发环境的整体结构

### 1.1 开发环境由哪些部分组成

```text
Windows 宿主机
├── Windows Terminal / IDE 集成终端（交互界面）
│   ├── PowerShell 7（Windows 命令解释器）
│   │   ├── Windows JDK、Maven、Python、Git
│   │   └── Docker CLI / WSL 管理命令
│   └── WSL2 Ubuntu（Linux 环境）
│       ├── Bash
│       ├── Linux JDK、Maven、Python、Git（按需安装）
│       └── Docker CLI（Docker Desktop WSL 集成）
└── Docker Desktop（以 WSL2 后端运行 Linux 容器）
    ├── Docker Engine
    └── MySQL、Redis、Nginx 等容器
```

此图表示逻辑关系，不表示实际进程树或所有 Docker Desktop 内部实现细节。

| 层次 | 职责 | 常见工具 |
| --- | --- | --- |
| 终端界面 | 接收输入、显示输出 | Windows Terminal、IDE Terminal |
| Shell | 解析命令、启动程序、组织管道 | PowerShell、Bash、CMD |
| 运行时与工具链 | 编译、运行、构建项目 | JDK、Maven、Python、Git |
| Linux 环境 | 提供 Linux 内核及用户空间 | WSL2 Ubuntu |
| 容器平台 | 管理镜像、容器、网络、数据卷 | Docker Desktop / Engine |
| 应用层 | 运行具体业务服务 | Spring Boot、MySQL、Nginx |

### 1.2 推荐的开发分工

- Windows：IDE、PowerShell、Windows 原生工具和本地 Java 开发（如果项目选择 Windows 工具链）。
- WSL2：Linux 命令、Linux 工具链、需要 Linux 行为的脚本或项目。
- Docker：运行独立的中间件与其他容器服务。

> [!IMPORTANT]
> 一个项目最好明确主要执行环境：Windows 工具链或 WSL2 工具链。不要仅因为两个环境都能运行命令，就混用依赖目录、解释器或编译缓存。

例如 Windows JDK 编译的 Java 字节码通常可在兼容的 Linux JVM 中运行，但 JDK 安装目录、原生库、启动脚本、Python 虚拟环境并不能直接跨系统共用。

---

## 2. 终端、Shell 与程序执行

### 2.1 Windows Terminal、PowerShell、CMD 与 WSL

四个工具都与命令行有关，但处在不同层级：终端提供交互界面，Shell 解释并执行命令，WSL2 提供 Linux 运行环境。

```mermaid
%%{init: {"theme":"base","htmlLabels":true,"themeVariables":{"fontFamily":"Microsoft YaHei, PingFang SC, Arial, sans-serif","fontSize":"15px","lineColor":"#6b6259","edgeLabelBackground":"#ffffff"},"flowchart":{"curve":"linear","rankSpacing":48,"nodeSpacing":26,"diagramPadding":14,"padding":12}}}%%
flowchart TB
    T("<div style='width:280px;text-align:center;line-height:1.6'><b>Windows Terminal</b><br/>终端界面：输入、输出、标签页</div>")
    C("<div style='width:230px;text-align:center;line-height:1.6'><b>CMD（cmd.exe）</b><br/>传统命令解释器，处理文本</div>")
    P("<div style='width:230px;text-align:center;line-height:1.6'><b>PowerShell 7（pwsh）</b><br/>Shell + 脚本语言，传递对象</div>")
    subgraph W["<b>WSL2：Linux 运行环境（轻量虚拟机）</b>"]
        direction TB
        B("<div style='width:210px;text-align:center;line-height:1.6'><b>Bash</b><br/>Linux Shell，解释 Linux 命令</div>")
        K("<div style='width:210px;text-align:center;line-height:1.6'><b>Linux 内核</b><br/>提供 Linux 系统调用</div>")
        B --> K
    end
    I("<div style='width:300px;text-align:center;line-height:1.6'><b>Windows 系统接口</b><br/>文件、进程、注册表、网络</div>")

    T --> C
    T --> P
    T --> W
    C --> I
    P --> I

    classDef terminal fill:#e8f0fe,stroke:#7c9fe0,color:#1f355c;
    classDef cmd fill:#f1f3f6,stroke:#9aa4b2,color:#333a44;
    classDef ps fill:#e3f2fd,stroke:#4a90d9,color:#123a5c;
    classDef bash fill:#e8f5e9,stroke:#6aa96f,color:#1f4a26;
    classDef kernel fill:#ffe9d6,stroke:#cf8a4f,color:#5a3212;
    classDef winapi fill:#f3f0ea,stroke:#b0a89a,color:#3d382f;
    class T terminal;
    class C cmd;
    class P ps;
    class B bash;
    class K kernel;
    class I winapi;
    style W fill:#fffaf2,stroke:#d9a45b,stroke-width:2px,color:#5a3a18;
```

| 名称 | 性质 | 典型用途 |
| --- | --- | --- |
| Windows Terminal | 终端宿主应用 | 打开多个 PowerShell、CMD 或 Ubuntu 标签页 |
| PowerShell 7 (`pwsh.exe`) | 跨平台 Shell | Windows 日常开发、对象管道、脚本 |
| Windows PowerShell 5.1 (`powershell.exe`) | Windows 内置传统版本 | 兼容部分旧模块与脚本 |
| CMD (`cmd.exe`) | Windows 命令解释器 | 旧批处理文件、传统命令 |
| WSL2 | Linux 运行环境 | 使用 Linux 工具、运行 Linux 程序 |
| Bash | Shell | Ubuntu 中常用的命令解释器 |

- **CMD（`cmd.exe`）**：Windows 传统命令解释器，支持 `.bat`、`.cmd` 批处理，管道主要传递文本，多用于兼容旧工具与旧脚本；能看懂常见命令即可，不必专门深入。
- **PowerShell**：建立在 .NET 之上的 Shell 兼脚本语言，采用 `Verb-Noun` 命名，cmdlet 之间传递对象，支持变量、函数、条件判断、循环和异常处理；PowerShell 7 可跨 Windows、Linux、macOS 运行。
- **Windows Terminal**：终端宿主应用，负责输入输出界面、多标签、分屏与主题，本身不解释命令。同一个窗口的不同标签页，实际执行命令的程序不同，类似 IDE 内置终端与 Shell 的关系。
- **WSL2**：通过轻量虚拟机运行真正的 Linux 内核，提供 Linux 运行环境；WSL 本身不是 Shell，进入发行版后通常由 Bash 解释命令。

> [!NOTE] 三层职责：界面、Shell 与运行环境
> 在 PowerShell 标签页执行 `wsl`，`wsl.exe` 由 PowerShell 启动；进入 Ubuntu 后执行 `ls -la`，该命令由 Bash 解析并运行在 Linux 内核上，Windows Terminal 始终只负责显示。打开 Ubuntu 标签页时，执行命令的是 Linux Shell，而不是 Windows PowerShell。

### 2.2 Windows PowerShell 5.1 与 PowerShell 7

PowerShell 有两套并存的产品体系，可以同时安装在同一台 Windows 电脑上；PowerShell 7 不是对 5.1 的覆盖升级。

```mermaid
%%{init: {"theme":"base","htmlLabels":true,"themeVariables":{"fontFamily":"Microsoft YaHei, PingFang SC, Arial, sans-serif","fontSize":"15px","lineColor":"#6b6259","edgeLabelBackground":"#ffffff"},"flowchart":{"curve":"linear","rankSpacing":50,"nodeSpacing":30,"diagramPadding":14,"padding":12}}}%%
flowchart TB
    T("<div style='width:300px;text-align:center;line-height:1.6'><b>Windows Terminal</b><br/>统一终端界面</div>")
    P5("<div style='width:290px;text-align:center;line-height:1.6'><b>Windows PowerShell 5.1</b><br/>powershell.exe · .NET Framework</div>")
    P7("<div style='width:290px;text-align:center;line-height:1.6'><b>PowerShell 7</b><br/>pwsh.exe · 现代 .NET</div>")
    OS("<div style='width:320px;text-align:center;line-height:1.6'><b>Windows 操作系统</b><br/>系统模块、文件与进程</div>")

    T --> P5
    T --> P7
    P5 --> OS
    P7 --> OS

    classDef terminal fill:#e8f0fe,stroke:#7c9fe0,color:#1f355c;
    classDef legacy fill:#f1f3f6,stroke:#9aa4b2,color:#333a44;
    classDef modern fill:#e3f2fd,stroke:#4a90d9,color:#123a5c;
    classDef os fill:#f3f0ea,stroke:#b0a89a,color:#3d382f;
    class T terminal;
    class P5 legacy;
    class P7 modern;
    class OS os;
```

| 对比项 | Windows PowerShell 5.1 | PowerShell 7 |
| --- | --- | --- |
| 可执行程序 | `powershell.exe` | `pwsh.exe` |
| 底层运行平台 | .NET Framework | 现代 .NET |
| 支持平台 | Windows | Windows、Linux、macOS |
| 安装方式 | Windows 系统自带 | 独立安装 |
| 管道机制 | 对象管道 | 对象管道 |
| 旧版 Windows 模块兼容性 | 较好 | 部分模块需要兼容机制 |
| 新功能开发 | 不再增加主要新功能 | 持续发展 |

两者可以互相启动：在 PowerShell 7 中执行 `powershell.exe`，或在 Windows PowerShell 5.1 中执行 `pwsh.exe`。这相当于启动另一个 Shell 进程，不会改变当前 Shell 的版本。

**判断当前版本。** `$PSVersionTable` 是自动变量，保存当前 PowerShell 的版本与运行环境。示例输出（版本号仅示意）：

```powershell
$PSVersionTable
```

```text
Name                      Value
----                      -----
PSVersion                 7.x.y
PSEdition                 Core
OS                        Microsoft Windows ...
Platform                  Win32NT
```

| 字段 | 含义 |
| --- | --- |
| `PSVersion` | 当前 PowerShell 版本 |
| `PSEdition` | 产品体系：`Desktop` 或 `Core` |
| `OS` | 当前操作系统信息 |
| `Platform` | 运行平台 |

`PSEdition` 为 `Desktop` 通常表示 Windows PowerShell 5.1；为 `Core` 表示 PowerShell 6 及后续版本（含 7.x）。也可以直接看 `$PSVersionTable.PSVersion.Major`，或确认 `(Get-Process -Id $PID).Path` 指向 `powershell.exe` 还是 `pwsh.exe`。

**为什么保留 5.1。** 主要是兼容旧版 Windows 管理模块、企业脚本和依赖 .NET Framework 的工具。日常 Java 后端开发优先使用 PowerShell 7，只在遇到旧模块兼容问题时改用 Windows PowerShell 5.1。两套体系多数基础命令相同，不需要专门学两遍；但个别模块、参数与行为存在差异，脚本跨版本使用前应先验证。

### 2.3 确认当前执行环境

```powershell
# PowerShell 版本及发行版
$PSVersionTable

# 当前 PowerShell 进程的可执行文件
(Get-Process -Id $PID).Path

# 当前目录及系统标识
Get-Location
$env:OS
$IsWindows

# Windows 账户身份
whoami.exe
```

```bash
# 在 Ubuntu 中执行
uname -a
cat /etc/os-release
pwd
whoami
```

版本与产品体系的判断见 2.2。`$IsWindows` 是现代 PowerShell 的自动变量，Windows PowerShell 5.1 中通常不存在，不要用它判断版本。

### 2.4 命令、脚本与可执行文件

```powershell
Get-Command java, mvn, python, git -ErrorAction SilentlyContinue |
    Select-Object Name, CommandType, Source

# 执行当前目录中的脚本或可执行文件
.\mvnw.cmd -v

# 路径含空格时，使用调用运算符 & 执行
& 'C:\Program Files\Java\jdk-21\bin\java.exe' -version
```

在 PowerShell 中，当前目录不是默认的裸命令搜索位置；执行当前目录脚本通常要写 `.\脚本名`。完整路径加引号只是字符串，使用 `&` 才会调用它。

---

## 3. 环境变量与作用域

### 3.1 环境变量的作用

环境变量是进程可读取的键值配置。例如 `JAVA_HOME` 告诉部分工具 JDK 的安装位置，`PATH` 提供外部命令的搜索目录，`TEMP` 指定临时文件位置。

环境变量不是 PowerShell 普通变量：

```powershell
$projectName = 'school-system'        # 普通 PowerShell 变量
$env:APP_ENV = 'dev'                  # 当前进程的环境变量
$env:APP_ENV                          # 读取环境变量
```

普通变量不会自动成为 Java、Python 等子进程的环境变量；环境变量一般会被之后启动的子进程继承。

### 3.2 三种作用域

| 作用域 | 范围 | 是否持久 | 修改权限 |
| --- | --- | --- | --- |
| Process（进程） | 当前进程及之后继承它的子进程 | 否 | 一般不需要管理员 |
| User（用户） | 当前 Windows 用户的持久配置 | 是 | 一般不需要管理员 |
| Machine（系统） | 计算机的持久系统配置 | 是 | 通常需要管理员 |

```text
持久配置：Machine + User
             ↓ 启动时形成或继承环境块
         Windows Terminal / IDE
             ↓ 子进程继承
           PowerShell
             ↓ 子进程继承
        Maven / Java / Python
```

> [!NOTE]
> 这是简化模型：子进程通常继承父进程现有环境，而不是每次启动都重新读取注册表中的持久配置。PATH 在正常 Windows 用户环境构建时还涉及系统与用户路径的组合，不应简单理解为用户 PATH 整体覆盖系统 PATH。

### 3.3 查看不同作用域的值

```powershell
$env:JAVA_HOME
[Environment]::GetEnvironmentVariable('JAVA_HOME', 'User')
[Environment]::GetEnvironmentVariable('JAVA_HOME', 'Machine')

$env:Path -split ';'
[Environment]::GetEnvironmentVariable('Path', 'User') -split ';'
[Environment]::GetEnvironmentVariable('Path', 'Machine') -split ';'
```

如果三处输出不一致，首先确认你想查看的是正在运行的进程，还是已保存的配置。

### 3.4 临时设置（推荐用于试验）

```powershell
# 仅改变当前 PowerShell 的进程环境
$env:JAVA_HOME = 'C:\Program Files\Java\jdk-21'
$env:Path = "$env:JAVA_HOME\bin;$env:Path"

java -version

# 删除当前进程中的临时变量
Remove-Item Env:APP_ENV -ErrorAction SilentlyContinue
```

关闭此 PowerShell 后，临时修改不会作为 Windows 用户配置保存。已经启动的 Java 程序也不会因为你修改了 PowerShell 的环境变量而自动改变环境。

### 3.5 持久设置

推荐使用 Windows「编辑帐户的环境变量」界面修改用户变量，逐项检查 PATH。也可以用 .NET API 写入指定作用域。

```powershell
# 示例：确认真实 JDK 路径后再执行
$jdk = 'C:\Program Files\Java\jdk-21'
Test-Path (Join-Path $jdk 'bin\java.exe')

# 确认上一步为 True 后，持久写入当前用户配置
[Environment]::SetEnvironmentVariable('JAVA_HOME', $jdk, 'User')

# 仅当确认不再需要该用户变量时才删除
# [Environment]::SetEnvironmentVariable('JAVA_HOME', $null, 'User')
```

修改 User/Machine 配置不会自动改写当前 PowerShell 的环境块。重新打开终端；如果新标签页仍继承旧环境，应完全退出并重新启动 Terminal 或 IDE，必要时重新登录 Windows。

> [!CAUTION]
> 不要用 `setx PATH "$env:PATH;新目录"` 修改 PATH：它可能把进程中已组合的系统和用户路径重复写入用户配置，还存在长度与变量展开方面的风险。

---

## 4. PATH 与命令查找

### 4.1 PATH 的工作方式

PATH 由多个目录组成，Windows 中通常使用分号 `;` 分隔，Linux 中使用冒号 `:` 分隔。它提供查找外部可执行文件的路径列表，而不是所有命令的唯一来源。

PowerShell 对同名命令通常按别名、函数、cmdlet、外部可执行程序等优先级解析；显式路径可以绕过同名命令冲突。外部程序还可能受到 `PATHEXT`、应用执行别名等机制影响。

```powershell
Get-Command java -All | Format-Table Name, CommandType, Source -AutoSize
where.exe java
$env:PATHEXT
```

- `Get-Command` 可以识别 PowerShell 自身的命令类型。
- `where.exe` 查找匹配的文件（通常包括当前目录和 PATH），不会完整反映 PowerShell 的函数与别名解析规则。
- PowerShell 中的 `where` 通常是 `Where-Object` 的别名，所以需要显式写 `where.exe`。

### 4.2 多版本冲突

模拟输出：

```text
Name      CommandType Source
----      ----------- ------
java.exe  Application C:\Tools\jdk-17\bin\java.exe
java.exe  Application C:\Tools\jdk-21\bin\java.exe
```

即使 `JAVA_HOME` 指向 JDK 21，直接执行 `java` 仍可能首先找到 JDK 17。`JAVA_HOME` 不会自动改变 PATH。

排查顺序：

1. 查看 `Get-Command java -All` 和 `java -version`。
2. 检查 `$env:JAVA_HOME` 与 `Test-Path "$env:JAVA_HOME\bin\java.exe"`。
3. 查看进程、用户、系统各自的 PATH，识别旧版本或代理程序。
4. 先用完整路径或临时 PATH 验证正确版本，再决定是否持久修改。
5. 完全重启受影响的终端或 IDE，并重新验证。

### 4.3 安全维护用户 PATH

> [!EXAMPLE]
> 建议优先通过图形界面逐项添加、移动和删除，避免整段覆盖。以下为添加单个真实目录的示例（执行前先确认路径和备份位置）：
>
> ```powershell
> $newDir = 'C:\Tools\apache-maven\bin'
> $oldPath = [Environment]::GetEnvironmentVariable('Path', 'User')
>
> # 备份用户 PATH，不混入系统 PATH
> $backup = Join-Path $HOME ("user-path-{0}.txt" -f (Get-Date -Format 'yyyyMMdd-HHmmss'))
> $oldPath | Set-Content -LiteralPath $backup -Encoding utf8
>
> if (-not (Test-Path -LiteralPath $newDir -PathType Container)) {
>     throw "目录不存在：$newDir"
> }
> $entries = @($oldPath -split ';' | Where-Object { $_ -ne '' })
> if ($entries -notcontains $newDir) {
>     $newPath = ($entries + $newDir) -join ';'
>     # 先预览；确认后才取消下一行注释
>     $newPath
>     # [Environment]::SetEnvironmentVariable('Path', $newPath, 'User')
> }
> ```

上述检查只避免完全相同的目录项，不会自动消除所有等价路径（如尾随反斜杠、变量展开后的路径）。追加目录也不保证覆盖更早出现的旧版本。恢复时先查看备份，确认不会覆盖后来新增的有效配置。

---

## 5. Java 与 Maven 开发环境

### 5.1 JDK 的目录与配置

| 内容 | 用途 |
| --- | --- |
| JDK 根目录 | `JAVA_HOME` 指向的位置 |
| `bin/java.exe` | 启动 JVM、运行 Java 应用 |
| `bin/javac.exe` | Java 编译器 |
| `bin/jar.exe` | JAR 文件工具 |
| PATH 中的 JDK `bin` | 支持从任意目录直接调用工具 |

```powershell
$env:JAVA_HOME
java -version
javac -version
Get-Command java, javac -All

# 直接检查 JAVA_HOME 对应的 Java（变量非空时）
if ($env:JAVA_HOME) {
    & (Join-Path $env:JAVA_HOME 'bin\java.exe') -version
}
```

`JAVA_HOME` 应指向 JDK 根目录，而非 `bin` 或 `java.exe`。IDE 可以独立指定项目 SDK，因此终端 Java 版本正确并不代表 IDE 使用的版本也正确。

### 5.2 Maven 与 Maven Wrapper

```powershell
mvn -v
# 在包含 Maven Wrapper 的项目根目录执行
.\mvnw.cmd -v
```

`mvn -v` 的模拟输出：

```text
Apache Maven 3.9.x
Maven home: C:\Tools\apache-maven
Java version: 21.0.x, vendor: Example Vendor, runtime: C:\Tools\jdk-21
OS name: "windows 11", arch: "amd64", family: "windows"
```

重点查看 Java version、runtime 和 Maven home。`mvn -v` 反映该次 Maven 启动使用的 Java，不一定与裸命令 `java -version` 一致；Maven Wrapper 主要固定 Maven 发行版，并不会自动固定 JDK。

| 配置 | 作用 |
| --- | --- |
| `pom.xml` | 项目依赖、插件、构建配置 |
| `.mvn/wrapper/` | Maven Wrapper 的发行版配置 |
| `%USERPROFILE%\.m2\settings.xml` | 用户级 Maven 镜像、代理、仓库等配置 |
| `%USERPROFILE%\.m2\repository` | 默认本地依赖仓库 |
| IDE Maven 配置 | Maven 发行版、运行 JDK、settings 文件等 |

> [!NOTE]
> Java 编译版本与运行 JVM 版本也不是同一个概念。例如 `maven.compiler.release=21` 控制编译目标，但不会安装 JDK 21。Maven Toolchains 或编译插件的特殊配置还可能选择与 Maven 启动 JVM 不同的编译器。

### 5.3 Spring Boot 启动方式

```powershell
# 在项目根目录（有 Maven Wrapper 的情况下）
.\mvnw.cmd spring-boot:run

# 或运行已经构建好的 JAR；替换为真实文件名
java -jar .\target\school-system.jar

# 临时指定 Spring Boot 配置
$env:SPRING_PROFILES_ACTIVE = 'dev'
$env:SERVER_PORT = '8081'
java -jar .\target\school-system.jar
```

Spring Boot 配置、IDE Run Configuration、命令行参数和系统环境变量属于不同配置来源，最终值取决于应用的配置优先级。不要在未检查项目配置的情况下断定环境变量一定会覆盖所有设置。

---

## 6. Python、uv 与虚拟环境

### 6.1 确认解释器与 pip 的对应关系

```powershell
Get-Command python, pip -All -ErrorAction SilentlyContinue
python --version
python -c "import sys; print(sys.executable)"
python -m pip --version
```

直接执行 `pip` 可能调用另一套 Python 的 pip。使用 `python -m pip` 可以使 pip 跟随当前选定的解释器（前提是该解释器已安装 pip）。WindowsApps 路径中的 Python 应用执行别名也可能与实际安装冲突。

### 6.2 项目虚拟环境

```powershell
# 在项目根目录创建（已有 .venv 时先检查，不要覆盖或重建）
python -m venv .venv

# 激活：修改当前 Shell 的 PATH 等环境信息
.\.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"
python -m pip --version

# 退出激活状态
deactivate

# 不激活也可以直接调用虚拟环境中的解释器
.\.venv\Scripts\python.exe --version
```

激活不是虚拟环境存在的必要条件，也不意味着安装了新 Python。Windows 和 Linux 的 `.venv` 目录结构及解释器路径不同，不要跨环境复制或共享它；根据依赖声明在目标环境重新创建。

### 6.3 uv 的定位

如果项目使用 uv，优先遵守项目已有的 `pyproject.toml`、`uv.lock` 和 Python 版本约束。

```powershell
uv --version
# 在 uv 管理的项目中：同步可能改变本地环境，先检查项目配置
uv sync
uv run python -c "import sys; print(sys.executable)"
```

不要随意同时用全局 pip、uv 与 Conda 修改同一项目环境。`uv run` 通常会检查和同步项目环境，不应把它当成完全无副作用的查询命令。

---

## 7. Git、IDE 与项目配置

### 7.1 Git 配置来源

```powershell
git --version
Get-Command git -All
git config --show-origin --get user.name
git config --show-origin --get user.email
git config --show-origin --get core.autocrlf
```

Git 的系统级、用户级、仓库级配置有各自作用域，与 Windows 环境变量作用域是两套机制。Windows Git 与 WSL Git 可能使用不同的用户配置、SSH 密钥和凭据管理器。

项目如果已有 `.gitattributes`，应优先按项目约定管理换行符。Linux Shell 脚本通常使用 LF；Windows PowerShell 7 可以读取常见的 LF/CRLF 文本。不要为了消除换行差异而未经检查全局改动 `core.autocrlf`。

### 7.2 IDE 与终端可能使用不同环境

典型现象：PowerShell 中 `java -version` 显示 21，IDE 运行项目时却显示 17。

需要分别检查：

| 位置 | 检查对象 |
| --- | --- |
| IDE 项目 SDK | 项目编译与分析使用的 JDK |
| IDE Maven Runner / Importer | Maven 启动与导入使用的 JDK |
| Run Configuration | 应用启动 JDK、环境变量、工作目录 |
| IDE 集成终端 | Shell 类型与继承的 PATH |
| 项目构建配置 | Java release、Toolchains 等 |

同理，IDE 中 Python 解释器也可能不是终端 PATH 中的 Python。修改全局 PATH 不是修复所有 IDE 配置问题的通用办法。

---

## 8. 权限、执行策略与敏感配置

### 8.1 普通用户与管理员权限

Windows 管理员账户不等于所有进程都以提升后的管理员权限执行。UAC（用户账户控制）可能要求显式提升权限。

```powershell
# 判断当前 PowerShell 是否具有管理员角色
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
```

| 操作 | 通常需要提升权限？ |
| --- | --- |
| 在个人项目目录中编辑文件 | 否 |
| 设置用户级环境变量 | 否 |
| 启动普通 Java/Python 项目 | 否 |
| 修改系统级环境变量 | 是 |
| 修改受保护的 Windows 系统目录 | 通常是 |
| 修改系统防火墙规则 | 通常是 |
| 管理 Windows 服务 | 视服务及其权限而定 |

遇到 Access denied 时，先确认路径、文件占用、ACL、当前身份及操作对象，不要习惯性地以管理员权限运行整个 IDE。Windows 管理员权限与 WSL 中的 `sudo` 也不是同一种权限机制。

### 8.2 PowerShell 执行策略

```powershell
Get-ExecutionPolicy -List
Get-ExecutionPolicy
```

执行策略会影响 `.ps1` 脚本的运行，但不等于完整安全边界。作用域优先级从高到低为 `MachinePolicy`、`UserPolicy`、`Process`、`CurrentUser`、`LocalMachine`；组策略可能限制本地修改。

如果可信的 Python 虚拟环境激活脚本被阻止，可以不激活，直接运行 `.\.venv\Scripts\python.exe`。确有需要且符合组织策略时，可在理解影响后选择当前用户的 `RemoteSigned`；不应为运行一个脚本而永久关闭全部执行限制。

```powershell
# 仅在确认确有需要、脚本可信且允许修改策略时使用
# Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

> [!WARNING]
> 从网上下载的脚本还可能携带来源区域标记。先阅读并验证脚本来源，不要对未知脚本批量执行 `Unblock-File`。详见 [对象管道与脚本](../核心知识/对象管道与脚本.md)。

### 8.3 密钥、密码与配置文件

- 不要把 API Key、数据库密码写进公开仓库、普通笔记或可分享的终端截图。
- 环境变量不是加密的密钥保险箱；子进程可能继承它，具有适当权限的程序也可能读取它。
- 使用项目支持的本地私有配置或凭据管理方案；`.env` 文件只有在工具明确支持或加载它时才生效。
- 将本地敏感配置从版本控制排除，并保留不含真实密钥的 `.env.example`。
- `.gitignore` 不会自动移除已被 Git 跟踪或提交过的密钥。发生泄漏时应撤销或轮换密钥，而不仅是删除文件。
- 分享排查结果时仅展示必要的变量，例如 `JAVA_HOME`、解释器路径，不要输出全部环境变量、访问令牌或 Docker 登录凭据。

---

## 9. Windows 与 WSL2 协同

### 9.1 两套工具链

```text
Windows PowerShell                   WSL2 Ubuntu / Bash
C:\Tools\jdk-21                      /usr/lib/jvm/...
Windows java.exe                     Linux java
Windows PATH（分号）                  Linux PATH（冒号）
Windows 用户配置                      Linux 用户配置
```

WSL 可以通过互操作机制调用部分 Windows 程序，但这不意味着 Windows 的 JDK、Python 或 Maven 就变成了 Linux 原生工具。WSL 默认可能将 Windows PATH 的条目加入 Linux 环境，仍需确认实际执行的程序。

```powershell
# Windows PowerShell 中查看 WSL
wsl --list --verbose
wsl --status
wsl --version

# 指定发行版运行 Linux 命令（发行版名称按实际情况替换）
wsl -d Ubuntu -- uname -a
wsl -d Ubuntu -- bash -lc 'command -v java; java -version'
```

```bash
# Ubuntu 中确认 Linux 工具来源
command -v java
type -a java
command -v python3
printf '%s\n' "$PATH"
```

注意：通过 `bash -lc` 启动的是登录 Shell，加载的配置可能与 IDE 的交互式 Bash 不完全相同。如果要排查当前 Ubuntu 终端的环境，应直接在该终端执行检查命令。

### 9.2 文件路径与存储位置

| 文件位置 | Windows 中访问 | WSL 中访问 |
| --- | --- | --- |
| Windows D 盘项目 | `D:\Projects\demo` | `/mnt/d/Projects/demo` |
| Ubuntu 内项目 | `\\wsl.localhost\Ubuntu\home\dev\demo` | `/home/dev/demo` |

```bash
# WSL 中转换路径
wslpath -u 'D:\Projects\demo'
wslpath -w /home/dev/demo
```

```powershell
# 从 Windows 打开 Ubuntu 的 Linux 文件系统（名称按实际情况修改）
explorer.exe '\\wsl.localhost\Ubuntu\home'
```

> [!TIP]
> 如果主要用 Windows JDK 和 Windows IDE 构建，项目放 Windows 文件系统通常更方便。如果主要用 WSL/Linux 工具链，或 Linux 容器需要频繁 bind mount 项目源代码，优先考虑 Linux 文件系统，以减少跨文件系统访问开销及权限、文件监听差异。

不要直接到 WSL 发行版内部数据目录中修改其虚拟磁盘文件。Windows 访问 Linux 文件时使用受支持的 WSL 路径和工具。

### 9.3 Windows 与 Linux 路径差异

| 对比项 | Windows | Linux |
| --- | --- | --- |
| 根目录 | `C:\`、`D:\` 等 | `/` |
| 路径分隔符 | `\` | `/` |
| 当前目录 / 上级目录 | `.` / `..` | `.` / `..` |
| 用户主目录 | `~` | `~` |
| 文件名大小写 | 默认通常不区分 | 通常区分 |
| 隐藏文件 | 通过隐藏属性标记 | 文件名以 `.` 开头 |
| 文件系统组织 | 多个驱动器 | 统一的目录树 |

PowerShell 自身的文件系统命令通常也接受 `/`，例如 `Get-ChildItem D:/LearningNotes`；但外部程序不一定同时支持两种分隔符。

Windows 中四种写法含义不同。假设当前位于 `C:\Users\Alice`，D 盘上次停留位置为 `D:\Work`（本次会话未访问过 D 盘时默认为 `D:\`）：

| 路径 | 示例指向 | 规则 |
| --- | --- | --- |
| `D:\Project` | `D:\Project` | 去 D 盘，从**根目录**开始 |
| `D:Project` | `D:\Work\Project` | 去 D 盘，从该盘**保存位置**开始 |
| `\Project` | `C:\Project` | 留在当前盘，从**根目录**开始 |
| `.\Project` | `C:\Users\Alice\Project` | 留在当前目录 |

区分要点：盘符后紧跟 `\` 表示从该盘根目录开始，不跟 `\` 则相对该盘的保存位置；单独的 `\` 是当前盘根目录，`.` 是当前目录。

![Windows 路径表示法对比：当前位于 C:\Users\Alice，D 盘记忆位置为 D:\Work](assets/windows-path-forms.jpg)

PowerShell 会为每个驱动器保存当前位置。若之前在 `D:\LearningNotes`，之后切到 C 盘，执行 `Set-Location D:` 会回到 `D:\LearningNotes`，而 `Set-Location D:\` 会进入 D 盘根目录。

路径含空格时加引号，例如 `Set-Location 'C:\Program Files'`。PowerShell 字符串中反斜杠通常**不是转义字符**，转义使用反引号；`"D:\Project\logs"` 不需要写成双反斜杠。

执行当前目录下的脚本要显式写出相对路径：`.\check.ps1`，而不是 `check.ps1`，与 Linux 的 `./check.sh` 类似，可减少误执行同名程序的风险。

WSL2 与 Windows 的路径互访、`wslpath` 转换见 9.2。

### 9.4 环境变量与配置文件的边界

| 配置 | 管理对象 |
| --- | --- |
| Windows 用户 / 系统环境变量 | Windows 进程启动环境 |
| PowerShell `$PROFILE` | 对应 PowerShell 宿主的启动配置 |
| Linux `~/.bashrc` | Bash 交互式非登录 Shell 的常见配置 |
| Linux `~/.profile`、`~/.bash_profile` | 登录 Shell 相关配置，具体加载规则取决于 Shell |
| Windows `%USERPROFILE%\.wslconfig` | WSL2 虚拟机全局配置 |
| Ubuntu `/etc/wsl.conf` | 单个 WSL 发行版的配置 |

Windows 环境变量不应被视为自动、完整地同步到 Linux。跨系统传递特定环境变量可使用 WSL 支持的 `WSLENV` 等机制，但日常开发更适合在项目实际运行的一侧配置对应环境。

### 9.5 WSL2 生命周期与资源管理

```powershell
wsl --list --verbose

# 结束指定发行版（会停止其中的运行程序，谨慎执行）
# wsl --terminate Ubuntu

# 关闭所有运行的 WSL 发行版和 WSL2 虚拟机（会中断服务）
# wsl --shutdown
```

`.wslconfig` 可以调整 WSL2 的内存、CPU 等资源配置，部分配置取决于 Windows 与 WSL 版本。不要为了降低空闲内存占用而随意设置过低的资源上限，否则 Java、Maven 构建及容器可能发生内存不足。

修改 `.wslconfig` 后可能需要关闭并重新启动 WSL2 才会生效。在操作前保存工作，并确认 Docker Desktop 或其他 WSL 服务不会受到不可接受的中断。

> 本篇只记录 Windows 与 WSL 的协同边界；Linux 内存、Namespace、cgroups、文件系统及 Docker 存储原理应查阅相应专题笔记。

---

## 10. Docker Desktop 与 WSL2 集成

### 10.1 CLI 与 Engine 的区别

```text
PowerShell 中的 Docker CLI ─┐
                            ├─ Docker Desktop 管理的 Engine（集成正常且指向同一端点时）
Ubuntu 中的 Docker CLI ──────┘
                                      └─ 镜像、容器、网络、数据卷
```

Docker CLI 是客户端；Docker Engine 才管理容器等资源。Windows 与 Ubuntu 两边的 Docker CLI 在正确集成时可以操作同一个 Engine，不需要为了使用 `docker` 命令就在 Ubuntu 中另装一套 Docker Engine。

如果确实安装了另一套独立 Engine 或使用远程 Docker context，则两边可能操作不同的资源。不要在未确认连接目标前删除镜像、容器或数据卷。

### 10.2 检查 Docker Desktop 与连接目标

```powershell
# 在 PowerShell 中执行
docker version
docker info
docker context show
docker context ls
Get-Command docker -All

# 当前进程中可能影响 Docker 连接目标的环境变量
$env:DOCKER_HOST
$env:DOCKER_CONTEXT
```

```bash
# 在 WSL Ubuntu 中执行
command -v docker
docker version
docker context show
docker info
```

重点查看：

| 检查项 | 判断依据 |
| --- | --- |
| Client 是否正常 | 能否找到并执行 Docker CLI |
| Server 是否正常 | CLI 能否连接 Engine，获取 Server 信息 |
| 当前 context 与端点 | 是否指向预期环境，而不是另一套或远程 Engine |
| Engine 信息与容器列表 | 两边是否实际操作同一环境 |
| WSL Integration | Docker Desktop 是否为目标发行版启用了集成 |

PowerShell 中 context 名称与 WSL 中的名称可能不同，不能仅凭名称判断是否连接同一个 Engine。还需结合端点、Server 信息和已知容器进行确认。若 Windows 可以使用 Docker 而 Ubuntu 不能，应先检查 WSL2 发行版及 Docker Desktop 的 WSL Integration 设置，而不是立即重装。

### 10.3 数据与路径的区别

- 容器文件系统不等于 Windows 项目目录，也不等于 Ubuntu 的 `/home`。
- Docker 命名卷由 Engine 管理；bind mount 连接的是可供相应 Engine/集成机制访问的宿主路径。
- Compose 中的相对 bind mount 路径通常基于 Compose 项目配置文件所在目录解析；多个配置文件或显式项目目录等选项可能影响基准路径。
- Windows 与 WSL 启动 Compose 时，先确认 Docker 连接目标及项目路径是否正确，不要把 `D:\...` 与 `/mnt/d/...` 随意混写。

```powershell
# 检查容器的实际挂载和端口（替换容器名称）
docker inspect demo-container --format '{{json .Mounts}}'
docker port demo-container
```

数据持久化和镜像管理的详细机制仍归入 Docker 专题。本篇不重复容器、卷和镜像的完整教学。

---

## 11. 本地开发网络与端口

### 11.1 先确认服务在哪里运行

`localhost` 通常表示当前网络环境中的本机回环地址。Windows、WSL2、容器之间可能存在转发、NAT 或镜像网络机制，不能直接假设所有环境中的 `localhost` 都指向同一服务。

| 服务运行位置 | 请求来源 | 常见访问方法 |
| --- | --- | --- |
| Windows | Windows | `localhost:实际端口` |
| WSL2 | Windows | 通常可通过 WSL 的 localhost 转发访问（视配置而定） |
| Windows | WSL2（NAT） | 通常使用 WSL 可达的 Windows 宿主地址；服务须监听可达地址 |
| Windows | WSL2（mirrored） | 支持条件满足时可通过 `127.0.0.1` 访问宿主服务 |
| Linux 容器 | Windows | 使用 Docker 发布到宿主机的端口 |
| 同一 Compose 网络中的容器 | 另一容器 | 通常使用 Compose 服务名和容器端口 |
| Windows 宿主服务 | Docker Desktop 容器 | 通常使用 `host.docker.internal:实际端口` |

实际行为还受绑定地址、防火墙、VPN、代理和网络模式影响。WSL2 默认 NAT 与可选 mirrored 模式不同，支持条件和配置见官方文档。

### 11.2 示例：Windows Spring Boot + Docker MySQL

假设 MySQL 的容器端口为 3306，发布到 Windows 回环地址的 3307 端口：

```text
Windows 上的 Spring Boot
      ↓ jdbc:mysql://127.0.0.1:3307/school
Windows 宿主端口 3307
      ↓ Docker 端口发布
MySQL 容器端口 3306
```

```yaml
# 仅展示 Compose 端口配置片段，不是完整可运行的 MySQL 配置
ports:
  - "127.0.0.1:3307:3306"
```

Windows 侧使用 `3307`，同一 Compose 网络内的其他容器一般通过服务名使用 `3306`。只有容器内部监听成功并且宿主端口正确发布后，宿主机才可能访问。

> [!IMPORTANT]
> 仅供 Windows 本地开发时，优先绑定回环地址，避免不必要地将数据库或管理后台暴露到局域网。若 WSL 或其他设备确实需要访问，应根据实际网络模式配置最小必要的监听范围和防火墙规则，而不是直接开放所有端口。

### 11.3 网络问题按层次定位

```powershell
# Windows：查看本机监听及对应 PID
Get-NetTCPConnection -State Listen -LocalPort 8080 -ErrorAction SilentlyContinue |
    Select-Object LocalAddress, LocalPort, OwningProcess

# Windows：测试实际目标的 TCP 连通性
Test-NetConnection -ComputerName 127.0.0.1 -Port 8080

# Windows：检查 HTTP 应用层响应
curl.exe -I http://127.0.0.1:8080/

# Docker：查看已发布端口
docker ps
docker port demo-container
```

```bash
# WSL：在服务实际运行的 Linux 环境中检查
ss -lntp
curl -I http://127.0.0.1:8080/

# NAT 环境下查看默认网关，供判断宿主机可达地址使用
ip route show default
```

- Windows 的端口监听表主要反映 Windows 自己的网络栈，不能替代 WSL 或容器内部的检查。
- TCP 测试成功仅表示连接能建立，不等于 HTTP 正常，更不等于数据库认证成功。
- `curl -I` 发送 HEAD 请求；某些 API 不支持 HEAD，此时改用符合实际接口的 GET 请求并检查状态码。
- 若 TCP 失败，先检查目标地址、实际监听端口、绑定地址与网络转发，再判断是否为防火墙问题。

具体故障案例与诊断流程归入后续的《常见故障排查.md》。

---

## 12. 开发环境检查与维护

### 12.1 日常检查命令

| 任务 | 建议命令 |
| --- | --- |
| 确认 PowerShell 版本 | `$PSVersionTable` |
| 检查 Java 来源与版本 | `Get-Command java -All`、`java -version` |
| 检查 JDK 路径 | `$env:JAVA_HOME` |
| 检查 Maven 使用的 Java | `mvn -v` 或 `.\mvnw.cmd -v` |
| 检查 Python 解释器 | `python -c "import sys; print(sys.executable)"` |
| 检查 pip 对应解释器 | `python -m pip --version` |
| 检查 Git 配置来源 | `git config --show-origin --get user.name` |
| 检查 WSL 发行版 | `wsl --list --verbose` |
| 检查 Docker Engine | `docker version`、`docker info` |
| 检查 Docker 连接目标 | `docker context show` |
| 检查 Windows 端口 | `Get-NetTCPConnection -State Listen` |

不需要每天机械执行全部检查。工具更新、环境修改、项目无法启动、切换工具链时，再按需检查相关项。

### 12.2 环境变更的基本原则

1. 明确要改变的是 Windows、WSL、容器还是 IDE 的配置。
2. 先记录当前工具来源、版本和配置作用域。
3. 优先进行临时、可逆的验证，不直接覆盖全局配置。
4. 确认解决问题后，再将确实需要的配置持久化。
5. 重新启动相关进程并验证实际执行结果。
6. 不进行与当前问题无关的重装、全局清理、删除数据卷或关闭安全机制。

### 12.3 学习验收

- [x] 能区分终端、Shell、Windows、WSL2 和 Docker Engine。
- [ ] 能说明进程级、用户级和系统级环境变量的区别及生效机制。
- [ ] 能用命令定位 PATH 中的工具版本冲突，并理解 `JAVA_HOME` 的独立作用。
- [ ] 能检查 Maven 与 IDE 实际使用的 JDK，定位 Python 与 pip 的对应关系。
- [ ] 能选择合理的 Windows/WSL 项目存储位置，避免混用虚拟环境和工具链。
- [ ] 能理解 Docker Desktop WSL 集成，并区分 CLI 问题与 Engine 连接问题。
- [ ] 能根据服务运行位置判断正确的访问地址和端口。
- [ ] 能在不随意提升权限、关闭安全机制或暴露密钥的情况下完成本地配置。

以上是能力目标，并非要求背诵所有命令或逐一机械实测。

---

## 13. 官方参考资料

- [Microsoft Learn：PowerShell 环境变量](https://learn.microsoft.com/zh-cn/powershell/module/microsoft.powershell.core/about/about_environment_variables)
- [Microsoft Learn：PowerShell 命令优先级](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_command_precedence)
- [Microsoft Learn：PowerShell 执行策略](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_execution_policies)
- [Apache Maven：安装 Maven](https://maven.apache.org/install.html)
- [Apache Maven：Windows 环境](https://maven.apache.org/guides/getting-started/windows-prerequisites.html)
- [Python 3.14：venv 虚拟环境](https://docs.python.org/3.14/library/venv.html)
- [uv：项目管理](https://docs.astral.sh/uv/concepts/projects/)
- [Git：git-config](https://git-scm.com/docs/git-config)
- [Microsoft Learn：WSL 基本命令](https://learn.microsoft.com/windows/wsl/basic-commands)
- [Microsoft Learn：WSL 与 Windows 文件及命令互操作](https://learn.microsoft.com/zh-cn/windows/dev-environment/wsl-interop)
- [Microsoft Learn：WSL 网络访问](https://learn.microsoft.com/zh-cn/windows/wsl/networking)
- [Microsoft Learn：WSL 高级配置](https://learn.microsoft.com/windows/wsl/wsl-config)
- [Docker Docs：Docker Desktop WSL2 后端](https://docs.docker.com/desktop/features/wsl/)
- [Docker Docs：WSL2 最佳实践](https://docs.docker.com/desktop/features/wsl/best-practices/)
- [Docker Docs：Docker Desktop 网络](https://docs.docker.com/desktop/features/networking/)

说明：本篇参考官方文档整理稳定的开发环境机制，不绑定某一最新版本。示例为说明性代码，未在实际 Windows、WSL 或 Docker Desktop 环境逐条运行。修改持久配置前应依据本机真实路径、权限、版本和项目要求确认操作。
