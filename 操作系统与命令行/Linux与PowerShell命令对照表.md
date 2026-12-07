# Linux 与 PowerShell 命令对照表

> 定位：Java 后端开发日常速查笔记，适用于 Linux（以 Ubuntu + Bash 为例）与 Windows PowerShell 7。
> 本表用于跨平台命令查询，不替代 Linux 系统原理笔记或 PowerShell 专项学习笔记。
> 命令按用途对应，并不意味着参数、输出结构及底层行为完全相同。

---

## 1. 基础与命令查询

### 1.1 位置、历史与界面

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 查看当前目录 | `pwd` | `Get-Location` |
| 切换目录 | `cd /path` | `Set-Location C:\path` |
| 返回上一级 | `cd ..` | `cd ..` |
| 返回用户主目录 | `cd ~` | `cd ~` |
| 清空屏幕 | `clear` | `Clear-Host` |
| 查看命令历史 | `history` | `Get-History` |

### 1.2 帮助、命令解析与身份

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 查看命令帮助 | `man ls`、`ls --help` | `Get-Help Get-ChildItem` |
| 查看帮助示例 | `man ls` | `Get-Help Get-ChildItem -Examples` |
| 查询命令类型与来源 | `type java` | `Get-Command java` |
| 查询所有匹配的命令 | `type -a java` | `Get-Command java -All` |
| 查询别名 | `alias` | `Get-Alias` |
| 查看当前用户 | `whoami` | `whoami.exe` |
| 查看主机名 | `hostname` | `hostname.exe` |

---

## 2. 文件与目录管理

### 2.1 查看目录

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 列出目录内容 | `ls` | `Get-ChildItem` |
| 查看详细信息 | `ls -l` | `Get-ChildItem` |
| 包含隐藏文件 | `ls -la` | `Get-ChildItem -Force` |
| 递归列出文件 | `ls -R` | `Get-ChildItem -Recurse` |

### 2.2 创建

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 创建目录 | `mkdir demo` | `New-Item -ItemType Directory -Path demo` |
| 创建空文件（新文件） | `touch demo.txt` | `New-Item -ItemType File -Path demo.txt` |
| 创建多级目录 | `mkdir -p a/b/c` | `New-Item -ItemType Directory -Force -Path a/b/c` |
| 创建文件并写入初始内容 | `printf 'hello' > a.txt` | `New-Item -ItemType File -Path a.txt -Value 'hello'` |

### 2.3 复制、移动与重命名

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 复制文件 | `cp a.txt b.txt` | `Copy-Item a.txt b.txt` |
| 递归复制目录（目标不存在） | `cp -r src backup` | `Copy-Item src backup -Recurse` |
| 复制目录内容（目标已存在） | `cp -r src/. backup/` | `Copy-Item './src/*' -Destination backup -Recurse` |
| 移动文件 | `mv a.txt dir/` | `Move-Item a.txt dir` |
| 重命名文件 | `mv a.txt b.txt` | `Rename-Item a.txt b.txt` |

### 2.4 删除

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 删除文件 | `rm a.txt` | `Remove-Item a.txt` |
| 递归删除目录 | `rm -r demo` | `Remove-Item demo -Recurse` |
| 删除隐藏或只读文件 | `rm -f a.txt` | `Remove-Item a.txt -Force` |
| 按字面名称删除含 `[]` 的文件 | `rm 'report[1].txt'` | `Remove-Item -LiteralPath 'report[1].txt'` |

### 2.5 查找、判断与摘要

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 查找指定名称的文件 | `find . -type f -name '*.log'` | `Get-ChildItem -Recurse -File -Filter '*.log'` |
| 判断文件是否存在 | `test -f a.txt` | `Test-Path a.txt -PathType Leaf` |
| 查看文件哈希（SHA-256） | `sha256sum a.txt` | `Get-FileHash a.txt -Algorithm SHA256` |

注意：`touch` 还可以**更新现有文件的时间戳**，`New-Item` 并不具备相同语义。Linux 的点号隐藏文件与 Windows 的 Hidden 文件属性也**不是同一机制**。删除目录前先确认路径，PowerShell 支持 `-WhatIf` 预览许多修改操作，例如 `Remove-Item demo -Recurse -WhatIf`。

