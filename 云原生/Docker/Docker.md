# 🐳 Docker 学习笔记（面向 Spring Boot 项目）

---

## 0. 🚀 新手极简速查

> 如果你忘了 Dockerfile 和 Compose 到底是干啥的，只看这一块就够了

### 0.1 **Dockerfile 是什么？**

- **一句话定义**：Dockerfile 是一份 **“自动化的安装说明书”**，Docker 照着它就能自动生成一个干净的镜像
- **核心指令（记住这4个就够了）**：

  | 指令 | 作用 | 大白话 |
  | :--- | :--- | :--- |
  | **FROM** | 指定基础镜像 | “基于谁” |
  | **WORKDIR** | 设置工作目录 | “进哪个文件夹干活” |
  | **COPY** | 复制文件到镜像 | “把代码拷进去” |
  | **CMD** | 容器启动时执行的命令 | “开机后自动运行啥” |

> **注意**：`COPY` 是构建时复制文件，`CMD` 是运行时才执行

- **什么时候用**：你写了一个项目（Spring Boot / Python / Node），需要把它打包成镜像去部署

- **怎么用**：

  ```bash
  docker build -t my-app .   # 打包成镜像（末尾 . 是构建上下文目录，见 §5.3.1）
  docker run -p 8080:8080 my-app  # 运行
  ```

- **示例**：

  ```dockerfile
  # 1. 基础环境：我用 Python 3.9 官方系统当底子
  FROM python:3.9
  
  # 2. 设置工作目录：进到容器里的 /app 文件夹干活
  WORKDIR /app
  
  # 3. 复制文件：把电脑里的代码复制进容器里
  COPY . .
  
  # 4. 启动命令：容器运行时，执行 python app.py
  CMD ["python", "app.py"]
  ```

---

### 0.2 **Docker Compose 是什么？**

- **一句话定义**：当你需要**同时管理多个容器**（如：后端 + MySQL + Redis）时，Compose 是一张 **“一键启动全家桶的布局图”**
- **核心字段（记住这4个就够了）**：

  | 关键词 | 大白话解释 | 举例 |
  | :--- | :--- | :--- |
  | **services** | 声明“我要开几个店” | 下面缩进的都是你要启动的容器 |
  | **build** | “现场用 Dockerfile 现做” | `build: .` 代表用当前目录的 Dockerfile 现打包 |
  | **image** | “去网上直接下载现成的” | `image: redis` 代表直接去官方仓库拽一个 Redis 过来用，连 Dockerfile 都不用写！ |
  | **depends_on** | “启动顺序” | 短语法只控制启动顺序，不等待数据库就绪；需 healthcheck 与 service_healthy，应用仍应支持重试 |

- **`docker-compose.yml`示例**（注意后缀是 `.yml`）：

  ```yaml
  # 使用当前 Compose Specification，无需 version 字段
  # 2. 核心：定义所有需要启动的“服务”
  services:
  
    # 服务A：你的 Python 后端（基于刚才的 Dockerfile）
    web:
      build: .                # 意思是：“去当前目录找 Dockerfile 来构建”
      ports:
        - "5000:5000"         # 把容器的 5000 映射到电脑的 5000
      depends_on:
        - db                  # 告诉工头：“先启动数据库，再启动我”
  
    # 服务B：数据库（不用写 Dockerfile，直接从网上下载官方现成的）
    db:
      image: postgres:15      # 意思是：“去网上下载 Postgres 15 这个成品”
      environment:            # 设置数据库的密码（环境变量）
        POSTGRES_PASSWORD: "${POSTGRES_PASSWORD:?请先设置数据库密码}"
      ports:
        - "5432:5432"         # 把数据库端口暴露出来
  ```

> [!IMPORTANT]
> **重点来了**：在 Compose 文件里，`web` 服务想连接 `db` 服务，**直接在代码里写主机名 `db` 就行**（比如 `postgresql://db:5432`）。Compose 会自动帮你们配好网络，你完全不用管 IP 地址！

- **使用**：在 `docker-compose.yml` 文件所在的目录，打开终端，敲：

  ```bash
  # 一键启动所有服务（-d 代表后台运行，像开机一样）
  docker compose up -d
  
  # 一键停止所有服务
  docker compose down
  
  # 查看所有服务的运行日志（看哪里报错）
  docker compose logs -f
  ```

- **什么时候用**：你的项目需要多个容器配合工作（比如后端要连数据库、缓存、AI模型等）

---

### 0.3 **它俩到底啥关系？**

| 对比项 | **Dockerfile** | **Docker Compose** |
| :--- | :--- | :--- |
| **管什么** | 管 **“怎么做”**（如何打包一个镜像） | 管 **“怎么跑”**（如何启动一堆镜像） |
| **文件类型** | 无后缀名，叫 `Dockerfile` | 叫 `docker-compose.yml` |
| **干活的** | 描述镜像构建过程；镜像可启动多个容器 | 负责同时管理和连接 N 个容器 |
| **是否必须** | 通常用于自定义镜像；使用现成镜像可不写 | **非必须**（但项目一复杂就是神器） |

> [!TIP]
> **“Dockerfile 负责把代码装进箱子（镜像），Compose 负责把箱子和数据库、Redis 一起通上电、插上网线（运行）”**

---

### 0.4 **菜鸟救急命令**（复制即用）

| 场景 | 命令 |
| :--- | :--- |
| 把 Dockerfile 打包成镜像 | `docker build -t my-app .` |
| 运行镜像 | `docker run -p 8080:8080 my-app` |
| 启动 compose 全家桶 | `docker compose up -d` |
| 关停 compose 全家桶 | `docker compose down` |
| 查看容器日志（找报错） | `docker logs 容器名 --tail 50` |
| 查看容器退出码 | `docker inspect 容器名 --format='{{.State.ExitCode}}'` |

---

<a id="1-核心概念"></a>

## 1. Docker 基础概念与使用场景