> [!WARNING] **复制与移动的默认行为**
> `Copy-Item` **默认就可能覆盖**目标位置的同名普通文件，不是只有 `-Force` 才会覆盖；用 `*` 复制目录内容时，**隐藏项可能被跳过**。`Move-Item` **没有 `-Recurse` 参数**，移动目录会连同内容一起移动，目标存在同名普通文件时默认通常报错。
>
> PowerShell 的 `-Path` 支持 `*`、`?`、`[]` 通配符，**即使加引号也仍按通配符解析**；需要字面名称时使用 `-LiteralPath`。

修改类命令可以先用 `-WhatIf` 检查范围，必要时用 `-Confirm` 请求确认。

---

## 3. 文本、日志与搜索

### 3.1 查看与跟踪

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 查看文件内容 | `cat app.log` | `Get-Content app.log` |
| 查看前 10 行 | `head -n 10 app.log` | `Get-Content app.log -TotalCount 10` |
| 查看最后 10 行 | `tail -n 10 app.log` | `Get-Content app.log -Tail 10` |
| 持续查看新增日志 | `tail -f app.log` | `Get-Content app.log -Tail 10 -Wait` |

### 3.2 搜索与统计

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 搜索文本（正则） | `grep 'ERROR' app.log` | `Select-String -Path app.log -Pattern 'ERROR' -CaseSensitive` |
| 忽略大小写搜索 | `grep -i 'error' app.log` | `Select-String -Path app.log -Pattern 'error'` |
| 按普通字符串搜索 | `grep -F 'a.b' app.log` | `Select-String -Path app.log -Pattern 'a.b' -SimpleMatch -CaseSensitive` |
| 递归搜索日志 | `grep -r --include='*.log' 'ERROR' .` | `Get-ChildItem -Recurse -File -Filter '*.log' \| Select-String -Pattern 'ERROR' -CaseSensitive` |
| 递归查找多种扩展名 | `find . -type f \( -name '*.java' -o -name '*.xml' \)` | `Get-ChildItem -Recurse -File -Include *.java,*.xml` |
| 统计文本行数 | `wc -l app.log` | `Get-Content app.log \| Measure-Object -Line` |
| 按文本排序 | `sort a.txt` | `Get-Content a.txt \| Sort-Object` |

### 3.3 写入与追加

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 覆盖写入文件 | `echo hello > a.txt` | `'hello' > a.txt` |
| 追加内容 | `echo hello >> a.txt` | `'hello' >> a.txt` |

注意：`Select-String` **默认不区分大小写**，并返回包含路径、行号、匹配内容等**属性的对象**。`wc -l` 统计换行符，与 PowerShell 的行计数在文件末尾没有换行等情况下可能不同。

`Get-ChildItem -Filter` **只接受一个模式**，通常由文件系统 Provider 执行过滤；需要多个名称模式时使用 `-Include`，并配合 `-Recurse` 更可靠。

---

## 4. 进程与系统资源

### 4.1 进程查看与控制

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 查看进程列表 | `ps aux` | `Get-Process` |
| 按名称查询进程 | `pgrep -a java` | `Get-Process -Name java` |
| 按 PID 查询进程 | `ps -p 1234 -f` | `Get-Process -Id 1234` |
| 终止进程（机制不同） | `kill 1234` | `Stop-Process -Id 1234` |
| 强制结束进程（近似用途） | `kill -9 1234` | `Stop-Process -Id 1234 -Force` |
| 实时监控进程 | `top` | `taskmgr.exe`（图形界面） |
| 查看进程线程数量 | `ps -p 1234 -o nlwp` | `(Get-Process -Id 1234).Threads.Count` |

### 4.2 系统资源

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 查看 CPU 信息 | `lscpu` | `Get-CimInstance Win32_Processor` |
| 查看内存信息 | `free -h` | `Get-CimInstance Win32_OperatingSystem \| Select-Object TotalVisibleMemorySize,FreePhysicalMemory` |
| 查看系统运行时间 | `uptime` | `(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime` |
| 查看磁盘容量 | `df -h` | `Get-Volume` |

关键区别：

> [!IMPORTANT] **`kill` 与 `Stop-Process` 机制不同**
> Linux 的 `kill` 默认发送 SIGTERM；Windows 的 `Stop-Process` 不等同于发送 SIGTERM，也不保证应用正常清理资源。优先使用应用自身的停止方式。

- PowerShell 的 `Get-Process` 中 `CPU` 属性是**累计 CPU 时间**（秒），不是 `top` 中的实时 CPU 使用率。
- `WorkingSet64` 表示进程**工作集大小**（字节），不等同于进程全部内存消耗。
- `Win32_OperatingSystem` 的上述两个内存字段**以 KB 为单位**，不能直接与 `free` 中的 `available` 等指标等同。

---

## 5. 网络、端口与 HTTP

### 5.1 地址、路由与连通性

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 查看 IP 地址 | `ip addr` | `Get-NetIPAddress` |
| 查看网卡及网络配置 | `ip addr` | `Get-NetIPConfiguration` 或 `ipconfig.exe /all` |
| 查看路由表 | `ip route` | `Get-NetRoute` |
| 测试主机连通性 | `ping -c 4 example.com` | `Test-Connection example.com -Count 4` |
| 测试 TCP 端口连通性 | `nc -zv 127.0.0.1 8080` | `Test-NetConnection 127.0.0.1 -Port 8080` |

### 5.2 端口与连接

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 查看 TCP 监听端口 | `ss -ltnp` | `Get-NetTCPConnection -State Listen` |
| 查看全部 TCP 连接 | `ss -tan` | `Get-NetTCPConnection` |
| 查看 UDP 端点 | `ss -uan` | `Get-NetUDPEndpoint` |
| 查询 8080 端口监听 | `ss -ltnp 'sport = :8080'` | `Get-NetTCPConnection -LocalPort 8080 -State Listen` |
| 查看连接与 PID | `ss -tunap` | `netstat.exe -ano` |

### 5.3 DNS、路由追踪与 HTTP

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| DNS 查询 | `dig example.com` | `Resolve-DnsName example.com` |
| 路由追踪 | `traceroute example.com` | `tracert.exe example.com` |
| 发送 HTTP GET | `curl http://localhost:8080` | `curl.exe http://localhost:8080` |
| 查看 HTTP 响应头（HEAD） | `curl -I http://localhost:8080` | `curl.exe -I http://localhost:8080` |
| 下载文件 | `curl -L -o a.zip https://example.com/a.zip` | `curl.exe -L -o a.zip https://example.com/a.zip` |
| 请求 JSON API 并解析 | `curl -s https://api.example.com/data \| jq .` | `Invoke-RestMethod https://api.example.com/data` |

说明：`nc`、`dig`、`traceroute`、`jq` 等工具**可能需要额外安装**。示例域名与 API 地址仅用于展示命令格式。

> [!TIP] **`ping` 通不代表端口可用**
> `ping` 成功不代表应用端口可用，应进一步检查 TCP 连接及 HTTP 响应。

---

## 6. 环境变量与开发工具

### 6.1 环境变量查看与修改

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 查看所有环境变量 | `printenv` | `Get-ChildItem Env:` |
| 查看 PATH | `echo "$PATH"` | `$env:PATH` |
| 查看 JAVA_HOME | `echo "$JAVA_HOME"` | `$env:JAVA_HOME` |
| 设置当前会话环境变量 | `export APP_ENV=dev` | `$env:APP_ENV = 'dev'` |
| 删除当前会话环境变量 | `unset APP_ENV` | `Remove-Item Env:APP_ENV` |
| 临时追加 PATH | `export PATH="$PATH:/opt/demo/bin"` | `$env:PATH += ';C:\demo\bin'` |
| 分行查看 PATH | `printf '%s\n' "$PATH" \| tr ':' '\n'` | `$env:PATH -split ';'` |

### 6.2 持久化与开发工具

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 设置持久用户环境变量 | 在 `~/.bashrc` 等适当启动文件中配置 `export` | `[Environment]::SetEnvironmentVariable('APP_ENV','dev','User')` |
| 查看 Java 命令来源 | `command -v java` | `Get-Command java` |
| 查看 Java 版本 | `java -version` | `java -version` |
| 查看 Maven 版本 | `mvn -v` | `mvn -v` |
| 查看 Python 版本 | `python3 --version` | `python --version` |
| 查看 Git 版本 | `git --version` | `git --version` |
| 查看 Docker 版本 | `docker version` | `docker version` |