测试里用容器替代本地数据库的做法见 [软件测试体系 4.3 Testcontainers 管理测试实例](../../软件工程与计算机基础/软件测试/知识笔记/软件测试体系.md#43-testcontainers-管理测试实例)。

- **镜像（Image）**：**只读模板**，包含应用和运行时文件（如 `app.jar`、Java 21 和相关库），也可指定默认启动命令。
- **容器（Container）**：**从镜像创建的实例**，可启动、停止、删除。容器启动后，应用进程在其中执行。
- **镜像仓库（Repository）**：**同名镜像及其标签的集合**；**Docker Hub 是托管仓库的注册服务**（Registry）

### 1.1 容器化技术

> [!ABSTRACT]
> **容器化**把应用、运行时、依赖和可随应用分发的配置打包进镜像。部署时，从镜像创建容器来运行应用。

---

#### 1.1.1 Spring Boot 应用怎么交付

| 交付方式 | 交付内容 | 目标机器需要准备 |
| :--- | :--- | :--- |
| 直接交付 JAR | `app.jar` | 版本匹配的 Java 运行时及其他系统依赖 |
| 交付容器镜像 | `app.jar`、Java 运行时和相关依赖 | 兼容的容器运行环境 |

> [!INFO]
> 同一镜像可以减少不同机器上的依赖版本差异。同一台 Linux 服务器也可以同时运行项目 A（Java 17）和项目 B（Java 21），因为两个容器各自使用镜像里的 Java。

> [!NOTE]
> 数据库连接等配置仍需按部署环境提供。MySQL 作为独立服务运行时，应用容器需要能访问它。

---

### 1.2 Docker 镜像是什么

---

#### 1.2.1 镜像里有哪些内容

以 Spring Boot 镜像 `my-java-app:1.0` 为例，镜像包含文件系统层和镜像配置。 [Docker 镜像基础](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-an-image/)

| 组成 | 示例 |
| :--- | :--- |
| **文件系统层** | 基础系统文件和库、Java 21 可执行文件和运行库、`app.jar` |
| **镜像配置** | 工作目录 `/app`、默认启动命令 `java -jar app.jar`、环境变量默认值 |

Java 21 在镜像里以文件形式保存。容器启动时，才会按启动配置创建 Java 进程。见 [§4.2 `docker run` 如何启动应用](#42-docker-run-如何启动应用)。

---

### 1.3 Docker 解决了哪些问题

---

#### 1.3.1 环境一致性、隔离与交付

| 问题 | Docker 的做法 |
| :--- | :--- |
| **环境一致性** | 把 Spring Boot 应用和 Java 21 一起打包。不同机器部署同一镜像时，使用镜像里相同的运行时和依赖。 |
| **环境隔离** | 让两个容器分别使用各自的 Java 17 和 Java 21。容器有各自的进程和文件系统视图，同时共享底层 Linux 内核。 |
| **部署与迁移** | 把构建好的镜像交付给另一台兼容的机器，再创建容器运行。镜像可通过仓库分发，也可通过文件迁移。 |

[§4.6 镜像怎么迁移](#46-镜像怎么迁移) · [Docker 容器基础](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/)

---

#### 1.3.2 应用仍需要外部服务

Spring Boot 镜像可以包含正确的 Java 21 和 `app.jar`。如果应用启动时必须连接 MySQL，数据库也要在配置的地址和端口上提供服务，而且应用容器需要能访问它。

> [!NOTE]
> 假设应用启动日志同时出现 `Communications link failure` 和 `Connection refused`，说明这次 TCP 连接被拒绝。可以检查 MySQL 是否已启动并监听目标端口，以及 Spring Boot 使用的数据库地址、端口和容器网络是否正确。应用如果在启动时必须连上数据库，就可能因此启动失败。 [Linux `connect(2)`](https://man7.org/linux/man-pages/man2/connect.2.html)

---

#### 1.3.3 Spring Boot 和 MySQL 分开部署

Spring Boot 容器运行应用镜像，MySQL 容器运行官方 `mysql` 镜像。两个容器加入同一个自定义 Docker 网络。若 Compose 中的数据库服务名是 `mysql`，应用可通过 `mysql:3306` 连接数据库。 [§6.2 自定义网络](#62-自定义网络) · [MySQL 官方镜像](https://hub.docker.com/_/mysql)

- **独立更新**。发布新版 Spring Boot 时，只需替换应用容器，继续使用原有的 MySQL 容器。
- **独立扩展**。可以增加 Spring Boot 实例，让它们连接同一个 MySQL 服务。 [Docker 多容器应用](https://docs.docker.com/get-started/docker-concepts/running-containers/multi-container-applications/)
- **数据持久化**。给 MySQL 的数据目录 `/var/lib/mysql` 挂载命名卷。即使将来重建 MySQL 容器，也可以挂载原来的卷来保留数据。 [§7.1.2 命名卷](#712-命名卷方便备份与共享) · [Docker 卷的生命周期](https://docs.docker.com/engine/storage/volumes/#a-volumes-lifecycle)

> [!NOTE]
> 两个容器可以独立更新，服务之间仍有依赖。MySQL 停止后，Spring Boot 的数据库操作可能失败。

---

### 1.4 Docker 容器与虚拟机的区别

---

#### 1.4.1 应用使用哪个内核

| 部署方式 | 应用运行环境 | 应用使用的内核 |
| :--- | :--- | :--- |
| Ubuntu 虚拟机 | 虚拟化软件提供虚拟硬件，客户机启动自己的操作系统和系统服务 | Ubuntu 客户机的 Linux 内核 |
| Linux 上的 Docker 容器 | 应用进程使用镜像提供的用户态文件，例如命令、库和 Java 运行时 | 运行这些容器的 Linux 宿主机内核 |

多个容器共享一个内核，启动容器时只需启动配置好的应用进程及其所需进程。虚拟机还需要启动客户机操作系统。资源比较见 [§3.2 三种部署方式的资源开销](#32-三种部署方式的资源开销) · [Docker 容器与虚拟机](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/#containers-versus-virtual-machines-vms)。

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":16,"nodeSpacing":32,"rankSpacing":28,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    subgraph VM["传统虚拟机"]
        direction TB
        VM_APP("<div style='width:250px;text-align:center;line-height:1.6'><b style='font-size:17px'>虚拟机 A</b><br/>应用程序 + 用户空间软件</div>")
        VM_KERNEL("<div style='width:250px;text-align:center;line-height:1.6'><b style='font-size:17px'>独立 Linux 内核</b><br/>每个虚拟机各启动一套</div>")
        VM_HW("<div style='width:250px;text-align:center;line-height:1.6'><b style='font-size:17px'>虚拟硬件</b><br/>虚拟 CPU、内存、磁盘</div>")
        HYPERVISOR("<div style='width:250px;text-align:center;line-height:1.6'><b style='font-size:17px'>Hypervisor</b><br/>虚拟化管理层</div>")
        VM_APP --> VM_KERNEL --> VM_HW --> HYPERVISOR
    end

    subgraph CT["Docker 容器"]
        direction TB
        CT_APP("<div style='width:250px;text-align:center;line-height:1.6'><b style='font-size:17px'>容器 A</b><br/>应用程序 + 用户空间软件</div>")
        CT_RUNTIME("<div style='width:250px;text-align:center;line-height:1.6'><b style='font-size:17px'>Docker 运行时</b><br/>准备容器隔离环境</div>")
        CT_KERNEL("<div style='width:250px;text-align:center;line-height:1.6'><b style='font-size:17px'>共享 Linux 内核</b><br/>宿主机已在运行</div>")
        CT_APP --> CT_RUNTIME --> CT_KERNEL
    end

    HYPERVISOR --> HW("<div style='width:250px;text-align:center;line-height:1.6'><b style='font-size:17px'>物理硬件</b><br/>CPU、内存、磁盘、网卡</div>")
    CT_KERNEL --> HW

    classDef vm fill:#ffe49e,stroke:#ae7014,color:#172033,stroke-width:1px;
    classDef ct fill:#bdf5d8,stroke:#218555,color:#172033,stroke-width:1px;
    classDef hyper fill:#cfb0ff,stroke:#8050b5,color:#172033,stroke-width:1px;
    classDef hw fill:#e3e1db,stroke:#79746b,color:#172033,stroke-width:1px;
    class VM_APP,VM_KERNEL,VM_HW vm;
    class CT_APP,CT_RUNTIME,CT_KERNEL ct;
    class HYPERVISOR hyper;
    class HW hw;
```

---

#### 1.4.2 Ubuntu 和 Alpine 容器

> [!NOTE]
> 同一台 Linux 服务器上的 Ubuntu 容器和 Alpine 容器各自使用基础镜像提供的命令和库。两者的进程由同一个宿主 Linux 内核运行。

##### 1.4.2.1 内核不等于完整的 Linux 系统

一个完整的 Linux 系统可以粗略分为三层：

| 层次 | 主要内容 |
| :--- | :--- |
| **用户空间** | Shell、包管理器、系统命令、C 标准库、Java / Python 等应用 |
| **内核空间** | Linux 内核：进程调度、内存管理、网络、文件系统、设备管理 |
| **硬件** | CPU、内存、磁盘、网卡 |

`bash`、`ls`、`cat`、`apt` 都是用户空间中的程序，不是内核功能。应用通过**系统调用**请求内核提供能力，系统调用是用户空间与内核空间的边界。 [Linux 系统调用手册](https://man7.org/linux/man-pages/man2/syscalls.2.html)

##### 1.4.2.2 Ubuntu 与 Alpine 的用户空间差异

| 对比项 | Ubuntu | Alpine |
| :--- | :--- | :--- |
| 内核类型 | Linux | Linux |
| 常用 Shell | Bash | ash |
| 软件包管理器 | apt | apk |
| C 标准库 | glibc | musl |
| 基础工具 | GNU Coreutils 等 | BusyBox 等 |

两者调用的都是同一个 Linux 内核，差别在用户空间装了什么。镜像里的基础文件决定了容器中能直接使用哪些命令和库。

##### 1.4.2.3 共享内核的三个支撑机制

- **镜像**：提供各自的用户空间程序和基础文件，见 [§1.2 Docker 镜像是什么](#12-docker-镜像是什么)。
- **Mount Namespace 等机制**：让每个容器拥有独立的文件系统视图，见 [§3.3.5 Mount Namespace](#335-mount-namespace-与挂载视图隔离)。
- **Linux 内核**：为两个容器中的程序提供进程调度、网络等底层能力。

> [!IMPORTANT]
> **共享内核不等于共享软件和文件。** 内核只有一份，用户空间却由各自的镜像提供；容器之间默认看不到对方的文件系统，除非显式挂载同一份数据。

##### 1.4.2.4 宿主机软件为什么不能直接使用

假设宿主机安装了 Java 21，而 Alpine 容器既没有安装 Java，也没有挂载宿主机的 Java 文件：

- `java -version` 在容器内不可用，因为没有可执行文件。
- Java 属于**用户空间**程序，不是内核能力，共享内核不会把宿主机的 Java 带进容器。
- 容器的文件系统视图来自镜像层与挂载，宿主机的 `/usr/bin/java` 不在其中。

> [!CAUTION]
> 即使把 Java 文件复制进 Alpine，也可能因 glibc 与 musl 不兼容而无法启动；这类程序需要额外的兼容层（如 `gcompat`），或改用 glibc 基础镜像。

---

<a id="144-一台物理机如何运行多个内核"></a>

#### 1.4.3 一台物理机如何运行多个内核

操作系统内核是管理进程、内存和设备的核心软件。两台虚拟机可以各自启动一套内核，由同一台物理机的 CPU 执行这些内核的指令。

**Hypervisor（虚拟机监控器）** 与宿主的虚拟化组件为每台虚拟机提供独立的虚拟硬件视图。客户机内核管理自己看到的处理器、内存和设备，虚拟化层负责协调对物理硬件的访问并提供隔离。 [Microsoft Hyper-V 架构](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/architecture)

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"nodeSpacing":32,"rankSpacing":28,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    HARDWARE("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>同一台物理机</b><br/>CPU、内存和磁盘</div>")
    HYPERVISOR("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Hypervisor</b><br/>协调对物理资源的访问，为虚拟机提供隔离</div>")
    LINUX("<div style='width:278px;text-align:center;line-height:1.6'><b style='font-size:18px'>虚拟机 A</b><br/>虚拟 CPU 和内存<br/>Linux 内核和应用</div>")
    WINDOWS("<div style='width:278px;text-align:center;line-height:1.6'><b style='font-size:18px'>虚拟机 B</b><br/>虚拟 CPU 和内存<br/>Windows 内核和应用</div>")

    HARDWARE --> HYPERVISOR
    HYPERVISOR --> LINUX & WINDOWS

    classDef host fill:#b9ebff,stroke:#16789e,color:#172033,stroke-width:1px;
    classDef hypervisor fill:#bdf5d8,stroke:#218555,color:#172033,stroke-width:1px;
    classDef linux fill:#ffe49e,stroke:#ae7014,color:#172033,stroke-width:1px;
    classDef windows fill:#efd1ff,stroke:#8e48ad,color:#172033,stroke-width:1px;
    class HARDWARE host;
    class HYPERVISOR hypervisor;
    class LINUX linux;
    class WINDOWS windows;
```

- **CPU**。客户机内核把应用的工作分配给虚拟 CPU（vCPU），虚拟化层再把可运行的 vCPU 调度到宿主的 CPU 上。假设宿主有 4 个物理核心，两台虚拟机各配置 4 个 vCPU。每台虚拟机都看到 4 个虚拟处理器，宿主仍有 4 个物理核心。两台虚拟机同时满载时可能竞争 CPU 时间。 [Hyper-V 的虚拟处理器调度](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/manage/manage-hyper-v-scheduler-types#understand-how-hyper-v-virtualizes-processors)
- **内存**。各客户机看到独立的内存地址范围，虚拟化层把这些地址映射到宿主的实际内存。若宿主有 16 GB 物理内存，宿主系统和各虚拟机共同使用这 16 GB。虚拟机的实际占用随配置和运行需求而变。 [Hyper-V 的内存处理](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/architecture#interrupt-and-memory-handling)

WSL 2 利用 Hyper-V 的部分虚拟化能力，在轻量级虚拟机中运行 Linux 内核。Docker Desktop 使用 WSL 2 后端时，Linux 容器的隔离由这台虚拟机里的 Linux 内核提供。同一个后端启动的容器共享该内核。 [Microsoft WSL 常见问题](https://learn.microsoft.com/en-us/windows/wsl/faq#does-wsl-2-use-hyper-v) · [Docker Desktop 的 WSL 2 后端](https://docs.docker.com/desktop/features/wsl/)

---

### 1.5 Docker 的典型使用场景

| 场景 | 示例 | Docker 提供的便利 |
| :--- | :--- | :--- |
| **本地开发** | 为 Spring Boot 项目启动指定版本的 MySQL 或 Redis | 减少宿主机上的安装步骤，按项目管理服务版本和启动配置。 |
| **应用部署** | 将 Spring Boot 和 Java 运行时打包为镜像，再部署到 Linux 服务器 | 用同一镜像交付应用及其运行环境，便于部署和迁移。 |
| **自动化测试** | 在 CI 中为集成测试启动临时数据库 | 每次测试可从指定的镜像和初始化配置开始，任务结束后清理容器。 |

> [!NOTE]
> **MySQL 运行数据需要单独迁移。** 在新服务器上使用同一镜像可以启动相同版本的 MySQL。运行后创建的 `school` 数据库保存在数据目录里。迁移时可以备份并恢复数据库，也可以通过数据卷迁移数据。 [§7.1.2 命名卷](#712-命名卷方便备份与共享) · [Docker 卷的生命周期](https://docs.docker.com/engine/storage/volumes/#a-volumes-lifecycle)

[CI/CD 笔记 §8.1 测试数据库](../DevOps/CI-CD.md#81-ci-数据库必须独立准备) · [GitHub Actions 服务容器](https://docs.github.com/en/actions/tutorials/use-containerized-services/use-docker-service-containers)

---

## 2. Docker 架构与运行环境

<a id="18-docker-engine"></a>

### 2.1 Docker Engine

**Docker Engine** 用于构建镜像、运行和管理容器。它采用客户端与服务端架构。 [Docker Engine 官方说明](https://docs.docker.com/engine/)

- **CLI** 提供命令行入口。
- **Engine API** 定义客户端与服务端的通信接口。
- **`dockerd`** 在后台持续运行，管理镜像、容器、网络和数据卷。

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"nodeSpacing":32,"rankSpacing":28,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    CLI("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Docker CLI（docker）</b><br/>解析命令，显示操作结果</div>")
    DAEMON("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Docker Daemon（dockerd）</b><br/>接收请求，管理镜像、容器、网络和数据卷</div>")
    RUNTIME("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>containerd 等运行组件</b><br/>执行容器的创建、启动等操作</div>")

    CLI <-->|"Docker Engine API：请求与响应"| DAEMON
    DAEMON -->|"协调容器操作"| RUNTIME

    classDef client fill:#e8dcd1,stroke:#8a674f,color:#172033,stroke-width:1px;
    classDef server fill:#e1ddee,stroke:#74618f,color:#172033,stroke-width:1px;
    classDef runtime fill:#efdde5,stroke:#9e637f,color:#172033,stroke-width:1px;
    class CLI client;
    class DAEMON server;
    class RUNTIME runtime;
```

**Server（服务端）** 是以 `dockerd` 为核心、提供 Docker API 的软件服务，可以与 CLI 在同一台电脑上运行，也可以部署在远程主机。 [Docker 客户端与服务端架构](https://docs.docker.com/get-started/docker-overview/#docker-architecture)

收到创建或启动容器的请求后，守护进程会协调 `containerd` 等组件在服务端环境中执行操作。 [Docker 容器运行时](https://docs.docker.com/engine/daemon/alternative-runtimes/)

> [!NOTE]
> **容器查询遇到连接错误**。`docker --version` 成功只说明 CLI 能完成本地版本查询。若 `docker ps` 提示无法连接守护进程，可从三个方面排查。 [§2.2.3 命令与守护进程的关系](#223-哪些命令需要连接守护进程)
>
> - **服务状态**。确认目标守护进程是否运行。本机 Docker Desktop 的后台服务未启动时也会出现这个现象。 [Docker 守护进程连接故障排查](https://docs.docker.com/engine/daemon/troubleshoot/#unable-to-connect-to-the-docker-daemon)
> - **连接地址**。确认 CLI 指向的地址正确且可达。 [检查 CLI 连接的目标](https://docs.docker.com/engine/daemon/troubleshoot/#check-which-host-your-client-is-connecting-to)
> - **访问权限**。确认当前用户能访问目标服务的通信端点。例如在 Linux 上，访问 Docker 的 Unix 套接字需要相应权限。 [Docker Engine 在 Linux 上的权限说明](https://docs.docker.com/engine/install/linux-postinstall/#manage-docker-as-a-non-root-user)

---

<a id="17-docker-cli-与守护进程"></a>

### 2.2 Docker CLI 与守护进程

---

<a id="171-组件职责"></a>

#### 2.2.1 组件职责

| 组件 | 职责 |
| :--- | :--- |
| **Docker CLI**（`docker`） | 解析命令，通过 Docker API 向目标守护进程发出请求，再显示返回的结果。 |
| **Docker Daemon**（`dockerd`） | 接收请求，管理镜像、容器、网络和数据卷。启动容器时，协调底层运行时。 |

守护进程在后台持续接收请求并管理容器。每次在终端调用 CLI，CLI 都可以向同一个守护进程查询或操作它管理的容器。CLI 和守护进程可以分别运行在不同的系统环境或机器上。 [Docker 官方架构说明](https://docs.docker.com/get-started/docker-overview/#docker-architecture)

---

<a id="172-命令执行过程"></a>

#### 2.2.2 命令执行过程

**查询运行中的容器**

```powershell
docker ps
```

1. **PowerShell** 找到并启动 `docker.exe`，把 `ps` 作为参数传给它。
2. **Docker CLI** 解析 `ps`，通过 Docker API 向守护进程请求容器列表。
3. **`dockerd`** 查询容器状态，返回正在运行的容器列表。
4. **Docker CLI** 将返回的结果显示为表格。

> [!NOTE]
> - **连接失败**。CLI 可以解析 `ps`。目标守护进程未运行时，查询在连接阶段失败，CLI 会报告连接错误。 [守护进程连接故障排查](https://docs.docker.com/engine/daemon/troubleshoot/#unable-to-connect-to-the-docker-daemon)
> - **列表为空**。守护进程正常响应且没有运行中的容器时，命令成功，表格没有容器条目。 [`docker ps` 命令参考](https://docs.docker.com/reference/cli/docker/container/ls/)

**启动 Nginx 容器**

```powershell
docker run -d --name web nginx
```

| 命令组成 | 作用 |
| :--- | :--- |
| `-d`（`--detach`） | 在后台运行容器。启动后，CLI 无须保持连接。 |
| `nginx` | 指定 Nginx 镜像。省略标签时使用 `nginx:latest`。 |

[`docker run` 命令参考](https://docs.docker.com/reference/cli/docker/container/run/)

1. **PowerShell 启动客户端**。PowerShell 调用 `docker.exe`，把镜像名和运行选项传给它。
2. **CLI 请求创建容器**。CLI 解析参数，通过 Docker API 将创建请求发给守护进程。
3. **守护进程检查镜像并创建容器**。取得镜像后，守护进程准备容器配置和可写层。在默认的 `missing` 策略下，镜像检查有两种结果。 [镜像拉取策略](https://docs.docker.com/reference/cli/docker/container/run/#set-the-pull-policy---pull) · [§4.2 `docker run` 如何启动应用](#42-docker-run-如何启动应用)

   - **镜像已存在**。守护进程直接使用已有镜像。
   - **镜像缺失**。守护进程通知 CLI，由 CLI 请求拉取。成功后 CLI 重试创建，失败时命令在创建容器前结束。

4. **Nginx 开始运行**。CLI 请求启动已创建的容器，守护进程协调底层组件启动 Nginx 主进程。`containerd` 管理容器的生命周期，默认使用 `runc` 按 OCI 运行时规范创建和启动容器。 [Docker 容器运行时](https://docs.docker.com/engine/daemon/alternative-runtimes/) · [runc 项目说明](https://github.com/opencontainers/runc)

> [!NOTE]
> **CLI 退出之后**。`docker run -d` 成功时，CLI 输出容器 ID 并退出。`dockerd` 负责容器管理和启动协调，容器中的 Nginx 主进程由 Linux 内核调度执行。Docker 后端和 Nginx 主进程继续运行时，关闭 PowerShell 后，在新终端连接同一个守护进程仍能查询到 `web` 容器。 [§3.1 容器与宿主机的关系](#31-容器与宿主机的关系) · [Docker 后台运行模式](https://docs.docker.com/reference/cli/docker/container/run/#detached-mode--d---detach)

---

<a id="174-哪些命令需要连接守护进程"></a>

#### 2.2.3 哪些命令需要连接守护进程

| 命令 | 信息来自哪里 | 需要连接守护进程 |
| :--- | :--- | :--- |
| `docker --version` | 本地 Docker CLI 的版本信息 | 否 |
| `docker ps` | 守护进程管理的运行中容器列表 | 是 |

排查时，可以用 `docker --version` 确认本地 CLI 能运行，再用 `docker ps` 检查守护进程能否响应。若要查询服务端版本，见 [§2.5.6 查看 Docker 版本](#256-查看-docker-版本)。 [`docker ps` 命令参考](https://docs.docker.com/reference/cli/docker/container/ls/)

---

<a id="19-docker-registry-与镜像拉取"></a>

### 2.3 Docker Registry 与镜像拉取

---

<a id="191-registry-与-docker-hub"></a>

#### 2.3.1 Registry 与 Docker Hub

**Registry（镜像仓库服务）** **负责存储和分发容器镜像**。 [Docker Registry 官方说明](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-registry/)

**Docker Hub** 是 **Docker 运营的镜像托管平台**。Docker 默认使用它提供的 Registry 服务。Hub 还提供账号和组织管理、公开与私有仓库、访问权限和网页管理功能。 [Docker Hub 功能](https://docs.docker.com/docker-hub/) · [Docker Hub 仓库管理](https://docs.docker.com/docker-hub/repos/)

**自建 Registry** 也可以分发镜像。例如公司可以自己部署私有 Registry，开发人员和部署服务器用包含该仓库地址的镜像引用，按各自获得的权限推送或拉取。 [Docker Registry 官方说明](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-registry/)

> [!example]
> 例如，在 Windows 构建好 Spring Boot 镜像 `my-java-app:1.0` 后，用 `docker tag` 为它添加包含目标仓库地址的引用，再推送到该仓库。有权限的 Linux 服务器可用同一个完整引用拉取。 [§4.6 镜像怎么迁移](#46-镜像怎么迁移)

一个 Registry 可以托管多个 Repository，同一个 Repository 可以用不同的标签标记镜像版本。 [镜像仓库与版本管理](镜像仓库与版本管理.md)

---

<a id="192-一次-docker-pull-如何完成"></a>

#### 2.3.2 一次 `docker pull` 如何完成

##### 2.3.2.1 拉取镜像并检查本地列表

以下用 Alpine 官方镜像演示。先拉取，再按完整引用查询当前 Engine 的镜像列表。 [Alpine 官方镜像](https://hub.docker.com/_/alpine)

```powershell
docker pull alpine:latest
docker image ls alpine:latest
```

| 输出 | 怎么读 |
| :--- | :--- |
| `Pull complete` | 对应的镜像层已拉取完成。整次拉取的结果要看最后的状态。 |
| `Digest: sha256:…` | 仓库中本次获取的清单或镜像索引的内容摘要，可用于固定拉取的内容。对照本地 `Id` 时，见 [§4.5.1 查看镜像元数据](#451-查看镜像元数据)。 |
| `Status: Downloaded newer image` | 本次成功下载了镜像。提示 `Image is up to date` 时，本地镜像已与远端该标签指向的内容一致。 |

结束后用列表确认 `alpine:latest` 已在当前 Engine 上可用。旧版列表将 `alpine` 和 `latest` 分列显示。磁盘用量和 `U` 标记的读法见 [§4.1.1 查看与识别本地镜像](#411-查看与识别本地镜像)。 [`docker pull` 输出示例](https://docs.docker.com/reference/cli/docker/image/pull/#examples) · [`docker image ls` 按名称和标签查询](https://docs.docker.com/reference/cli/docker/image/ls/#list-images-by-name-and-tag)

##### 2.3.2.2 Engine 如何获取和保存镜像

`alpine:latest` 是镜像引用的简写，按 Docker 的默认命名规则展开为 `docker.io/library/alpine:latest`。CLI 通过 Docker Engine API 发出拉取请求，守护进程从 Registry 获取标签指向的镜像内容，下载缺少的层并复用已有的层。 [镜像引用规则](https://docs.docker.com/reference/cli/docker/image/tag/) · [`docker pull` 命令参考](https://docs.docker.com/reference/cli/docker/image/pull/)

> [!INFO]
> `docker pull` 省略标签时默认使用 `latest`，例如 `docker pull hello-world` 等同于 `docker pull hello-world:latest`。仓库维护者决定 `latest` 指向哪个版本，发布时间更晚的版本也可能使用其他标签。远端标签改变时，本地引用仍指向原来的镜像，可以重新拉取来更新。 [`docker pull` 命令参考](https://docs.docker.com/reference/cli/docker/image/pull/#pull-an-image-from-docker-hub) · [镜像仓库与版本管理](镜像仓库与版本管理.md)

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"nodeSpacing":32,"rankSpacing":28,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    CLI("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Docker CLI</b><br/>docker pull alpine:latest</div>")
    DAEMON("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>dockerd</b><br/>处理镜像拉取请求</div>")
    REGISTRY("<div style='width:278px;text-align:center;line-height:1.6'><b style='font-size:18px'>Registry</b><br/>提供镜像内容</div>")
    STORAGE("<div style='width:278px;text-align:center;line-height:1.6'><b style='font-size:18px'>目标 Engine 的镜像存储</b><br/>保存镜像内容，复用已有层</div>")

    CLI -->|"发出拉取请求"| DAEMON
    DAEMON <-->|"请求与下载镜像"| REGISTRY
    DAEMON -->|"保存镜像内容"| STORAGE

    classDef client fill:#e8dcd1,stroke:#8a674f,color:#172033,stroke-width:1px;
    classDef server fill:#e1ddee,stroke:#74618f,color:#172033,stroke-width:1px;
    classDef registry fill:#efdde5,stroke:#9e637f,color:#172033,stroke-width:1px;
    classDef storage fill:#e3e1db,stroke:#79746b,color:#172033,stroke-width:1px;
    class CLI client;
    class DAEMON server;
    class REGISTRY registry;
    class STORAGE storage;
```

**本地镜像**以 CLI 当前连接的 Docker Engine 为准。连到远程 Engine 时，拉取结果保存在远程 Engine 管理的镜像存储中。 [§2.1 Docker Engine](#21-docker-engine)

| 命令 | 作用 |
| :--- | :--- |
| `docker pull alpine:latest` | 从仓库获取镜像，使它在目标 Engine 上可用 |
| `docker image ls` | 查看目标 Engine 已保存的镜像，见 [§4.1.1 查看与识别本地镜像](#411-查看与识别本地镜像) |
| `docker run --name web nginx:latest` | 用镜像创建并启动名为 `web` 的容器 |
| `docker ps` | 查看目标 Engine 上正在运行的容器 |

单独拉取时，Docker 只更新目标 Engine 的镜像存储。需要创建并启动容器时，使用 `docker run`。它默认使用目标 Engine 中已有的镜像，缺少时再尝试拉取。 [§2.2.2 创建与拉取流程](#222-命令执行过程)

---

<a id="110-docker-基本架构串联"></a>

### 2.4 Docker 基本架构串联

以从 PowerShell 执行 `docker run -d --name web nginx` 为例，Docker Engine 是这套容器运行与管理系统。CLI 通过 Docker Engine API 向核心服务端进程 `dockerd` 发出请求。 [§2.1 Docker Engine](#21-docker-engine)

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"nodeSpacing":32,"rankSpacing":28,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    CLI("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>PowerShell 调用 Docker CLI</b><br/>docker run -d --name web nginx</div>")
    ENGINE("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Docker Engine 服务端（dockerd）</b><br/>按默认拉取策略检查所需镜像</div>")
    LOCAL("<div style='width:278px;text-align:center;line-height:1.6'><b style='font-size:18px'>本地已有镜像</b><br/>使用本地镜像</div>")
    REGISTRY("<div style='width:278px;text-align:center;line-height:1.6'><b style='font-size:18px'>本地缺少镜像</b><br/>CLI 请求从 Registry 拉取</div>")
    CONTAINER("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>创建并启动 web 容器</b><br/>Engine 根据镜像创建容器，协调运行组件启动 Nginx</div>")

    CLI -->|"Docker Engine API"| ENGINE
    ENGINE --> LOCAL & REGISTRY
    LOCAL --> CONTAINER
    REGISTRY -->|"拉取成功后重试创建"| CONTAINER

    classDef cli fill:#b9ebff,stroke:#16789e,color:#172033,stroke-width:1px;
    classDef engine fill:#bdf5d8,stroke:#218555,color:#172033,stroke-width:1px;
    classDef local fill:#ffe49e,stroke:#ae7014,color:#172033,stroke-width:1px;
    classDef registry fill:#efd1ff,stroke:#8e48ad,color:#172033,stroke-width:1px;
    classDef container fill:#ffd3be,stroke:#b9522e,color:#172033,stroke-width:1px;
    class CLI cli;
    class ENGINE engine;
    class LOCAL local;
    class REGISTRY registry;
    class CONTAINER container;
```

镜像提供 Nginx 的程序文件和默认启动配置。容器是从该镜像创建的实例。容器中的 Nginx 进程由 Engine 所在 Linux 环境的内核调度。 [§1.2 Docker 镜像](#12-docker-镜像是什么) · [§2.2.2 启动 Nginx 的过程](#222-命令执行过程)

> [!NOTE]
> **通信结果和请求处理结果需要分别判断。** 在上面的 Nginx 示例中，守护进程先向 CLI 返回镜像缺失的结果，CLI 随后发出拉取请求。守护进程能把处理错误返回给 CLI，说明这次 API 请求和响应已经完成。 [Docker 默认拉取策略](https://docs.docker.com/reference/cli/docker/container/run/#set-the-pull-policy---pull)

| 提示 | 能确认的环节 | 排查方向 |
| :--- | :--- | :--- |
| `Cannot connect to the Docker daemon` | CLI 未能连接到目标守护进程 | 检查守护进程状态、连接地址和访问权限。 [§2.1 Docker Engine](#21-docker-engine) |
| 拉取报错含 `Error response from daemon` 和 `pull access denied` | CLI 已收到守护进程的响应，操作在获取镜像时失败，本次命令还未启动 Nginx。 | 核对镜像引用及拉取权限。 |
| `docker ps` 成功返回容器列表 | 守护进程响应了这一次查询，空列表也是有效响应。 | 比较两条命令的结果时，先确认它们连接同一个 Engine。 [`docker ps`](https://docs.docker.com/reference/cli/docker/container/ls/) · [Docker 连接上下文](https://docs.docker.com/engine/manage-resources/contexts/) |
| 守护进程返回 `The container name "/web" is already in use` | 新容器在创建阶段遇到名称冲突，`web` 已被同一个 Engine 中的容器占用。 | 用 `docker ps -a` 查看 `NAMES` 和 `STATUS`，包括已停止的容器。 |

`pull access denied` 可以定位到镜像拉取失败。具体原因仍需核实，例如镜像引用写错、仓库不存在，或访问私有仓库时未登录有拉取权限的账号。 [Moby 拉取错误处理](https://github.com/moby/moby/blob/master/daemon/containerd/image_pull.go#L237-L245) · [Registry 认证与访问范围](https://docs.docker.com/reference/api/registry/auth/)

如果 `docker ps -a` 中的 `web` 显示为 `Exited (0)`，它已停止运行，容器对象和名称仍然保留。`docker stop` 停止容器中的进程，删除容器对象会释放它占用的名称。 [列出所有容器](https://docs.docker.com/reference/cli/docker/container/ls/#show-both-running-and-stopped-containers--a---all) · [停止容器](https://docs.docker.com/reference/cli/docker/container/stop/) · [删除容器](https://docs.docker.com/reference/cli/docker/container/rm/)

---

<a id="111-docker-运行环境"></a>

### 2.5 Docker 运行环境

---

<a id="1111-docker-desktop-与-linux-docker-engine"></a>

#### 2.5.1 Docker Desktop 与 Linux Docker Engine

- **Docker Engine** 负责构建镜像、运行和管理容器。 [§2.1 Docker Engine](#21-docker-engine)
- **Docker Desktop** 是桌面应用，集成 Engine、Docker CLI、Compose 和图形界面，也负责管理本机后端，例如 Windows 上的 WSL 2 后端。 [Docker Desktop 官方说明](https://docs.docker.com/desktop/)

**Linux 容器里的进程由 Linux 内核调度**。内核还提供 namespace 来隔离进程、网络等视图，并通过 cgroup 统计和限制资源用量。因此，在符合要求的 Ubuntu 服务器上直接安装 Docker Engine，就能用服务器现有的 Linux 内核运行容器。 [§3.1 容器与宿主机的关系](#31-容器与宿主机的关系) · [Ubuntu 上的 Docker Engine](https://docs.docker.com/engine/install/ubuntu/)

| 场景 | 命令发到哪里 | Linux 容器使用的内核 |
| :--- | :--- | :--- |
| Ubuntu 服务器直接安装 Engine | Ubuntu 上的 CLI → 同机 Engine | Ubuntu 服务器的 Linux 内核 |
| Windows 上的 Docker Desktop 使用 WSL 2 后端 | PowerShell 中的 CLI → Desktop 管理的 Engine | WSL 2 虚拟机的 Linux 内核 |

CLI 指向 Desktop 管理的本地 Engine 时，图形界面和命令行看到的是同一套容器、镜像和卷。CLI 也适用于没有桌面界面的 Linux 服务器，可用于部署和排障。 [Docker Desktop 图形界面](https://docs.docker.com/desktop/use-desktop/) · [Docker Context](https://docs.docker.com/engine/manage-resources/contexts/)

---

<a id="143-windows-上的-wsl-2-与-docker"></a>

#### 2.5.2 Windows 上的 WSL 2 与 Docker

##### 2.5.2.1 系统调用与 WSL 版本

**系统调用**是应用程序向操作系统内核请求服务的接口，例如打开文件、读取数据或创建进程。以 Python 读取文本文件为例，Python 运行时会通过系统调用向内核发出文件操作请求。 [Linux 系统调用手册](https://man7.org/linux/man-pages/man2/syscalls.2.html)

```python
with open("test.txt", "r", encoding="utf-8") as f:
    print(f.read())
```

| 版本 | Linux 程序的请求如何处理 | 运行环境 |
| :--- | :--- | :--- |
| WSL 1 | 兼容层把 Linux 系统调用转换为 Windows 内核能够处理的操作。 | Windows 内核和兼容层 |
| WSL 2 | Linux 内核直接处理 Linux 系统调用。 | 由 Windows 管理的轻量级虚拟机 |

[Microsoft WSL 版本对比](https://learn.microsoft.com/zh-cn/windows/wsl/compare-versions)

> [!NOTE]
> **WSL 1 兼容的是系统调用。** `ls` 仍作为 Linux 程序执行。它请求读取目录时，兼容层将该请求转换为 Windows 内核能够处理的操作，再把结果返回给 `ls`。

##### 2.5.2.2 内核与文件系统如何共享

Docker Desktop 使用 WSL 2 后端时，Docker Engine 在专用的 `docker-desktop` WSL 发行版中运行。Docker 创建的 Linux 容器共享 WSL 2 虚拟机里的 Linux 内核。 [Docker Desktop 的 WSL 2 后端](https://docs.docker.com/desktop/features/wsl/)

> [!NOTE]
> **WSL 2 虚拟机运行完整的 Linux 内核。** 同一个 Docker Engine 启动多个 Linux 容器时，这些容器里的应用进程都向该 Linux 内核发出系统调用。 [Microsoft WSL 版本对比](https://learn.microsoft.com/zh-cn/windows/wsl/compare-versions)

在同一个 Windows 用户的常规 WSL 2 环境中，多个发行版可以同时运行在一台轻量级虚拟机里，共享该虚拟机的 Linux 内核。 [WSL 2 架构](https://learn.microsoft.com/en-us/windows/wsl/compare-versions#wsl-2-architecture) · [Docker Desktop 的 WSL 2 后端](https://docs.docker.com/desktop/features/wsl/#enable-docker-in-a-wsl-2-distribution)

| 场景 | 分开的部分 | 共享的部分 |
| :--- | :--- | :--- |
| 同一个 Ubuntu 发行版的多个终端窗口 | 各自的 Shell 会话，可运行不同程序 | Ubuntu 的根文件系统、WSL 2 虚拟机及其 Linux 内核 |
| 同时运行 Ubuntu、Debian 等 WSL 2 发行版 | 各发行版的根文件系统和进程命名空间 | WSL 2 虚拟机及其 Linux 内核 |
| 同一个 Docker Engine 启动的两个普通 Linux 容器 | 各自的容器可写层 | 同一个 Linux 内核。若来自同一镜像，也共享镜像的只读层 |

同一个 Linux 内核可以同时运行使用不同文件系统视图的进程。WSL 为每个发行版挂载自己的虚拟磁盘作为根文件系统，并用进程命名空间限制进程的可见范围。 [WSL 发行版的启动过程](https://wsl.dev/technical-documentation/init/#wsl2-specific-distributions-startup) · [§3.5 容器的可写层](#35-同一个镜像如何运行多个容器)

发行版之间也可以通过共享挂载点访问文件，例如 `/mnt/wsl`。

##### 2.5.2.3 在终端检查文件与内核版本

**在终端检查文件与内核版本**

同一 Ubuntu 发行版的两个终端使用同一个 `~` 家目录：窗口 A 执行 `touch ~/docker-test.txt` 后，窗口 B 用 `ls ~/docker-test.txt` 能看到它。两个窗口的 Shell 会话各自独立，但 `~` 都展开为同一文件系统中的同一家目录。 [Bash 的波浪号展开规则](https://www.gnu.org/software/bash/manual/html_node/Tilde-Expansion.html)

`uname -r` 输出相同只说明内核发行版本相同；判断是否共享同一个内核实例，要看两个终端所在的发行版是否运行于同一台 WSL 2 虚拟机。 [GNU `uname` 命令参考](https://www.gnu.org/software/coreutils/manual/html_node/uname-invocation.html)

---

<a id="1112-docker-在-windows-与-wsl-2-中的运行方式"></a>

#### 2.5.3 Docker 在 Windows 与 WSL 2 中的运行方式

**新增容器不等于新增一台虚拟机。** 同一 Docker Desktop WSL 2 后端中的普通 Linux 容器共享已有的 Linux 内核，不需要为每个容器再启动一个独立内核。进程、网络和文件系统视图可以隔离，CPU、内存等资源仍由同一个内核管理，资源用量可通过 cgroups 约束。 [Docker 容器与虚拟机](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/#containers-versus-virtual-machines-vms)

##### 2.5.3.1 WSL 2 后端与发行版

- **WSL 2** 提供轻量级虚拟机和 Linux 内核。选择 WSL 2 后端前，Windows 上需要有可用的 WSL 2。 [Docker Desktop 安装要求](https://docs.docker.com/desktop/setup/install/windows-install/#system-requirements)
- **`docker-desktop`** 是 Docker Desktop 管理的专用发行版，在其中运行 Docker Engine。
- **Ubuntu 24.04** 是可选的用户发行版，可以另外安装。Docker Desktop 可以仅用自己的后端运行 Linux 容器。 [Docker Desktop 的 WSL 2 后端](https://docs.docker.com/desktop/features/wsl/)

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"nodeSpacing":32,"rankSpacing":28,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    HOST("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Windows 主机</b><br/>提供 WSL 2 运行所需的虚拟化支持</div>")
    WSL("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>WSL 2 轻量级虚拟机</b><br/>为下面两个发行版提供共享的 Linux 内核</div>")
    DESKTOP("<div style='width:278px;text-align:center;line-height:1.6'><b style='font-size:18px'>docker-desktop</b><br/>独立根文件系统<br/>Docker Desktop 管理，运行 Engine</div>")
    UBUNTU("<div style='width:278px;text-align:center;line-height:1.6'><b style='font-size:18px'>Ubuntu 24.04</b><br/>独立根文件系统<br/>可选的用户发行版，提供 Bash</div>")

    HOST --> WSL
    WSL --> DESKTOP & UBUNTU

    classDef host fill:#b9ebff,stroke:#16789e,color:#172033,stroke-width:1px;
    classDef wsl fill:#bdf5d8,stroke:#218555,color:#172033,stroke-width:1px;
    classDef desktop fill:#ffe49e,stroke:#ae7014,color:#172033,stroke-width:1px;
    classDef ubuntu fill:#efd1ff,stroke:#8e48ad,color:#172033,stroke-width:1px;
    class HOST host;
    class WSL wsl;
    class DESKTOP desktop;
    class UBUNTU ubuntu;
```

在同一 Windows 用户的常规配置下，两者可以共享 WSL 2 的 Linux 内核。各发行版有独立的根文件系统和进程环境，`/etc`、`/usr` 等目录各归所属发行版。发行版可通过共享挂载点交换文件。 [Microsoft WSL 架构说明](https://learn.microsoft.com/en-us/windows/wsl/compare-versions#wsl-2-architecture) · [§2.5.2 多个终端与发行版](#252-windows-上的-wsl-2-与-docker)

> [!NOTE]
> **Docker Desktop 的 Hyper-V 后端。** 如果 Docker Desktop 使用独立的 Hyper-V 后端运行 Linux 容器，Desktop 的容器虚拟机和 Ubuntu 所在的 WSL 2 虚拟机分别使用自己的 Linux 内核。 [Windows 上的 Docker Desktop 后端选项](https://docs.docker.com/desktop/setup/install/windows-install/#system-requirements) · [Docker Desktop 的 WSL 2 隔离说明](https://docs.docker.com/desktop/features/wsl/#wsl-2-security-in-docker-desktop)

##### 2.5.3.2 安装 Ubuntu 并启用 WSL 集成

在 WSL 2 已经可用的环境中，可以用下列命令添加 Ubuntu 24.04。发行版名称以 `wsl --list --online` 列出的结果为准。 [Microsoft WSL 基本命令](https://learn.microsoft.com/en-us/windows/wsl/basic-commands)

```powershell
wsl --install -d Ubuntu-24.04
```

| 命令组成 | 作用 |
| :--- | :--- |
| `--install` | 安装 WSL 或添加指定的 Linux 发行版。 |
| `-d Ubuntu-24.04` | 用 `-d`（`--distribution`）选择 Ubuntu 24.04。 |
| `--list --online` | 列出可安装的发行版及命令所需的名称。 |

Docker Desktop 使用 WSL 2 后端运行 Linux 容器时，可以为指定的 Ubuntu 发行版启用集成。 [Docker Desktop 的 WSL 集成](https://docs.docker.com/desktop/features/wsl/#enable-docker-in-a-wsl-2-distribution)

1. 在 Docker Desktop 中打开 **Settings → Resources → WSL Integration**。
2. 开启目标 Ubuntu 发行版的开关，并应用设置。

- **启用集成后**，Ubuntu 终端的 CLI 可通过 Docker API 向 Desktop 的 Engine 发送请求，例如用 `docker ps` 查询容器。 [§2.2.2 命令执行过程](#222-命令执行过程)
- **在 PowerShell 和 Ubuntu 中对照**。两个 CLI 指向同一个 Engine，且两次查询间容器运行状态相同时，`docker ps` 会列出同一组容器。切换 Docker Context 可以改变连接目标。 [Docker 连接上下文](https://docs.docker.com/engine/manage-resources/contexts/) · [`docker ps` 命令参考](https://docs.docker.com/reference/cli/docker/container/ls/)
- **在 Ubuntu 中独立运行 Engine**。也可安装 Linux 版 Engine，让 CLI 连接 Ubuntu 自己的守护进程。在同一发行版里混用 Desktop 的 WSL 集成与直接安装的 Engine 或 CLI 可能发生冲突。 [Ubuntu 上的 Docker Engine](https://docs.docker.com/engine/install/ubuntu/) · [Docker Desktop 的 WSL 2 后端配置](https://docs.docker.com/desktop/features/wsl/#turn-on-docker-desktop-wsl-2)

> [!TIP]
> 已启用 WSL 集成时，Ubuntu 中的 `docker` 命令直接连到 Desktop 的 Engine，**不需要再安装一次 Docker Engine**；再装一份反而可能与集成环境冲突。

##### 2.5.3.3 查看发行版和运行状态

```powershell
wsl -l -v
```

`-l`（`--list`）列出已安装的发行版，`-v`（`--verbose`）一并显示运行状态和 WSL 版本。示例输出如下。

```text
  NAME              STATE      VERSION
* Ubuntu-24.04      Running    2
  docker-desktop    Running    2
```

这里的 `VERSION` 是 WSL 版本。两行都标为 `Running` 和 `2`，表示两个 WSL 2 发行版都在运行。内核的共享关系要结合 Desktop 的实际后端和 WSL 2 架构判断。 [Microsoft WSL 发行版列表命令](https://learn.microsoft.com/en-us/windows/wsl/basic-commands#list-installed-linux-distributions)

---

<a id="173-windows-与-wsl-2-中的运行位置"></a>

#### 2.5.4 Windows 与 WSL 2 中的运行位置

- **Windows**。从 PowerShell 调用的 Docker CLI 在这里运行。
- **WSL 2**。Docker Desktop 使用 WSL 2 后端时，守护进程和它启动的 Linux 容器在这里运行。容器共享 WSL 2 提供的 Linux 内核。 [§2.5.2 Windows 上的 WSL 2 与 Docker](#252-windows-上的-wsl-2-与-docker) · [Docker Desktop 的 WSL 2 后端](https://docs.docker.com/desktop/features/wsl/)

---

<a id="1114-docker-服务的启动与停止"></a>

#### 2.5.5 Docker 服务的启动与停止

在 Windows 使用 Desktop 的本地 Linux Engine 时，先启动 Desktop 并等 Engine 就绪。执行 `docker run -d --name web nginx` 后，Engine 创建并启动 `web` 容器，Nginx 进程随后运行。

| 操作对象 | 启动 | 停止 | 查看状态 |
| --- | --- | --- | --- |
| **Windows 上的 Docker Desktop** | `docker desktop start` | `docker desktop stop` | `docker desktop status` |
| Linux 上由 `systemd` 管理的 `docker.service` | `sudo systemctl start docker` | `sudo systemctl stop docker` | `sudo systemctl status docker` |
| 已存在的 `web` 容器（Engine 可用时） | `docker start web` | `docker stop web` | `docker ps -a` |

**使用条件**：

- **Windows**。使用桌面应用启停，或在支持 Desktop CLI 的版本中使用表中的 `docker desktop` 命令。 [Docker Desktop CLI](https://docs.docker.com/desktop/features/desktop-cli/)
- **Linux**。在管理该 Engine 的 Linux 系统中运行 `systemctl`。如果当前发行版的 PID 1 不是 `systemd`，命令在访问 Docker 服务前就会失败。使用 WSL 集成时，Desktop 的 Engine 由 Windows 上的 Docker Desktop 管理。 [Linux 上启动 Docker Daemon](https://docs.docker.com/engine/daemon/start/) · [WSL 的 systemd 说明](https://learn.microsoft.com/en-us/windows/wsl/systemd) · [§2.5.3 WSL 运行方式](#253-docker-在-windows-与-wsl-2-中的运行方式)
- **单个容器**。确保 Engine 可用且容器已存在。`docker ps -a` 列出当前 Engine 上的所有容器，包括已停止的容器。 [§4.1 基础命令](#41-基础命令)

> [!WARNING]
> Desktop 停止后，本地 Engine 不再提供服务：`docker ps`、`docker info` 等需要连接 Engine 的命令会失败；正在运行的容器通常停止，但镜像与容器配置保留。重新启动 Desktop 后能否自动启动容器，取决于重启策略和停止前的状态。 [Docker Daemon 停止时的默认行为](https://docs.docker.com/engine/daemon/live-restore/) · [容器重启策略](https://docs.docker.com/engine/containers/start-containers-automatically/) · [§2.2.3](#223-哪些命令需要连接守护进程)

---

<a id="1115-查看-docker-版本"></a>

#### 2.5.6 查看 Docker 版本

| 命令 | 读取的信息 | 对 Engine 连接的要求 |
| --- | --- | --- |
| `docker --version` | **本机 Docker CLI 的版本** | 无需连接 Engine |
| `docker version` | **本机 `Client` 及目标 `Server` 的版本信息** | 获取 `Server` 信息时需要 |

**怎么看输出**

| 输出部分 | 重点字段 | 能确认什么 |
| :--- | :--- | :--- |
| `Client` | `OS/Arch`：客户端的目标系统和架构；`Context`：当前的 Docker 连接配置名。 | 本机客户端的信息。 [Docker Context](https://docs.docker.com/engine/manage-resources/contexts/) |
| `Server` | Engine 和运行组件的版本；`Engine` 下的 `OS/Arch` 对应服务端平台。 | 目标 Engine 已通过 Docker API 响应这次版本查询。 [Docker 版本命令参考](https://docs.docker.com/reference/cli/docker/version/) · [§2.1 Docker Engine](#21-docker-engine) |
| 连接错误 | 本次尝试访问的 API 端点，例如 Windows 上的 `npipe://` 表示本机命名管道。 | 连接失败时仍可能显示 `Client`，不能据此判断服务端可用。 [Docker Desktop 的连接端点](https://docs.docker.com/desktop/troubleshoot-and-support/faqs/general/#how-do-i-connect-to-the-remote-docker-engine-api) |

---

<a id="1116-查看-docker-系统信息"></a>

#### 2.5.7 查看 Docker 系统信息

```powershell
docker info
```

输出的 `Server` 部分显示当前连接的 Engine 管理的资源和运行环境。 [`docker info` 命令参考](https://docs.docker.com/reference/cli/docker/system/info/)

| 查看目的 | 字段 | 含义 |
| :--- | :--- | :--- |
| 资源数量 | `Containers` | Engine 管理的容器总数，包括已停止的容器。 |
| 资源数量 | `Images` | 该 Engine 上的镜像数量。同一镜像的多个标签只计一次。 |
| 服务端版本 | `Server Version` | Engine 服务端的版本。 |
| 运行平台 | `Operating System` | Engine 报告的操作系统或运行环境名称。 |
| 运行平台 | `Kernel Version` | Engine 运行环境使用的内核版本。 |
| 运行平台 | `OSType` | 服务端的容器平台类型，例如 `linux`。 |
| 运行平台 | `Architecture` | 服务端报告的架构，例如 `x86_64`。 |
| 运行平台 | `Name` | Engine 报告的主机名。 |
| 可见资源 | `CPUs` | Engine 进程可见的逻辑 CPU 数。 |
| 可见资源 | `Total Memory` | Engine 运行环境报告的总内存。 |
| 数据位置 | `Docker Root Dir` | Engine 报告的 Docker 数据根目录。 |

> [!CAUTION]
> `CPUs` 和 `Total Memory` 是 Engine 运行环境**可见的容量**，不是当前使用量。**实时 CPU 与内存用量用 `docker stats` 查看**；**磁盘占用用 `docker system df` 查看**，见 [§9.1.1](#261-读懂-docker-system-df)。 [Engine 系统信息实现](https://github.com/moby/moby/blob/master/daemon/info.go) · [`docker stats` 命令参考](https://docs.docker.com/reference/cli/docker/container/stats/)

- **平台**。把 `Operating System`、`OSType` 和 `Kernel Version` 一起读。Windows 上使用 Docker Desktop 的 WSL 2 后端时，Engine 仍使用 Linux 内核。 [Docker Desktop 的 WSL 2 后端](https://docs.docker.com/desktop/features/wsl/)
- **路径**。`Docker Root Dir` 以 Engine 服务端的文件系统为参照。在 Windows 的 Docker Desktop Linux 后端中，它是 Docker Desktop 管理的 Linux 环境里的路径。 [Docker Daemon 的数据目录](https://docs.docker.com/engine/daemon/#daemon-data-directory)

按需查看其他配置字段。`Storage Driver` 对应镜像与容器的存储后端，`Logging Driver` 对应日志驱动，`Cgroup Version` 和 `Runtimes` 对应资源隔离与容器运行时，代理字段可用于排查镜像拉取。 [`docker info` 输出示例](https://docs.docker.com/reference/cli/docker/system/info/#examples)

---

## 3. 容器隔离与资源管理

<a id="16-容器与宿主机的关系"></a>

### 3.1 容器与宿主机的关系

在原生 Linux 上，容器里的进程由宿主机内核调度，使用宿主机的 CPU、内存和磁盘。以一台 8 核 CPU、16 GB 内存、500 GB 磁盘的服务器为例，MySQL 和 Spring Boot 容器都从这台服务器获取资源，宿主机上的其他进程也会占用这些资源。

Linux 容器通常使用[命名空间（Namespace）](#33-linux-namespace-与资源视图隔离)隔离进程、网络等视图，并通过 cgroup 统计资源用量和实施已配置的限制。一个容器可以同时运行多个进程。例如，Nginx 容器中可以有一个 master 进程和多个 worker 进程。

| 对象 | 磁盘（SSD/HDD） | 运行时的 RAM 与 CPU |
| :--- | :--- | :--- |
| 镜像 | 保存程序、依赖和只读镜像层。 | 拉取、解包和读取时可能短期使用内存和 CPU。 |
| 已停止的容器 | 保留容器配置和可写层，挂载的数据另计。 | 容器里的程序已退出。 |
| 运行中的容器 | 读写可写层、挂载的数据或日志。 | 内核调度容器进程，JVM 堆和 MySQL 缓冲区会占用内存。 |
| Docker Engine | 保存守护进程的配置、元数据等。 | 守护进程和配套组件运行时使用内存和 CPU。 |

以 Java 应用为例，镜像体积表示它的存储规模。启动容器后，JVM 根据配置和运行负载使用堆等内存，运行时用量要单独查看。 [容器存储](https://docs.docker.com/engine/storage/) · [容器资源用量](https://docs.docker.com/reference/cli/docker/container/stats/)

默认情况下，容器在宿主机内核允许的范围内按需使用 CPU 和内存。部署时可以为单个容器设置上限，以减少资源竞争对其他服务的影响。 [Docker 资源限制](https://docs.docker.com/engine/containers/resource_constraints/)

**WSL 2 使用 Windows 电脑的物理 RAM。** Windows 程序和 WSL 2 虚拟机共享整台电脑的物理内存。在 Docker Desktop 的 WSL 2 后端中，守护进程与容器进程使用的是虚拟机分到的内存。WSL 2 按需分配内存，也能将部分可回收内存返还给 Windows。Linux 页缓存何时回收受 WSL 配置影响，例如 `autoMemoryReclaim`。 [Docker Desktop 的 WSL 2 后端](https://docs.docker.com/desktop/features/wsl/) · [Microsoft WSL 配置参考](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)

---

<a id="113-三种部署方式的资源开销"></a>

### 3.2 三种部署方式的资源开销

假设同一个 Spring Boot 应用使用相同的 Java 21 运行时、JVM 参数和负载。应用本身的 CPU 和内存用量通常相近，整机开销还取决于部署方式。

| 部署方式 | 运行环境的开销 |
| :--- | :--- |
| 在 Linux 上直接运行 | Java 进程直接使用宿主系统。 |
| 在 Docker 容器中运行 | Java 进程共享底层 Linux 内核，整机用量还包括 Docker 和容器相关开销。 |
| 在独立虚拟机中运行 | 整机用量还包括客户机内核和系统服务的开销。 |

假设 Java 应用直接运行时使用 600 MB 内存，仅凭这个数值无法推算容器中的内存用量。实际用量还受资源限制影响。把 Java 放进镜像，主要是为了隔离依赖、简化部署和复用交付产物。 [Docker 容器与虚拟机](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/#containers-versus-virtual-machines-vms)

> [!TIP]
> **共享镜像层节省的是磁盘空间。** 多个镜像可以复用相同的 Java 21 基础层。每个单独启动的 Java 应用仍有自己的 JVM 进程和堆。比较磁盘占用时，还要算上镜像里的基础系统库。 [Docker 镜像层与容器层](https://docs.docker.com/engine/storage/drivers/#container-and-layers)

在 Windows 上使用 Docker Desktop 的 WSL 2 后端时，比较整机资源占用要计入 WSL 2 和 Docker Desktop 的开销。 [Docker Desktop 的 WSL 2 后端](https://docs.docker.com/desktop/features/wsl/)

#### 3.2.1 启动过程对比

以同样运行 Nginx 为例，两种方式的启动路径不同。

| 步骤 | 传统虚拟机 | Docker 容器 |
| :--- | :--- | :--- |
| 1 | 初始化虚拟硬件 | 准备容器文件系统 |
| 2 | 启动独立的 Linux 内核 | 配置 Namespace、cgroups 等 |
| 3 | 初始化操作系统 | 启动 Nginx 主进程及工作进程 |
| 4 | 启动相关系统服务 | — |
| 5 | 启动 Nginx | — |

Docker 不需要重新启动完整操作系统，因为 Linux 内核已经在运行；它只需准备隔离环境，再启动应用进程。容器可以包含一个主进程和多个工作进程，这些进程都由同一个共享内核调度，见 [§3.1 容器与宿主机的关系](#31-容器与宿主机的关系)。前提是镜像已准备好、Docker Engine 正常运行。

> [!IMPORTANT]
> **容器启动的本质是启动隔离环境中的进程，而不是启动一台新的计算机。**

#### 3.2.2 资源开销减少在哪里

| 资源 | 减少开销的原因 |
| :--- | :--- |
| CPU | 不需要重复运行完整操作系统的后台任务。 |
| 内存 | 不需要为每个容器运行独立的内核。 |
| 磁盘 | 镜像只包含必要的用户空间文件，并且可以共享镜像层。 |
| 启动时间 | 不需要经历完整的操作系统启动流程。 |

容器内的应用本身仍然消耗 CPU、内存等资源；这里比较的是运行环境带来的额外开销。

容器可以发布端口供外部访问，也可以挂载宿主机目录来读写文件。

---

<a id="161-linux-namespace-与-pid-隔离"></a>

<a id="33-linux-namespace-与-pid-隔离"></a>

### 3.3 Linux Namespace 与资源视图隔离

Linux 内核通过 **Namespace（命名空间）** 隔离进程看到的资源视图。容器共享底层内核，同时可以拥有独立的进程、网络和挂载视图。 [Linux Namespace 手册](https://man7.org/linux/man-pages/man7/namespaces.7.html)

> [!NOTE]
> Linux 提供的 Namespace 不止三种，还有 UTS（主机名与域名）、IPC（进程间通信）、User（用户与权限映射）、Cgroup、Time 等。容器场景中最常讨论的是 PID、Network 和 Mount 三类。

| Namespace 类型 | 隔离的对象 | 典型表现 |
| :--- | :--- | :--- |
| [PID Namespace](#331-pid-与-pid-namespace-的区别) | 进程编号与可见范围。 | 两个容器内都可以出现 PID 1。 |
| [Network Namespace](#334-network-namespace-与端口隔离) | 网络接口、IP 地址、路由表和端口等网络环境。 | 独立网络视图中的容器都可以监听内部 TCP 80。 |
| [Mount Namespace](#335-mount-namespace-与挂载视图隔离) | 文件系统挂载视图。 | 两个容器可以看到不同的挂载结构。 |

---

<a id="为什么两个容器都能有-pid-1"></a>

<a id="331-为什么两个容器都能有-pid-1"></a>

#### 3.3.1 PID 与 PID Namespace 的区别

**PID（Process ID）是进程编号。** PID Namespace **由 Linux 内核管理**，决定 PID 的编号范围和进程的可见范围。同一个命名空间中，不同存活进程的 PID 必须唯一。

可以用学校和班级来理解这两个编号范围。把宿主机的初始 PID Namespace 看作全校，把各容器的 PID Namespace 看作不同班级。

| 学生 | 班级 | 全校编号 | 班内编号 |
| :--- | :--- | :--- | :--- |
| 张三 | 一班 | `3500` | `1` |
| 王五 | 二班 | `4600` | `1` |

> [!EXAMPLE]
> 学生对应进程，全校编号对应宿主机视角的 PID，班内编号对应容器视角的 PID。不同班级都可以有编号 `1`，不同 PID Namespace 也可以各自使用 PID `1`。

---

<a id="同一进程的不同-pid-视图"></a>

#### 3.3.2 同一进程的不同 PID 视图

##### 3.3.2.1 父子命名空间中的进程编号

PID Namespace 可以形成父子层级，宿主机的初始 PID Namespace 位于根部，宿主机进程也处于 PID Namespace 中。

假设容器 A、B 的 PID Namespace 是初始命名空间的两个直接子级，MySQL、Nginx 分别作为各自容器内的 PID 1 运行。图中箭头表示命名空间的父子关系。

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":16,"nodeSpacing":36,"rankSpacing":36,"padding":18,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    HOST_NS("<div style='width:620px;text-align:center;line-height:1.7'><b style='font-size:18px'>宿主机的初始 PID Namespace</b><br/>同一个 Linux 内核管理各层命名空间中的 PID</div>")
    MYSQL_NS("<div style='width:278px;text-align:center;line-height:1.7'><b style='font-size:18px'>容器 A：PID Namespace A</b><br/>MySQL 进程 mysqld<br/>容器内 PID：1<br/>宿主机 PID：3500</div>")
    NGINX_NS("<div style='width:278px;text-align:center;line-height:1.7'><b style='font-size:18px'>容器 B：PID Namespace B</b><br/>Nginx 进程 nginx<br/>容器内 PID：1<br/>宿主机 PID：4600</div>")

    HOST_NS --> MYSQL_NS & NGINX_NS

    classDef kernel fill:#cfb0ff,stroke:#8050b5,color:#172033,stroke-width:1px;
    classDef mysql fill:#ffbf9b,stroke:#b66c2e,color:#172033,stroke-width:1px;
    classDef nginx fill:#ffb5d4,stroke:#b84d82,color:#172033,stroke-width:1px;
    class HOST_NS kernel;
    class MYSQL_NS mysql;
    class NGINX_NS nginx;
```

图里的 `3500` 和 `1` 都指向**同一个 `mysqld` 进程**。`3500` 是它在宿主机初始 PID Namespace 中的编号，`1` 是它在容器 A 的 PID Namespace 中的进程编号。两个编号均由同一个 Linux 内核管理。

##### 3.3.2.2 进程可见范围

- 初始 PID Namespace 可以看到两个子命名空间中的进程。命名空间可以继续嵌套，可见范围也包括更深层的后代。
- 两个兄弟分支各自看到本命名空间及其后代的进程。对可见进程的操作仍受权限限制。 [Linux PID Namespace 手册](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html)

---

<a id="适用范围"></a>

#### 3.3.3 适用范围

- Docker 默认使用独立的 PID Namespace；`--pid=host`、`--pid=container:<名称或ID>` 可以共享相应的 PID Namespace。 [Docker PID 配置](https://docs.docker.com/reference/cli/docker/container/run/)

- Docker Desktop 使用 WSL 2 后端时，这里的宿主机指运行容器的 **Linux 环境**。见 [§2.5.3 Windows 与 WSL 2 中的运行方式](#253-docker-在-windows-与-wsl-2-中的运行方式)。

---

#### 3.3.4 Network Namespace 与端口隔离

**Network Namespace 提供独立的网络环境**，隔离网络接口、IP 地址、路由表以及 TCP/UDP 端口空间等。 [Linux Network Namespace 手册](https://man7.org/linux/man-pages/man7/network_namespaces.7.html)

这种隔离由内核提供，无需为每个容器单独配备物理网卡。

##### 3.3.4.1 容器内部的监听端口

下图以两个 Nginx 容器为例。它们各有独立的 Network Namespace，都在各自的网络环境内监听 TCP `0.0.0.0:80`。示例省略宿主机端口发布。

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":16,"nodeSpacing":36,"rankSpacing":36,"padding":18,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    KERNEL("<div style='width:620px;text-align:center;line-height:1.7'><b style='font-size:18px'>同一个 Linux 内核</b><br/>管理两个独立的 Network Namespace</div>")
    WEB_A("<div style='width:278px;text-align:center;line-height:1.7'><b style='font-size:18px'>容器 A：Nginx</b><br/>Network Namespace A<br/>监听 TCP 0.0.0.0:80</div>")
    WEB_B("<div style='width:278px;text-align:center;line-height:1.7'><b style='font-size:18px'>容器 B：Nginx</b><br/>Network Namespace B<br/>监听 TCP 0.0.0.0:80</div>")

    KERNEL --> WEB_A & WEB_B

    classDef kernel fill:#cfb0ff,stroke:#8050b5,color:#172033,stroke-width:1px;
    classDef left fill:#ffbf9b,stroke:#b66c2e,color:#172033,stroke-width:1px;
    classDef right fill:#ffb5d4,stroke:#b84d82,color:#172033,stroke-width:1px;
    class KERNEL kernel;
    class WEB_A left;
    class WEB_B right;
```

- **内部端口可以重复**：两个 TCP 80 属于不同的端口空间，因此不会直接冲突。在同一 Network Namespace 中，同一 IP 的同一 TCP 监听端口通常会冲突；共享监听 Socket 等例外见 [§6.5.1 监听端点与端口复用](#651-监听端点与端口复用)。

- **回环地址属于当前网络视图**：`127.0.0.1` 指向当前命名空间自身，因此 A、B 各自的 `127.0.0.1:80` 互不冲突。`0.0.0.0` 也只表示当前命名空间内的监听范围。见 [§6.3 回环地址](#63-回环地址loopback与容器网络)。

##### 3.3.4.2 容器互访与宿主机端口发布

- **隔离后仍可通信**：Docker 可以通过虚拟网络接口、bridge 等机制连接不同命名空间；具体能否通信取决于网络配置。同一自定义网络内的容器可通过对方的 IP 或容器名访问监听端口，例如各自监听 80 的两个 Nginx 容器可用 `172.18.0.x:80` 互访。见 [§6.2 自定义网络](#62-自定义网络)及 [Docker 网络概览](https://docs.docker.com/engine/network/)。

> [!WARNING]
> **加入同一网络不等于共享 Namespace。** 各容器的 IP、网络接口、回环地址、路由表和端口空间仍然独立；同一 bridge 网络只提供连通性与名称解析。可以理解为连接同一个路由器的几台电脑：网络环境各自独立，只是彼此可达。

- **宿主机发布端口另算**：两个容器内部都监听 80，并不意味着它们能同时发布到宿主机同一 IP 的同一 TCP 端口。见 [§6.5 端口绑定](#65--p-绑定-ip127001-vs-0000)。

以上示意以独立的 Network Namespace 为前提。`host`、`container` 网络模式会共享相应的网络环境，适用条件见 [§6.1 网络模式](#61-网络模式详解)及 [Docker 共享网络配置](https://docs.docker.com/engine/network/#container-networks)。

---

#### 3.3.5 Mount Namespace 与挂载视图隔离

##### 3.3.5.1 挂载与文件系统视图

`/` 是进程看到的文件系统根目录。**挂载（mount）** 由内核把文件系统或目录接到指定路径，例如把另一块磁盘的文件系统挂载到 `/data`。符号链接（symlink）通过一个特殊文件记录目标路径。 [Linux 符号链接手册](https://man7.org/linux/man-pages/man7/symlink.7.html)

Mount Namespace 隔离进程看到的挂载结构。两个容器执行 `ls /` 时，看到哪些目录取决于镜像与挂载配置。容器可以使用同一块磁盘上的数据。 [Linux Mount Namespace 手册](https://man7.org/linux/man-pages/man7/mount_namespaces.7.html)

| 机制 | 主要作用 |
| :--- | :--- |
| Mount Namespace | 隔离进程可见的挂载列表与挂载结构。 |
| 镜像层与容器可写层 | 提供容器默认的文件内容及写入位置，见 [§3.5](#35-同一个镜像如何运行多个容器)。 |
| Volume、Bind Mount | 在指定容器路径接入卷或宿主机目录，见 [§7.1](#71-数据挂载三种方式)。 |

##### 3.3.5.2 通过绑定挂载共享数据

假设管理员把宿主机的 `/data/shared` 同时绑定挂载到两个容器的 `/app/data`。箭头表示路径映射。

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":16,"nodeSpacing":36,"rankSpacing":36,"padding":18,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    APP_A("<div style='width:278px;text-align:center;line-height:1.7'><b style='font-size:18px'>容器 A</b><br/>独立的 Mount Namespace A<br/>/app/data/config.txt</div>")
    APP_B("<div style='width:278px;text-align:center;line-height:1.7'><b style='font-size:18px'>容器 B</b><br/>独立的 Mount Namespace B<br/>/app/data/config.txt</div>")
    DATA("<div style='width:620px;text-align:center;line-height:1.7'><b style='font-size:18px'>同一份宿主机数据</b><br/>/data/shared/config.txt</div>")

    APP_A & APP_B --> DATA

    classDef left fill:#ffbf9b,stroke:#b66c2e,color:#172033,stroke-width:1px;
    classDef right fill:#ffb5d4,stroke:#b84d82,color:#172033,stroke-width:1px;
    classDef data fill:#cfb0ff,stroke:#8050b5,color:#172033,stroke-width:1px;
    class APP_A left;
    class APP_B right;
    class DATA data;
```

两个容器各有自己的挂载视图，通过绑定挂载访问**同一份底层文件**。在读写挂载且权限允许时，A 将内容从 `hello` 改成 `world`，B 重新读取时通常也会看到 `world`。应用缓存了旧内容时，需刷新缓存。 [Docker Bind Mount](https://docs.docker.com/engine/storage/bind-mounts/)

> [!WARNING]
> **Mount Namespace 隔离的是挂载视图，不是存储本身。** 两个容器把同一个卷挂到各自的 `/shared`，仍是两套独立的挂载视图，只是视图里的 `/shared` 指向同一份数据；持久化由 Volume 或 Bind Mount 接入，不由 Mount Namespace 提供。未被挂载的路径（如 `/tmp`）仍各自落在可写层，A 在 `/tmp/a.txt` 写的文件 B 看不到。

Nginx 的目录挂载示例见 [§7.1.3](#713-宿主机目录挂载开发调试最常用)。容器运行环境由多种 Namespace、[cgroups](#34-linux-cgroups-与资源限制)和文件系统机制共同组成，各自负责不同部分。

---

<a id="162-linux-cgroups-与资源限制"></a>

### 3.4 Linux cgroups 与资源限制

**cgroups（Control Groups，控制组）负责资源用量的统计与控制。** Docker 利用这套 Linux 内核机制，限制容器进程组的 CPU、内存等用量。 [Linux cgroup 文档](https://docs.kernel.org/admin-guide/cgroup-v2.html#what-is-cgroup)

---

<a id="为什么-namespace-还不够"></a>

#### 3.4.1 为什么 Namespace 还不够

容器虽然有各自的资源视图，最终仍使用同一台宿主机的 CPU 和内存。Namespace 不会自动划分固定份额，一个容器消耗过多资源，仍可能影响其他服务。

下图示例为两个容器设置不同的资源限制。

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":16,"nodeSpacing":36,"rankSpacing":36,"padding":18,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    CGROUPS("<div style='width:620px;text-align:center;line-height:1.7'><b style='font-size:18px'>Linux 内核的 cgroups 机制</b><br/>同一台宿主机：8 核 CPU / 16 GB 内存<br/>按配置统计和限制容器进程组的资源使用</div>")
    MYSQL("<div style='width:278px;text-align:center;line-height:1.7'><b style='font-size:18px'>容器 A：MySQL</b><br/>内存上限：4 GiB<br/>CPU 配额：2 个逻辑 CPU 当量</div>")
    BACKEND("<div style='width:278px;text-align:center;line-height:1.7'><b style='font-size:18px'>容器 B：Spring Boot</b><br/>内存上限：2 GiB<br/>CPU 配额：1 个逻辑 CPU 当量</div>")

    CGROUPS --> MYSQL & BACKEND

    classDef cgroups fill:#cfb0ff,stroke:#8050b5,color:#172033,stroke-width:1px;
    classDef mysql fill:#ffbf9b,stroke:#b66c2e,color:#172033,stroke-width:1px;
    classDef backend fill:#ffb5d4,stroke:#b84d82,color:#172033,stroke-width:1px;
    class CGROUPS cgroups;
    class MYSQL mysql;
    class BACKEND backend;
```

cgroups 控制的是**可以使用多少宿主机资源**，不会为容器创造一套独立的 CPU 和内存。

---

<a id="使用示例与易错点"></a>

#### 3.4.2 使用示例与易错点

多个服务共用宿主机内存时，某个程序内存泄漏会挤占其他容器。`--memory` 通过 cgroups 设置内存上限，降低这种风险。下面同时为 Nginx 容器设置 CPU 和内存上限。

```bash
docker run -d \
  --name web \
  --memory=512m \
  --cpus=1.5 \
  nginx
```

| 参数 | 含义 |
| :--- | :--- |
| `--memory=512m` | 设置 512 MiB 的内存硬限制。 |
| `--cpus=1.5` | CPU 计算时间配额上限相当于 1.5 个逻辑 CPU。 |

> [!CAUTION]
> **资源限制的三个易错点**
>
> - **CPU 配额不是独占核心**。`--cpus` 限制的是总体计算时间，容器线程仍可被调度到任意逻辑 CPU 上；需要限定具体 CPU 时用 `--cpuset-cpus`。cgroups 按周期（典型 100 ms）分配配额：`--cpus 0.5` 相当于每 100 ms 最多执行 50 ms。配额用尽后进入 CPU Throttling，等待下一周期继续执行。 [Docker CPU 限制](https://docs.docker.com/engine/containers/resource_constraints/#cpu)
>
> - **内存上限不是预先分配**。程序按需使用内存，设置 `512m` 不会立即占用 512 MiB；多个容器的上限之和也可以超过物理内存，未使用的部分不预留，其他容器仍可使用剩余物理内存。 [Linux 内存限制](https://docs.kernel.org/admin-guide/cgroup-v2.html#memory-interface-files)
>
> - **超过上限会触发 OOM Kill**。内核先尝试回收内存，仍无法满足时终止相关进程；OOM 即 Out Of Memory。若被终止的是容器主进程，容器会停止，`--restart` 可按策略重新启动，但无法修复内存泄漏。

| 对比 | `--memory` | `--cpus` |
| :--- | :--- | :--- |
| 限制对象 | 内存使用量。 | CPU 计算时间配额。 |
| 达到限制后的表现 | 回收内存，仍不足可能 OOM Kill。 | CPU 限流，等待后续周期。 |
| 是否终止容器 | 主进程被杀时容器停止。 | 通常不会，只表现为执行变慢。 |

`--memory` 不等于内存与 Swap 的总额度，Swap 额度还受宿主机和 `--memory-swap` 配置影响。 [Docker 内存与 Swap](https://docs.docker.com/engine/containers/resource_constraints/#--memory-swap-details)

---

<a id="namespace-与-cgroups-怎么区分"></a>

#### 3.4.3 Namespace 与 cgroups 怎么区分

| 机制 | 主要作用 | 对应需求 |
| :--- | :--- | :--- |
| Namespace | 决定进程**能看到哪些**系统资源（视图隔离）。 | 容器 A 默认看不到容器 B 的进程。 |
| cgroups | 统计和限制进程组**能使用多少**资源。 | 容器 A 的内存使用不超过设置的上限。 |

#### 3.4.4 谁配置规则，谁执行限制

以 `docker run -d --name nginx-lab --cpus 2 --memory 512m nginx:latest` 为例，各环节的职责不同：

| 操作 | 负责组件 |
| :--- | :--- |
| 解析用户输入的命令 | Docker CLI |
| 接收容器创建请求 | Docker Daemon（`dockerd`） |
| 准备容器运行环境 | Engine 及运行时组件（如 `containerd`、`runc`） |
| 配置 cgroups 资源限制 | Docker 后端及运行时组件 |
| 实际执行 CPU、内存限制 | Linux 内核 |
| 调度容器内的进程 | Linux 内核 |

> [!IMPORTANT]
> **Docker 负责容器管理，Linux 内核负责底层资源管理。** Engine 通过 cgroups 向内核写入限制规则，但真正执行规则、分配 CPU 时间的是内核；Engine 没有独立于 Linux 内核的调度系统。

容器内外的线程处于同一套内核调度体系：无论 Java 程序直接运行还是放在容器里，决定线程何时、在哪个 CPU 上执行的始终是 Linux 内核。cgroups 提供统计与限制机制，本身不决定线程的调度顺序；`--cpus` 设置的是配额上限，也不会改变调度器。是否使用容器，只改变隔离环境和资源规则，不改变「线程由内核调度」这一事实。

组件分层见 [§2.1 Docker Engine](#21-docker-engine)，运行位置见 [§1.4.1 应用使用哪个内核](#141-应用使用哪个内核)。

---

<a id="122-同一个镜像如何运行多个容器"></a>

### 3.5 同一个镜像如何运行多个容器

---

#### 3.5.1 共享只读层，独立可写层

在同一个 Docker Engine 上，可以从同一份 `nginx:latest` 镜像创建 `web1` 和 `web2`。两个容器共享镜像的只读层，各自拥有独立的可写层，并分别运行自己的 Nginx 进程。 [Docker 镜像层与容器层](https://docs.docker.com/engine/storage/drivers/#container-and-layers)

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"nodeSpacing":32,"rankSpacing":28,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    IMAGE("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>nginx:latest 镜像</b><br/>两个容器共享的只读镜像层</div>")
    WEB1("<div style='width:278px;text-align:center;line-height:1.6'><b style='font-size:18px'>web1 容器</b><br/>独立可写层，写入 /tmp/test.txt</div>")
    WEB2("<div style='width:278px;text-align:center;line-height:1.6'><b style='font-size:18px'>web2 容器</b><br/>独立可写层，保留自己的写入</div>")

    WEB1 & WEB2 --> IMAGE

    classDef image fill:#cfb0ff,stroke:#8050b5,color:#172033,stroke-width:1px;
    classDef left fill:#ffbf9b,stroke:#b66c2e,color:#172033,stroke-width:1px;
    classDef right fill:#ffb5d4,stroke:#b84d82,color:#172033,stroke-width:1px;
    class IMAGE image;
    class WEB1 left;
    class WEB2 right;
```

即使两个容器执行同一命令并产生相同输出，它们也各有自己的容器 ID、可写层和运行记录。启用日志记录时，可用容器名或容器 ID 分别查看日志。如果程序读取的文件位于各自的可写层，容器内的不同写入也可能改变程序结果。 [Docker 容器日志](https://docs.docker.com/reference/cli/docker/container/logs/) · [§3.5.2 OverlayFS 与写时复制](#352-修改已有文件copy-up)

> [!NOTE]
> **写入发生在各自的可写层。** 假设没有配置共享挂载，`web1` 写入可写层的 `/tmp/test.txt` 只出现在 `web1` 的文件系统中。需要共享文件时，可以把同一个卷挂载到两个容器中。

---

<a id="352-修改已有文件copy-up"></a>

#### 3.5.2 OverlayFS 与写时复制（Copy-on-Write）

Docker 在 Linux 上常用 **OverlayFS**（联合文件系统）将多层只读镜像层与顶层容器可写层合并为一个统一的根目录视图。容器读写文件时采用**写时复制（Copy-on-Write，CoW）**机制： [Docker OverlayFS 存储驱动](https://docs.docker.com/engine/storage/drivers/overlayfs-driver/)

| 操作 | OverlayFS 的处理方式 | 对镜像只读层的影响 |
| :--- | :--- | :--- |
| **读文件** | 从可写层向下逐层查找，命中后直接读取，**零拷贝** | 不修改 |
| **改文件（copy-up）** | 首次修改只读层中的文件时，先把**完整文件**复制到容器可写层，再修改这份副本 | 不修改（仅覆盖当前容器视图） |
| **删文件（whiteout）** | 只读层无法直接删除；在可写层创建**隐藏标记（whiteout 文件）**遮蔽底层文件（删目录时创建不透明目录） | 不修改（底层文件仍在磁盘上） |

**示例：修改镜像已有文件**

假设镜像中的 `/app/config.txt` 内容为 `hello`，`web1` 和 `web2` 都没有在 `/app` 配置挂载：

1. **读取原文件**：文件未被修改时，两个容器都直接从镜像只读层读取 `hello`。
2. **首次修改触发 copy-up**：`web1` 要把内容改为 `world`，OverlayFS 先将该文件复制到 `web1` 的可写层，再写入 `world`。
3. **视图各自独立**：同一路径优先呈现可写层版本；镜像原文件和 `web2` 均不受影响。

预期读取结果：

| 位置 | `/app/config.txt` 的内容 |
| :--- | :--- |
| 镜像只读层 | `hello` |
| `web1` | `world` |
| `web2` | `hello` |

> [!TIP]
> **写时复制带来的两条工程推论**
>
> - **容器启动为何只要零点几秒**：`docker run` 无需复制几百 MB 的整份镜像，只需挂载现有只读层并在顶部叠一层空的可写层；copy-up 仅在真正修改文件时按需发生。
> - **写密集或大文件修改避开可写层**：OverlayFS 的 copy-up 是**文件级**的，即使只改大文件中的几个字节也会先拷贝整份文件；数据库、日志等频繁写入场景应挂载 Volume，绕开存储驱动的 CoW 开销（见 [§7.1](#42-数据挂载三种方式)）。普通可写层的改动相互独立，需要多容器共享写入时改用共享挂载（见 [§3.3.5](#335-mount-namespace-与挂载视图隔离)）。

---

#### 3.5.3 停止、重启与删除后的数据

| 操作 | 对可写层、挂载数据和镜像的影响 |
| :--- | :--- |
| `docker stop web1` | 默认保留容器及其可写层，只停止其中的进程。 [停止容器](https://docs.docker.com/reference/cli/docker/container/stop/) |
| `docker start web1` | 启动同一个已停止的容器，继续使用原有可写层，之前写入的文件不会因这次启停自动清除。 [启动已有容器](https://docs.docker.com/reference/cli/docker/container/start/) |
| `docker restart web1` | 重启同一个容器，继续使用原有可写层，不因重启自动清除其中的文件。 [重启容器](https://docs.docker.com/reference/cli/docker/container/restart/) |
| `docker rm web1` | `web1` 停止后，可用此命令删除该容器及其可写层。默认保留挂载数据和原镜像，`web2` 可以继续运行。 [删除容器](https://docs.docker.com/reference/cli/docker/container/rm/) |
| `docker rmi nginx:latest` | 移除本地标签。移除最后一个标签时，Engine 会尝试删除镜像，容器仍引用该镜像时可能发生冲突。 [§4.5.3 移除标签与删除镜像](#453-移除标签与删除镜像) |

`docker start` 使用已有容器；重新执行 `docker run` 创建的是新容器，不会自动继承旧容器的可写层。

Volume 和 Bind Mount 的数据不属于普通容器可写层，其保留与清理由卷、宿主机目录及删除选项决定，不能把“删除容器”理解为“删除所有挂载数据”。挂载方式见 [§7.1](#71-数据挂载三种方式)。

---

<a id="2-常用命令"></a>

## 4. 镜像与容器操作

在查阅具体命令前，先用一张图串联 **Dockerfile、本地镜像、容器、镜像仓库与归档文件** 之间的核心流转关系：

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"15px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"diagramPadding":16,"nodeSpacing":44,"rankSpacing":44,"padding":14,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    DF("<div style='width:180px;text-align:center;line-height:1.5'><b style='font-size:17px'>Dockerfile</b><br/>构建说明与上下文</div>")
    REG("<div style='width:190px;text-align:center;line-height:1.5'><b style='font-size:17px'>Docker Registry</b><br/>远程仓库（如 Docker Hub）</div>")
    IMG("<div style='width:210px;text-align:center;line-height:1.5'><b style='font-size:17px'>本地镜像（Images）</b><br/>只读模板 · 流转核心</div>")
    TAR("<div style='width:180px;text-align:center;line-height:1.5'><b style='font-size:17px'>归档文件（*.tar）</b><br/>离线导出与迁移</div>")
    CT("<div style='width:210px;text-align:center;line-height:1.5'><b style='font-size:17px'>容器（Containers）</b><br/>运行或已停止的实例</div>")

    DF -->|"build"| IMG
    IMG -->|"tag"| IMG
    IMG -->|"push"| REG
    REG -->|"pull"| IMG
    IMG -->|"save"| TAR
    TAR -->|"load"| IMG
    IMG -->|"run / create"| CT
    CT -->|"commit"| IMG
    CT -->|"stop / start / restart"| CT

    classDef df fill:#ffe49e,stroke:#ae7014,color:#172033,stroke-width:1px;
    classDef reg fill:#b9ebff,stroke:#16789e,color:#172033,stroke-width:1px;
    classDef img fill:#cfb0ff,stroke:#8050b5,color:#172033,stroke-width:1px;
    classDef tar fill:#ffd3be,stroke:#b9522e,color:#172033,stroke-width:1px;
    classDef ct fill:#bdf5d8,stroke:#218555,color:#172033,stroke-width:1px;
    class DF df;
    class REG reg;
    class IMG img;
    class TAR tar;
    class CT ct;
```

> [!TIP]
> **抓住主线：本地镜像（Images）是整个流转的中心枢纽。**
>
> - **镜像来源**：从 `Dockerfile` 构建（`build`）、从仓库拉取（`pull`）、从离线归档导入（`load`），或从容器改动提交（`commit`，仅建议临时调试，生产应使用 `Dockerfile` 可复现构建）。
> - **镜像分发与标识**：`push` 推送到仓库、`save` 导出为离线归档；`tag` 只新增名称引用，不复制底层文件层（见 [§4.5.2](#452-为本地镜像打标签)）。
> - **容器运行与控制**：`run`（或 `create` + `start`）从镜像创建容器，后续通过 `stop` / `start` / `restart` 控制同一容器的启停状态（见 [§4.2](#42-docker-run-如何启动应用)）。

<a id="21-基础命令"></a>

### 4.1 **基础命令**

| **命令** | **功能** | **示例** |
| --------------------- | -------------------------------- | ------------------------------------------ |
| `docker run` | ==**创建并启动**一个新容器，在其中运行命令== | `docker run -d ubuntu` |
| `docker ps` | ==**列出**当前**正在运行**的容器== | `docker ps` |
| `docker ps -a` | 列出**所有**容器（包括已停止的容器） | `docker ps -a` |
| `docker build` | ==使用`Dockerfile`**构建镜像**== | `docker build -t my-image .` |
| `docker image ls`（`docker images`） | 列出目标 Engine 的本地镜像，见 [§4.1.1 查看与识别本地镜像](#411-查看与识别本地镜像) | `docker image ls` |
| `docker pull` | 从 Docker 仓库**拉取镜像** | `docker pull ubuntu` |
| `docker push` | 将**镜像推送**到 Docker 仓库 | `docker push my-image` |
| `docker exec` | ==在运行的容器中**执行命令**== | `docker exec -it container_name bash` |
| `docker stop` | **停止**一个或多个容器 | `docker stop container_name` |
| `docker start` | **启动**已停止的容器 | `docker start container_name` |
| `docker restart` | **重启**一个容器 | `docker restart container_name` |
| `docker rm` | **删除**一个或多个**容器**；运行中的容器需加 `-f` 强制删除 | `docker rm -f nginx-lab` |
| `docker rmi` | **移除本地镜像标签或镜像**，见 [§4.5.3 移除标签与删除镜像](#453-移除标签与删除镜像) | `docker rmi hello-lab:v1` |
| `docker logs` | ==**查看容器的日志**== | `docker logs container_name` |
| `docker inspect` | 获取容器或镜像的**详细信息** | `docker inspect container_name` |
| `docker exec -it` | 进入容器的交互式终端 | `docker exec -it container_name /bin/bash` |
| `docker network ls` | 列出所有`Docker`**网络** | `docker network ls` |
| `docker volume ls` | 列出所有`Docker`**卷** | `docker volume ls` |
| `docker compose up -d` | 后台启动多容器应用（从 docker-compose.yml 文件） | `docker compose up -d` |
| `docker compose down` | 停止并删除由`docker-compose`启动的容器、网络等 | `docker compose down` |
| `docker compose logs -f` | 实时查看`compose`服务日志 | `docker compose logs -f backend` |
| `docker compose restart` | 重启`compose`中的某个服务 | `docker compose restart backend` |
| `docker compose ps` | 列出`compose`管理的容器状态 | `docker compose ps` |
| `docker info` | 显示`Docker`系统的**详细信息** | `docker info` |
| `docker version` | 显示`Docker`客户端和守护进程的**版本信息** | `docker version` |
| `docker stats` | 显示容器的实时资源使用情况 | `docker stats` |
| `docker login` | 登录`Docker`仓库 | `docker login` |
| `docker logout` | 登出`Docker`仓库 | `docker logout` |
| `docker system prune -a` | 删除已停止的容器、未使用的网络、未被容器引用的镜像和未使用的构建缓存（慎用） | `docker system prune -a` |

**常用 `docker run` 选项**

| 选项 | 作用 |
| :--- | :--- |
| `-t`（`--tty`） | 分配伪终端（TTY），见 [§4.2.6](#426--t-与-it分配伪终端)。 |
| `-i`（`--interactive`） | 保持标准输入（STDIN）打开，常与 `-t` 组合为 `-it`，见 [§4.2.5](#425--i保持标准输入打开)。 |
| `-d`（`--detach`） | 后台运行。 |
| `-p 宿主机端口:容器端口` | 发布端口，不改变容器内应用的监听端口，见 [§6.5.3](#653-端口发布不改变容器内的监听端口)。 |
| `-p 绑定IP:宿主机端口:容器端口` | 发布端口并指定宿主机绑定地址。 |
| `--name` | 指定容器名称。 |
| `-e 变量=值` | 设置容器环境变量，见 [§4.3.2](#432-基本语法与示例)。 |
| `--env-file 文件` | 从文件批量读取环境变量，见 [§4.3.6](#436-批量传入--env-file)。 |
| `-v 宿主机目录:容器目录` | 挂载宿主机目录或数据卷，持久化数据，见 [§7.1](#42-数据挂载三种方式)。 |
| `--mount type=…,source=…,target=…` | 显式声明挂载参数，见 [§7.1.4](#714---mount更明确的挂载写法)。 |
| `--restart=always` | 设置自动重启策略，见 [§4.8](#48--restart自动重启策略)。 |
| `-m 512m`（`--memory=512m`） | 设置 512 MiB 内存硬限制。 |
| `--cpus="1.5"` | 设置 CPU 配额限制。 |
| `--network` | 指定容器加入的网络，见 [§6.2.1.4](#6214---network-与--p-的区别)。 |
| `--network-alias` | 为容器设置在自定义网络中的别名。 |
| `--rm` | 容器退出后自动移除容器及其关联的匿名卷，见 [§4.2.7](#427---rm容器退出后自动删除)。 |

[`docker run` 选项](https://docs.docker.com/reference/cli/docker/container/run/#options)

**注意 `-t` 在不同命令中的含义**：

| 命令 | `-t` 的含义 |
| :--- | :--- |
| `docker build -t myapp:1.0 .` | `-t`（`--tag`）设置镜像引用，`myapp` 是仓库名，`1.0` 是标签。末尾 `.` 指定当前目录为[构建上下文](#531-构建上下文)（不是 Dockerfile 路径）。 |
| `docker run -t 镜像名` | TTY：为容器分配伪终端。 |

**端口绑定示例**：

```bash
# 只允许宿主机本机访问，外网/局域网连不进来
docker run -d -p 127.0.0.1:8081:8080 myapp:1.0

# 等价于 -p 8081:8080，绑定所有网卡
docker run -d -p 0.0.0.0:8081:8080 myapp:1.0
```

**网络与别名示例**：

```bash
# 加入已经创建的 app-net 网络
docker run -d --name backend --network app-net myapp:1.0

# 在自定义网络中设置别名 db
docker run -d --network app-net --network-alias db mysql:8
```

`bridge`、`host`、`none`、`container:容器名` 和自定义网络的区别，见 [§6.2.1 `docker run --network` 用法补充](#621-docker-run---network-用法补充)。

---

#### 4.1.1 查看与识别本地镜像

用 `docker image ls`（也可用 `docker images`）查看当前 Engine 保存的镜像。用 `docker ps -a` 查看已创建的容器，包括已停止的容器。 [`docker image ls` 命令参考](https://docs.docker.com/reference/cli/docker/image/ls/) · [容器列表](https://docs.docker.com/reference/cli/docker/container/ls/)

##### 4.1.1.1 镜像列表的字段

| 字段 | 读法 |
| :--- | :--- |
| `IMAGE` 或 `REPOSITORY`、`TAG` | Docker CLI 29 的默认视图用 `IMAGE` 显示 `仓库名:标签`。旧视图分两列显示，例如 `hello-world` 和 `latest`。 |
| `ID` 或 `IMAGE ID` | 通常显示缩写。多行 ID 相同时，这些引用指向同一个镜像。 |
| `CREATED` | 旧视图中的镜像创建时间，来自镜像元数据。 |
| `SIZE` | 传统镜像存储下的镜像层累计大小。 |
| `CONTENT SIZE`、`DISK USAGE` | 使用 containerd 镜像存储时，前者统计已保存的镜像内容，层通常为压缩格式。后者还计入已解包层。 |
| `EXTRA` 中的 `U` | 至少有一个现有容器引用该镜像，已退出的容器也计入。 |

[Docker 29.0.0 发布说明](https://docs.docker.com/engine/release-notes/29/#2900) · [Docker CLI 新版列表](https://github.com/docker/cli/pull/6566/files) · [Engine 镜像空间与引用统计](https://raw.githubusercontent.com/moby/moby/docker-v29.5.2/daemon/containerd/image_list.go)

##### 4.1.1.2 核对磁盘占用与容器引用

不同 ID 的镜像也可以共享底层数据，逐行相加会重复计算。用 `docker system df -v` 查看共享与独占空间，用 `docker stats` 查看运行中容器的内存。 [§9.1.1 读懂 `docker system df`](#261-读懂-docker-system-df)

排查镜像引用时，用 `docker ps -a` 查找容器。标签改过指向时，核对容器实际引用的镜像 ID。删除容器会移除它持有的引用。 [§4.2.1 一次性容器与退出状态](#421-hello-world一次性容器与退出状态)

---

<a id="112-docker-run-如何启动应用"></a>

### 4.2 `docker run` 如何启动应用

假设镜像 `my-java-app` 包含 Java 21 和 `app.jar`，启动命令为 `java -jar app.jar`。

```bash
docker run my-java-app
```

1. **准备镜像**。Docker 管理目标机器上的镜像文件，将解包后的镜像层用于容器文件系统。
2. **创建容器**。Docker 以只读镜像层为基础，默认给新容器添加自己的可写层。
3. **启动应用**。容器内的 Java 21 执行 `app.jar`。宿主机无需单独安装 Java。

[`docker run` 命令参考](https://docs.docker.com/reference/cli/docker/container/run/) · [镜像层与容器层](https://docs.docker.com/engine/storage/drivers/#container-and-layers)

| 命令 | 对启动命令的处理 |
| :--- | :--- |
| `docker build` | 将 Dockerfile 中的 `CMD` 写入镜像配置，作为容器启动时的默认命令或参数。 |
| `docker create` | 创建容器并确定启动配置，包括从镜像继承的默认值和本次指定的覆盖项。容器处于 `Created` 状态，等待启动。 |
| `docker start` | 按保存的配置启动已有容器的主进程，沿用容器 ID。 |
| `docker run` | 创建并启动新容器，分配新的容器 ID。 |
| `docker restart` | 运行中的容器先停止再启动，已停止的容器直接启动。两种情况都沿用原来的容器 ID。 |

[`docker create` 命令参考](https://docs.docker.com/reference/cli/docker/container/create/) · [`docker start` 命令参考](https://docs.docker.com/reference/cli/docker/container/start/) · [`docker restart` 命令参考](https://docs.docker.com/reference/cli/docker/container/restart/) · [§5.1.2 RUN、CMD 与 ENTRYPOINT](#312-cmd-vs-entrypoint)

**容器生命周期状态**（对应 `docker ps -a` 的 `STATUS` 列）：

| 状态 | 含义 | 常见触发方式 |
| :--- | :--- | :--- |
| `Created` | 配置与可写层已就绪，主进程尚未启动。 | `docker create` |
| `Running` | 主进程运行中，显示为 `Up …`。 | `docker run`、对 Created 或 Exited 容器执行 `docker start` |
| `Exited` | 主进程已结束。 | 正常结束、程序崩溃、`docker stop` 或 `docker kill` |
| `Restarting` | 退出后按重启策略正在重新拉起。 | 配置 `--restart` 且进程反复退出，见 [§4.8](#48--restart自动重启策略) |

> [!TIP]
> `docker run` 相当于 `docker create` 加 `docker start` 两步合并。`Exited` 只表示主进程结束，容器对象、可写层和日志仍在，可继续 `docker start`、`docker logs`、`docker inspect`、`docker cp`；执行 `docker rm` 之后这些才一并清除，见 [§3.5.3](#353-停止重启与删除后的数据)。

状态转换关系如下（图中常见写法的 `STOPPED` 对应 `docker ps -a` 的 `Exited`）：

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":16,"nodeSpacing":36,"rankSpacing":36,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    CREATE_CMD("<div style='width:250px;text-align:center;line-height:1.6'><b style='font-size:17px'>docker create</b><br/>只创建，不启动</div>")
    RUN_CMD("<div style='width:250px;text-align:center;line-height:1.6'><b style='font-size:17px'>docker run</b><br/>创建并启动</div>")
    CREATED("<div style='width:250px;text-align:center;line-height:1.7'><b style='font-size:17px'>Created</b><br/>配置与可写层就绪<br/>主进程尚未启动</div>")
    RUNNING("<div style='width:250px;text-align:center;line-height:1.7'><b style='font-size:17px'>Running</b><br/>主进程运行中（Up）</div>")
    EXITED("<div style='width:250px;text-align:center;line-height:1.7'><b style='font-size:17px'>Exited</b><br/>主进程已结束<br/>容器对象仍保留</div>")
    PAUSED("<div style='width:250px;text-align:center;line-height:1.7'><b style='font-size:17px'>Paused</b><br/>进程暂停，不占用 CPU</div>")
    DELETED("<div style='width:250px;text-align:center;line-height:1.7'><b style='font-size:17px'>Deleted</b><br/>容器与可写层已清除</div>")

    CREATE_CMD -->|"create"| CREATED
    CREATED -->|"start"| RUNNING
    RUN_CMD -->|"run"| RUNNING
    RUNNING -->|"stop / kill"| EXITED
    EXITED -->|"start"| RUNNING
    RUNNING <-->|"pause / unpause"| PAUSED
    CREATED -->|"rm"| DELETED
    EXITED -->|"rm"| DELETED

    classDef cmd fill:#e8dcd1,stroke:#8a674f,color:#172033,stroke-width:1px;
    classDef created fill:#ffe49e,stroke:#ae7014,color:#172033,stroke-width:1px;
    classDef running fill:#bdf5d8,stroke:#218555,color:#172033,stroke-width:1px;
    classDef exited fill:#ffd3be,stroke:#b9522e,color:#172033,stroke-width:1px;
    classDef paused fill:#e1ddee,stroke:#74618f,color:#172033,stroke-width:1px;
    classDef deleted fill:#e3e1db,stroke:#79746b,color:#172033,stroke-width:1px;
    class CREATE_CMD,RUN_CMD cmd;
    class CREATED created;
    class RUNNING running;
    class EXITED exited;
    class PAUSED paused;
    class DELETED deleted;
```

---

#### 4.2.1 hello-world：一次性容器与退出状态

用 `hello-world` 检查 Engine 能否启动一次性容器。

```powershell
docker run hello-world
```

> [!NOTE]
> 本地缺少镜像时，Docker 先尝试拉取，再创建并启动容器；拉取失败则不会创建容器。

成功输出包含下面的关键行：

```text
Hello from Docker!
```

镜像的 `Config.Cmd` 为 `["/hello"]`。Docker 执行容器内的 `/hello` 并把标准输出传给终端。主进程正常结束后，用 `docker ps -a` 查看保留的容器，预期状态为 `Exited (0)`。未指定 `--name` 时，Docker 会自动生成容器名。 [hello-world 官方镜像配置](https://github.com/docker-library/repo-info/blob/master/repos/hello-world/remote/latest.md#hello-worldlatest---linux-amd64) · [§5.1.2 RUN、CMD 与 ENTRYPOINT](#312-cmd-vs-entrypoint)

| 状态示例 | 如何理解 |
| :--- | :--- |
| `Up … (healthy)` | 容器正在运行，配置的健康检查当前报告健康。 [健康检查状态](https://docs.docker.com/reference/dockerfile/#healthcheck) |
| `Exited (0)` | 主进程已退出，退出码为 0，通常表示正常结束；容器对象仍在列表中。 |
| `Exited (255)` | 主进程以非零退出码结束；仅凭 255 无法确定原因，仍需查看日志等证据。 |

> [!IMPORTANT]
> **停止不等于删除。** `Exited` 只说明主进程结束，容器对象和可写层仍保留，需要执行 `docker rm` 才会移除。

拉取阶段遇到令牌请求中断时，见 [§9.6 拉取镜像时的认证 EOF](#96-拉取镜像时的认证-eof)。

---

#### 4.2.2 指定本次启动命令

语法为 `docker run [选项] 镜像 [命令] [参数]`。 [`docker run` 命令参考](https://docs.docker.com/reference/cli/docker/container/run/)

```powershell
docker run --name alpine-lab alpine:latest echo "Hello from Alpine"
```

| 命令组成 | 作用 |
| :--- | :--- |
| `echo "Hello from Alpine"` | 指定要运行的程序 `echo`，以及包含空格的单个参数 `Hello from Alpine`。 |

镜像名后的命令和参数会覆盖 Alpine 的默认 `CMD`（`["/bin/sh"]`）。如果镜像设有 exec 形式的 `ENTRYPOINT`，这些参数会交给入口程序。 [Alpine 官方镜像配置](https://github.com/docker-library/repo-info/blob/master/repos/alpine/remote/latest.md) · [§5.1.2 RUN、CMD 与 ENTRYPOINT](#312-cmd-vs-entrypoint)

> [!TIP]
> 排查启动失败时，先确认实际执行的命令：对照 `docker ps --no-trunc` 的 `COMMAND` 列或镜像的 `Config.Cmd`，检查覆盖后的命令是否符合预期。

主进程 `echo` 打印 `Hello from Alpine` 后正常退出。用 `docker ps -a` 可以看到保留的容器及其 `Exited (0)` 状态。`docker ps` 只列出运行中的容器。 [Docker 容器列表](https://docs.docker.com/reference/cli/docker/container/ls/)

---

#### 4.2.3 再次启动已有容器

`docker start` 沿用已有容器的 ID 和启动配置，从头运行一个新的主进程。`docker start` 成功时回显容器名。启动时以 `NAMES` 列的完整容器名为准，保留原有大小写。 [§2.4 名称冲突的排查](#110-docker-基本架构串联) · [`docker start` 命令参考](https://docs.docker.com/reference/cli/docker/container/start/)

```powershell
docker start -a alpine-lab
```

`-a`（`--attach`）把容器的标准输出和标准错误接到当前终端。预期再次输出 `Hello from Alpine`，随后状态变为 `Exited (0)`，容器 ID 与启动前相同（用 `docker ps -a` 核对）。

> [!WARNING]
> 已退出的容器仍占用名称，同名 `docker run` 会在创建阶段报冲突；需要复用就执行 `docker start`，不再需要则先 `docker rm`。

---

#### 4.2.4 重启正在运行的容器

用一个每 10 秒输出一行 `heartbeat` 的 Alpine 容器观察重启前后的状态。

```powershell
docker run -d --name alpine-ops alpine:latest sh -c 'while true; do echo heartbeat; sleep 10; done'
docker restart alpine-ops
```

| 命令组成 | 作用 |
| :--- | :--- |
| `sh -c '…'` | 让容器内的 Shell 执行引号中的命令。 |
| `while true` | 让作为容器主进程的 Shell 持续循环。 |
| `echo heartbeat` | 每轮向标准输出写一行 `heartbeat`。 |
| `sleep 10` | 每轮等待 10 秒，再进入下一轮。 |

> [!NOTE]
> 这里的 `-c` 是 `sh` 自己的选项，不是 `docker run` 的参数：它让 Shell 把后面整个字符串当作命令执行。去掉 `-c` 时，`sh` 会把该字符串当作脚本文件名，通常会报找不到文件。

其余参数见 [§4.1](#41-基础命令)。重启前确认容器状态为 `Up`；重启后容器 ID 和可写层沿用原来的，可用 `docker ps --filter "name=alpine-ops"` 核对。 [§3.5.3 停止、重启与删除后的数据](#353-停止重启与删除后的数据) · [Engine 重启流程](https://raw.githubusercontent.com/moby/moby/docker-v29.5.2/daemon/restart.go)

`CREATED` 中的相对时间从容器创建时开始计算，会随着时间继续增长。`STATUS` 中的 `Up` 时长从最近一次启动开始计算，重启后重新计时。要比较重启前后的确切启动时间，可查看 `State.StartedAt`。 [§4.4.1 查看容器配置与运行状态](#441-查看容器配置与运行状态)

> [!CAUTION]
> `restart` 会终止并重新启动主进程：内存中尚未持久化的状态会丢失，而可写层和挂载数据保留。需要保留会话状态时，应先落盘再重启。

---

#### 4.2.5 `-i`：保持标准输入打开

**一个运行中的程序通常有三种标准数据通道**：

- **stdin（标准输入）**：程序接收输入数据。
- **stdout（标准输出）**：程序写出正常结果。
- **stderr（标准错误）**：程序写出错误信息。

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"nodeSpacing":32,"rankSpacing":28,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart LR
    STDIN("<div style='width:160px;text-align:center;line-height:1.6'><b style='font-size:18px'>stdin</b><br/>输入</div>")
    PROG("<div style='width:160px;text-align:center;line-height:1.6'><b style='font-size:18px'>程序</b><br/>处理数据</div>")
    STDOUT("<div style='width:200px;text-align:center;line-height:1.6'><b style='font-size:18px'>stdout / stderr</b><br/>标准输出 / 标准错误</div>")

    STDIN --> PROG --> STDOUT

    classDef stdin fill:#b9ebff,stroke:#16789e,color:#172033,stroke-width:1px;
    classDef prog fill:#bdf5d8,stroke:#218555,color:#172033,stroke-width:1px;
    classDef stdout fill:#ffe49e,stroke:#ae7014,color:#172033,stroke-width:1px;
    class STDIN stdin;
    class PROG prog;
    class STDOUT stdout;
```

**以 Linux 中的 `cat` 为例。** 不指定文件时，`cat` 从标准输入读取数据并写到标准输出，输入 `hello` 就原样输出 `hello`。Python 的 `input()` 同理，等待并读取一行输入。

> [!NOTE]
> **标准输入不一定来自键盘**，也可以来自其他程序、文件或管道。

##### 4.2.5.1 `-i` 的作用

`-i`（`--interactive`）**保持容器的标准输入打开，即使 Docker 客户端没有附着在容器上**。它让容器中的程序（例如 `cat`）能从 Docker 客户端连接的标准输入读取数据。 [`docker run` 选项](https://docs.docker.com/reference/cli/docker/container/run/)

容器中的程序与宿主机中的终端处于不同的运行环境。Docker 默认**不保持容器的标准输入打开**，但在非分离模式下可以把程序的标准输出传回终端。

> [!TIP]
> `-i` 主要影响的是**输入，而不是输出**。描述它时用**标准输入通道**这一术语；「写入通道」还可能指文件写入、网络写入，含义更宽。

> [!NOTE]
> `-i` 只控制标准输入，**不是让容器在后台运行，也不是自动打开 Shell**。它不影响容器通过网络接收 HTTP 请求，也不影响程序向文件写入数据。三个参数的职责：
>
> - **`-d`（`--detach`）**：决定容器在前台还是后台运行。它**不保证容器永远运行**，容器主进程结束时容器仍会退出。
> - **`-t`（`--tty`）**：为容器分配伪终端（pseudo-TTY），涉及终端的显示与交互行为。
> - **`-i`（`--interactive`）**：只负责把标准输入接到容器。

##### 4.2.5.2 通过管道向容器传入输入

**示例：把一行数据通过管道传入容器。** 用 PowerShell 管道向 Alpine 容器中的 `cat` 传递一行数据，不进入持续交互模式。

```powershell
"Hello Docker" | docker run -i --name alpine-input-lab alpine:latest cat
```

| 命令组成 | 作用 |
| :--- | :--- |
| `alpine:latest cat` | 在 Alpine 容器中运行 `cat`。 |

**数据流向**：PowerShell 把 `"Hello Docker"` 经管道交给 Docker CLI；`-i` 让 CLI 把标准输入接到容器；`cat` 读取该行并写到 stdout，输出再传回终端；输入结束后 `cat` 读到 EOF 退出。

> [!NOTE]
> `-i` 本身**不负责读取、处理或打印**数据，真正读取并输出内容的是 `cat`。

**预期输出** `Hello Docker`。容器随后处于 `Exited (0)` 状态，不会自动删除。

> [!TIP]
> **去掉 `-i` 为什么读不到管道数据？** Docker 默认不把客户端标准输入接到容器，`cat` 一开始就读到 EOF，没有内容可输出便退出；管道里的数据根本没有到达容器。

> [!NOTE]
> **持续输入与管道输入的区别。** 直接运行 `docker run -i alpine:latest cat` 并逐行输入时，stdin 持续打开，可连续接收多行；未分配 `-t`，所以没有提示符，按 `Ctrl+C` 结束。管道数据传完即 EOF，`cat` 随即退出。

##### 4.2.5.3 什么时候需要 `-i`

| 容器用途 | 是否通常需要 `-i` |
| :--- | :--- |
| 运行 Nginx 网站服务 | 不需要 |
| 运行 Spring Boot 后端 | 不需要 |
| 运行 MySQL 数据库服务 | 不需要 |
| 运行需要 `input()` 接收数据的 Python 程序 | 需要 |
| 通过管道向容器内的程序传入数据 | 需要 |
| 进入容器 Shell 并输入命令 | 需要配合 `-t`，见 [§4.2.6.3](#4263-实操对比i-sh-与-it-sh) |

> [!NOTE]
> Spring Boot 虽然需要接收 HTTP 请求，但 HTTP 请求走的是**网络通道**，而不是标准输入，因此不需要依靠 `-i`。

##### 4.2.5.4 命令行参数与标准输入的区别

**示例：两条输出相同、传递路径不同的命令。** 两条命令最终都输出 `Hello`，但数据进入容器的方式不同。

```powershell
# 命令 A
docker run alpine:latest echo "Hello"

# 命令 B
"Hello" | docker run -i alpine:latest cat
```

| 命令 | `Hello` 如何传给容器内程序 | 是否需要 `-i` |
| :--- | :--- | :--- |
| 命令 A | 作为 `echo` 的**命令行参数**，随启动命令写入容器启动配置 | 不需要 |
| 命令 B | 通过 PowerShell 管道经**标准输入**传入 | 需要 |

> [!IMPORTANT]
> **输出相同不代表传递路径相同。** 判断是否需要 `-i`，看数据是走命令行参数还是走标准输入。`echo` 从自己的参数拿到文本，不读 stdin；`cat` 未指定文件时只从 stdin 读取，没有 `-i` 就拿不到数据。

---

#### 4.2.6 `-t` 与 `-it`：分配伪终端

`-t`（`--tty`）**为容器分配一个伪终端（Pseudo-TTY）**。

**先区分两个概念**：

- **标准输入**：程序接收数据的通道，`-i` 负责保持它打开。
- **终端**：提供人与程序交互的环境，`-t` 负责提供。

能向程序输入数据，**不等于**程序拥有完整的终端交互环境。上一节的 `cat` 只需要一个输入通道，不需要终端功能。

##### 4.2.6.1 伪终端提供什么

平时在 PowerShell 或 Linux Shell 中使用的以下功能，都依赖终端、Shell 与程序之间的协作，而不只是传输字符串：

- **交互式命令提示符**
- **方向键与命令历史**
- **退格键修改输入**
- **需要终端的程序界面**，例如 `top`
- **终端控制字符**

Linux 提供伪终端机制，让程序可以像连接到真实终端一样进行交互。Docker 的 `-t` 就是为容器分配这样的终端设备。

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"nodeSpacing":32,"rankSpacing":28,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    subgraph I_ONLY["仅使用 -i"]
        direction TB
        PS1("<div style='width:200px;text-align:center;line-height:1.6'><b style='font-size:18px'>PowerShell</b></div>")
        IN1("<div style='width:240px;text-align:center;line-height:1.6'><b style='font-size:18px'>标准输入通道</b></div>")
        P1("<div style='width:280px;text-align:center;line-height:1.6'><b style='font-size:18px'>容器内程序</b><br/>可以接收输入，但未分配伪终端</div>")
        PS1 --> IN1 --> P1
    end
    subgraph I_T["同时使用 -it"]
        direction TB
        PS2("<div style='width:200px;text-align:center;line-height:1.6'><b style='font-size:18px'>PowerShell</b></div>")
        TTY("<div style='width:240px;text-align:center;line-height:1.6'><b style='font-size:18px'>伪终端（TTY）</b></div>")
        P2("<div style='width:280px;text-align:center;line-height:1.6'><b style='font-size:18px'>容器内程序</b><br/>保持输入并提供终端交互环境</div>")
        PS2 <--> TTY <--> P2
    end

    classDef shell fill:#b9ebff,stroke:#16789e,color:#172033,stroke-width:1px;
    classDef stdin fill:#ffd3be,stroke:#b9522e,color:#172033,stroke-width:1px;
    classDef tty fill:#bdf5d8,stroke:#218555,color:#172033,stroke-width:1px;
    classDef prog fill:#efd1ff,stroke:#8e48ad,color:#172033,stroke-width:1px;
    class PS1,PS2 shell;
    class IN1 stdin;
    class TTY tty;
    class P1,P2 prog;
```

##### 4.2.6.2 `-i` 与 `-t` 的区别

| 参数 | 作用 |
| :--- | :--- |
| `-i` | 保持标准输入打开，见 [§4.2.5](#425--i保持标准输入打开)。 |
| `-t` | 分配伪终端（TTY）。 |
| `-it` | 同时启用上述两个功能。 |

两个参数相互独立，只是经常搭配使用。**`-i` 解决能否持续接收输入，`-t` 解决程序有没有终端交互环境。** Docker 官方也建议人工交互式 Shell 场景组合使用 `-it`。 [`docker run` 选项](https://docs.docker.com/reference/cli/docker/container/run/)

**场景选择**：

| 使用场景 | 参数 |
| :--- | :--- |
| 通过管道向程序传递数据 | `-i` |
| 人工进入 Linux Shell 操作 | `-it` |
| 后台运行 Spring Boot 或 Nginx | `-d` |

> [!NOTE]
> **同名短参数在不同命令中含义不同。** `docker build -t myapp:v1 .` 中的 `-t` 是 `--tag`，给镜像打标签；`docker run -it alpine:latest sh` 中的 `-t` 是 `--tty`，分配伪终端。对照表见 [§4.1](#41-基础命令)。

##### 4.2.6.3 实操对比：`-i sh` 与 `-it sh`

用 Alpine 的 `sh` 对比两种参数组合的效果。

```powershell
# 第一步：仅使用 -i
docker run -i alpine:latest sh

# 第二步：同时使用 -it
docker run -it alpine:latest sh
```

两次进入后分别执行 `pwd`、`ls`，再用 `exit` 退出。

**实测结果（Windows PowerShell 终端）**

**仅使用 `-i`**：命令没有正常执行。

```powershell
PS C:\Users\Lenovo\Desktop> docker run -i alpine:latest sh
pwd
: not found
ls
: not found
```

**同时使用 `-it`**：出现 `/ #` 提示符，命令正常执行。

```powershell
PS C:\Users\Lenovo\Desktop> docker run -it alpine:latest sh
/ # pwd
/
/ # ls
bin    etc    lib    mnt    proc   run    srv    tmp    var
dev    home   media  opt    root   sbin   sys    usr
/ # exit
```

| 观察点 | 仅 `-i` | `-it` |
| :--- | :--- | :--- |
| 是否出现提示符 | 无 | 出现 `/ #` |
| 命令能否执行 | 否，每条命令返回 `: not found` | 是，`pwd`、`ls` 正常输出 |
| 终端交互表现 | 只有输入通道，缺少行处理 | 与平时的 Linux 终端一致 |
| 适合人工操作 Shell | 不太适合 | 适合 |

> [!IMPORTANT]
> **实测与「能输入就能执行」的直觉不同。** 依据：本次 PowerShell 终端实际输出。
>
> Windows 与 Linux 的换行符不同：Windows 常用 `\r\n`（CRLF），Linux 用 `\n`（LF）。没有伪终端时，PowerShell 输入的回车可能随命令行一起进入容器，Shell 尝试执行的其实是 `pwd\r` 而不是 `pwd`，因此报 `not found`。**这是基于现象的推测，未检查实际输入的字节，尚不能完全确认。**
>
> 使用 `-it` 后，伪终端按终端规则处理输入字符（回车转换、回显、提示符），命令才正常执行。
>
> **实践建议**：在 Windows PowerShell 中交互式运行 Shell 用 `-it`；仅需单向传数据（如 [§4.2.5.2](#4252-通过管道向容器传入输入) 的 `cat`）时，`-i` 配合管道即可。

---

#### 4.2.7 `--rm`：容器退出后自动删除

`--rm` 让容器退出时**自动删除该容器**（连同可写层），不需要再手动执行 `docker rm`。

```powershell
# 不带 --rm：容器保留为 Exited (0)
docker run --name alpine-lab alpine:latest echo "Hello Docker"

# 带 --rm：主进程退出后容器自动删除
docker run --rm --name alpine-auto alpine:latest echo "Hello Docker"
```

| 组合 | 主进程退出后 |
| :--- | :--- |
| 不带 `--rm` | 容器保留为 `Exited (0)`，可用 `docker ps -a` 查到 |
| 带 `--rm` | 容器自动删除，可写层随容器移除，`docker ps -a` 中不再出现 |

**验证**：`docker ps -a` 查不到该容器，说明已删除；`docker image ls alpine:latest` 仍有输出，说明镜像未受影响。停止、重启与删除对可写层和挂载数据的影响见 [§3.5.3](#353-停止重启与删除后的数据)。

##### 4.2.7.1 什么时候使用 `--rm`

| 使用场景 | 是否推荐 |
| :--- | :--- |
| 临时测试命令 | 推荐 |
| 临时进入 Linux Shell | 推荐 |
| 一次性数据处理任务 | 适合 |
| 长期运行 Spring Boot 服务 | 通常不使用 |
| 需要保留容器进行故障排查 | 不推荐 |

##### 4.2.7.2 临时进入 Shell

```powershell
docker run --rm -it alpine:latest sh
```

输入 `exit` 退出后容器自动删除，不会积累大量已退出的实验容器。

> [!NOTE]
> `--rm` 只删除容器：**不删除镜像**，也不删除命名卷或 Bind Mount 中的数据；与该容器关联的匿名卷会被一起删除。 [`docker run --rm` 选项](https://docs.docker.com/reference/cli/docker/container/run/#rm)

#### 4.2.8 主进程决定容器的存活

在默认的独立 PID Namespace 中，容器的主进程是 PID 1。主进程退出，本次运行结束。通过 `docker exec` 启动的附加进程无法让容器继续运行，单独退出这些附加进程通常也不会停止容器。

##### 4.2.8.1 `-d` 只管宿主机这一侧

[`docker run -d`](https://docs.docker.com/reference/cli/docker/container/run/)（`--detach`）让客户端在启动容器后返回容器 ID，终端可继续使用。它不会改变容器内的启动命令，也不会延长主进程的寿命。

> [!IMPORTANT]
> **[`docker ps`](https://docs.docker.com/reference/cli/docker/container/ls/) 默认按运行状态列出容器，前台和后台启动的容器都能看到。** 如果刚拿到容器 ID 就查不到它，先用 `docker ps -a` 确认是否已退出，再用 `docker logs 容器名` 查看主进程的输出。

示例（Bash / PowerShell），启动后立即执行两条查询命令，约 60 秒后只重复最后两条，预期结果如下。

```bash
docker run -d --name timer alpine sleep 60
docker ps --filter name=timer
docker ps -a --filter name=timer
```

| 查询时机 | `docker ps` | `docker ps -a` |
| :--- | :--- | :--- |
| `sleep` 正在运行 | `Up` | `Up` |
| 约 60 秒后，`sleep` 正常结束 | 无该容器 | `Exited (0)` |

示例使用默认重启策略，未加 `--rm`。若启用 [`--rm`](#427---rm容器退出后自动删除)，退出后容器会被自动删除，`docker ps -a` 也查不到它。

##### 4.2.8.2 容器内的主进程必须在前台

**`-d` 让 Docker 客户端不再等待容器，`&` 让容器里的 Shell 不再等待子进程。** 假设启动命令是 `sh -c "java -jar app.jar &"`，且 `sh` 是 PID 1。

1. `sh` 在后台启动 `java` 子进程，随后执行到命令末尾，没有等待 Java 服务结束。
2. `sh` 退出，容器随之停止。内核会终止该 PID Namespace 中仍在运行的 Java 进程。
3. 默认情况下容器仍保留。即使看到 `Exited (0)`，也只能说明 `sh` 正常退出，不能证明 Java 服务启动成功。

长期服务应让应用持续在前台运行。可直接启动 `java -jar app.jar`，需要 Shell 展开变量时可用 `sh -c 'exec java $JAVA_OPTS -jar app.jar'` 让 Java 取代 Shell，直接接收停止信号。

#### 4.2.9 `docker stop` 的信号与 PID 1

在 Linux 容器中，[`docker stop`](https://docs.docker.com/reference/cli/docker/container/stop/) 默认先向主进程（PID 1）发送 `SIGTERM`，给应用留出清理资源的时间。超时仍未退出时，Docker 再发送 `SIGKILL`。默认等待 10 秒，可用 `docker stop --timeout 30 app` 将本次等待延长到 30 秒。

[`docker kill`](https://docs.docker.com/reference/cli/docker/container/kill/) 默认直接发送 `SIGKILL`，应用无法捕获该信号做清理。两条命令都可用 `--signal` 指定信号，镜像也可用 `STOPSIGNAL` 修改默认停止信号。

**为什么停机时会等满超时时间？**

以 `sh -c "java -jar app.jar"` 为例，如果 `sh` 保留为 PID 1，且没有向子进程转发 `SIGTERM`，Java 就收不到停机通知。此时若 `sh` 也一直没有退出，Docker 会等到超时再强制终止容器。

Linux 对 PID 1 的信号处理有特殊规则，不能假定未注册处理函数的 PID 1 会因 `SIGTERM` 退出。应用收到信号后清理耗时过长也会导致超时，应结合进程关系和停机日志判断。

> [!IMPORTANT]
> 用 Shell 启动应用时，显式使用 `exec` 可让应用取代 Shell 成为 PID 1，直接接收停止信号。本笔记的 Spring Boot 模板已使用 `ENTRYPOINT ["sh", "-c", "exec java $JAVA_OPTS -jar app.jar"]`，见 [§5.5](#34--实战模板spring-boot-生产级-dockerfile已修复优雅停机)。退出码 `137` 的其他可能见 [§9.4](#210--排障三板斧容器起不来时别慌)。

---

<a id="311--e"></a>

### 4.3 `-e`

`-e`（`--env`）用于**在启动容器时传入环境变量**，提供给容器内部的程序使用，不会直接修改宿主机的环境变量。 [`docker run` 选项](https://docs.docker.com/reference/cli/docker/container/run/)

#### 4.3.1 为什么需要环境变量

同一份镜像在不同环境运行时，往往只需替换配置。以 Spring Boot 连接 MySQL 为例：

| 配置 | 开发环境 | 生产环境 |
| :--- | :--- | :--- |
| 数据库地址（同一自定义网络中的数据库容器名） | `mysql-dev` | `mysql-prod` |
| 数据库用户名 | `dev` | `app` |
| 应用端口 | `8080` | `9090` |

如果每次改完配置都要改代码、打包、构建镜像，代价很高。目标是：**镜像不变，在创建容器时传入不同的配置**，环境变量就是常见做法。

同一个镜像可以创建多个容器，各自设置不同的环境变量，IMAGE ID 不变，无需重新构建。

| 容器 | 应用环境 | 环境变量 |
| :--- | :--- | :--- |
| 容器 A | 开发 | `APP_ENV=dev`、`SERVER_PORT=8080` |
| 容器 B | 生产 | `APP_ENV=prod`、`SERVER_PORT=9090` |

> [!NOTE]
> **设置环境变量不代表应用一定会使用它。** Spring Boot 支持用 `SERVER_PORT` 配置监听端口；自定义变量如 `APP_ENV`，需要应用里有对应的读取逻辑才会生效。Docker 负责提供环境变量，应用负责读取和使用它。

#### 4.3.2 基本语法与示例

容器默认不会继承运行 Docker CLI 的终端里的全部环境变量。以 `DB_HOST` 为例，下面两种写法的取值来源不同。

| 写法 | 容器中的值 |
| :--- | :--- |
| `-e DB_HOST=mysql` | 明确指定为 `mysql` |
| `-e DB_HOST` | Docker CLI 从自身环境中读取同名变量。若未设置，容器中也不设置该变量 |

**Linux 容器中的环境变量名区分大小写**，通常约定使用大写字母和下划线。示例（PowerShell / Bash）：

```powershell
docker run --rm -e APP_ENV=prod -e app_env=dev alpine printenv APP_ENV app_env
```

预期按查询顺序分两行输出 `prod` 和 `dev`。两个名称可以同时存在，互不覆盖。

#### 4.3.3 一次传入多个变量

```bash
docker run -d \
  --name backend \
  -e APP_ENV=production \
  -e DB_HOST=mysql \
  -e DB_PORT=3306 \
  myapp:1.0
```

#### 4.3.4 在程序中读取

##### 4.3.4.1 Spring Boot 配置绑定与占位符

**直接覆盖属性**。Spring Boot 支持松散绑定，`SERVER_PORT` 对应 `server.port`，`SPRING_DATASOURCE_URL` 对应 `spring.datasource.url`，无需在 YAML 中预留占位符。

对同一个属性，以下三种配置来源的默认优先级从高到低为 **应用命令行参数**（如 `--server.port=7070`）> **环境变量** > **`application.yml`**。

示例（PowerShell / Bash），假设镜像内的应用默认监听 `8080`，希望容器内改用 `9090`，宿主机仍用 `8080` 访问。

```bash
docker run -d -e SERVER_PORT=9090 -p 127.0.0.1:8080:9090 myapp:1.0
```

`SERVER_PORT` 决定应用监听哪个端口。`-p` 将宿主机的 `127.0.0.1:8080` 转发到容器的 `9090`，右侧端口要与实际监听端口一致。

**用占位符拼接配置**。只想替换连接地址中的主机名或端口时，可在 `application.yml` 中写 `${属性名:默认值}`。

```yaml
spring:
  datasource:
    url: jdbc:mysql://${DB_HOST:mysql}:${DB_PORT:3306}/app
```

**先替换占位符，再读连接串。** 若两个属性都未设置，Spring Boot 解析后得到 `jdbc:mysql://mysql:3306/app`。这里的主机名 `mysql` 需要能在容器网络中解析。

| 位置 | 作用 |
| :--- | :--- |
| `url:` | YAML 用冒号分隔配置键和配置值 |
| `jdbc:mysql://` | [MySQL JDBC URL](https://dev.mysql.com/doc/connector-j/en/connector-j-reference-jdbc-url-format.html) 的常用前缀，`//` 后接主机地址 |
| `${DB_HOST:mysql}` 内的 `:` | 分隔属性名和默认值。若未设置 `DB_HOST`，整个占位符替换为 `mysql` |
| `${...}:${...}` 中间的 `:` | 分隔主机名和端口，替换后仍保留在 `mysql:3306` 中 |

> [!TIP]
> 如果同时传入 `DB_HOST` 和 `SPRING_DATASOURCE_URL`，后者会覆盖 YAML 中的整条 URL。此时修改 `DB_HOST` 不会改变连接地址，因为应用没有使用包含该占位符的模板。

[Spring Boot 外部化配置与属性优先级](https://docs.spring.io/spring-boot/reference/features/external-config.html)

##### 4.3.4.2 Python 读取环境变量

[`os.environ`](https://docs.python.org/3/library/os.html#os.environ) 是表示当前 Python 进程环境变量的映射对象，用法类似字典。**缺少键时是否报错，取决于取值方式。**

| 写法 | 未设置 `DB_HOST` | 已设置 `DB_HOST=` |
| :--- | :--- | :--- |
| `os.environ["DB_HOST"]` | 抛出 `KeyError` | `""` |
| `os.environ.get("DB_HOST", "mysql")` | 返回 `"mysql"` | `""` |
| `os.getenv("DB_HOST", "mysql")` | 返回 `"mysql"` | `""` |

后两种写法在读取环境变量时等效，省略默认值时，缺少键会返回 `None`。[CPython 3.13 的实现](https://github.com/python/cpython/blob/3.13/Lib/os.py#L752)中，`os.getenv(key, default)` 直接调用 `environ.get(key, default)`。

```python
import os

db_host = os.getenv("DB_HOST", "mysql")
db_port = int(os.getenv("DB_PORT", "3306"))
api_key = os.environ["API_KEY"]
```

环境变量的值是字符串。端口需要整数时用 `int()` 转换，空字符串或 `abc` 会引发 `ValueError`。

> [!WARNING]
> **必填还要检查是否为空。** 启动时用 `os.environ["API_KEY"]` 可以及时发现漏配，但传入 `-e API_KEY=` 时键仍存在。若要求非空，还需显式校验读取到的值。

<a id="435-在运行中的容器里检查"></a>

#### 4.3.5 排查环境变量未生效

**第一步，按容器状态确认变量是否传入。** 以下示例仅查询 `DB_HOST`，避免输出其他变量中的凭证。

容器正在运行且镜像提供 `printenv` 时（PowerShell / Bash）：

```bash
docker exec backend printenv DB_HOST
```

容器已退出、反复重启或缺少 `printenv` 时，可从宿主机读取已有容器的 `.Config.Env` 数组（PowerShell）：

```powershell
docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' backend |
    Select-String -CaseSensitive '^DB_HOST='
```

命令成功时，`DB_HOST=mysql` 表示已配置，只有 `DB_HOST=` 表示值为空，没有匹配行表示未设置该名称。`-CaseSensitive` 可避免误匹配 `db_host`。

**第二步，检查 Docker 参数位置。** [`docker run`](https://docs.docker.com/reference/cli/docker/container/run/) 的语法是 `docker run [OPTIONS] IMAGE [COMMAND] [ARG...]`。`-e` 和 `--env-file` 要放在镜像名前。写成 `docker run myapp:1.0 -e DB_HOST=mysql` 时，镜像名后的内容会被当作启动命令或参数。

**第三步，核对应用实际读取的配置。** 直接按名称读取时，检查拼写和大小写。使用 Spring Boot 时，还要核对属性映射和优先级。例如，`SERVER_PORT` 已传入但监听端口未变，可检查启动参数中是否另有 `--server.port`，再对照启动日志确认。

> [!NOTE]
> [`docker inspect`](https://docs.docker.com/reference/cli/docker/inspect/) 的 `.Config.Env` 记录容器创建时的环境配置，[`docker exec`](https://docs.docker.com/reference/cli/docker/container/exec/) 中的 `printenv` 显示新进程继承的环境。两者都不能单独证明应用最终采用了哪个值。

#### 4.3.6 批量传入：`--env-file`

环境变量较多时，逐个 `-e` 会让命令变得很长。把配置写进文件，再用 `--env-file` 一次读取：

```text
# app.env
DB_HOST=mysql
DB_PORT=3306
```

```powershell
docker run --rm --env-file ./app.env -e DB_PORT=3307 alpine printenv DB_HOST DB_PORT
```

> [!NOTE]
> 预期分两行输出 `mysql` 和 `3307`。同名变量以显式传入的 `-e DB_PORT=3307` 为准，文件中的其他变量仍然有效。

| 对比项 | `-e` | `--env-file` |
| :--- | :--- | :--- |
| 配置来源 | 命令行 | 文件 |
| 设置多个变量 | 重复使用 `-e` | 一个文件集中管理 |
| 适用场景 | 少量配置、临时测试 | 大量配置、项目部署 |
| 是否修改镜像 | 否 | 否 |

`--env-file` 在创建容器时读取文件，不会将它挂载进容器。修改文件后，`docker restart` 仍沿用原配置，需要用更新后的文件重新创建容器。

> [!WARNING]
> 环境变量文件不是加密文件。包含真实密码时注意文件访问权限，不要提交到 Git 仓库。

---

<a id="23-️-容器高级控制与调试"></a>

### 4.4 ⚙️ 容器高级控制与调试

| 命令 | 功能 | 示例 |
| :--- | :--- | :--- |
| `docker attach` | 连接容器主进程的标准输入/输出/错误流，不会启动新 shell | `docker attach container_name` |
| `docker pause` | **暂停**容器内所有进程（挂起状态，不占用 CPU） | `docker pause container_name` |
| `docker unpause` | 恢复被暂停的容器 | `docker unpause container_name` |
| `docker wait` | 阻塞当前终端，直到容器停止并返回退出码 | `docker wait container_name` |
| `docker rename` | 重命名一个已有的容器 | `docker rename old_name new_name` |
| `docker update` | 更新资源上限。`--cpus=2` 设置 CPU 时间配额，`-m 4G` 设置 4 GiB 内存上限；也可用 `--restart` 修改重启策略。 [资源更新选项](https://docs.docker.com/reference/cli/docker/container/update/) | `docker update --cpus=2 -m 4G container_name` |
| `docker kill` | **强制杀死**容器进程（发送 SIGKILL，比 `stop` 更粗暴） | `docker kill container_name` |
| `docker container prune` | 删除所有**已停止**的容器。`-f`（`--force`）跳过确认。 [容器清理选项](https://docs.docker.com/reference/cli/docker/container/prune/) | `docker container prune -f` |

---

#### 4.4.1 查看容器配置与运行状态

用 `docker container inspect alpine-ops` 查看容器的完整 JSON，镜像配置用 `docker image inspect` 查看。通用的 `docker inspect` 可以按名称或 ID 查多种对象。遇到同名对象时，用专用命令或加 `--type=container` 指定类型。 [容器检查命令](https://docs.docker.com/reference/cli/docker/container/inspect/) · [`docker inspect --type`](https://docs.docker.com/reference/cli/docker/inspect/#type) · [§4.5.1 查看镜像元数据](#451-查看镜像元数据)

用 `--format` 进行只读查询，提取需要的字段。

```powershell
docker container inspect --format '{{.Created}}' alpine-ops
docker container inspect --format '{{.State.StartedAt}}' alpine-ops
docker container inspect --format '{{.State.Pid}}' alpine-ops
docker container inspect --format '{{.State.Status}} {{.NetworkSettings.IPAddress}}' alpine-ops
```

| 字段 | 怎么读 |
| :--- | :--- |
| `Id` | 容器的完整 ID。 |
| `Created` | 容器最初创建的时间，对应 `docker ps` 中的 `CREATED`。 |
| `State.StartedAt` | 最近一次启动的时间。容器正在运行时，`Up` 时长从这里开始计算。 |
| `State.Running` | 表示容器运行状态的布尔值。需要区分暂停、重启中或退出时，可查看 `State.Status`。 |
| `State.Pid` | 容器运行时，主进程在 Engine 所在 Linux 环境中的 PID。 |
| `NetworkSettings.IPAddress` | 容器在当前 Docker 网络中的 IPv4 地址；同一自定义网络内也可直接用容器名访问，见 [§6.2.1.1](#6211-创建容器并加入自定义网络)。 |

时间戳末尾的 `Z` 表示 UTC（`+00:00`）。延后启动或重启都可能让 `StartedAt` 晚于 `Created`。要核对一次重启，可以比较同一个容器 ID 在操作前后的 `StartedAt`。 [RFC 3339 时间戳](https://www.rfc-editor.org/rfc/rfc3339.html#section-2) · [Engine 容器状态字段](https://raw.githubusercontent.com/moby/moby/docker-v29.5.2/api/types/container/container.go)

Docker Desktop 使用 WSL 2 后端时，`State.Pid` 是 WSL 2 中 Linux 环境所见的进程编号。容器使用独立的 PID Namespace 时，同一个主进程在容器内通常显示为 PID `1`。 [§2.5.4 Windows 与 WSL 2 中的运行位置](#173-windows-与-wsl-2-中的运行位置) · [§3.3.2 同一进程的不同 PID 视图](#同一进程的不同-pid-视图)

#### 4.4.2 `docker exec`：在运行中的容器里启动新进程

`docker exec` **不接管容器原有进程**，而是在运行中的容器里**额外启动一个新进程**。新进程加入目标容器已有的 Namespace（Mount、Network、PID 等），因此看到的目录、端口和进程表与容器内原有应用一致。 [§3.3 Linux Namespace](#33-linux-namespace-与资源视图隔离)

```bash
# 单次执行命令，进程结束即退出
docker exec my-nginx ls /etc/nginx

# 启动交互式 Shell，-i 与 -t 的含义见 §4.2.5、§4.2.6
docker exec -it my-nginx sh
```

| 结论 | 原因 |
| :--- | :--- |
| 容器必须是 `Running` 状态 | 已停止的容器没有运行中的进程环境，`exec` 会直接报错。 |
| 退出 Shell 不会停止容器 | `exec` 启动的是额外进程，容器是否运行由主进程决定，与这个新进程无关。 |
| `exec` 与 `attach` 不同 | `attach` 连接主进程的标准输入/输出流，不启动新进程；`exec` 另起进程，退出不影响主进程。 |

已停止的容器仍可用 `docker logs`、`docker inspect`、`docker cp` 查看现场，或 `docker start` 重新启动，只是不能 `exec`。

> [!NOTE]
> 容器内 `ps` 能看到 `exec` 启动的进程，是因为它与应用进程同处一个 PID Namespace，看到的是**容器自己的 PID Namespace 视角**；在宿主机视角下，这个进程另有一个全局 PID，见 [§3.3.2](#332-同一进程的不同-pid-视图)。**`docker top` 输出的正是宿主机视角下的这些 PID**。

> [!TIP]
> **容器名之后的内容按原样执行。** `docker exec` 在容器名后面接的是容器内要运行的程序和参数：误写成 `docker exec -it exec-lab -sh` 时，Docker 会到 `$PATH` 中查找名为 `-sh` 的程序，报 `executable file not found in $PATH`。交互 Shell 一般先试 `bash`；Alpine 等精简镜像默认只有 BusyBox 提供的 `sh`，报同样错误就换成 `sh`，两者的差异见 [§1.4.2.2](#1422-ubuntu-与-alpine-的用户空间差异)。

---

<a id="22--镜像深度操作"></a>

### 4.5 🧩 镜像深度操作

> [!SUMMARY]
> **本节按用途分四组**
>
> - **查看**：`docker image inspect` 读元数据，`docker history` 看分层历史。
> - **引用**：`docker tag` 给镜像增加名称，不复制文件层。
> - **迁移**：`docker save` / `docker load` 在机器之间搬运镜像。
> - **快照与提交**：`docker export` / `docker import`、`docker commit` 把容器文件系统或改动保存为镜像。

**查看与历史**

| 命令 | 功能 | 示例 |
| :--- | :--- | :--- |
| `docker image inspect` | 读取本地镜像的详细元数据，见 [§4.5.1 查看镜像元数据](#451-查看镜像元数据) | `docker image inspect hello-world:latest` |
| `docker history` | 查看分层和构建历史。`--no-trunc` 显示未截断的内容。 [构建历史选项](https://docs.docker.com/reference/cli/docker/image/history/) | `docker history ubuntu:22.04 --no-trunc` |

**引用管理**

| 命令 | 功能 | 示例 |
| :--- | :--- | :--- |
| `docker tag` | 给已有镜像添加一个引用，见 [§4.5.2 为本地镜像打标签](#452-为本地镜像打标签) | `docker tag hello-world:latest hello-lab:v1` |

**迁移：镜像归档**

| 命令 | 功能 | 示例 |
| :--- | :--- | :--- |
| `docker save` | 导出镜像。`-o`（`--output`）指定输出文件 `myapp.tar`。 [镜像导出选项](https://docs.docker.com/reference/cli/docker/image/save/) | `docker save -o myapp.tar nginx:alpine` |
| `docker load` | 从归档导入镜像。`-i`（`--input`）指定读取的归档文件。 [镜像导入选项](https://docs.docker.com/reference/cli/docker/image/load/) | `docker load -i myapp.tar` |

> [!FAILURE]
> **`save`/`load` 与 `export`/`import` 不能混用。** 前者面向镜像，保留分层、标签和启动配置；后者面向容器文件系统，输出扁平快照，会丢失历史与镜像元数据，导入后通常没有默认 `CMD`，运行时要显式指定命令。

**快照与提交：容器视角**

| 命令 | 功能 | 示例 |
| :--- | :--- | :--- |
| `docker export` | 将**容器**当前文件系统**导出**为快照（扁平化，丢失历史） | `docker export container_id > snapshot.tar` |
| `docker import` | 从压缩包或 URL **导入**内容创建镜像（配合 `export`） | `docker import myapp.tar.gz myapp:imported` |
| `docker commit` | 将容器改动保存为新镜像，常用于调试。生产镜像优先用 Dockerfile 构建。`-m`（`--message`）记录提交说明。 [容器提交选项](https://docs.docker.com/reference/cli/docker/container/commit/) | `docker commit -m "fix bug" container_id newimg:v2` |

---

#### 4.5.1 查看镜像元数据

用 `docker info` 查看 Docker Engine 的运行环境。要查看某个镜像的完整 ID、目标平台或默认启动配置，先用 `docker image ls` 找到镜像引用，再用 `docker image inspect` 查询。 [§2.5.7 查看 Docker 系统信息](#1116-查看-docker-系统信息) · [`docker image inspect` 命令参考](https://docs.docker.com/reference/cli/docker/image/inspect/)

> [!INFO]
> `docker image inspect` 是**只读操作**，默认以 JSON 数组返回结果；即使只查一个镜像，最外层仍是数组。

##### 4.5.1.1 查看完整元数据

```powershell
docker image inspect hello-world:latest
```

至少指定一个本地镜像。若提示 `requires at least 1 argument`，检查命令末尾是否写了镜像引用，例如 `hello-world:latest`。 [`docker image inspect` 参数](https://docs.docker.com/reference/cli/docker/image/inspect/)

| JSON 字段 | 怎么读 |
| :--- | :--- |
| `Id` | 完整镜像 ID，用来识别本地镜像对象。`docker image ls` 通常只显示它的缩写。 |
| `RepoTags` | 当前指向该镜像的 `仓库名:标签` 列表。一个镜像 ID 可以对应多个标签。 |
| `RepoDigests` | `仓库名@sha256:…` 形式的引用。这里的摘要标识清单或镜像索引，可用于拉取指定内容。 |
| `Os` | 镜像面向的操作系统，例如 `linux`。Linux 容器使用运行环境提供的 Linux 内核。 |
| `Architecture` | 镜像面向的 CPU 架构，例如 `amd64`（x86-64）或 `arm64`。 |
| `Config.Cmd` | 默认命令。配置了 `ENTRYPOINT` 时，这组值提供默认参数。 |
| `Config.WorkingDir` | 容器启动进程的默认工作目录。`/` 表示容器内的根目录。 |
| `RootFS.Layers` | 组成镜像根文件系统的层标识，可用来查看镜像涉及哪些文件系统层。 |

[Engine 镜像检查字段](https://raw.githubusercontent.com/moby/moby/docker-v29.5.2/api/types/image/image_inspect.go) · [镜像仓库与版本管理](镜像仓库与版本管理.md) · [§2.5.3 WSL 2 内核与 Docker](#1112-docker-在-windows-与-wsl-2-中的运行方式)

镜像 ID 的来源取决于存储后端。以 Engine 29.5.2 为例，经典镜像存储的 `Id` 来自镜像配置摘要。使用 containerd 镜像存储按标签检查时，`Id` 使用该标签目标的清单或索引摘要，所以它可能与拉取时的 `Digest` 一致。 [OCI 镜像 ID](https://github.com/opencontainers/image-spec/blob/v1.1.1/config.md#imageid) · [Engine 经典镜像检查](https://raw.githubusercontent.com/moby/moby/docker-v29.5.2/daemon/images/image_inspect.go) · [Engine containerd 镜像检查](https://raw.githubusercontent.com/moby/moby/docker-v29.5.2/daemon/containerd/image_inspect.go)

##### 4.5.1.2 只查目标平台

用 `--format`（可简写为 **`-f`**）指定 Go 模板，只提取所需字段。下面的写法将 `.Os` 和 `.Architecture` 用 `/` 拼接，输出形如 `linux/amd64`： [Docker 输出格式](https://docs.docker.com/engine/cli/formatting/)

```powershell
docker image inspect --format '{{.Os}}/{{.Architecture}}' hello-world:latest
```

模板语法拆解（以 `'{{.Architecture}}'` 为例）：

- **外层单引号 `'…'`**：防止终端（Shell）提前解析大括号或变量。
- **`{{ … }}`**：Go 模板取值占位符，输出括号内表达式的值。
- **`.`**：代表 `inspect` 返回的最顶层 JSON 对象。
- **`Architecture`**：JSON 字段名，**严格区分大小写**（嵌套字段用点号继续展开，如 `.Config.Cmd`）。

> [!TIP]
> `--format` 适合只取少数字段：输出是纯文本，便于直接阅读、复制或交给脚本判断，不必在整段 JSON 中查找。

##### 4.5.1.3 从配置判断启动行为

Linux 版 `hello-world` 的 `Config.Cmd` 为 `["/hello"]`。运行 `docker run hello-world` 时，Docker 采用这项默认配置，从容器文件系统启动 `/hello`。数组只有一个元素，所以没有额外参数。 [§4.2.1 一次性容器与退出状态](#421-hello-world一次性容器与退出状态) · [§5.1.2 RUN、CMD 与 ENTRYPOINT](#312-cmd-vs-entrypoint)

---

#### 4.5.2 为本地镜像打标签

`docker tag 原镜像引用 新镜像引用` 让第二个引用指向第一个引用对应的镜像。两个引用共用同一个镜像对象和文件层，原引用仍可使用。打标签只更新名称引用，指向的镜像及其 ID 保持不变。 [`docker tag` 命令参考](https://docs.docker.com/reference/cli/docker/image/tag/)

##### 4.5.2.1 添加并查看标签

以本地已有的 `hello-world:latest` 为例，添加 `hello-lab:v1` 后，分别按完整引用查询。

```powershell
docker tag hello-world:latest hello-lab:v1
docker image ls hello-world:latest
docker image ls hello-lab:v1
```

两条查询应分别显示原引用和新引用，`ID` 或 `IMAGE ID` 应一致。 [`docker image ls` 按名称和标签查询](https://docs.docker.com/reference/cli/docker/image/ls/#list-images-by-name-and-tag)

##### 4.5.2.2 比较完整镜像 ID

用 `docker image inspect --format '{{.Id}}'` 分别提取两个引用的完整 ID：

```powershell
docker image inspect --format '{{.Id}}' hello-world:latest
docker image inspect --format '{{.Id}}' hello-lab:v1
```

> [!CHECK]
> 两次输出相同，说明两个引用指向同一个镜像对象，而不是复制了一份镜像。需要脚本判断时，确认两次查询都成功且返回非空，再用 `-eq` 比较；打标签后预期结果为真。 [Engine 镜像 ID 字段](https://raw.githubusercontent.com/moby/moby/docker-v29.5.2/api/types/image/image_inspect.go) · [PowerShell `-eq`](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_comparison_operators#equality-operators)

##### 4.5.2.3 命名格式与生产版本规范

镜像的完整引用格式为：

```text
[仓库地址/][命名空间/]镜像名:标签
```

例如 `docker.io/library/nginx:1.25-alpine` 或 `myuser/myapp:1.0.0`。标签本质类似 Git tag，是指向同一镜像 ID 的可读指针，不会占用额外磁盘空间。

**推荐标签规范：**

- **语义化版本号**（如 `v1.0.0`、`v1.0.1`）：用于正式发布版本，便于直观识别与回滚。
- **日期 + Git Commit ID**（如 `20261229-a3f9c1`）：用于 CI/CD 自动化构建，一眼追溯到具体代码提交。

> [!WARNING]
> **生产环境严禁只用 `:latest`。** `:latest` 只是省略标签时的默认值，并不代表“最新或稳定”；反复覆盖推送后无法确认线上运行的准确版本，出现故障时也无旧标签可供回滚。Digest 固定、GHCR 权限及回滚策略详见 [镜像仓库与版本管理](镜像仓库与版本管理.md)。

---

#### 4.5.3 移除标签与删除镜像

`docker rmi` 是 `docker image rm` 的简写，用于移除当前 Engine 上的本地镜像或标签。删除容器使用 `docker rm`。 [镜像删除](https://docs.docker.com/reference/cli/docker/image/rm/) · [容器删除](https://docs.docker.com/reference/cli/docker/container/rm/)

##### 4.5.3.1 判断移除范围

- **镜像还有其他标签。** 按完整的 `仓库名:标签` 操作时，移除指定的标签。其他标签仍指向同一个镜像，照常使用原来的镜像 ID。
- **目标是最后一个标签。** Docker 会尝试移除标签和镜像对象。已有容器仍引用镜像时，普通删除可能报冲突。镜像删除后，其他镜像仍在使用的文件层会保留。 [Engine 镜像删除规则](https://raw.githubusercontent.com/moby/moby/docker-v29.5.2/daemon/containerd/image_delete.go) · [§9.1.1 读懂 `docker system df`](#261-读懂-docker-system-df)

> [!CAUTION]
> 只移除一个标签时，使用完整的 `仓库名:标签`。按镜像 ID 加 `-f` 可能移除该 ID 关联的多个标签。 [`docker image rm` 示例](https://docs.docker.com/reference/cli/docker/image/rm/#examples)

##### 4.5.3.2 移除一个标签并验证

先确认 `hello-world:latest` 和 `hello-lab:v1` 指向同一个镜像 ID，再移除 `hello-lab:v1`。 [§4.5.2.2 用 PowerShell 比较完整镜像 ID](#4522-用-powershell-比较完整镜像-id)

```powershell
docker rmi hello-lab:v1
docker image ls hello-world:latest
docker image ls hello-lab:v1
```

> [!SUCCESS]
> 预期删除命令显示 `Untagged: hello-lab:v1`，表示该标签引用已移除。核对镜像是否仍在时，看后续的列表查询：`hello-world:latest` 应显示移除前的镜像 ID，`hello-lab:v1` 的查询应没有匹配项。 [移除标签的输出示例](https://docs.docker.com/reference/cli/docker/image/rm/#examples) · [`docker image ls` 按名称和标签查询](https://docs.docker.com/reference/cli/docker/image/ls/#list-images-by-name-and-tag)

##### 4.5.3.3 删除本地镜像并验证

选一个本地已有、确认不再需要的镜像（例如 `ossrs/srs:5`；后续还要做 SRS 实验时换一个目标）。同名标签日后可能指向不同内容，需要复用同一版本时可按摘要引用。 [按摘要拉取镜像](https://docs.docker.com/reference/cli/docker/image/pull/#pull-an-image-by-digest-immutable-identifier)

删除前记录完整 ID，并确认没有容器在使用它：

```powershell
docker image inspect ossrs/srs:5 --format '{{.Id}} {{json .RepoTags}}'
docker ps -a --filter 'ancestor=ossrs/srs:5'
```

`--format` 显示完整 ID 和指向该镜像的标签；`--filter 'ancestor=…'` **筛选基于该镜像创建的容器**，结果只有表头时表示没有容器引用。确认后删除：

```powershell
docker rmi ossrs/srs:5
```

`Untagged` 表示移除了引用，`Deleted` 对应镜像对象或相关数据的删除；仍被其他镜像共用的文件层会保留。若删除报冲突，先查看报错指出的依赖。 [删除命令输出示例](https://docs.docker.com/reference/cli/docker/image/rm/#examples)

```powershell
docker image ls ossrs/srs:5
docker image inspect '替换为删除前记录的完整镜像ID'
```

> [!BUG]
> **`Untagged` 不等于镜像已删除。** 按标签查询无匹配项，说明该标签已移除；用删除前记录的完整 ID 查询返回 `No such image`，才能确认当前 Engine 已找不到该镜像对象。

---

<a id="114-镜像怎么迁移"></a>

### 4.6 镜像怎么迁移

**构建结果保存在哪里。** 使用默认的 Docker 构建驱动时，`docker build` 成功后会将镜像导入构建所用的 Docker Engine 的镜像存储。向 Registry 发布需要显式推送，例如构建后执行 `docker push`，或在适用的构建命令里指定推送输出。 [默认 Docker 构建驱动](https://docs.docker.com/build/builders/drivers/docker/) · [构建输出方式](https://docs.docker.com/build/exporters/)

将镜像交付到其他机器运行，通常采用**在线镜像仓库**或**离线归档文件**两种方式，跨设备部署时还需核对 **CPU 架构**。

---

#### 4.6.1 在线分发：通过镜像仓库推送与拉取

目标服务器能访问公网或企业私有仓库（如 Docker Hub、阿里云容器镜像服务 ACR、自建 Harbor）时，标准推送流程分 3 步：

```bash
# 1. 登录目标仓库（省略地址默认登录 Docker Hub）
docker login
# 登录私有或云厂商仓库示例：docker login registry.example.com

# 2. 按目标仓库规范重打标签（须包含命名空间/仓库前缀，否则无权推送）
docker tag myapp:1.0.0 myuser/myapp:1.0.0

# 3. 推送镜像到仓库
docker push myuser/myapp:1.0.0
```

推送完成后，目标服务器执行 `docker pull myuser/myapp:1.0.0` 即可拉取运行。GHCR 令牌登录、Digest 精确拉取与 CI 凭证管理详见 [镜像仓库与版本管理](镜像仓库与版本管理.md)。

> [!NOTE]
> **为什么推送前要先 `docker tag` 加上 `myuser/`？** 直接推送不带命名空间的短名称（如 `myapp:1.0.0`）时，Docker 默认将其解析到 Docker Hub 的官方仓库 `library/`（`nginx`、`alpine` 所在位置），普通账号没有写入权限会被直接拒绝；加上自己的用户名或私有仓库前缀后，Docker 才能定位到目标账号仓库。

---

#### 4.6.2 离线迁移：`docker save` 与 `docker load`

当目标服务器处于**内网或断网环境**、无法连接镜像仓库时，可将镜像导出为单个 `.tar` 归档文件，通过 `scp` 或移动存储拷贝到目标机再导入： [`docker save` 参考](https://docs.docker.com/reference/cli/docker/image/save/) · [`docker load` 参考](https://docs.docker.com/reference/cli/docker/image/load/)

| 操作 | 命令示例 | 说明 |
| :--- | :--- | :--- |
| **导出镜像** | `docker save -o app-v1.tar myapp:1.0.0` | `-o`（`--output`）指定输出路径；打包完整镜像（保留只读层、构建历史与原始标签） |
| **导入镜像** | `docker load -i app-v1.tar` | `-i`（`--input`）指定输入文件；可加 `-q`（`--quiet`）静默导入不刷屏，导入后用 `docker image ls` 核对 |

离线部署整套服务时，也可以一次打包多个镜像（例如 `docker save -o bundle.tar myapp:1.0.0 mysql:8.0`）。切勿将 `save`/`load` 与容器快照命令 `export`/`import` 混用（见 [§4.5](#22--镜像深度操作)）。

> [!WARNING]
> **跨终端优先用 `-o` / `-i`，避免在 PowerShell 中用重定向**：Linux 教程常见 `docker save 镜像 > app.tar` / `docker load < app.tar` 写法，但在 Windows PowerShell（尤其是 5.1）中 `>` 会按文本编码改写输出流、可能破坏二进制 `.tar` 文件，且 PowerShell 不支持 `<` 输入重定向；统一使用 `-o` / `-i` 最稳妥。

---

#### 4.6.3 跨架构部署：`amd64` 与 `arm64`

不同设备使用的 CPU 指令集不同，镜像构建与运行必须匹配目标架构：

| 架构标识 | 常见别名 | 典型设备 |
| :--- | :--- | :--- |
| **`amd64`** | `x86_64` | 主流 Intel/AMD 的 Windows/Linux 电脑、常规 x86 云服务器 |
| **`arm64`** | `aarch64` | Apple Silicon（M1–M4）Mac、树莓派、ARM 云服务器 |

> [!WARNING]
> **高频踩坑：`exec format error`。** 例如在 `arm64` 架构的 Mac 上直接执行 `docker build`，推到 `amd64` 架构的 Linux 云服务器运行，容器启动时会直接报错 `exec /usr/bin/java: exec format error`——原因是指令集架构不匹配，目标 CPU 无法执行另一种架构的机器码。

**应对与核对方法：**

```bash
# 构建时通过 --platform <操作系统/CPU架构> 显式指定目标平台
docker build --platform linux/amd64 -t myapp:1.0.0 .

# 检查本地镜像的目标平台与架构（--format 语法见 §4.5.1.2）
docker image inspect --format '{{.Os}}/{{.Architecture}}' myapp:1.0.0
```

Docker Desktop（Windows / macOS）默认内置 QEMU 跨架构仿真，可直接运行 `--platform` 跨架构构建；在原生 Linux 宿主机上执行跨架构构建前，需先确认已安装 QEMU / `binfmt_misc` 支持。 [Docker 多平台构建文档](https://docs.docker.com/build/building/multi-platform/)

---

<a id="24--文件与数据交互主机容器"></a>

### 4.7 📂 文件与数据交互（主机↔容器）

| 命令 | 功能 | 示例 |
| :--- | :--- | :--- |
| **`docker cp`** | ==在**主机与容器**之间**拷贝**文件/目录== | `docker cp 源 目标`，两个方向见下表 |
| `docker diff` | 查看容器**文件系统**相对于镜像的改动（新增/修改/删除） | `docker diff container_name` |

`docker cp` 的两个方向（前源后目，容器一侧加 `容器名:` 前缀）：

| 方向 | 示例 | 说明 |
| :--- | :--- | :--- |
| **宿主机 → 容器** | `docker cp ./local.txt container:/app/` | 把宿主机文件送进容器。 |
| **容器 → 宿主机** | `docker cp container:/app/log.txt ./` | 把容器内文件取到宿主机，目标可指定新文件名。 |

> [!IMPORTANT]
> **`docker cp` 的两条边界。** 容器处于 `Exited` 状态时照样能复制，不像 `docker exec` 要求运行中；它是**一次性拷贝而不是挂载**——复制进容器的文件落在可写层，宿主机源文件之后的修改不会同步，删除容器时这份文件也会消失。需要持续同步或持久化时用 Volume、Bind Mount，见 [§7.1](#71-数据挂载三种方式)。

---

<a id="48--restart自动重启策略"></a>

### 4.8 `--restart`：自动重启策略

#### 4.8.1 按退出原因选择策略

先区分**主进程自行退出**和**手动停止容器**。执行 `docker stop` 后，四种策略都不会立即拉起容器。若之后重启 Docker 守护进程，是否恢复运行取决于策略和停止前的操作。

| 策略 | 自行退出 `0` | 自行退出非 `0` | 运行中遇到守护进程重启后 | 手动停止后再重启守护进程 |
| :--- | :--- | :--- | :--- | :--- |
| `no`（默认） | 不重启 | 不重启 | 不启动 | 保持停止 |
| `on-failure[:N]` | 不重启 | 重试，可限次数 | 不因守护进程重启而启动 | 保持停止 |
| `always` | 重启 | 重启 | 启动 | 启动 |
| `unless-stopped` | 重启 | 重启 | 启动 | 保持停止 |

- **一次性任务**通常用 `no`。失败后可安全重试的批处理任务可用 `on-failure:2`。若每次都失败，首次执行加上最多 2 次自动重试，共执行 3 次。中途返回 `0` 就结束。
- **长期服务**若要保留维护时的手动停止决定，选 `unless-stopped`。若明确要求守护进程下次启动时连手动停掉的服务也恢复，选 `always`。

示例（Bash / PowerShell），创建时指定策略，或修改已有容器的策略。

```bash
docker run -d --name web --restart=unless-stopped nginx
docker update --restart=always web
```

[Docker 重启策略](https://docs.docker.com/engine/containers/start-containers-automatically/) · [修改已有容器的策略](https://docs.docker.com/reference/cli/docker/container/update/)

#### 4.8.2 排查重启循环

应用启动后因配置错误反复退出时，`always` 和 `unless-stopped` 都可能陷入重启循环。两者都不限制重试次数。若只想在非零退出时有限重试，可用 `on-failure:N`（`N` 为正整数）。

Docker 会逐步延长重试间隔。容器可能在 `Up` 和 `Restarting` 之间切换，单次看到 `Up` 也可能只是恰好处于启动阶段。

示例（Bash / PowerShell），检查已有容器 `app`。

```bash
docker ps -a --filter "name=app"
docker logs --tail 50 app
docker inspect -f 'restarts={{.RestartCount}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}}' app
```

1. **确认是否反复重启**。间隔一段时间重复查看 `RestartCount`。计数持续增加说明仍在重启，单次非零只说明此前重启过。
2. **定位退出原因**。对照多次启动日志中重复出现的错误。优先在 `Restarting` 或 `Exited` 时查看退出码和 OOM 标记，重新运行后状态可能已更新。判读见 [§9.4](#210--排障三板斧容器起不来时别慌)。
3. **暂停重试**。需要保留现场时，执行 `docker stop app`，保留容器供检查。修正外部配置后可用 `docker start app` 验证。若需更换镜像或修改创建时传入的环境变量，则按新配置重建容器。

> [!WARNING]
> **重启策略只根据容器退出或守护进程重启等事件生效。** 主进程仍在运行时，即使健康检查显示 `unhealthy`，单靠 `--restart` 也不会重启容器。

[重试间隔与重启计数](https://docs.docker.com/reference/cli/docker/container/run/)

---

<a id="3-dockerfile-模板spring-boot-项目--ai-扩展"></a>

## 5. Dockerfile 与镜像构建

面向 Spring Boot 应用的多阶段构建模板、分层 Jar 提取与健康检查写法见 [Spring Boot 9.1 Maven 打包与 Docker 容器化](../../编程语言/JAVA/Spring/Spring%20Boot/Spring%20Boot.md#91-maven-打包与-docker-容器化)。

<a id="31-常用指令详解"></a>

### 5.1 **常用指令详解**

| 指令 | 作用 | 示例 |
| :--- | :--- | :--- |
| **FROM** | **指定基础镜像**（常规首行指令） | `FROM eclipse-temurin:21-jre-alpine` |
| **WORKDIR** | **设置工作目录**，不存在则自动创建，后续指令在此目录下执行 | `WORKDIR /app` |
| **COPY** | **从构建上下文复制文件/目录**到镜像（日常一律优先用 `COPY`） | `COPY target/*.jar app.jar` |
| **ADD** | 复制文件，且支持本地 tar 归档自动解压与远程 URL 下载 | `ADD app.tar.gz /app/` |
| **RUN** | 构建 ==镜像== 时**执行命令**（安装依赖、编译、配置），结果固化进镜像层 | `RUN apk add --no-cache curl` |
| **ARG** | **构建期参数**（仅 `docker build` 阶段有效，运行时不可见） | `ARG APP_VER=1.0` |
| **ENV** | **设置环境变量**（构建期与运行期均有效，运行时可用 `-e` 覆盖） | `ENV JAVA_OPTS="-Xmx512m"` |
| **EXPOSE** | 声明容器内**监听端口**（仅元数据与文档作用，不自动发布到宿主机） | `EXPOSE 8080` |
| **USER** | 切换后续 `RUN`、`CMD`、`ENTRYPOINT` 的**执行用户**（最小权限） | `USER app` |
| **HEALTHCHECK** | 定义周期性**健康探测命令**，识别进程存活但业务假死的状态 | `HEALTHCHECK CMD curl -f http://localhost:8080/health \|\| exit 1` |
| **CMD** | ==容器== 启动时的**默认命令或默认参数**，可被 `docker run` 后面的内容覆盖 | `CMD ["java", "-jar", "app.jar"]` |
| **ENTRYPOINT** | 容器启动时的**固定主程序入口**，可用 `--entrypoint` 覆盖；exec 形式可接收追加参数 | `ENTRYPOINT ["java", "-jar", "app.jar"]` |

---

#### 5.1.1 基础与文件指令：`FROM`、`WORKDIR`、`COPY` vs `ADD`

- **`FROM`**：指定基础镜像（如 `eclipse-temurin:21-jre-alpine`、`python:3.11-slim`）。常规 Dockerfile 以 `FROM` 开头（之前仅允许用于参数化基础镜像版本的 `ARG`）。
- **`WORKDIR`**：切换后续 `RUN`、`COPY`、`ADD`、`CMD`、`ENTRYPOINT` 的默认工作目录；目标目录不存在时会**自动创建**。

> [!WARNING]
> **不要用 `RUN cd /app` 代替 `WORKDIR /app`。** 每条 `RUN` 都在独立的临时进程中执行，指令结束后工作目录变更随即失效，不会延续到下一条指令。

**`COPY` 与 `ADD` 的区别：**

| 指令 | 行为范围 | 选用建议 |
| :--- | :--- | :--- |
| **`COPY`** | 仅把[构建上下文](#531-构建上下文)中的文件或目录原样复制到镜像，行为透明。 | **日常场景一律优先使用**。 |
| **`ADD`** | 除复制外，遇到本地可识别的归档包（如 `.tar`、`.tar.gz`）会自动解压，也支持远程 URL 下载。 | 仅在明确需要“复制本地归档并自动解压”时使用；下载远程文件建议用 `RUN curl` 并在同层清理缓存。 |

[Dockerfile 最佳实践：ADD 或 COPY](https://docs.docker.com/build/building/best-practices/#add-or-copy)

---

<a id="312-cmd-vs-entrypoint"></a>

#### 5.1.2 执行时机与启动指令：`RUN`、`CMD` 与 `ENTRYPOINT`

区分这三条指令只需抓住**执行时机**与**运行时是否可被覆盖**两个维度：

| 指令 | 执行时机 | 核心作用 | `docker run 镜像 <附加内容>` 时的行为 |
| :--- | :--- | :--- | :--- |
| **`RUN`** | `docker build` 构建镜像时 | 安装依赖、系统配置、编译代码（结果固化进镜像层） | 无关（构建完成后已固定） |
| **`CMD`** | `docker run` 启动容器时 | 指定容器默认启动命令或默认参数（多条时仅最后一条生效） | **整体被替换** |
| **`ENTRYPOINT`** | `docker run` 启动容器时 | 固定容器主程序入口（多条时仅最后一条生效） | **不被替换**，附加内容作为参数追加到入口后（需 `--entrypoint` 才可覆盖） |

> [!TIP]
> **安装依赖（如 `pip install -r requirements.txt`、`mvn dependency:go-offline`）必须写在 `RUN` 中。** 依赖属于构建期准备，写入 `RUN` 会固化到镜像层并复用构建缓存；若错写进 `CMD`，每次启动容器都会重复下载安装。

##### 5.1.2.1 Shell Form 与 Exec Form（两种写法对比）

`RUN`、`CMD`、`ENTRYPOINT` 三条指令均支持两种语法：

- **Shell Form（字符串格式）**：直接写命令（如 `CMD java -jar app.jar`）。
- **Exec Form（JSON 数组格式）**：用方括号和**双引号**拆分可执行文件与参数（如 `CMD ["java", "-jar", "app.jar"]`；单引号不是合法 JSON）。

| 对比维度 | Shell Form（`CMD java -jar app.jar`） | Exec Form（`CMD ["java", "-jar", "app.jar"]`） |
| :--- | :--- | :--- |
| **底层实际执行** | Docker 自动套壳：`/bin/sh -c "java -jar app.jar"` | 直接启动目标程序，**不经过 Shell** |
| **PID 1 与优雅停机** | **`sh` 成为 PID 1**，`java` 是子进程；`sh` 不转发 `SIGTERM` 时，`docker stop` 等满超时后被 `SIGKILL` 强杀（`137`） | **`java` 直接成为 PID 1**，可直接接收 `SIGTERM` 实现优雅停机（`0` 或 `143`） |
| **变量（`$VAR`）与管道（`\|` / `&&`）** | 支持（由 Shell 解析展开） | **不支持**（如 `["echo", "$APP_MODE"]` 会原样输出字面量 `$APP_MODE`） |

> [!TIP]
> **实战选型原则：**
>
> - **`CMD` 与 `ENTRYPOINT` 优先用 Exec Form**：保证应用主进程直接为 PID 1，正常响应 `docker stop`。若确实需要 Shell 展开环境变量（如 `$JAVA_OPTS`），显式写 `["sh", "-c", "exec java $JAVA_OPTS -jar app.jar"]`，用 `exec` 让应用取代 Shell 成为 PID 1（原理见 [§4.2.9](#429-docker-stop-的信号与-pid-1) 与 [§5.5](#34--实战模板spring-boot-生产级-dockerfile已修复优雅停机)）。
> - **`RUN` 日常用 Shell Form**：构建期常需 `&&`、`||` 或环境变量拼接，且 `RUN` 在构建完成即结束，不涉及运行期优雅停机问题。
> - **易混区分**：运行时附加参数是否会覆盖命令取决于 **`CMD` vs `ENTRYPOINT`**，与 Shell / Exec 写法无关；Exec Form 解决的是 **PID 1 与优雅停机**问题。

##### 5.1.2.2 `ENTRYPOINT` 与 `CMD` 的组合用法

`CMD` 保存容器启动时的默认配置；当存在 exec 形式的 `ENTRYPOINT` 时，`CMD` 提供默认参数并追加到入口之后，`docker run` 镜像名后的附加参数会替换 `CMD`。 [§4.2 `docker run` 如何启动应用](#42-docker-run-如何启动应用) · [Dockerfile `CMD` 参考](https://docs.docker.com/reference/dockerfile/#cmd) · [§4.5.1 查看镜像元数据](#451-查看镜像元数据)

```dockerfile
ENTRYPOINT ["echo", "Hello,"]
CMD ["World"]
```

- `docker run --rm demo:1.0` → 走默认 `CMD`，预期输出 `Hello, World`
- `docker run --rm demo:1.0 Docker` → `Docker` 替换 `CMD` 并追加到 `ENTRYPOINT` 后，预期输出 `Hello, Docker`

> [!NOTE]
> **`ENTRYPOINT` 锁定主程序的两个常见实战价值：**
>
> - **防止主程序被误覆盖，同时允许动态改参数**：如服务镜像设 `ENTRYPOINT ["java", "-jar", "app.jar"]` + `CMD ["--spring.profiles.active=dev"]`，上线时执行 `docker run myapp:1.0 --spring.profiles.active=prod` 既保证仍运行该 JAR，又能按环境切换参数。
> - **把容器封装为命令行工具**：如设 `ENTRYPOINT ["curl"]`，调用时只需 `docker run --rm my-curl https://example.com`，无需每次重复写程序名。

---

#### 5.1.3 配置、端口、安全与健康检查：`ENV` vs `ARG`、`EXPOSE`、`USER`、`HEALTHCHECK`

**1. `ARG`（构建参数）vs `ENV`（环境变量）**

| 对比维度 | `ARG`（构建参数） | `ENV`（环境变量） |
| :--- | :--- | :--- |
| **生效时机** | 仅在 `docker build` **构建期**有效 | **构建期 + 容器运行期**均有效 |
| **容器运行后是否可见** | 不可见（构建结束即不进入容器环境） | 可见（`printenv` 可查，程序可直接读取） |
| **外部覆写方式** | `docker build --build-arg VER=2.0 .` | `docker run -e APP_MODE=prod ...`（见 [§4.3](#311--e)） |
| **典型用途** | 版本号、软件源地址等构建期临时变量 | 时区（`TZ=Asia/Shanghai`）、JVM 参数、应用默认配置 |

`ENV` 的核心价值是为镜像设定一套**合理默认值**：运行时未通过 `-e` 覆写时，容器可直接按默认值启动。

```dockerfile
ARG BUILD_VER=1.0
ENV APP_MODE=prod
# 容器启动后，进程读取 $BUILD_VER 为空，读取 $APP_MODE 为 prod
```

> [!WARNING]
> 虽然 `ARG` 不会保留到运行时的容器环境中，但其值可能残留在镜像构建历史（`docker history`）或构建缓存里，**切勿用 `ARG` 传递密码、API Key 等敏感凭证**。 [Dockerfile `ARG` 参考](https://docs.docker.com/reference/dockerfile/#arg)

**2. `EXPOSE` 只是端口声明，不等于端口发布**

- **`EXPOSE` 与 `-p` 相互独立**：`EXPOSE 8080` 仅声明“容器内应用监听 8080”，**不会**自动把端口暴露给宿主机；实际发布仍由运行时的 `-p 宿主机端口:容器端口` 决定。两者端口可以不同（如 `EXPOSE 8080` 配 `-p 9090:8080`），即使未写 `EXPOSE`，`-p` 照样生效，详见 [§6.5](#444--p-绑定-ip127001-vs-0000)。
- **为什么不直接用 `#` 注释代替**：`#` 注释在构建完成后就会丢失，只有镜像而无 Dockerfile 时无从查看；`EXPOSE` 则会写入镜像元数据（`Config.ExposedPorts`），既可通过 `docker image inspect` 查询，也能被 `docker run -P`（大写 `P` 随机映射已声明端口）及各类部署平台自动识别。

**3. `USER`：最小权限与目录归属**

容器默认以 **`root`** 运行；一旦应用存在漏洞被攻破，攻击者在容器内直接拥有高权限。`USER <用户名>`（如 `USER nobody` 或新建普通用户 `USER app`）会将**该行之后**的 `RUN`、`CMD`、`ENTRYPOINT` 切换为非特权用户执行。

> [!WARNING]
> **高频易错点：`Permission denied` 与 `chown` / `USER` 的先后顺序。** Dockerfile 前半段默认以 `root` 执行，`WORKDIR`、`COPY` 创建的目录和文件归属均为 `root`。切换为普通用户后，应用写入这些目录会报权限不足。
>
> **顺序不可颠倒**：必须先趁 `root` 身份将目标目录归属转交给普通用户（`RUN chown -R app:app /app`），再执行 `USER app`；若先切普通用户再执行 `chown`，普通用户本身无权修改 `root` 目录的归属，构建阶段就会直接报错（完整写法见 [§5.5](#34--实战模板spring-boot-生产级-dockerfile已修复优雅停机)）。

**4. `HEALTHCHECK`：识别“进程活着但业务假死”**

`docker ps` 显示 `Up` 只代表 PID 1 进程尚未退出，无法识别死锁、卡死或关键依赖断连等“假死”状态。配置 `HEALTHCHECK` 后，Docker 会按周期在容器内执行探测命令，并在 `docker ps` 的 `STATUS` 列标出 `(healthy)` 或 `(unhealthy)`：

```dockerfile
HEALTHCHECK --interval=30s --timeout=3s \
  CMD wget -qO- http://localhost:8080/health || exit 1
```

各探测参数含义见 [§5.6](#35-实战模板-2python-ai-推理服务-dockerfile)。需注意 `HEALTHCHECK` 仅上报健康状态，单靠 `--restart` 不会因 `unhealthy` 自动重启容器（见 [§4.8.2](#482-排查重启循环)）。

---

<a id="32-镜像分层与构建缓存"></a>

### 5.2 镜像分层与构建缓存

#### 5.2.1 镜像分层：只读镜像层与容器可写层

Docker 镜像不是一整块打包文件，而是采用**分层存储**（Union File System），由多层**只读层（Image Layers）**自下而上叠加而成： [Docker 镜像层与容器层](https://docs.docker.com/engine/storage/drivers/#container-and-layers)

- **只读镜像层（Image Layers，Read Only）**：Dockerfile 中每条改动文件系统的指令（如 `FROM`、`COPY`、`ADD`、`RUN`）通常会生成一层只读层，构建完成后即锁定不可修改；`ENV`、`CMD`、`ENTRYPOINT`、`EXPOSE` 等主要写入镜像元数据，不一定产生文件系统层。
- **容器可写层（Container Layer，Read/Write）**：执行 `docker run` 创建容器时，Docker 在所有只读层最上方叠加一层薄薄的可写层。容器内的新建、修改与删除都落在这层；`docker rm` 删除容器后，可写层随之清除，底层镜像不受影响（读/改/删的底层写时复制与 whiteout 机制见 [§3.5.2 OverlayFS 与写时复制](#352-修改已有文件copy-up)）。

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"15px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"nodeSpacing":20,"rankSpacing":20,"padding":12,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    RW("<div style='width:460px;text-align:center;line-height:1.5'><b style='font-size:17px'>容器可写层（Container Layer · Read/Write）</b><br/>docker run 时叠加；写入、copy-up 与 whiteout 落在此层，删容器即清空</div>")
    subgraph RO["镜像只读层（Image Layers · Read Only · 打包锁定，多容器/多镜像共享）"]
        direction TB
        L3("<div style='width:440px;text-align:center;line-height:1.4'><b style='font-size:16px'>业务代码层</b>：COPY target/app.jar app.jar（变动频繁）</div>")
        L2("<div style='width:440px;text-align:center;line-height:1.4'><b style='font-size:16px'>依赖与配置层</b>：RUN 安装依赖 / 配置环境（变动较少）</div>")
        L1("<div style='width:440px;text-align:center;line-height:1.4'><b style='font-size:16px'>基础镜像层</b>：FROM eclipse-temurin:21-jre-alpine（底层共享）</div>")
        L3 --- L2 --- L1
    end

    RW --> RO

    classDef rw fill:#ffe49e,stroke:#ae7014,color:#172033,stroke-width:1px;
    classDef l3 fill:#ffb5d4,stroke:#b84d82,color:#172033,stroke-width:1px;
    classDef l2 fill:#b9ebff,stroke:#16789e,color:#172033,stroke-width:1px;
    classDef l1 fill:#bdf5d8,stroke:#218555,color:#172033,stroke-width:1px;
    class RW rw;
    class L3 l3;
    class L2 l2;
    class L1 l1;
```

分层存储带来三项直接收益：

- **节省磁盘空间**：多个基于同一基础镜像（如 `alpine`、`eclipse-temurin:21-jre`）的镜像在磁盘上只存一份公共只读层。
- **提高拉取效率**：`docker pull` 只需下载本地尚不存在的层，已有层直接跳过。
- **加速重复构建**：重新执行 `docker build` 时，未发生变化的层可直接复用构建缓存。

---

#### 5.2.2 构建缓存与失效传导规则

`docker build` 会将构建过的每一层存入本地**构建缓存（Build Cache）**。下次构建时，Docker **严格按 Dockerfile 从上到下的顺序逐行比对**： [Docker 构建缓存失效规则](https://docs.docker.com/build/cache/invalidation/)

- **全局共享而非绑定单容器**：构建缓存归属于本机 Docker Daemon（BuildKit），而非某个容器或项目。Docker 基于「上一层缓存键 + 当前指令文本 + 涉及文件校验和」计算指纹；不同项目只要前几行完全一致（例如相同的 `FROM` 与 `WORKDIR`），也会自动复用同一份本地缓存。
- **元数据指令同样参与缓存链**：`ENV`、`WORKDIR`、`CMD` 等指令不增加文件体积，但仍作为节点参与缓存比对。
- **`RUN` vs `COPY`/`ADD` 的比对方式**：`RUN` 仅比对**指令文本本身**（不会主动检查外部软件源或网络资源内容是否变化）；`COPY` / `ADD` 除指令文本外，还会计算源**文件内容与元数据的校验和**（不含修改时间 `mtime`）。

**导致缓存失效的 4 类原因：**

1. **当前指令文本变化**（哪怕增减一个空格或包名）。
2. **`COPY` / `ADD` 的源文件内容或元数据校验和变化**。
3. **前面任意一层失效**（连锁传导）。
4. **手动指定 `--no-cache`**，或当前指令依赖的 `ARG` 值发生变化。

> [!IMPORTANT]
> **缓存失效的连锁反应（铁律）**：每条指令命中缓存时，构建日志会标注 **`CACHED`** 并跳过执行；**一旦第 N 层缓存失效，第 N 层之后的所有层（N+1、N+2…）缓存全部跟着失效**，必须从第 N 层起重新执行。

因此，编写 Dockerfile 应遵循 **“变动频率低的放前面，变动频率高的放后面”** 原则：先把基础环境、依赖清单和依赖安装放在前面，最后再复制频繁改动的业务源码。

**优化前后对照（Maven 项目示例）：**

```dockerfile
# ❌ 慢写法：代码一改，COPY . . 失效，连带下一行每次重新下载全部依赖
COPY . .
RUN mvn clean package -DskipTests

# ✅ 快写法：先拷依赖清单装依赖；只要 pom.xml 没变，前两层直接命中 CACHED
COPY pom.xml .
RUN mvn dependency:go-offline -B
COPY src ./src
RUN mvn clean package -DskipTests -B
```

---

#### 5.2.3 分层排查与缓存控制

构建镜像或排查“为什么镜像体积异常大 / 为什么没命中缓存”时，常用以下三种手段：

| 工具 / 方法 | 用法示例 | 适用场景 |
| :--- | :--- | :--- |
| **查看分层历史** | `docker history myapp:1.0` | 查看每一层对应的 Dockerfile 指令与体积占用，定位镜像膨胀来源；加 `--no-trunc` 查看完整指令（见 [§4.5](#22--镜像深度操作)）。 |
| **跳过缓存重建** | `docker build --no-cache -t myapp:1.0 .` | 强制忽略所有本地缓存、从头重新执行；常用于 `apt-get update` / `apk update` 命中旧缓存导致索引过期，或怀疑缓存状态异常时。 |
| **读懂构建日志** | 观察 `docker build` 步骤输出 | 重点排查 3 项：**`CACHED` 标记**（定位首条未命中缓存的断裂点）、**步骤编号与耗时**（如 `[4/6] ... 38.2s` 定位慢步骤）、**退出与报错信息**（如 `exit code: 1`、`failed to solve`，向上回溯具体命令失败原因）。 |

> [!TIP]
> **分层与瘦身避坑（whiteout 效应）**：因为只读层无法改写，在后一条 `RUN` 里用 `rm` 删除前一条 `RUN` 留下的安装包或缓存，只会在新层写入 whiteout 隐藏标记，原文件仍留在旧层占用镜像体积。下载与清理必须合并在同一条 `RUN` 中完成（如 `apt-get update && apt-get install ... && rm -rf /var/lib/apt/lists/*`，见 [§10.1](#36-镜像优化技巧速查)）。

---

<a id="38--dockerignore-文件按构建方式选择"></a>

### 5.3 构建上下文（Build Context）与 `.dockerignore`

<a id="531-构建上下文"></a>

#### 5.3.1 什么是构建上下文（末尾的 `.` 不是 Dockerfile 路径）

执行 `docker build -t myapp:1.0 .` 时，末尾的 `.` **不是 `Dockerfile` 的路径**，而是**构建上下文（Build Context）**的根目录（这里指当前目录）。 [Docker Build Context 官方文档](https://docs.docker.com/build/concepts/context/)

之所以常被误认为是 `Dockerfile` 路径，是因为省略 `-f`（`--file`）时，Docker 默认到构建上下文根目录里寻找名为 `Dockerfile` 的文件。

**理解构建上下文需要抓住三条机制：**

- **为什么必须指定上下文（Client / Daemon 分离）**：你在终端调用的 Docker CLI（Client）与负责构建镜像的后台服务（Docker Daemon / BuildKit，如 Windows 上位于 WSL 2 后台，或远程主机）是分离的两个进程（见 [§2.1 Docker Engine](#21-docker-engine)），服务端不能随意访问客户端硬盘。执行 `docker build` 时，必须由 Client 指定一个目录作为本次构建的“原材料范围”（传统引擎先打包发送整目录，BuildKit 按 `.dockerignore` 过滤后按需传输所需文件）。
- **`COPY` / `ADD` 不能越出上下文**：`Dockerfile` 中 `COPY`、`ADD` 的源路径一律相对构建上下文根目录解析，无法通过 `../` 读取上下文之外的宿主机文件。
- **`Dockerfile` 与上下文可以分离**：`Dockerfile` 不在上下文根目录、或文件名不叫 `Dockerfile` 时，用 `-f`（`--file`）单独指定 `Dockerfile` 路径，末尾参数仍指定构建上下文目录。

| `docker build` 组成部分 | 作用与默认规则 |
| :--- | :--- |
| `-t 名称:标签`（`--tag`） | 指定镜像仓库名与标签；省略 `:标签` 时默认 `:latest`；不加 `-t` 也能构建成功，但镜像无名称，只能按镜像 ID 引用。 |
| `-f 路径`（`--file`） | 显式指定 `Dockerfile` 路径；省略时默认查找构建上下文根目录下的 `Dockerfile`。 |
| 末尾路径（如 `.`） | 指定构建上下文根目录，决定构建器可访问的文件边界。 |

```bash
# ✅ 常见写法：当前目录为构建上下文，默认读取 ./Dockerfile
docker build -t myapp:1.0 .

# ✅ 分离写法：Dockerfile 在子目录，但构建上下文仍是项目根目录（.）
#    Dockerfile 中的 COPY pom.xml . 与 COPY src ./src 仍相对项目根目录查找
docker build -f docker/Dockerfile.prod -t myapp:1.0 .

# ❌ 常见误用：把 Dockerfile 所在子目录当成末尾参数
#    此时上下文缩小为 ./docker，Dockerfile 无法 COPY 上层目录的 pom.xml 或 src/
docker build -t myapp:1.0 ./docker
```

> [!WARNING]
> **切勿把过大的无关目录设为构建上下文**（例如直接在 `/`、`C:\` 或用户家目录执行 `docker build .`）。无关文件进入上下文会拖慢扫描与传输、频繁破坏构建缓存，还可能把本机敏感文件暴露给构建过程；应始终配合下面的 `.dockerignore` 精确收敛上下文内容。

---

#### 5.3.2 `.dockerignore` 文件（按构建方式选择）

在构建上下文根目录（通常为项目根目录）新建 `.dockerignore`（语法与 `.gitignore` 类似）。它在 **Client 将上下文提交给构建器之前**即生效，被匹配的文件根本不会进入构建过程——既避免打包传输大量无关文件，也防止 `.env`、密钥等敏感文件被 `COPY . .` 误打进镜像：

```dockerignore
# 适用于容器内多阶段 Maven 构建；外部构建后 COPY JAR 时不可排除该产物
target/
*.jar
*.war

# IDE 和版本控制
.git/
.gitignore
.idea/
*.iml
.vscode/
.DS_Store

# 敏感配置与日志
.env
.env.*
logs/
*.log
application-local.yml
application-dev.yml

# 系统文件
Thumbs.db
```

外部先运行 Maven、再 `COPY target/app.jar` 时，删除上面三条产物排除规则；也可在末尾添加 `!target/`、`!target/app.jar` 放行目标文件。

---

<a id="33-多阶段构建java-项目瘦身必用"></a>

### 5.4 多阶段构建（Java 项目瘦身必用）

#### 5.4.1 为什么需要多阶段构建

编译打包阶段与上线运行阶段所需的环境差异很大：以 Spring Boot 应用为例，编译阶段需要完整的 **JDK + Maven + 源代码**，而运行阶段只需要 **JRE + 打包后的 `app.jar`**。

普通单阶段构建会把编译器、源码和构建缓存全部留在最终镜像里，既臃肿又扩大攻击面。**多阶段构建（Multi-stage Builds）**允许在同一个 Dockerfile 中编写多个 `FROM`，默认**最终镜像只保留最后一个 `FROM` 阶段的内容**，前序阶段仅用于产出构建成品，其余中间产物全部丢弃。 [Docker 多阶段构建官方文档](https://docs.docker.com/build/building/multi-stage/)

| 对比维度 | 普通单阶段构建 | 多阶段构建 |
| :--- | :--- | :--- |
| **Dockerfile 结构** | 单个 `FROM` | 2 个及以上 `FROM`，最后一个决定最终镜像 |
| **最终镜像包含内容** | 源码 + 编译器（JDK / Maven / `gcc`）+ 运行产物 | 仅运行环境 + 编译后的成品 |
| **典型体积（Java 示例）** | 约 600 MB～800 MB | 200 MB 以内（通常缩减 60%～80%） |
| **安全性** | 容器内暴露源码与编译工具，攻击面较大 | 无源码与编译器，攻击面显著收窄 |
| **分发与维护效率** | 镜像大导致 `push`/`pull` 慢；传统瘦身需多份 Dockerfile 与拷贝脚本 | 体积小、分发部署快，单份 Dockerfile 一体化构建 |

---

#### 5.4.2 核心语法与 Java 示例

多阶段构建的核心语法由两条指令配合完成：

- **`FROM <镜像> AS <别名>`**：开启一个全新的构建阶段并为其命名（如 `builder`）；每写一条新 `FROM` 都会抛开前序阶段的临时工具与缓存。
- **`COPY --from=<别名> <源路径> <目标路径>`**：普通 `COPY` 从宿主机[构建上下文](#531-构建上下文)复制文件；加上 `--from=<别名>` 后则**跨阶段**从指定前序阶段的文件系统中精准抽取成品。

Java 应用尤为受益于构建与运行分离：**JDK** 包含 JRE、编译器（`javac`）与调试工具，叠加 Maven 与本地 `.m2` 仓库常达 600～800 MB；而 **JRE** 仅保留 JVM 与核心类库，虽不能编译源码，但足以运行已打包的 `.jar`（配 Alpine 仅约 150 MB）。

```dockerfile
# 第一阶段：构建（使用 Maven + JDK 编译打包，起别名 builder）
FROM maven:3.9-eclipse-temurin-21-alpine AS builder
WORKDIR /build
COPY pom.xml .
RUN mvn dependency:go-offline -B       # 缓存依赖，加速后续构建
COPY src ./src
RUN mvn clean package -DskipTests -B

# 第二阶段：运行（仅用轻量 JRE，只取 builder 产出的 JAR）
FROM eclipse-temurin:21-jre-alpine
WORKDIR /app
COPY --from=builder /build/target/*.jar app.jar
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "app.jar"]
```

> [!SUCCESS]
> **多阶段构建的效果**：镜像体积可从 600MB+ 降至 200MB 以内，且最终镜像中不包含源码、Maven 与 JDK 编译器。

---

#### 5.4.3 跨语言复用：Python 编译依赖瘦身

Python 虽然无需编译为 `.jar`，但安装含 C/C++ 扩展的库（如 `cryptography`、`psycopg2`、`numpy`）时常需临时安装 `gcc`、`build-essential` 等编译工具（约 200～400 MB），运行阶段却不再需要它们。

通用做法是在构建阶段安装编译器，并将所有 `pip` 依赖集中装入独立虚拟环境（`/opt/venv`），便于运行阶段一条 `COPY --from=builder /opt/venv /opt/venv` 整体搬运并丢弃编译器：

```dockerfile
# 第一阶段：安装编译工具并把依赖装入独立虚拟环境
FROM python:3.11-slim AS builder
RUN apt-get update && apt-get install -y --no-install-recommends gcc build-essential \
    && python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 第二阶段：轻量运行镜像，只拷走虚拟环境与业务代码（不含 gcc）
FROM python:3.11-slim
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
WORKDIR /app
COPY app.py .
CMD ["python", "app.py"]
```

> [!TIP]
> **两个常用瘦身参数**：`pip install --no-cache-dir` 避免保留 pip 本地下载缓存；`apt-get install --no-install-recommends` 跳过非必需的推荐软件包，进一步减少镜像层体积。

---

#### 5.4.4 进阶：`COPY --from` 的三种来源

`COPY --from=<来源>` 并不局限于单个 `builder` 阶段，它支持从以下 **3 类来源**复制文件： [Dockerfile `COPY --from` 参考](https://docs.docker.com/reference/dockerfile/#copy---from)

| 来源类型 | 写法示例 | 典型用途与建议 |
| :--- | :--- | :--- |
| **同一 Dockerfile 的多个命名阶段** | `COPY --from=frontend ...` | 一个 Dockerfile 可含任意多个 `FROM`，最终阶段可分别从多个构建阶段汇集产物（如前端构建 + 后端构建合并打包）。**最常用**。 |
| **外部现成镜像（本地或远程）** | `COPY --from=nginx:alpine /etc/nginx/nginx.conf /app/` | 无需额外写 `FROM` 阶段，直接从已有或远端镜像提取单个配置或工具文件；本地缺失时构建期会自动拉取。 |
| **前序阶段的从 0 序号** | `COPY --from=0 /build/app.jar .` | 未写 `AS 别名` 时的按位引用。前序插入新阶段会导致序号整体错位，**实战一律优先使用 `AS 别名`**。 |

**示例 1：同一 Dockerfile 从多个构建阶段汇集产物（前后端合并）**

```dockerfile
FROM node:20-alpine AS frontend
WORKDIR /web
COPY web/ .
RUN npm install && npm run build

FROM maven:3.9-eclipse-temurin-21 AS backend
WORKDIR /api
COPY api/ .
RUN mvn clean package -DskipTests

FROM eclipse-temurin:21-jre-alpine
WORKDIR /app
COPY --from=frontend /web/dist ./static
COPY --from=backend /api/target/*.jar ./app.jar
ENTRYPOINT ["java", "-jar", "app.jar"]
```

**示例 2：直接从外部现成镜像提取文件**

```dockerfile
FROM eclipse-temurin:21-jre-alpine
# 无需为此单独写 FROM 阶段，直接提取目标镜像中的默认配置或独立工具
COPY --from=nginx:alpine /etc/nginx/nginx.conf /app/nginx.conf
```

> [!WARNING]
> **跨镜像拷贝二进制工具时的兼容性边界**：直接从外部镜像拷贝可执行文件时，需确认该程序与当前运行镜像的 CPU 架构及 C 标准库兼容（优先静态编译产物或同为 glibc/musl 环境，参见 [§1.4.2.4](#1424-宿主机软件为什么不能直接使用)）。

---

<a id="34--实战模板spring-boot-生产级-dockerfile已修复优雅停机"></a>

### 5.5 ⭐ 实战模板：Spring Boot 生产级 Dockerfile（已修复优雅停机）

> **相比网上多数教程，本模板特别修复了 `docker stop` 时无法优雅停机的致命缺陷。**

```dockerfile
# ========== 构建阶段 ==========
FROM maven:3.9-eclipse-temurin-21-alpine AS builder
WORKDIR /build

# 先复制 pom，利用 Docker 缓存（就算依赖多，第一次慢，后面秒构建）
COPY pom.xml .
RUN mvn dependency:go-offline -B

# 复制源码并打包
COPY src ./src
RUN mvn clean package -DskipTests -B

# ========== 运行阶段 ==========
FROM eclipse-temurin:21-jre-alpine

# 1. 安装 curl + 设置时区
RUN apk add --no-cache curl tzdata && \
    cp /usr/share/zoneinfo/Asia/Shanghai /etc/localtime && \
    echo "Asia/Shanghai" > /etc/timezone && \
    apk del tzdata

# 2. 创建非 root 用户（安全必备）
RUN addgroup -S app && adduser -S app -G app
WORKDIR /app

# 3. 从构建阶段复制 jar
COPY --from=builder /build/target/*.jar app.jar
RUN chown -R app:app /app
USER app

# 4. JVM 参数（容器感知）
ENV JAVA_OPTS="-XX:+UseContainerSupport -XX:MaxRAMPercentage=60.0"

EXPOSE 8080

# 5. 使用 exec 替换 sh 进程，让 Java 能正常接收 SIGTERM 信号（实现优雅停机）
ENTRYPOINT ["sh", "-c", "exec java $JAVA_OPTS -jar app.jar"]

# 6. 配合 Spring Boot 2.3+ 的 /actuator/health/readiness
HEALTHCHECK --interval=30s --timeout=3s --start-period=60s --retries=3 \
  CMD curl -f http://localhost:8080/actuator/health/readiness || exit 1
```

**配套 Spring Boot 配置（在 `application.yml` 中开启）**：

```yaml
# 管理端点和指标配置分开控制，暴露范围按采集或排障需要设置。
management:
  endpoint:
    health:
      probes:
        enabled: true
  endpoints:
    web:
      exposure:
        include: health
server:
  shutdown: graceful
spring:
  lifecycle:
    timeout-per-shutdown-phase: 30s
```

**构建与运行**：

```bash
# 构建镜像
docker build -t my-spring-app .
# 运行容器（停机等待时间大于 Spring 的 30s 超时）
docker run -d --stop-timeout 40 -p 8080:8080 --name spring-app -m 512m --cpus="1.5" my-spring-app
```

| 选项 | 作用 |
| :--- | :--- |
| `--stop-timeout 40` | 停止容器时，发出停止信号后最多等待 40 秒，超时才强制终止。 |
| `-p 8080:8080` | 将宿主机的 `8080` 端口发布到容器的 `8080` 端口。 |
| `-m 512m`、`--cpus="1.5"` | 设置 512 MiB 内存上限和相当于 1.5 个逻辑 CPU 的计算时间配额。 |

其余选项（`-t`、`-d`、`--name`）见 [§4.1](#41-基础命令)。

[`docker build` 选项](https://docs.docker.com/reference/cli/docker/buildx/build/#options) · [`docker run` 选项](https://docs.docker.com/reference/cli/docker/container/run/#options)

---

<a id="35-实战模板-2python-ai-推理服务-dockerfile"></a>

### 5.6 实战模板 2：Python AI 推理服务 Dockerfile

```dockerfile
FROM python:3.10-slim

# 健康检查与时区文件需要这些系统包
RUN apt-get update && apt-get install -y --no-install-recommends curl tzdata \
    && rm -rf /var/lib/apt/lists/*

# 设置时区
ENV TZ=Asia/Shanghai
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

WORKDIR /app

# 先复制依赖文件，利用缓存
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制模型和代码
COPY model/ /app/model/
COPY app.py .

EXPOSE 5000

# 非 root 运行
RUN groupadd -r app && useradd -r -g app app && chown -R app:app /app
USER app

# 健康检查
HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:5000/health || exit 1

ENTRYPOINT ["python", "app.py"]
```

Java 和 Python 模板中的 `HEALTHCHECK` 使用同一组参数。

| 选项 | 作用 |
| :--- | :--- |
| `--interval=30s` | 按 30 秒的常规间隔运行探测。 |
| `--timeout=3s` | 单次探测最多运行 3 秒，超时视为失败。 |
| `--start-period=60s` 或 `30s` | 为应用启动留出时间。只要容器仍处于启动阶段，宽限期内的失败就不计入重试次数。 |
| `--retries=3` | 连续失败 3 次后，容器标记为 `unhealthy`。 |
| `curl -f`（`--fail`） | 让 HTTP 错误响应产生失败退出码，供健康检查判断。 |

[Dockerfile `HEALTHCHECK` 参考](https://docs.docker.com/reference/dockerfile/#healthcheck) · [curl `--fail` 参考](https://curl.se/docs/manpage.html#-f)

> 生产环境建议用 Gunicorn 替换 `python app.py`，稳定性更好

---

## 6. Docker 网络

服务间按容器名互访的实际编排见 [Redis 8. 用 Compose 搭建带认证和持久化的实例](../数据库与中间件/Redis.md#8-用-compose-搭建带认证和持久化的实例)。

Network Namespace 与端口隔离的原理见 [§3.3.4](#334-network-namespace-与端口隔离)，本章介绍具体网络配置。

<a id="44-网络模式详解"></a>

### 6.1 网络模式详解

| 模式 | 说明 | 适用场景 |
| ------ | ------ | ---------- |
| **bridge** | 默认模式，容器通过 veth pair 连接 docker0 网桥，NAT 访问外网 | 大多数单机容器通信 |
| **host** | 容器共享宿主机网络栈，无 NAT 隔离 | 性能敏感（如高并发网关），但端口会冲突 |
| **none** | 禁用所有网络，仅 lo 回环 | 完全隔离场景 |
| **container** | 与另一个容器共享网络栈 | 如 Sidecar 模式（日志采集、代理） |
| **自定义 bridge** | 用户创建的 bridge 网络，支持 DNS 自动解析（服务名互访） | docker compose 默认使用 |

**默认桥接网络**：创建容器时未指定 `--network`，容器会加入 Docker 自动创建的 `bridge` 网络，等价于 `--network bridge`。bridge 可理解为一个**虚拟交换机**，负责连接各容器的网络接口；Network Namespace 负责隔离网络环境，两者并不矛盾。

```bash
# 查看容器网络详情
docker inspect 容器名 | grep -A 20 "NetworkSettings"

# 默认 bridge 通常使用 docker0；自定义 bridge 使用各自网桥，网段以 inspect 为准
# 自定义网桥提供容器名解析，应用端口是否可达仍需单独验证
```

#### 6.1.1 默认网桥与端口转发路径

以原生 Linux 上默认的 IPv4 bridge 和 NAT 模式为例。每个容器通过一对虚拟以太网接口（veth pair）接入网桥，一端位于容器内，另一端接在宿主机的 `docker0` 上。

```mermaid
flowchart TB
    ext("<b>外部网络</b><br/>客户端与外部服务")
    host("<b>Linux 宿主机</b><br/>出口网卡与路由")
    br("<b>docker0</b><br/>默认虚拟网桥")
    gw("<b>代理容器</b><br/>eth0")
    api("<b>后端容器</b><br/>eth0 · 监听 8080")
    ext <--> host
    host -->|入站 DNAT · 18080 转 8080| br
    br -->|出站 SNAT · 地址伪装| host
    br <-->|veth pair| gw
    br <-->|veth pair| api
    style ext fill:#f4e6ff,stroke:#8843ae,color:#46205b
    style host fill:#ffe0ca,stroke:#bc5922,color:#612b0e
    style br fill:#f6d6ea,stroke:#b6367b,color:#631843
    style gw fill:#dcf1bb,stroke:#658c24,color:#304812
    style api fill:#dcf1bb,stroke:#658c24,color:#304812
```

- **同网桥直连**。代理通过网桥访问后端 IP 的 `8080`，无需发布端口。
- **外部访问**。发布 `-p 18080:8080` 后，典型入站路径通过 DNAT 将宿主机的 `18080` 转到后端容器的 `8080`。容器内不会因此新增 `18080` 监听端口。
- **容器主动出网**。默认情况下，外发流量通常通过地址伪装（MASQUERADE）将源地址改为宿主机出口地址。[Docker 端口发布与网关模式](https://docs.docker.com/engine/network/port-publishing/)

---

<a id="43-自定义网络"></a>

### 6.2 自定义网络

单独执行 `docker run` 且未指定网络时，Linux 容器通常加入名为 `bridge` 的默认网络。Compose 默认给项目创建一个使用 `bridge` 驱动的**自定义网络**，同网络内可按服务名访问。[网桥区别](https://docs.docker.com/engine/network/drivers/bridge/) · [Compose 网络](https://docs.docker.com/compose/how-tos/networking/)

容器默认拥有各自独立的 Network Namespace（见 [§3.3.4](#334-network-namespace-与端口隔离)）。要让两个容器通信，需让它们接入同一个 Docker 网络；`docker run --network` 就是在创建容器时指定加入哪个网络。

**默认桥接网络与自定义桥接网络的差异**：

| 对比项 | 默认桥接网络 | 自定义桥接网络 |
| :--- | :--- | :--- |
| 网络名称 | `bridge` | 用户指定（如 `app-net`） |
| 创建方式 | Docker 自动创建 | `docker network create` |
| 容器间通过 IP 通信 | 支持 | 支持 |
| 自动解析容器名 | 默认不支持 | 支持 |
| 项目间网络隔离 | 较弱 | 更方便 |

不同项目可各用一个自定义网络（如 `project-a-net`、`project-b-net`），默认隔离彼此的直接通信。

```yaml
networks:
  app-net:
    driver: bridge

services:
  backend:
    networks:
      - app-net
  inference:
    networks:
      - app-net
```

此时 `backend` 内可用 `http://inference:5000/predict` 访问 AI 服务。

---

<a id="447-docker-run---network-用法补充"></a>

#### 6.2.1 `docker run --network` 用法补充

##### 6.2.1.1 创建容器并加入自定义网络

`docker network create` 只是**创建网络**，容器要加入网络，需要在 `docker run` 时用 `--network` 指定。

```bash
# 1. 创建自定义 bridge 网络
docker network create app-net

# 2. 启动容器并加入该网络
docker run -d --name backend --network app-net myapp:1.0

# 3. 同一网络内的另一个容器，可直接用容器名访问
docker run -d --name mysql --network app-net \
  -e MYSQL_ROOT_PASSWORD="${MYSQL_ROOT_PASSWORD:?请先设置数据库密码}" mysql:8
```

此时 `backend` 容器内可以通过 `mysql:3306` 连接数据库。自定义 bridge 网络自带 DNS 解析，容器名可以作为主机名使用。Spring Boot 中对应 `jdbc:mysql://mysql:3306/school`。

**JDBC 地址拆解**：

| 部分 | 含义 |
| :--- | :--- |
| `jdbc` | Java Database Connectivity，Java 数据库连接技术。 |
| `mysql` | MySQL 的 JDBC 子协议；`//` 之后再次出现的 `mysql` 是容器名（主机名）。 |
| `3306` | 数据库监听端口。 |
| `school` | 数据库名。 |

**容器名如何解析**：自定义网络内置 DNS，把容器名解析为容器 IP（例如 `172.18.0.3`）后再建立 TCP 连接；DNS 只负责解析，数据库请求不经过 DNS 转发。重新创建容器导致 IP 变化时，只要容器名和网络不变，JDBC 地址无需修改。

容器 IP 变化时 JDBC 地址无需修改，但容器重建会断开已有连接，应用需要重新连接，还可能受 DNS 缓存影响——**配置不变不代表连接永不中断**。

> [!tip]
> **同一个自定义 Docker 网络中的容器，通常不需要通过 `-p` 就能相互访问监听中的服务**

##### 6.2.1.2 常见网络模式

| 写法 | 含义 | 注意 |
| :--- | :--- | :--- |
| `--network bridge` | 默认桥接网络 | 默认网络下容器名不能直接 DNS 解析，推荐自定义网络 |
| `--network host` | 共享宿主机网络栈 | 容器端口就是宿主机端口，容易冲突 |
| `--network none` | 无网络 | 只有回环口，完全隔离 |
| `--network container:xxx` | 与 `xxx` 容器共享网络栈 | Sidecar / 代理场景 |
| `--network app-net` | 加入自定义网络 | 同网络内容器名可互访 |

##### 6.2.1.3 调整容器网络与 Compose 配置

假设运行中的网关 `gateway` 已接入前端网络 `net-a`，还需直连后端网络 `net-b` 中的 `api`。用 [`docker network connect`](https://docs.docker.com/reference/cli/docker/network/connect/) 给网关追加网络即可，原连接保留，无需重建容器。示例适用于 Bash 和 PowerShell。

```bash
docker network connect net-b gateway
docker inspect -f '{{json .NetworkSettings.Networks}}' gateway
```

预期输出的最外层同时包含 `net-a` 和 `net-b`。这说明网关已接入两个网络，其他容器仍各自隔离。再按 §6.2.3 验证 `api` 的解析结果，并从网关请求后端实际监听的端口。若需撤销接入，可执行 `docker network disconnect net-b gateway`。

由 Compose 管理的网关应把两个网络都写进服务配置，确保重建后仍保留连接。以下片段假设两个网络已在 Docker 中创建。

```yaml
services:
  gateway:
    networks: [net-a, net-b]

networks:
  net-a: {external: true}
  net-b: {external: true}
```

**按操作对象区分**

| 要做什么 | 使用方式 |
| :--- | :--- |
| 创建网络 | `docker network create app-net` |
| 创建容器时加入网络 | `docker run --network app-net ...` |
| 给已运行容器补加网络 | `docker network connect app-net 容器名` |
| 在 Compose 中配置网络 | 服务下使用 `networks:` 字段 |

##### 6.2.1.4 `--network` 与 `-p` 的区别

| 参数 | 主要作用 |
| :--- | :--- |
| `--network` | 指定容器连接到哪个网络。 |
| `-p` | 将容器端口发布到宿主机。 |

MySQL 只供同一自定义网络中的 Spring Boot 访问时，通常不需要给它设置 `-p`。

**两种访问场景**：

| 场景 | 是否通常需要 `-p` | JDBC 主机名 | JDBC 端口 |
| :--- | :--- | :--- | :--- |
| Spring Boot 在 Windows（IDEA），MySQL 在 Docker | 需要 | `localhost` | 宿主机发布端口（如 `3307`） |
| Spring Boot 与 MySQL 都在同一 Docker 网络 | 不需要 | 容器名（如 `mysql`） | 容器内监听端口 `3306` |

`--network` 解决容器之间的连接问题，`-p` 解决通过宿主机发布端口访问容器服务的问题。同网络访问无需发布端口，也能避免把数据库暴露到宿主机。

**是否部署端口，取决于访问者能否直接到达容器 IP。** 同一 Docker 网络内的容器可以（如 `mysql:3306`）；Windows 宿主机上的程序通常不能直接访问 bridge 网络内的容器 IP，需要通过 `-p` 发布端口。

> [!WARNING]
> **Windows 中的 Spring Boot 不能用容器名。** 它没有加入 `app-net`，无法利用 Docker DNS 解析容器名，应使用 `localhost:宿主机发布端口`；只有同一 Docker 网络内的容器才能用容器名互访。

> [!NOTE]
> 同一网络中的容器仍各自拥有**独立的 Network Namespace**：IP、网络接口、回环地址、路由表和端口空间都不共享；能互访是因为 bridge 提供了连接路径，不是共享网络环境。**隔离不等于断开，连接不等于共享。**

| 概念 | 负责什么 |
| :--- | :--- |
| Network Namespace | 隔离各自的网络环境。 |
| Bridge | 连接不同的网络环境。 |
| Docker DNS | 将容器名称解析为 IP。 |
| `--network` | 指定容器加入哪个网络。 |
| `-p` | 将容器端口发布到宿主机。 |

---

#### 6.2.2 内置 DNS 如何把容器名解析为 IP

例如代理访问 `http://api:8080` 时，先解析主机名 `api`，再向返回的 IP 发起 TCP 连接。端口 `8080` 来自 URL。后端重建后 IP 可能改变，使用稳定名称便于重新解析，但应用仍可能缓存旧地址。

在自定义网络中，容器通常通过 `/etc/resolv.conf` 中的 `nameserver 127.0.0.11` 访问 [Docker 内置 DNS](https://docs.docker.com/engine/network/#dns-services)。Docker 按查询方接入的网络查找容器名和网络别名，外部域名查询则转交上游 DNS。默认 `bridge` 仍可解析外部域名，但不自动注册同网容器名供彼此查询。

**容器名 / Compose 服务名 vs `--network-alias` 怎么选**：

| 写法 | 适用场景 | 工程价值 |
| :--- | :--- | :--- |
| **容器名 / Compose 服务名** | 单实例、拓扑简单的项目 | 最直接省事，无需额外配置别名 |
| **网络别名（`--network-alias`）** | 需要把业务角色与具体容器解耦，或多实例轮询 | 下游统一访问业务名（如 `heat-api`），容器改名（`heat-api-v2`）或扩成多实例时上游配置无需修改 |

> [!TIP]
> **工程原则**：凡是动态分配的地址（容器 IP、重启可能变动的私网 IP），一律不硬编码进配置文件。若上游是 Nginx 等会在启动时缓存 DNS 的代理，还需配合 `resolver 127.0.0.11` 防止后端重建后继续请求旧 IP，见 [Nginx §13.5.2](../数据库与中间件/Nginx/Nginx.md#1352-docker-重建后端后快速返回-502) 与 [换热站 502 事后复盘](../运维与服务部署/换热站项目/部署与运维手册/云平台部署与运维踩坑手册.md#事后复盘5-个月后重看硬编码-ip-的根因与标准解法)。

> [!IMPORTANT]
> **相同的 DNS 地址不代表共享同一组名称。** 若 `gateway` 只加入 `net-a`，`api` 只加入 `net-b`，即使双方都使用 `127.0.0.11`，代理也无法通过 Docker 的内部记录查到另一个网络中的 `api`。

**写死 IP 只能跳过名称解析。** 在同一宿主机上，Docker 默认通过[网桥隔离规则](https://docs.docker.com/engine/network/drivers/bridge/)限制不同 bridge 网络间的直接通信。即使知道后端 IP，也不能据此直连其未发布的端口。经宿主机已发布端口访问则是另一条路径。若网关需要直接访问两个网络，见 §6.2.1.3。

#### 6.2.3 验证容器名解析

示例（PowerShell / Bash），假设代理容器 `gateway` 正在运行，镜像提供 `cat` 和 `nslookup`。

```bash
docker inspect -f '{{.Name}} {{json .NetworkSettings.Networks}}' gateway api
docker exec gateway cat /etc/resolv.conf
docker exec gateway nslookup api
```

1. **查网络**。比较两个容器的网络名，找出共同的自定义网络，记下该网络中后端的 `IPAddress`。
2. **查解析器**。`nameserver` 只说明查询发往哪里。判断容器加入了哪些网络，以第一步为准。
3. **查答案**。将回答区中 `api` 对应的地址与第一步比较。输出开头的 `127.0.0.11` 是 DNS 服务器地址。匹配后仍需验证后端端口是否监听。

若代理已退出，无法执行 `docker exec`。可从同网络的其他运行中容器查询，或用临时容器执行 `docker run --rm --network app-net alpine nslookup api`。这只能验证该网络当前的解析结果，不能证明已退出的代理当时也接入了该网络。

---

<a id="441-回环地址loopback与容器网络"></a>

### 6.3 回环地址（loopback）与容器网络

**回环地址**就是机器跟自己通信用的地址，常见写法：

| 写法 | 说明 |
| :--- | :--- |
| `127.0.0.1` | IPv4 回环地址 |
| `localhost` | 通常解析到 `127.0.0.1`（也可能解析到 `::1`） |
| `::1` | IPv6 回环地址 |
| `lo` | Linux 回环网卡 |

特点：**只有本机自己能访问，外部机器访问不到**。

---

<a id="442-关键默认-bridge-网络中的容器有独立回环地址"></a>

#### 6.3.1 关键：默认 bridge 网络中的容器有独立回环地址

- **宿主机**的 `127.0.0.1` = 宿主机自己
- **默认 bridge 容器内**的 `127.0.0.1` = **容器自己**，不是宿主机；host 模式或 container 模式会共享相应网络栈

所以容器里写：

```python
connect(host="localhost", port=3306)   # ❌ 连的是容器自己，不是宿主机 MySQL
```

如果 MySQL 装在宿主机上，容器内用 `localhost` 是**连不到的**，因为容器里的 `localhost` 指向容器自身。

---

<a id="446-容器如何访问宿主机服务hostdockerinternal"></a>

### 6.4 容器如何访问宿主机服务（host.docker.internal）

如果 MySQL / Redis 安装在**宿主机**上，而不是 Compose 里的服务，那么容器内**不能用 `localhost` 或 `127.0.0.1`**，因为容器里的 `localhost` 指容器自己。

**此时应使用**：

```python
connect(host="host.docker.internal", port=3306)
```

**或 Spring Boot 配置**：

```yaml
spring:
  datasource:
    url: jdbc:mysql://host.docker.internal:3306/mydb
```

**说明**：

| 环境 | 是否需要额外配置 |
| :--- | :--- |
| Windows / Mac Docker Desktop | 默认支持 `host.docker.internal` |
| Linux | 需要在 Compose 服务中加 `extra_hosts` |
| 宿主机 MySQL | 原生 Linux bridge 下须监听容器可达的宿主机地址，并配置防火墙及账号权限；Docker Desktop 需按其转发机制验证 |

**Linux 下 Compose 配置**：

```yaml
services:
  backend:
    extra_hosts:
      - "host.docker.internal:host-gateway"
```

**单独 `docker run` 时等价写法**：

```bash
docker run --add-host=host.docker.internal:host-gateway ...
```

`--add-host` 给容器添加主机名映射。冒号左边是容器内使用的名称，右边的 `host-gateway` 由 Engine 解析为宿主机网关地址。 [Docker 主机名映射选项](https://docs.docker.com/reference/cli/docker/container/run/#add-host)

**连接地址速查**

| MySQL 所在位置 | 容器内使用的地址 |
| :--- | :--- |
| 宿主机 | `host.docker.internal:3306` |
| Compose 中名为 `mysql` 的服务 | `mysql:3306` |
| 当前容器自身 | `localhost:3306` |

---

<a id="443-宿主机-mysql-只监听-127001-时容器也连不上"></a>

#### 6.4.1 宿主机 MySQL 只监听 127.0.0.1 时，容器也连不上

即使改用 `host.docker.internal`，如果宿主机 MySQL 配置为：

```ini
bind-address = 127.0.0.1
```

它只接受**宿主机本机回环**的连接，容器通过网桥过来的流量会被拒绝。需要改成：

```ini
bind-address = 0.0.0.0
```

也可绑定容器可达的宿主机网卡地址。`bind-address` 接受监听地址，不接受 CIDR 网段；网段访问限制需配置防火墙及 MySQL 账号授权。以上是原生 Linux bridge 场景，Docker Desktop 的宿主机转发机制不同，应实测。

#### 6.4.2 为什么不是“把宿主机加进自定义网络”？（`host-gateway` 原理）

常见误区是认为：“容器和宿主机上的服务（如 `systemd` 托管的 Spring Boot）要互通，建个自定义网络把宿主机和容器一起加进去就行。”实际上做不到，也不需要：

1. **自定义网络只能加入容器，宿主机天生就是网桥网关**：`docker network connect` 的目标只能是容器，Docker 内置 DNS（`127.0.0.11`）也只为同网络内的容器注册名字，不会给宿主机或宿主机进程注册 DNS 记录。宿主机本身就作为网桥的网关一端存在（例如默认网桥 `docker0` 上的 `172.17.0.1`，自定义网桥 `br-xxxx` 上的 `172.18.0.1`）。
2. **`--add-host=host.docker.internal:host-gateway` 实际做了什么**：容器启动时，Docker Engine 会把特殊关键字 `host-gateway` 自动替换成宿主机网关 IP（Linux 下默认对应 `docker0` 的网关地址，也可由守护进程配置 `host-gateway-ip`），并把一条映射写进容器的 `/etc/hosts`（例如 `172.17.0.1 host.docker.internal`）。容器随后请求 `host.docker.internal:8080` 时，查 `/etc/hosts` 得到网关 IP，流量直接经虚拟网桥到达宿主机上的 `8080` 端口——既不用写死宿主机可能变动的 `eth0` 私网 IP，也不用手动查网桥地址。
3. **Linux 上常见卡点（防火墙超时）**：除了 §6.4.1 提到的不能只监听 `127.0.0.1` 之外，若宿主机防火墙（如 `ufw`、`iptables`）默认拦截了来自 `docker0` / `br-*` 网桥的入站包，容器请求 `host.docker.internal:8080` 会一直无响应直到超时（例如 Nginx 返回 `504`），需放行对应网桥到目标端口的访问。
4. **选型边界**：如果希望彻底摆脱“容器访宿主机”这套网桥网关和防火墙配置，直接把宿主机上的后端进程也**容器化**，让所有服务都作为容器加入同一自定义 bridge 网络，就能统一用容器名 / 服务名互访。

---

<a id="444--p-绑定-ip127001-vs-0000"></a>

### 6.5 `-p` 绑定 IP：`127.0.0.1` vs `0.0.0.0`

`-p` 的完整格式：

```text
-p [宿主机IP:]宿主机端口:容器端口[/协议]
```

> [!IMPORTANT]
> `-p` 只建立宿主机端口到容器端口的发布关系，**不会修改容器内应用实际监听的端口**。

**发布地址的含义**：宿主机 IP 决定 Docker 把容器端口发布到宿主机的哪个网络地址。省略 IP 时发布到所有宿主机地址（等价于 `0.0.0.0`）；省略协议时默认 `tcp`。

- **`127.0.0.1`**：回环地址，代表当前机器自身。
- **`0.0.0.0`**：绑定所有本地 IPv4 地址；本机可经回环访问，局域网电脑可经宿主机局域网 IP 访问（防火墙等条件允许时）。

**常见写法对照**：

| 写法 | 绑定地址 | 谁能访问 |
| :--- | :--- | :--- |
| `-p 8081:8080` | `0.0.0.0:8081` | 本机 + 局域网 + 外网（受防火墙影响） |
| `-p 0.0.0.0:8081:8080` | `0.0.0.0:8081` | 同上，显式写法 |
| `-p 127.0.0.1:8081:8080` | `127.0.0.1:8081` | **只有宿主机自己** |
| `-p 192.168.1.10:8081:8080` | 指定网卡 IP | 绑定该宿主机地址，来源是否可达取决于路由和防火墙 |

> [!TIP]
> 这里的 `127.0.0.1` 是**宿主机上的绑定地址**，不是容器内的回环：只在宿主机回环口监听 8081，转发到容器 8080，外网和局域网都连不进来。

> [!NOTE]
> `0.0.0.0` 是**绑定地址**，不是其他电脑访问时填写的目标地址。局域网中的电脑要填宿主机的局域网 IP，例如 `192.168.1.100:8088`。

**示例：指定绑定地址**

```bash
# 只允许宿主机本机访问，外网/局域网连不进来
docker run -d --name backend -p 127.0.0.1:8081:8080 myapp:1.0

# 等价于 -p 8081:8080，绑定所有网卡
docker run -d --name backend -p 0.0.0.0:8081:8080 myapp:1.0
```

**安全实践**：

```bash
# ❌ 数据库端口直接暴露到所有网卡，风险高
docker run -d -p 3306:3306 mysql:8

# ✅ 只允许宿主机访问数据库
docker run -d -p 127.0.0.1:3306:3306 mysql:8
```

> [!CAUTION]
> 省略宿主机 IP 等于绑定 `0.0.0.0`。数据库、Redis、管理后台等只给本机用的服务应显式写成 `-p 127.0.0.1:端口:端口`；需要对外提供服务的 Web/API 才使用 `-p 8080:8080`。

**组合示例**：MySQL 只供本机通过 3307 访问，Spring Boot 供局域网通过 9000 访问。

```bash
docker run -d --name mysql -p 127.0.0.1:3307:3306 mysql:8
docker run -d --name backend -p 9000:8080 myapp:1.0
```

**判断访问范围**：宿主机局域网 IP 为 `192.168.1.100`，Nginx 以 `-p 127.0.0.1:8088:80` 启动，防火墙无额外限制。

| 访问方式 | 能否成功 | 原因 |
| :--- | :--- | :--- |
| 本机 `localhost:8088` | 可以 | 命中宿主机回环地址 `127.0.0.1:8088` |
| 本机访问 `192.168.1.100:8088` | 不可以 | 8088 只绑定在回环地址，未监听局域网 IP |
| 局域网其他电脑访问 `192.168.1.100:8088` | 不可以 | 宿主机没有在该 IP 上开放 8088 |

**Compose 等价写法**：

```yaml
ports:
  - "127.0.0.1:3306:3306"   # 只绑回环
  - "8080:8080"             # 绑所有网卡
```

---

#### 6.5.1 监听端点与端口复用

TCP 监听通常通过 Socket（套接字）实现。判断两个监听是否冲突，要结合下面的范围：

```text
Network Namespace + 协议 + 本地 IP 地址 + 端口
```

例如，同一 Network Namespace 中，Nginx 已监听 TCP `0.0.0.0:8080`，另一个普通程序再独立监听相同地址，预期会报 `Address already in use`（`EADDRINUSE`）。

**`0.0.0.0` 是通配监听地址**，表示当前命名空间内的所有 IPv4 本地地址，不是某一块网卡的地址。它与具体本地 IP 的同端口监听范围也会重叠，不能仅凭 IP 字符串不同判断没有冲突。 [Linux IPv4 绑定规则](https://man7.org/linux/man-pages/man7/ip.7.html)

以下均以 TCP 监听为例：

| 场景 | 结论 |
| :--- | :--- |
| 同一 Network Namespace，两个普通程序分别监听相同 IP 和端口 | 通常冲突。 |
| 不同 Network Namespace，分别监听相同 IP 和端口 | 端口空间独立，可以同时监听。 |
| 同一 Network Namespace，满足 `SO_REUSEPORT` 条件 | 多个独立的监听 Socket 可以绑定同一地址。 |
| 多个进程共享一个已打开的监听 Socket | 可以共同使用这个 Socket，无需各自重复绑定。 |

> [!NOTE]
> **判断容器端口冲突，看两个监听是否在同一 Network Namespace 内竞争相同的地址、协议和端口。** 两个容器内部都监听 80 不冲突，是否属于同一个 Docker 网络也不影响；只有当它们发布到宿主机同一端口（例如都用 `-p 8080:80`）时才冲突。

- **`SO_REUSEPORT`：多个 Socket 共同绑定。** 每个参与的 Socket 都需在 `bind()` 前启用该选项，绑定进程还需满足相同有效 UID 等条件；内核可以在这些监听 Socket 之间分配新连接。 [Linux Socket 选项](https://man7.org/linux/man-pages/man7/socket.7.html)

- **共享监听 Socket：多个进程使用同一个 Socket。** 例如，父进程先打开监听 Socket，`fork()` 后子进程继承对应描述符，就可以共享该监听对象。这与多个程序各自重新绑定同一地址不同。 [Linux `fork()` 的描述符继承](https://man7.org/linux/man-pages/man2/fork.2.html)

这些机制需要应用支持。Docker 的普通 `-p` 发布仍需单独检查宿主机端口是否冲突，见下一节。

---

#### 6.5.2 两个容器如何发布相同的内部端口

假设两个 Nginx 容器都监听内部 TCP 80，宿主机的 8080、8081 端口可用。

```bash
# 宿主机 8080 → web1 的内部 80
docker run -d -p 8080:80 --name web1 nginx

# 宿主机 8081 → web2 的内部 80
docker run -d -p 8081:80 --name web2 nginx
```

两个容器内部的 80 属于不同的 Network Namespace，宿主机发布端口也分别为 8080、8081，因此不会因这两处端口设置相互冲突。

如果都发布到宿主机的 **`0.0.0.0:8080/TCP`**，预期第二次发布会因端口冲突而失败。容器内部端口可以重复，不代表宿主机的同一发布端点也能重复使用。 [Docker 端口发布与映射](https://docs.docker.com/engine/network/port-publishing/)

##### 6.5.3 端口发布不改变容器内的监听端口

以 `-p 8080:80` 为例，Nginx 仍在容器内监听 80；宿主机的 8080 与容器的 80 之间由 Docker 建立转发关系。客户端访问 `http://localhost:8080` 时，请求经宿主机 8080 转发到容器 80。

**诊断示例**：Spring Boot 镜像中的应用实际监听 TCP 8080，希望通过浏览器访问 `http://localhost:9000`。

| 问题 | 结论 |
| :--- | :--- |
| ① `-p` 参数怎么写 | `-p 9000:8080`：宿主机 9000 → 容器 8080 |
| ② 应用内部监听端口会变成 9000 吗 | 不会，仍是容器内的 8080 |
| ③ 不加 `-p` 容器能启动吗 | 能。启动与端口发布无关，只是宿主机无法通过 9000 访问它 |

> [!WARNING]
> **常见错误：顺序写反。** 写成 `-p 8080:9000` 时，宿主机 8080 被映射到容器 9000；应用实际监听的是 8080，请求转发到容器内没有程序监听的 9000 端口，无法到达服务。记忆方式：`-p` 从左到右依次是**宿主机端口、容器端口**。

**端口映射与容器启动相互独立。** 不配置 `-p` 时，容器仍可正常启动并监听容器内的端口；之前未用 `-p` 的 `alpine-ops` 也能持续运行。此时只是宿主机没有建立发布关系，浏览器访问 `localhost:9000` 无法到达服务；同一 Docker 网络中的其他容器在满足通信条件时仍可访问它。

| 应用实际监听 | 期望从宿主机访问 | `-p` 参数 |
| :--- | :--- | :--- |
| Spring Boot 容器内 8080 | `localhost:9000` | `-p 9000:8080` |
| MySQL 容器内 3306 | `localhost:3307` | `-p 3307:3306` |

> [!CHECK]
> 用 `docker port 容器名` 核对发布关系，典型输出为 `8080/tcp -> 0.0.0.0:9000`；没有输出说明该容器没有发布端口。 [`docker port` 命令参考](https://docs.docker.com/reference/cli/docker/container/port/)

> [!NOTE]
> 容器内应用监听哪个端口由应用配置决定；`EXPOSE` 只声明端口，`-p` 才发布端口。见 [§5.1](#51-常用指令详解)。

#### 6.5.4 容器之间互访使用容器内端口

同一自定义网络中的容器互访，使用**容器名 + 容器内监听端口**。`-p` 发布的宿主机端口只在宿主机侧生效，容器网络里并不存在这个端口。

假设 `sender`（`-p 8001:8080`）和 `receiver`（`-p 8002:8080`）同属 `app-net`，两个服务都在容器内监听 `8080`。从 `sender` 容器内部访问：

| 地址 | 能否到达 receiver | 原因 |
| :--- | :--- | :--- |
| `http://localhost:8080` | 否 | `localhost` 只指当前所在的 Network Namespace，这里就是 `sender` 自己。`sender` 若也监听 `8080`，请求由它自己应答，返回成功也不代表到达 receiver；未监听则直接连接被拒绝。见 [§6.3 回环地址](#63-回环地址loopback与容器网络)。 |
| `http://receiver:8080` | 能 | 自定义网络 DNS 把容器名解析为容器 IP，端口是 receiver 在容器内的监听端口。 |
| `http://receiver:8002` | 否 | `8002` 是宿主机侧的发布端口，receiver 的网络环境里没有进程监听它。 |

> [!IMPORTANT]
> `-p 8002:8080` 只建立「宿主机 `8002` → receiver 容器 `8080`」的转发。容器之间经 bridge 直达对方，不经过宿主机的发布端口，所以互访要写容器内的 `8080`。
>
> 反过来，启动 `receiver` 时去掉 `-p 8002:8080`、只保留 `--network app-net`，`http://receiver:8080` 仍然可通；失去的只是宿主机通过 `8002` 访问 receiver 的路径，见 [§6.2.1.4](#6214---network-与--p-的区别)。

---

<a id="25--网络与卷volume精细管理"></a>

### 6.6 🌐 网络精细管理

| 命令 | 功能 | 示例 |
| :--- | :--- | :--- |
| `docker network create` | 创建自定义网络。`--driver` 指定驱动，例如 `bridge` 或 `overlay`。 [网络驱动选项](https://docs.docker.com/reference/cli/docker/network/create/) | `docker network create --driver bridge my-net` |
| `docker network inspect` | 查看网络的详细配置与连接的容器 | `docker network inspect my-net` |
| `docker network rm` | 删除一个网络 | `docker network rm my-net` |
| `docker network prune` | 删除所有未被使用的网络 | `docker network prune` |

---

<a id="445-一句话区分"></a>

### 6.7 一句话区分

| 你在哪 | `localhost` / `127.0.0.1` 指谁 |
| :--- | :--- |
| 宿主机终端 | 宿主机自己 |
| 容器内部 | 容器自己 |
| 容器想连宿主机 | 用 `host.docker.internal`（Mac/Win 默认，Linux 加 `extra_hosts`） |
| 容器想连另一个容器 | 用**容器名/服务名**，不是 `localhost` |
| `-p 127.0.0.1:8081:8080` | 宿主机只在回环口监听，**只有本机能访问** |
| `-p 8081:8080` | 宿主机绑 `0.0.0.0`，**外部也能访问** |

---

## 7. 数据挂载与持久化

数据库数据目录需要持久化到什么程度见 [MySQL 26. 备份恢复体系](../数据库与中间件/MySQL/基础知识/MySQL.md#26-备份恢复体系)。

<a id="42-数据挂载三种方式"></a>

### 7.1 数据挂载三种方式

> [!QUESTION]
> **为什么需要 `-v`？**
>
> 不配置挂载时，数据写入容器的可写层，删除容器时会一并丢失（见 [§3.5.3](#353-停止重启与删除后的数据)）。`-v` 把指定的存储位置挂载到容器路径，让数据独立于可写层。

**语法**：

```text
-v 来源:容器路径[:访问模式]
```

冒号左侧的「来源」有两种常见形式：

| 对比 | Bind Mount（绑定挂载） | Volume（数据卷） |
| :--- | :--- | :--- |
| 写法 | `-v C:\docker-data:/app/data` | `-v my-data:/app/data` |
| 来源 | 指定的宿主机路径 | Docker 管理的数据卷 |
| 存储位置 | 用户指定 | Docker 管理 |
| 常见用途 | 配置文件、源代码、共享目录 | 数据库、MinIO 等持久化数据 |
| 能否被多个容器共享 | 能 | 能 |
| 对宿主机目录结构依赖 | 较强 | 较弱 |
| 从 Windows 直接编辑 | 方便 | 通常不方便 |
| 删除容器后 | 宿主机目录中的数据保留 | 命名卷中的数据保留 |

例如 MinIO 常用的 `-v minio-data:/data` 属于 Volume 方式。

> [!note]
两者都让容器通过挂载访问**独立于可写层**的存储

> [!note] 区别在于**存储位置由谁指定、谁管理**：
> Bind Mount 直接使用你指定的宿主机目录
> Volume 在底层通常也是真实目录，但**由 Docker 管理**，Linux 上的典型路径为 `/var/lib/docker/volumes/<卷名>/_data`

这不是 Docker 在两个目录之间同步文件，而是**双方通过不同路径访问同一份底层数据**。Windows 使用 Docker Desktop 的 WSL 2 后端时，本地卷保存在 Docker 管理的 Linux 存储环境中，通常不在 Windows 的普通目录里。

> [!NOTE]
> **空挂载的初始化行为不同。** 挂载到已有文件的目录时，空的 Bind Mount 会遮蔽镜像中原有文件；空的 Volume 则默认把镜像中原有文件复制进卷。详见 [Docker 卷文档](https://docs.docker.com/engine/storage/volumes/)。

> [!tip] **选择原则**：
> 需要自己直接管理和编辑的文件优先 Bind Mount；由应用长期生成和维护的数据优先 Volume。

| 使用场景 | 推荐方式 |
| :--- | :--- |
| Nginx 配置文件、前端静态资源、需直接编辑的应用配置 | Bind Mount |
| MySQL 数据库文件、MinIO 对象数据、Redis 持久化数据 | Volume |

---

<a id="421-匿名卷docker-自动管理"></a>

#### 7.1.1 匿名卷（Docker 自动管理）

```yaml
volumes:
  - /app/logs        # 容器内路径
```

---

<a id="422-命名卷方便备份与共享"></a>

#### 7.1.2 命名卷（方便备份与共享）

在服务内配置挂载：

```yaml
volumes:
  - app-logs:/app/logs
```

在 Compose 根节点声明同名卷：

```yaml
volumes:
  app-logs:          # 顶层声明
```

删除容器后命名卷仍保留；用同名卷创建的新容器可以继续读取原来的数据——数据属于卷，不属于某个容器。

---

<a id="423-宿主机目录挂载开发调试最常用"></a>

#### 7.1.3 宿主机目录挂载（开发调试最常用）

**Compose 服务内片段**：

```yaml
volumes:
  - ./logs:/app/logs           # 日志持久化
  - ./models:/app/model        # 模型热更新，无需重建镜像
```

在 Linux 宿主机上，先将网页文件放在 `/home/user/site`，再启动容器。

```bash
docker run -d \
  --name web \
  -v /home/user/site:/usr/share/nginx/html \
  nginx
```

| `-v` 参数的组成 | 作用 |
| :--- | :--- |
| `/home/user/site` | 宿主机上的源目录。 |
| `/usr/share/nginx/html` | 容器内的挂载目标。 |
| **`:ro` / `:rw`** | 附加在末尾的可选后缀。**`ro` 只读，`rw` 读写，省略时默认读写**。 |

挂载只遮住目标目录的原有文件，原文件留在原处。容器通过挂载点直接访问同一份宿主机数据。挂载 Nginx 配置等不希望容器修改的文件时，在末尾加 `:ro` 只读挂载。 [Docker Bind Mount 用法](https://docs.docker.com/engine/storage/bind-mounts/)

挂载视图隔离与数据共享的关系见 [§3.3.5](#335-mount-namespace-与挂载视图隔离)。

#### 7.1.4 `--mount`：更明确的挂载写法

`--mount` 与 `-v` 都能完成挂载，只是**参数写法不同**：

```bash
# -v
-v C:\docker-data:/data

# --mount
--mount type=bind,source=C:\docker-data,target=/data
```

**语法**：

```text
--mount type=挂载类型,source=来源,target=目标路径[,readonly]
```

| 参数 | 含义 |
| :--- | :--- |
| `type` | 挂载类型：`bind`（绑定挂载）、`volume`（数据卷）、`tmpfs`（内存临时文件系统，暂不展开）。 |
| `source` | 数据来源。 |
| `target` | 容器内的挂载路径。 |
| `readonly` | 可选，设为只读挂载。 |

**写法对照**：

| 场景 | `-v` | `--mount` |
| :--- | :--- | :--- |
| Bind Mount | `-v C:\docker-data:/data` | `--mount type=bind,source=C:\docker-data,target=/data` |
| Volume | `-v mysql-data:/var/lib/mysql` | `--mount type=volume,source=mysql-data,target=/var/lib/mysql` |
| 只读 Bind Mount | `-v C:\docker-data:/data:ro` | `--mount type=bind,source=C:\docker-data,target=/data,readonly` |

> [!tip] **`-v` 更简洁，`--mount` 的含义更明确**。

> [!WARNING] **PowerShell 中传入变量**：
> `source` 用变量（如 `$lab` 表示宿主机目录）时，用双引号包住整个挂载配置
> 参数之间用英文逗号 `,`，中文逗号会解析失败

```powershell
docker run --rm --name alpine-mount --mount "type=bind,source=$lab,target=/data,readonly" alpine:latest cat /data/test.txt
```

**只读验证**：读取成功；在容器内创建文件会失败，报 `Read-only file system`（如 `touch /data/new.txt`），说明 `readonly` 生效。

> [!WARNING] **源路径不存在时行为不同**
> `-v C:\docker-test:/data` 会由 Docker 自动创建缺失的宿主机目录；`--mount type=bind,source=C:\docker-test,target=/data` 默认报错，提示源路径不存在。正式部署时，这能更早暴露路径拼写错误。

| 场景 | 推荐写法 |
| :--- | :--- |
| 临时实验、简单挂载 | `-v` |
| 正式部署、复杂挂载配置 | `--mount` |

两者没有性能优劣；类型和配置相同时，底层挂载机制基本相同。

---

### 7.2 卷（Volume）精细管理

| 命令 | 功能 | 示例 |
| :--- | :--- | :--- |
| `docker volume create` | 创建一个数据卷 | `docker volume create my-data` |
| `docker volume inspect` | 查看数据卷的挂载路径与元数据 | `docker volume inspect my-data` |
| `docker volume rm` | 删除一个数据卷 | `docker volume rm my-data` |
| `docker volume prune` | 默认删除未使用的匿名卷。`-a`（`--all`）也包含未使用的命名卷，`-f`（`--force`）跳过确认。 [卷清理选项](https://docs.docker.com/reference/cli/docker/volume/prune/) | `docker volume prune -f` |

---

<a id="1117-docker-基本目录与数据存放位置"></a>

### 7.3 Docker 基本目录与数据存放位置

使用 Docker Desktop 的 WSL 2 后端时，从 Windows 桌面等本地目录执行 `docker pull`，CLI 会向当前 Docker Context 指定的 Engine 发出请求，镜像由该 Engine 保存。同一台机器上的 Ubuntu 发行版也有自己的根文件系统。 [镜像拉取与存储](#232-一次-docker-pull-如何完成) · [Docker Context](https://docs.docker.com/engine/manage-resources/contexts/) · [Docker Desktop 的 WSL 2 后端](https://docs.docker.com/desktop/features/wsl/)

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"rankSpacing":26,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    PS("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Windows PowerShell</b><br/>在 Windows 目录中调用 Docker CLI</div>")
    ENGINE("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Docker Desktop 管理的 Linux 环境</b><br/>Engine 处理请求，报告数据根目录 /var/lib/docker</div>")
    DISK("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Windows 磁盘</b><br/>Docker Desktop 管理的虚拟磁盘保存 Linux 后端的数据</div>")
    UBUNTU("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>另外安装的 WSL 2 Ubuntu</b><br/>独立的发行版根文件系统，拥有自己的 /home 和 /etc</div>")

    PS -->|"Docker API"| ENGINE
    ENGINE -->|"持久化到虚拟磁盘"| DISK
    DISK ~~~ UBUNTU

    classDef shell fill:#b9ebff,stroke:#16789e,color:#172033,stroke-width:1px;
    classDef engine fill:#bdf5d8,stroke:#218555,color:#172033,stroke-width:1px;
    classDef disk fill:#ffe49e,stroke:#ae7014,color:#172033,stroke-width:1px;
    classDef ubuntu fill:#efd1ff,stroke:#8e48ad,color:#172033,stroke-width:1px;
    class PS shell;
    class ENGINE engine;
    class DISK disk;
    class UBUNTU ubuntu;
```

| 位置 | 如何理解 |
| :--- | :--- |
| Engine 报告的 `Docker Root Dir` | 在 Linux 上通常是 `/var/lib/docker`。卷、配置等数据由守护进程管理。 |
| containerd 镜像存储 | 启用时，镜像内容和容器快照由 containerd 管理。在典型的 Linux 安装中，其默认目录为 `/var/lib/containerd`。 |
| Windows 上的磁盘映像 | Docker Desktop 将 WSL 2 后端的数据持久化到 Windows 磁盘上的虚拟磁盘（VHDX）。 |

**在 Windows 上定位磁盘映像。** WSL 2 后端的默认数据目录是 `C:\Users\<用户名>\AppData\Local\Docker\wsl`。要确认它实际占用哪块 Windows 磁盘，在 Docker Desktop 的 **Settings → Resources → Advanced → Disk image location** 查看已配置的位置。 [Docker Desktop 的 WSL 2 存储](https://docs.docker.com/desktop/features/wsl/) · [Desktop 数据与虚拟磁盘](https://docs.docker.com/desktop/settings-and-maintenance/backup-and-restore/)

镜像、可写层以及挂载数据的生命周期在阶段 5 实操。 [Engine 数据目录与 containerd](https://docs.docker.com/engine/daemon/#daemon-data-directory)

---

<a id="4-docker-compose-模板多服务编排"></a>

## 8. Docker Compose

<a id="1113-docker-engine-与-docker-compose-v2"></a>

### 8.1 Docker Engine 与 Docker Compose V2

**`compose.yaml` 声明服务配置**，包括镜像、端口、环境变量、网络和数据卷。例如，`web` 服务可以使用 `nginx:latest`，并通过 `8080:80` 将宿主机的 8080 端口映射到容器的 80 端口。 [Compose 应用模型](https://docs.docker.com/compose/intro/compose-application-model/)

**Compose 读取配置、检查现有资源，再通过 API 请求 Engine 操作。** 服务配置和镜像都未变化时，默认可以复用已有容器。 [`docker compose up` 命令参考](https://docs.docker.com/reference/cli/docker/compose/up/)

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","themeVariables":{"fontSize":"16px","lineColor":"#475569","edgeLabelBackground":"#ffffff","darkMode":false,"background":"#ffffff","primaryTextColor":"#172033"},"flowchart":{"curve":"linear","diagramPadding":12,"nodeSpacing":32,"rankSpacing":28,"padding":16,"wrappingWidth":660},"themeCSS":"background-color: #ffffff;"}}%%
flowchart TB
    CONFIG("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>compose.yaml</b><br/>声明 Spring Boot、MySQL、Redis 等服务配置</div>")
    COMPOSE("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Docker Compose</b><br/>docker compose up -d</div>")
    ENGINE("<div style='width:620px;text-align:center;line-height:1.6'><b style='font-size:18px'>Docker Engine</b><br/>创建和启动容器，管理网络和数据卷</div>")

    CONFIG -->|"Compose 读取项目配置"| COMPOSE
    COMPOSE -->|"发出 Docker API 请求"| ENGINE

    classDef config fill:#e8dcd1,stroke:#8a674f,color:#172033,stroke-width:1px;
    classDef compose fill:#e1ddee,stroke:#74618f,color:#172033,stroke-width:1px;
    classDef engine fill:#efdde5,stroke:#9e637f,color:#172033,stroke-width:1px;
    class CONFIG config;
    class COMPOSE compose;
    class ENGINE engine;
```

**命令写法**

- **V1** 使用独立命令 `docker-compose`。
- **V2 和 V5** 作为 Docker CLI 插件使用 `docker compose`。用 `docker compose version` 查看已安装的版本。 [Compose 版本演进](https://docs.docker.com/compose/intro/history/) · [版本命令参考](https://docs.docker.com/reference/cli/docker/compose/version/)

YAML 配置与多服务项目的实操安排在学习计划的阶段 6。 [§8 Docker Compose 模板](#8-docker-compose)

---

<a id="41-核心字段说明"></a>

### 8.2 **核心字段说明**

| 字段 | 作用 | 示例 |
| ------ | ------ | ------ |
| **services** | **定义所有服务** | 见下方完整示例 |
| **ports** | 端口**映射**，`宿主机端口:容器端口` | `"8080:8080"` |
| **volumes** | 数据挂载，**持久化存储** | `./logs:/app/logs` |
| **networks** | 自定义**网络**，容器间通过服务名互访 | `networks: - app-net` |
| **depends_on** | **控制启动顺序**（不保证内部服务就绪） | `depends_on: - inference` |
| **restart** | **重启**策略，推荐 `unless-stopped` | `restart: unless-stopped` |
| **environment** | 注入**环境变量** | `SPRING_PROFILES_ACTIVE=docker` |

`restart` 字段对应 `docker run --restart`，各策略含义与选择建议见 [§4.8](#48--restart自动重启策略)。

---

<a id="45--完整编排模板spring-boot--ai-推理服务"></a>

### 8.3 ⭐ 完整编排模板：Spring Boot + AI 推理服务

- **相比网上多数模板，本模板额外兼容了新旧版本 Compose 的资源限制，并修复了 Linux 下无法访问宿主机的问题**

```yaml
services:
  backend:                        # Spring Boot 后端
    build: ./backend              # Dockerfile 所在目录
    container_name: spring-backend
    ports:
      - "8080:8080"
    environment:
      - JAVA_OPTS=-XX:+UseContainerSupport -XX:MaxRAMPercentage=60.0
      - SPRING_PROFILES_ACTIVE=docker
      - AI_SERVICE_URL=http://inference:5000/predict
    volumes:
      - ./logs/backend:/app/logs   # 日志持久化
    networks:
      - app-net
    restart: unless-stopped
    stop_grace_period: 40s
    depends_on:
      - inference
    
    # ⭐【新增】双保险资源限制（兼容新旧版本 Compose）
    mem_limit: 512m                # 老版本 Compose 靠这个
    cpus: '1.5'                    # 老版本 Compose 靠这个
    deploy:                        # 新版本 Compose 和 Swarm 模式靠这个
      resources:
        limits:
          cpus: '1.5'
          memory: 512M
        reservations:
          cpus: '0.5'
          memory: 256M

    # ⭐ 容器访问宿主机 MySQL/Redis 用：host.docker.internal:3306
    # Mac/Win 默认支持；Linux 靠下面这行映射 host-gateway
    extra_hosts:
      - "host.docker.internal:host-gateway"

    logging:                       # 日志轮转，防止撑满磁盘
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  inference:                      # AI 推理服务
    build: ./inference
    container_name: ai-inference
    ports:
      - "5000:5000"
    volumes:
      - ./models:/app/model        # 挂载模型，方便更新
      - ./logs/inference:/app/logs
    networks:
      - app-net
    restart: unless-stopped
    
    # 也给 AI 服务加个资源限制（防止它把内存吃光导致后端 OOM）
    mem_limit: 1g
    cpus: '1.0'
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 1G
    
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

networks:
  app-net:
    driver: bridge
```

> [!TODO]
> **套用模板前逐项确认**
>
> - [ ] 把 `build: ./backend`、`build: ./inference` 改为项目实际目录。
> - [ ] 确认宿主机端口 `8080`、`5000` 未被占用。
> - [ ] 按服务器内存调整 `mem_limit` 与 `deploy.resources.limits.memory`，保持两者数值一致。
> - [ ] 容器需要访问宿主机服务时保留 `extra_hosts` 映射，否则可删除。

---

<a id="47-compose-常用运维命令"></a>

### 8.4 **Compose 常用运维命令**

| 命令 | 作用 |
| ------ | ------ |
| `docker compose up -d` | 启动服务，`-d`（`--detach`）让容器在后台运行。 |
| `docker compose down` | **停止并删除容器、网络** |
| `docker compose logs -f [服务名]` | **实时查看日志** |
| `docker compose restart [服务名]` | 重启指定服务 |
| `docker compose ps` | 查看所有服务状态 |
| `docker compose up -d --build` | `--build` 在启动前构建服务镜像，`-d` 让容器在后台运行。 [Compose 启动选项](https://docs.docker.com/reference/cli/docker/compose/up/) |
| `docker compose build` | 只构建镜像，不启动 |

---

<a id="27--docker-compose-深度补充"></a>

### 8.5 🧩 Docker Compose 深度补充

| 命令 | 功能 | 示例 |
| :--- | :--- | :--- |
| `docker compose exec` | 在 compose 运行中的服务里执行命令（与 `run` 区分） | `docker compose exec web bash` |
| `docker compose build` | 构建指定服务的镜像。`--no-cache` 在本次构建中跳过构建缓存。 [Compose 构建选项](https://docs.docker.com/reference/cli/docker/compose/build/) | `docker compose build --no-cache web` |
| `docker compose pull` | 拉取 compose 服务依赖的最新镜像 | `docker compose pull backend` |
| `docker compose stop` | 停止 compose 服务（不删除容器） | `docker compose stop web` |
| `docker compose rm` | 删除已停止的服务容器。`-v`（`--volumes`）同时移除附加的匿名卷。 [Compose 删除选项](https://docs.docker.com/reference/cli/docker/compose/rm/) | `docker compose rm -v web` |
| `docker compose config` | 验证并查看合并后的 compose 配置（排错用） | `docker compose config` |

---

## 9. 监控、日志与排障

应用侧的指标暴露与健康检查端点见 [Spring Boot 10.1 核心端点与配置](../../编程语言/JAVA/Spring/Spring%20Boot/Spring%20Boot.md#101-核心端点与配置)。

<a id="26--监控排障与系统信息"></a>

### 9.1 🔍 监控、排障与系统信息

| 命令 | 功能 | 示例 |
| :--- | :--- | :--- |
| `docker top` | 查看容器内运行的**进程列表**（类似 Linux `top`） | `docker top container_name` |
| `docker events` | 实时查看 Engine 事件。`--since 1h` 从一小时前开始读取可用的历史事件，再继续跟踪。 [事件时间筛选](https://docs.docker.com/reference/cli/docker/system/events/#limit-events-by-time---since---until) | `docker events --since 1h` |
| `docker port` | 查看容器**端口映射**情况 | `docker port container_name` |
| `docker system df` | 只读查看镜像、容器、本地卷和构建缓存的磁盘占用。 [`docker system df` 命令参考](https://docs.docker.com/reference/cli/docker/system/df/) | `docker system df -v` |
| `docker system prune` | 清理停止的容器、未使用的网络、悬空镜像和未使用的构建缓存。`-a` 扩大镜像清理范围，`--volumes` 额外清理未使用的匿名卷，`-f` 跳过确认。 [`docker system prune` 命令参考](https://docs.docker.com/reference/cli/docker/system/prune/) | `docker system prune -f` |
| `docker system events` | （同 `docker events`，系统级事件查看） | `docker system events` |

> [!DANGER]
> **`docker system prune -a` 不可撤销**：它会删除未被容器引用的镜像、构建缓存和已停止的容器；再加上 `--volumes` 还会删除未使用的匿名卷。执行前先用 `docker system df` 和 `docker ps -a` 确认影响范围，不要在生产环境直接执行。

---

<a id="261-读懂-docker-system-df"></a>

#### 9.1.1 读懂 `docker system df`

`TOTAL` 是每类资源的总数，`ACTIVE` 的统计口径随资源类型变化。 [`docker system df` 命令参考](https://docs.docker.com/reference/cli/docker/system/df/) · [Engine 29.5.2 的空间统计](https://raw.githubusercontent.com/moby/moby/docker-v29.5.2/daemon/disk_usage.go)

| 类型 | `ACTIVE` 统计什么 | `SIZE` 怎么读 |
| :--- | :--- | :--- |
| `Images` | 被至少一个容器引用的镜像，已停止的容器也可以持有引用。 | 镜像数据的占用。详细模式中的 `SHARED SIZE` 和 `UNIQUE SIZE` 分别显示共享和独占的镜像数据。 |
| `Containers` | 运行中、暂停中或重启中的容器。 | 统计容器可写层。镜像层、容器日志和挂载数据需另看。 |
| `Local Volumes` | 有容器引用的本地卷。 | 统计本地卷的数据。查看 Bind Mount 的数据时，应检查容器的 `Mounts` 和对应的宿主机路径。 |
| `Build Cache` | 正在使用的构建缓存记录。 | 构建缓存数据的占用。后续构建可复用匹配的缓存。 [§5.2 镜像分层与构建缓存](#52-镜像分层与构建缓存) |

**容器停止与删除。** 停止容器会保留它对镜像的引用，删除容器才会移除这项引用。只要还有其他容器引用该镜像，它仍计入镜像行的 `ACTIVE`。 [删除镜像的规则](https://docs.docker.com/engine/manage-resources/pruning/#prune-images)

**可回收空间。** `RECLAIMABLE` 是 Docker 按当前状态报告的可回收空间。构建缓存可能与镜像共享数据，因此应查看 `RECLAIMABLE`，并结合引用关系和清理规则判断实际能释放多少。查看单项占用时可用 `docker system df -v`。 [`docker system df` 详细模式](https://docs.docker.com/reference/cli/docker/system/df/#examples) · [构建缓存与镜像共享存储](https://docs.docker.com/reference/cli/docker/buildx/du/) · [Bind Mount](https://docs.docker.com/engine/storage/bind-mounts/)

---

<a id="46-生产环境配置日志集中化"></a>

### 9.2 生产环境配置（日志集中化）

```yaml
# 方案1：json-file 驱动 + 轮转（默认）
logging:
  driver: "json-file"
  options:
    max-size: "10m"
    max-file: "3"

# 方案2：local 驱动（Docker 20.10+，性能更好）
logging:
  driver: "local"
  options:
    max-size: "10m"

# 方案3：发送到 Fluentd，再转发到 Elasticsearch
logging:
  driver: fluentd
  options:
    fluentd-address: "localhost:24224"
    tag: "docker.{{.Name}}"
```

---

<a id="29-调试排障命令"></a>

### 9.3 **调试排障命令**

| 场景 | 命令 |
| ------ | ------ |
| [查看容器日志](#931-查看容器日志) | `docker logs 容器名` |
| 查看容器实时资源 | `docker stats 容器名` |
| 查看容器进程 | `docker top 容器名` |
| 查看容器详细配置 | `docker inspect 容器名` |
| 查看容器内文件系统变化 | `docker diff 容器名` |
| 复制容器内文件到宿主机 | `docker cp 容器名:/app/logs .` |
| 进入已停止的容器 | `docker commit 容器名 debug-image && docker run --rm -it --entrypoint sh debug-image` |
| 查看容器退出码 | `docker inspect 容器名 --format='{{.State.ExitCode}}'` |

---

#### 9.3.1 查看容器日志

`docker logs` 读取 Docker 收集的容器标准输出（stdout）和标准错误（stderr）。能读到哪些历史日志取决于日志驱动或本地日志缓存。应用只写 `/app/logs/app.log` 等文件时，可到对应路径查看，或用 `docker cp` 复制出来。 [Docker 容器日志](https://docs.docker.com/engine/logging/) · [远程日志驱动与本地缓存](https://docs.docker.com/engine/logging/dual-logging/)

沿用后台运行的 `alpine-ops`。它会定期输出 `heartbeat`，可用下面的命令查看。 [§4.2.4 重启正在运行的容器](#424-重启正在运行的容器)

```powershell
docker logs --tail 5 alpine-ops
docker logs --timestamps --tail 5 alpine-ops
docker logs --tail 3 -f alpine-ops
```

| 选项 | 怎么读 |
| :--- | :--- |
| `--tail 5`（`-n 5`） | 取最近 5 行历史日志。默认值 `all` 表示读取全部可用历史。 |
| `--timestamps`（`-t`） | 为每条日志显示时间戳，末尾的 `Z` 表示 UTC。 |
| `-f`（`--follow`） | 输出历史日志后继续跟踪新日志。与 `--tail 3` 组合时，先显示最近 3 行再跟踪。 |

查看带时间戳的输出时，连续两条 `heartbeat` 通常相隔约 10 秒，对应循环中的 `sleep 10`。

跟踪时按 `Ctrl+C` 结束当前日志读取。容器里的 Shell 仍会继续循环，可用 `docker ps --filter "name=alpine-ops"` 确认状态仍为 `Up`。 [`docker logs` 选项](https://docs.docker.com/reference/cli/docker/container/logs/#options) · [Docker CLI 日志读取实现](https://raw.githubusercontent.com/docker/cli/v29.5.2/cli/command/container/logs.go)

---

<a id="210--排障三板斧容器起不来时别慌"></a>

### 9.4 🚑 **排障三板斧**（容器起不来时别慌）

容器启动失败或反复退出时，先从宿主机查看日志和状态。若状态反复显示 `Restarting`，见 [§4.8](#48--restart自动重启策略)。

1. **看日志（第一板斧）**：
   ```bash
   # 用容器状态和近期日志确认启动进度及失败位置。
   docker logs 容器名 --tail 100
   ```
   - 看到 `Exception` 或 `Error` 直接定位代码报错
   - 如果啥都没有，加 `-f` 实时盯着

2. **看退出码（第二板斧）**：
   ```bash
   # 读取容器或镜像的实际状态，和配置中的期望值对照。
   docker inspect 容器名 --format='{{.State.ExitCode}}'
   ```

   | 退出码 | 含义 | 常见来源 |
   | :--- | :--- | :--- |
   | `0` | 主进程未报错地结束 | 一次性任务完成；`docker run -d alpine sh` 读到 EOF 也会立即 `Exited (0)` |
   | `1` | 应用内部报错 | 代码异常、配置写错、端口冲突、启动失败，优先看 `docker logs` |
   | `143` | 常见于进程被 `SIGTERM` 终止（`128 + 15`） | 应用也可能捕获停止信号、清理后自行返回 `0` |
   | `137` | 常见于进程被 `SIGKILL` 终止（`128 + 9`） | 默认的 `docker kill`、`docker stop` 超时或内核因内存不足终止进程 |

   > [!WARNING]
   > - **仅凭 `137` 无法确定发生了 OOM。** `128 + 信号编号` 是常见约定，程序也能主动返回相同的退出码。
   > - 对已退出的容器执行 `docker inspect -f '{{.State.OOMKilled}}' app`。`true` 表示 Docker 记录到了 OOM 事件，需结合内存限制和内核日志判断原因。若为 `false`，可先核对是否有人强制停止容器或停机超时。
   > - `0` 只说明主进程没有抛出错误地结束，不代表服务已按预期工作。停止信号的处理过程见 [§4.2.9](#429-docker-stop-的信号与-pid-1)。

3. **仅在容器运行时进入内部（第三板斧）**：
   ```bash
   # 如果是 Alpine 系统（没有 bash），用 sh
   docker exec -it 容器名 sh
   # 进去后执行 ps aux 看进程，或者 curl localhost:端口 看通不通
   ```
   若连 `sh` 都没有（如 Distroless、`scratch` 基础镜像），改用宿主机侧的 `docker logs`、`docker inspect`、`docker top` 和 `docker cp` 完成排查，不必强行进入容器。

---

<a id="28-️-排障口诀"></a>

### 9.5 ⚠️ 排障口诀

- **`save` 配 `load`**：镜像迁移；**`export` 配 `import`**：文件系统快照（别混用）。
- **`stop` 优雅退出** vs **`kill` 暴力强杀**：前者给进程 SIGTERM，后者直接 SIGKILL。
- **`commit` 救急不救穷**：生产环境请用 `Dockerfile + build` 实现可复现构建。

---

### 9.6 拉取镜像时的认证 EOF

拉取 Docker Hub 镜像时，可能出现以下认证错误。

```text
docker: failed to authorize: failed to fetch oauth token:
Post "https://auth.docker.io/token": EOF
```

1. **定位失败环节。** `EOF` 表示令牌请求的连接或响应提前结束。公开镜像也可能走匿名令牌流程。同一次输出里的 `Pull complete` 只说明对应层已经下载完成。 [Docker Registry 认证流程](https://docs.docker.com/reference/api/registry/auth/)
2. **重试并核对结果。** 用 `docker image ls` 确认镜像可用。若执行的是 `docker run hello-world`，再检查 `Hello from Docker!` 和 `docker ps -a` 中的 `Exited (0)`。 [§4.2.1 一次性容器与退出状态](#421-hello-world一次性容器与退出状态)
3. **持续失败时检查连接。** 核对认证服务可达性、网络路径和 Docker Desktop 的代理设置。重试成功只说明故障已恢复，确定根因还需要日志或网络证据。 [Docker Desktop 代理设置](https://docs.docker.com/desktop/settings-and-maintenance/settings/#proxies)

---

## 10. 镜像优化与安全

Java 应用的分层 Jar 与体积精简实测见 [Spring Boot 9.1 Maven 打包与 Docker 容器化](../../编程语言/JAVA/Spring/Spring%20Boot/Spring%20Boot.md#91-maven-打包与-docker-容器化)。

<a id="36-镜像优化技巧速查"></a>

### 10.1 镜像优化技巧速查

- **选对基础镜像**：优先用 `alpine` 或 `slim` 版本，避免 `latest` 完整版；固定具体版本号，如 `eclipse-temurin:21.0.2_13-jre-alpine`
- **多阶段构建**：`Java/Go`项目必备，编译与运行分离
- **合并 RUN 命令**：减少层数，及时清理缓存和临时文件

  ```dockerfile
  RUN apt-get update && apt-get install -y --no-install-recommends 包名 \
      && rm -rf /var/lib/apt/lists/*
  ```

- **添加 `.dockerignore`**：排除 `.git`、`target`（仅容器内多阶段构建时）、`node_modules` 等无关内容（参考 §5.3）
- **固定依赖版本**：Python 用 `requirements.txt` 锁定版本，Maven 在 `pom.xml` 中明确版本号

---

<a id="37-镜像安全扫描"></a>

### 10.2 镜像安全扫描

构建后检查漏洞：

```bash
# Docker 内置（需登录）
docker scout cves my-spring-app

# 开源工具 Trivy
trivy image my-spring-app
```

**安全加固建议：**

- 使用非 root 用户（已有 ✅）
- 最小化基础镜像（alpine/slim，已有 ✅）
- 固定基础镜像版本，避免 `latest`
- 只暴露必要的端口
- 只复制必要的文件（配合 `.dockerignore`）

---

<a id="5-cicd-流水线示例github-actions"></a>

## 11. CI/CD 流水线示例（GitHub Actions）

CI/CD 的概念、GitHub Actions 基础、测试与发布条件见 [CI/CD 学习笔记](../DevOps/CI-CD.md)；镜像标签、仓库权限和版本追溯见 [镜像仓库与版本管理](镜像仓库与版本管理.md)。本节保留镜像发布模板。

```yaml
# .github/workflows/docker-build.yml
name: Build and Push Docker Image

on:
  push:
    branches: [main]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
      
      - name: Set up JDK 21
        uses: actions/setup-java@v4
        with:
          java-version: '21'
          distribution: 'temurin'
          
      - name: Build with Maven
        run: mvn --batch-mode --no-transfer-progress verify
        
      - name: Login to Docker Hub
        uses: docker/login-action@v3
        with:
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}
          
      - name: Build and Push
        uses: docker/build-push-action@v6
        with:
          context: .
          push: true
          tags: ${{ secrets.DOCKER_USERNAME }}/my-spring-app:${{ github.sha }}
          # ⭐【新增】开启 GitHub Actions 原生缓存（第二次构建秒级完成）
          cache-from: type=gha
          cache-to: type=gha,mode=max
```

---

<a id="6-注意事项落地必看"></a>

## 12. 注意事项（落地必看）

| 注意事项 | 说明 |
| ---------- | ------ |
| **jar 名称固定** | 在 `pom.xml` 中设置 `<finalName>app</finalName>`，避免 `COPY target/*.jar` 多文件报错 |
| **多阶段构建优先** | 编译与运行分离，最终镜像不含 Maven 和源码，更小更安全 |
| **非 root 用户运行** | 务必创建普通用户并`USER`切换，降低安全风险 |
| **健康检查** | 先添加 spring-boot-starter-actuator 并启用 probes，让工具获取健康状态，标记健康状态；普通 Docker/Compose 不会仅因 unhealthy 自动重启 |
| **时区设置** | Alpine 默认 UTC，需手动设置为`Asia/Shanghai`或其他时区 |
| **日志与模型持久化** | 使用 volumes 挂载到宿主机，容器删除数据不丢 |
| **网络互联** | 自定义网络下用**服务名**互访，如 `inference:5000`，不要硬编码 IP |
| **资源限制** | 生产环境通过 `-m` / `--cpus` 或 Compose 的 `deploy.resources` 限制 CPU/内存，防止雪崩 |
| **访问宿主机** | 容器内 `localhost` 指向自身；连接宿主机 MySQL/Redis 用 `host.docker.internal:3306`。Windows/Mac 默认支持；Linux 需在 Compose 服务下加 `extra_hosts: - "host.docker.internal:host-gateway"`。若数据库本身是 Compose 服务，则直接用服务名，如 `mysql:3306`。 |
| **优雅停机** | Spring Boot 可配置 `server.shutdown=graceful`，配合 `SIGTERM` 保证请求处理完毕（已在本笔记 Dockerfile 中用 `exec` 修复 ✅） |
| **镜像安全更新** | 定期执行 `docker build --pull .` 拉取最新基础镜像；使用 `docker scout` 或 `trivy` 扫描漏洞 |
| **Compose 版本字段** | Docker Compose V2 不再需要 `version`，写上可能报警告，可移除 |
| **JVM 容器感知** | Java 8u191+ / 11+ 默认开启 `-XX:+UseContainerSupport`，JVM 自动读取 cgroup 内存限制；早期版本需显式配置，否则按宿主机总内存分配导致 OOM |
| **日志轮转** | 生产必配 `logging` 的 `max-size` 和 `max-file`，防止日志撑满磁盘 |
| **`.dockerignore` 必备** | 创建 `.dockerignore` 排除无关文件；多阶段构建可排除宿主机 target，外部构建再 COPY JAR 时须保留目标产物（已在本笔记 5.3 提供模板 ✅） |
| **`--network` 参数** | `docker run` 时用 `--network app-net` 加入自定义网络；同一自定义网络内容器可用**容器名**互访。`docker network connect/disconnect` 可动态连接/断开已运行容器。Compose 中用 `networks:` 字段，不是 `--network`。 |
| **回环地址** | `127.0.0.1` 和 `::1` 是回环地址，`localhost` 是主机名，`lo` 是回环接口，**只有本机自己能访问**。容器内的 `localhost` 指容器自己，不是宿主机；容器连宿主机 MySQL 要用 `host.docker.internal`，原生 Linux bridge 下宿主机 MySQL 需监听容器可达地址，并按需授权。 |

---

<a id="7-参考与扩展"></a>

## 13. 参考与扩展

- 参考链接：[https://www.runoob.com/docker/docker-tutorial.html](https://www.runoob.com/docker/docker-tutorial.html)
- 网课链接：[https://www.bilibili.com/video/BV1s54y1n7Ev/](https://www.bilibili.com/video/BV1s54y1n7Ev/?spm_id_from=333.1387.favlist.content.click&vd_source=e0c0ad2a316e90d4078b1131e8182407)