关键区别：Linux PATH 分隔符为 `:`，Windows 为 `;`。PowerShell 中 `$env:` 访问当前进程的环境变量，修改后可被随后启动的子进程继承。通过 .NET 方法设置用户级持久变量通常**不会自动更新当前 PowerShell 进程**，应重新打开终端或同步修改当前进程变量。Linux 的持久配置取决于 shell 的启动方式。

---

## 7. 权限、服务与系统管理

### 7.1 用户与权限

| 功能 | Linux | PowerShell 7（Windows） |
| --- | --- | --- |
| 查看当前用户身份 | `id` | `whoami.exe /all` |
| 查看文件权限 | `ls -l a.txt` | `Get-Acl a.txt` |
| 修改文件权限 | `chmod`、`chown` | `Set-Acl`、`icacls.exe`（权限模型不同） |
| 以提升权限执行任务 | `sudo 命令` | `Start-Process pwsh -Verb RunAs`（启动提升权限的新终端） |

### 7.2 服务与日志

| 功能 | Linux | PowerShell 7（Windows） |
| --- | --- | --- |
| 查询服务 | `systemctl status nginx` | `Get-Service -Name <服务名>` |
| 列出服务 | `systemctl list-units --type=service --all` | `Get-Service` |
| 启动服务 | `sudo systemctl start nginx` | `Start-Service -Name <服务名>` |
| 停止服务 | `sudo systemctl stop nginx` | `Stop-Service -Name <服务名>` |
| 重启服务 | `sudo systemctl restart nginx` | `Restart-Service -Name <服务名>` |
| 查询系统或服务日志 | `journalctl -u nginx` | `Get-WinEvent -LogName System -MaxEvents 20`（系统事件日志示例） |

注意：`systemctl` 需要 Linux 环境启用 systemd。Windows 服务与 Linux systemd unit **并非完全等价**，Windows 事件日志也**不一定包含应用自身的日志**。

> [!NOTE] **ACL 与 `rwx` 不是同一套模型**
> Windows ACL 与 Linux 传统 rwx 权限不能直接转换；`Get-ChildItem` 的 `Mode` 列（`d`、`a`、`r`、`h`、`s`、`l` 等）表示项目类型与 Windows 文件属性，也不是 `rwx` 权限位。

修改权限或停止系统服务前应确认影响范围。

---

## 8. 管道与数据处理

Linux Bash 管道通常把一个程序的标准输出字节流传给下一个程序；PowerShell cmdlet 之间的管道通常传递对象。

### 8.1 文本与对象处理

| 功能 | Linux（Bash） | PowerShell 7（Windows） |
| --- | --- | --- |
| 管道 | `命令1 \| 命令2` | `命令1 \| 命令2` |
| 文本筛选 | `grep` | `Select-String` |
| 按字段筛选 | `awk` | `Where-Object` |
| 选择字段或属性 | `cut`、`awk` | `Select-Object` |
| 排序 | `sort` | `Sort-Object` |
| 去重 | `sort -u` | `Sort-Object -Unique` |
| 统计数量 | `wc -l` | `Measure-Object` |
| 查看对象属性与方法 | 无直接对应的通用命令 | `Get-Member` |
| 格式化为表格 | `column -t` | `Format-Table` |

### 8.2 示例：查看占用内存较高的 5 个进程

Linux：

```bash
ps -eo pid,comm,rss --sort=-rss | head -n 6
```

PowerShell：

```powershell
Get-Process |
    Sort-Object WorkingSet64 -Descending |
    Select-Object -First 5 Id, ProcessName, WorkingSet64
```

Linux 示例包含表头，RSS 通常以 KiB 为单位；PowerShell 的 WorkingSet64 以字节为单位。两者均可用于初步查看驻留物理内存较大的进程，但统计口径可能不同。

PowerShell 应**先筛选、排序、选择对象属性，最后再使用 `Format-Table` 展示**。不要将格式化后的输出继续当作原始进程对象处理。

---

## 9. Bash 与 PowerShell 基础语法

### 9.1 变量、比较与脚本

| 功能 | Bash | PowerShell |
| --- | --- | --- |
| 定义变量 | `name='demo'` | `$name = 'demo'` |
| 引用变量 | `"$name"` | `"$name"` |
| 注释 | `# comment` | `# comment` |
| 执行命令并获取输出 | `result=$(pwd)` | `$result = Get-Location` |
| 数值相等比较 | `[[ $n -eq 1 ]]` | `$n -eq 1` |
| 数值大于比较 | `[[ $n -gt 1 ]]` | `$n -gt 1` |
| 查看上一个外部程序退出码 | `$?` | `$LASTEXITCODE` |
| 查看上一操作是否成功 | 通过退出状态判断（`$?` 为数值） | `$?`（布尔值） |
| 执行脚本 | `bash demo.sh` | `pwsh -File .\demo.ps1` |

### 9.2 条件判断示例

```bash
if [[ -f app.log ]]; then
    echo '日志存在'
fi
```

```powershell
if (Test-Path app.log -PathType Leaf) {
    Write-Output '日志存在'
}
```

### 9.3 循环示例

```bash
for n in 1 2 3; do
    echo "$n"
done
```

```powershell
foreach ($n in 1, 2, 3) {
    Write-Output $n
}
```

PowerShell 的脚本执行还可能受到执行策略限制；不要为了运行陌生脚本而随意降低安全设置。

---

## 10. Windows、WSL2 与 Docker 开发环境

### 10.1 系统与 WSL

| 功能 | Linux / WSL2 内部 | Windows PowerShell |
| --- | --- | --- |
| 查看操作系统 | `cat /etc/os-release` | `Get-ComputerInfo` |
| 查看 WSL 发行版 | `wsl.exe --list --verbose`（WSL 互操作可用时） | `wsl --list --verbose` |
| 查看 WSL 状态 | `wsl.exe --status`（WSL 互操作可用时） | `wsl --status` |
| 进入 Ubuntu | 已位于 Ubuntu 时无需执行 | `wsl -d Ubuntu`（按实际发行版名称） |
| 关闭 WSL2 | 不建议在目标 WSL 会话内操作 | `wsl --shutdown` |
| 访问 Windows C 盘 | `cd /mnt/c`（默认自动挂载配置） | `Set-Location C:\` |
| 访问 WSL 主目录 | `cd ~` | `Set-Location '\\wsl.localhost\Ubuntu\home\用户名'` |

### 10.2 Docker

| 功能 | Linux / WSL2 内部 | Windows PowerShell |
| --- | --- | --- |
| 查看容器 | `docker ps -a` | `docker ps -a` |
| 查看容器日志 | `docker logs 容器名` | `docker logs 容器名` |
| 查看 Docker 上下文 | `docker context ls` | `docker context ls` |
| 查看 Docker Compose 服务 | `docker compose ps` | `docker compose ps` |

Docker CLI 命令通常可以直接复用，但需要确保当前 shell **能连接到预期的 Docker Engine**，并确认当前 context、路径、环境变量等是否一致。

> [!CAUTION] **`wsl --shutdown` 会中断所有 WSL 任务**
> 它会关闭正在运行的 WSL 发行版及 WSL2 虚拟机，可能中断 Docker Desktop 或其他任务。

---

## 11. 常见 PowerShell 别名与注意事项

### 11.1 常见默认别名

以下为 Windows 上 PowerShell 的常见默认别名（实际配置可通过 `Get-Alias` 验证）。

| 常见写法 | 对应的 PowerShell 命令 |
| --- | --- |
| `ls`、`dir`、`gci` | `Get-ChildItem` |
| `pwd` | `Get-Location` |
| `cd` | `Set-Location` |
| `cat`、`gc`、`type` | `Get-Content` |
| `cp`、`copy` | `Copy-Item` |
| `mv`、`move` | `Move-Item` |
| `rm`、`del`、`ri` | `Remove-Item` |
| `ps` | `Get-Process` |
| `kill` | `Stop-Process` |
| `echo` | `Write-Output` |
| `cls`、`clear` | `Clear-Host` |
| `?` | `Where-Object` |
| `%` | `ForEach-Object` |

### 11.2 常见 Linux 写法与 PowerShell 参数语义

| Linux 写法 | PowerShell 对应 | 关键差异 |
| --- | --- | --- |
| `ls -la` | `Get-ChildItem -Force` | 别名不转换参数，`-la` 不是 `Get-ChildItem` 的参数 |
| `mkdir -p a/b` | `New-Item -ItemType Directory -Force -Path a/b` | `-Force` 可创建多级目录 |
| `cp -r src backup` | `Copy-Item src backup -Recurse` | 默认可能覆盖同名普通文件；用 `*` 时隐藏项可能跳过 |
| `mv a.txt dir/` | `Move-Item a.txt dir` | 没有 `-Recurse`；目标同名普通文件默认通常报错 |
| `rm -rf demo` | `Remove-Item demo -Recurse -Force` | 通常不进回收站；`-Force` 不绕过 ACL |
| `rm 'report[1].txt'` | `Remove-Item -LiteralPath 'report[1].txt'` | PowerShell 引号不会关闭通配符解析 |
| `rm -i a.txt` | `Remove-Item a.txt -Confirm` | 近似对应，提示行为不完全相同 |

`-WhatIf` 与 `-Confirm` 是 PowerShell 的通用安全机制，可用于许多修改类命令：**前者预览、后者请求确认**；并非所有命令都支持。

### 11.3 注意事项

- `ls -la`、`ps aux`、`rm -rf` 等 Linux 写法不能原样当作 PowerShell cmdlet 的参数使用。
- PowerShell 默认别名通常只映射命令名称，不自动转换 Linux 参数。
- `curl.exe` 明确调用 Windows 的 curl 可执行程序，避免与自定义别名或旧版 Windows PowerShell 中的 `curl` 别名混淆。
- 学习和编写 `.ps1` 脚本时，优先使用完整 cmdlet 名称，便于阅读和维护。
- Windows PowerShell 5.1 与 PowerShell 7 在部分命令、默认编码和原生命令处理方面存在差异，本表以 Windows 上的 PowerShell 7 为准。

---

## 12. Java 后端开发常用排障示例

### 12.1 Spring Boot 的 8080 端口被占用

Linux：

```bash
ss -ltnp 'sport = :8080'
ps -p 1234 -f
```

PowerShell：

```powershell
Get-NetTCPConnection -LocalPort 8080 -State Listen |
    Select-Object LocalAddress, LocalPort, OwningProcess

Get-Process -Id 1234
```

先确认监听地址、PID 和进程身份，再决定如何停止应用。上述 PID 1234 是示例值，需替换为实际查询结果。Linux 上查看其他用户进程的详细监听信息可能需要提升权限。

### 12.2 JAVA_HOME 正确，但 Java 版本不符合预期

Linux：

```bash
echo "$JAVA_HOME"
type -a java
java -version
```

PowerShell：

```powershell
$env:JAVA_HOME
Get-Command java -All
java -version
```

重点检查 PATH 中实际命中的 Java 命令。`JAVA_HOME` 正确并不代表直接执行 `java` 时一定使用该目录下的 JDK。

### 12.3 容器运行正常，但 Windows 无法访问服务

先在 Docker CLI 所在环境检查：

```text
docker ps
docker port 容器名
docker logs --tail 50 容器名
```

然后在 Windows PowerShell 测试宿主机映射端口（以 8080 为例）：

```powershell
Test-NetConnection 127.0.0.1 -Port 8080
curl.exe -I http://127.0.0.1:8080
```

排查方向：容器是否运行、应用是否监听正确地址与端口、端口是否发布到宿主机、Docker Engine 所在环境，以及必要时的 WSL 网络配置和防火墙。HEAD 请求不被应用支持时，可改用普通 GET 验证。

---

## 13. 官方参考资料

- [GNU Bash Reference Manual](https://www.gnu.org/software/bash/manual/)
- [GNU Coreutils Manual](https://www.gnu.org/software/coreutils/manual/)
- [PowerShell 官方文档](https://learn.microsoft.com/powershell/)
- [PowerShell About 主题](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/)
- [WSL 基本命令](https://learn.microsoft.com/windows/wsl/basic-commands)
- [Docker CLI 参考](https://docs.docker.com/reference/cli/docker/)

> 学习原则：Linux 作为主要系统学习方向；PowerShell 作为 Windows 本地开发与排障的补充技能。遇到陌生命令时先查帮助，不必背诵全部参数。
