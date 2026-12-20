# 📦 Maven 核心笔记（Java 云原生 AI 方向）

---

## 1. Maven 是什么？

- **项目构建工具**：管理**依赖、编译、测试、打包、部署**
- **核心文件**：`pom.xml`（Project Object Model）

### **特点**

- **约定优于配置**：提供标准化的项目结构和构建生命周期
- **依赖管理**：自动处理项目依赖关系
- **插件体系**：丰富的插件支持各种构建任务
- **多模块支持**：简化大型项目的管理
- **中央仓库**：访问全球共享的库

> [!TIP]
> **核心心法**：依赖交给 Maven 管，打包交给 Maven 做，你只负责写好 Java 业务逻辑和 Dockerfile

---

## 2. 安装与配置

```bash
# 下载解压后配置环境变量
export MAVEN_HOME=/opt/maven
export PATH=$MAVEN_HOME/bin:$PATH

# 验证
mvn -v
```

**配置文件**：`~/.m2/settings.xml`（可配置阿里云镜像加速）

```xml
<!-- 按 XML 层级合并配置，核对根节点、目标属性和实际生效文件。 -->
<settings>
    <mirrors>
        <mirror>
            <id>aliyun</id>
            <mirrorOf>central</mirrorOf>
            <url>https://maven.aliyun.com/repository/public</url>
        </mirror>
    </mirrors>
</settings>
```

### 2.1 `settings.xml` 与依赖下载排查

**先检查用户配置的 XML，再看 Maven 实际访问的仓库。** `mirrorOf` 按仓库 ID 匹配。例如 `central,!spring-milestones` 会将 `central` 的请求交给该镜像。Maven Central 已发布的依赖能否从镜像下载，要以该镜像的实际响应为准。 [Maven 镜像规则](https://maven.apache.org/guides/mini/guide-mirror-settings.html)

在 PowerShell 检查默认用户配置的 XML 语法。若有解析错误，按提示的行列号检查原文件，例如 `<name>` 是否以 `</name>` 闭合。

```powershell
$settingsXml = [System.Xml.XmlDocument]::new()
$settingsXml.Load((Join-Path $env:USERPROFILE '.m2\settings.xml'))
```

在含 `mvnw.cmd` 的工程目录，用空的临时用户配置对照重跑同一构建命令。

```powershell
$tempSettings = New-TemporaryFile
'<settings xmlns="http://maven.apache.org/SETTINGS/1.0.0"/>' |
    Set-Content -LiteralPath $tempSettings.FullName -Encoding UTF8
.\mvnw.cmd -s $tempSettings.FullName -U -DskipTests package
```

`-s` 只替换本次运行的用户配置，安装级配置仍生效。`-U` 会重新检查此前未找到的发行版及更新的快照。若重试成功，优先检查原用户配置中的镜像、代理或启用的 Profile。仍失败时，按日志中的失败仓库 URL、依赖完整坐标和具体错误定位。 [Maven 命令行选项](https://maven.apache.org/ref/3.9.12/maven-embedder/cli.html) · [Maven 配置参考](https://maven.apache.org/settings.html)

**Profile 名称和实际 JDK 分别核对。** `jdk-17` 只是 Profile ID，是否启用要看 `<activation>`、`<activeProfiles>` 或命令行 `-P`。用 `.\mvnw.cmd -v` 查看 Maven 当前运行的 Java 版本。 [Maven Profile 激活](https://maven.apache.org/guides/introduction/introduction-to-profiles.html)

#### IDEA 和终端使用同一份 Maven 配置

在 IDEA 中打开 **设置 → 构建、执行、部署 → 构建工具 → Maven**，勾选 **用户设置文件（User settings file）** 旁的 **重写（Override）**，选用独立的长期配置文件，例如 `~/.m2/settings-central.xml`，再重新加载 Maven 项目。终端构建用 `-s` 指向同一个文件。 [IDEA Maven 设置](https://www.jetbrains.com/help/idea/maven.html) · [重新加载 Maven 项目](https://www.jetbrains.com/help/idea/delegate-build-and-run-actions-to-maven.html)

**选课系统实测。** IDEA 排查时使用含阿里云镜像的用户配置。终端使用临时配置从 Maven Central 下载，并以 `-DskipTests package` 得到 `BUILD SUCCESS`。随后确认 IDEA 端依赖解析已恢复。阿里云镜像是否缺少对应依赖仍待单独验证。

#### IDEA 字节码目标与项目 JDK

选课系统已确认项目 SDK 为 OpenJDK 21.0.7，项目语言级别为 Java 21，模块 SDK 继承项目设置。针对 IDEA 报出的模块目标 `5` 和回退 SDK `17`，下一项是核对 **模块 → 源 → 语言级别**。旧目标的来源以及重建结果待确认。 [IDEA 项目设置与语言级别](https://www.jetbrains.com/help/idea/project-settings-and-structure.html)

1. 在 **文件 → 项目结构 → 项目** 中将语言级别显式设为 21。再到 **模块 → 依赖** 核对模块使用项目 SDK（JDK 21），到 **模块 → 源** 核对语言级别为 21 或继承项目。保存、重新加载 Maven 项目并重建。 [IDEA SDK 设置](https://www.jetbrains.com/help/idea/sdk.html) · [IDEA 模块语言级别](https://www.jetbrains.com/help/idea/configure-modules.html)
2. 若仍报旧目标，用 `.\mvnw.cmd -v` 确认 Maven 运行时的 JDK，用 `.\mvnw.cmd help:effective-pom` 核对实际生效的编译目标。目标缺失时，可在 POM 的 `<properties>` 显式设置 `<maven.compiler.release>21</maven.compiler.release>`。继承 `spring-boot-starter-parent` 的项目可能已有这个属性，以有效 POM 为准。 [Maven 编译目标](https://maven.apache.org/guides/mini/guide-java-target.html) · [Spring Boot 父 POM](https://docs.spring.io/spring-boot/maven-plugin/using.html)
3. 若有效 POM 已是 21，重新导入后 IDEA 仍显示旧目标，到 **设置 → 构建、执行、部署 → 编译器 → Java 编译器** 核对项目目标字节码版本。可显式设为 21，同时检查模块是否有单独覆盖。若错误持续，可查看 `.idea/compiler.xml`（若存在）定位残留配置。 [IDEA Java 编译器设置](https://www.jetbrains.com/help/idea/java-compiler.html)

### 2.2 本地依赖缓存与磁盘占用

Maven 将下载的依赖缓存到本地仓库，默认路径是 `~/.m2/repository`，可在 `settings.xml` 中用 `localRepository` 修改。其他项目可以复用缓存的相同版本。项目自己的编译和打包产物通常在 `target/`。 [Maven 本地仓库配置](https://maven.apache.org/settings.html#simple-values) · [Maven 标准目录布局](https://maven.apache.org/guides/introduction/introduction-to-the-standard-directory-layout.html)

日志中的 `0.5/2.6 MB` 是单个文件的下载进度。用 PowerShell 可以统计默认本地仓库中所有文件的总大小。

```powershell
$repoPath = Join-Path $env:USERPROFILE '.m2\repository'
$bytes = (Get-ChildItem -LiteralPath $repoPath -Recurse -File |
    Measure-Object -Property Length -Sum).Sum
'{0:N2} GiB' -f ($bytes / 1GB)
```

仓库大小随依赖数量和版本积累而变化。日志出现 `Downloaded from central` 表示有文件下载成功，整个构建的结果以最终的 `BUILD SUCCESS` 或 `BUILD FAILURE` 为准。

---

## 3. ==常用 Maven 命令==

| 命令 | 说明 |
| ------ | ------ |
| `mvn clean` | 删除 `target/` 目录 |
| `mvn compile` | 编译 Java 代码 |
| `mvn test` | 执行测试用例 |
| `mvn package` | 打包成 JAR（或 WAR） |
| `mvn install` | 将 JAR 安装到本地仓库 |
| `mvn spring-boot:run` | 直接运行 Spring Boot 应用 |
| `mvn dependency:tree` | 查看依赖树（排冲突神器） |

> 💡 快速跳过测试：`mvn clean package -DskipTests`

---

## 4. **`pom.xml` 核心结构**（Spring Boot 示例）

Starter 替我们省掉了哪些依赖声明见 [Spring Boot 1.2 Starter 机制](../../编程语言/JAVA/Spring/Spring%20Boot/Spring%20Boot.md#12-starter-机制)。

```xml
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 
         http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>

    <!-- 坐标：唯一标识你的项目 -->
    <groupId>com.aiops</groupId>
    <artifactId>java-ai-gateway</artifactId>
    <version>1.0.0</version>
    <packaging>jar</packaging>

    <!-- 父工程：Spring Boot 统一依赖管理 -->
    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>3.1.5</version>
        <relativePath/>
    </parent>

    <properties>
        <java.version>17</java.version>
        <maven.compiler.source>17</maven.compiler.source>
        <maven.compiler.target>17</maven.compiler.target>
    </properties>

    <dependencies>
        <!-- Spring Boot Web -->
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-web</artifactId>
        </dependency>

        <!-- 调用 AI API 所需（例如 OkHttp 或 SpringAI） -->
        <dependency>
            <groupId>com.squareup.okhttp3</groupId>
            <artifactId>okhttp</artifactId>
            <version>4.12.0</version>
        </dependency>

        <!-- 或者使用 SpringAI 官方 starter -->
        <!--
        <dependency>
            <groupId>org.springframework.ai</groupId>
            <artifactId>spring-ai-openai-spring-boot-starter</artifactId>
            <version>0.8.0</version>
        </dependency>
        -->
    </dependencies>

    <build>
        <plugins>
            <!-- Spring Boot 打包插件：生成可执行 fat jar -->
            <plugin>
                <groupId>org.springframework.boot</groupId>
                <artifactId>spring-boot-maven-plugin</artifactId>
            </plugin>
        </plugins>
    </build>
</project>
```

> [!IMPORTANT]
> **结构顺序**：`<properties>` → `<dependencies>` → `<build>` 符合 POM 规范

### 4.1 单 Maven 工程、目录嵌套与多模块

**目录布局看 `pom.xml` 放在哪，模块划分看聚合 POM 声明了哪些子模块。** `src/main/java` 是相对于对应 Maven 工程目录的默认源码路径。 [Maven 标准目录布局](https://maven.apache.org/guides/introduction/introduction-to-the-standard-directory-layout.html) · [Maven 项目聚合](https://maven.apache.org/guides/introduction/introduction-to-the-pom.html#project-aggregation)

| 结构 | 识别方式 |
| --- | --- |
| 仓库根目录下的单 Maven 工程 | 根目录直接放 `pom.xml` 和 `src/`，与 `docs/`、`database/` 并列。 |
| 放在子目录里的单 Maven 工程 | 唯一的工程放在 `backend/`，由 `backend/pom.xml` 构建 `backend/src/`。 |
| Maven 多模块 | 聚合 POM 用 `<modules>` 声明子模块，例如 `student/` 和 `teaching/`，各模块有自己的 `pom.xml`。 |

**学生选课系统采用仓库根目录下的单 Maven 工程。** 学生、课程、排课按 `src/main/java/` 下的业务包划分，作为一个 Spring Boot 应用一起测试和打包。配置 Maven Wrapper 后，在仓库根目录即可执行 `./mvnw package`。

---

## 5. JAR vs WAR（大白话版）

Spring Boot 可执行 Jar 的分层结构与容器化打包见 [Spring Boot 9.1 Maven 打包与 Docker 容器化](../../编程语言/JAVA/Spring/Spring%20Boot/Spring%20Boot.md#91-maven-打包与-docker-容器化)。

> 只需要懂到"叫得出名字、知道怎么用"的程度，完全不需要懂内部结构

### 5.1 本质上就是个"压缩包"

就像 `.zip` 或 `.rar` 一样，把一堆文件压缩成一个文件

- **JAR** = Java 普通压缩包（装的是你写的**代码逻辑**）
- **WAR** = Java 网站专用压缩包（装的是**代码逻辑 + 网页样式**）

---

### 5.2 最关键的区别：归档结构与部署方式

| 类型 | 特点 | 用法 |
| ------ | ------ | ------ |
| **JAR** | Java 类与资源的归档；普通库 JAR 通常不能独立运行 | 配有主类且依赖可用时可用 `java -jar`；Spring Boot 可执行 JAR 通常包含嵌入式服务器及运行依赖 |
| **WAR** | 遵循 Web 应用结构（如 `WEB-INF`），通常部署到 Servlet 容器 | 普通 WAR 部署到 Tomcat 等容器；Spring Boot 正确配置的可执行 WAR 也可用 `java -jar` |

是否能独立运行取决于主类、运行依赖和打包配置，不能只看扩展名。

---

### 5.3 在 Maven 里怎么用？（两步）

**第一步（选类型）**：在 `pom.xml` 里写

```xml
<packaging>jar</packaging>
<!-- 或 -->
<packaging>war</packaging>
```

**第二步（看结果）**：

- Spring Boot **可执行 JAR** → 使用 `java -jar` 启动；普通库 JAR 供其他项目依赖
- 普通 **WAR** → 部署到兼容的 Servlet 容器；Spring Boot 外置容器部署还需配置 `SpringBootServletInitializer` 等

> [!TIP]
> 网站也可以使用 Spring Boot 可执行 JAR。按部署环境是否要求外置 Servlet 容器选择 JAR 或 WAR。

---

## 6. 依赖管理要点（避免踩坑）

### 6.1 scope 理解

| scope | 作用范围 | 典型场景 |
| ------- | --------- | --------- |
| `compile` | **默认**，进入编译、测试及运行类路径；普通 JAR 不会自动内嵌这些依赖 | 大部分依赖；Spring Boot `repackage` 可将运行依赖打入可执行归档 |
| `provided` | 编译测试需要，**打包时排除** | `lombok`、Servlet API（容器已提供） |
| `test` | 仅测试阶段使用 | `junit` |

### 6.2 排除传递依赖（解决冲突）

```xml
<!-- 放到 pom.xml 的对应节点，区分依赖版本管理、实际依赖与构建插件。 -->
<dependency>
    <groupId>org.example</groupId>
    <artifactId>some-lib</artifactId>
    <exclusions>
        <exclusion>
            <groupId>com.conflict</groupId>
            <artifactId>bad-version</artifactId>
        </exclusion>
    </exclusions>
</dependency>
```

---

## 7. 生命周期与插件关系

测试在哪几个阶段被执行、报告在哪见 [软件测试体系 6.1 Maven 生命周期与测试分组](../../软件工程与计算机基础/软件测试/知识笔记/软件测试体系.md#61-maven-生命周期与测试分组)。

| 阶段 | 执行插件目标 | 说明 |
| ------ | ------------- | ------ |
| `clean` | `maven-clean-plugin:clean` | 清理 target |
| `compile` | `maven-compiler-plugin:compile` | 编译源码 |
| `test` | `maven-surefire-plugin:test` | 执行测试 |
| `package` | JAR 项目默认绑定 `maven-jar-plugin:jar`；配置后可再执行 `spring-boot:repackage` | 先生成普通归档，再重打包为 Boot 可执行归档 |
| `install` | `maven-install-plugin:install` | 安装到本地仓库 |
| `deploy` | `maven-deploy-plugin:deploy` | 将构建产物发布到配置的远程 Maven 仓库，不等于启动应用 |

> [!IMPORTANT]
> **调用规则**：`mvn 阶段`会执行同一生命周期中此前的阶段。例如 `mvn package` 包含编译和测试，但不会执行独立 clean 生命周期中的 `clean`。

---

## 8. 针对目前项目的实战 Tips

### 📌 场景1：Docker 镜像中如何使用 Maven？

- **方案A（推荐）**：在本地用 `mvn clean package` 生成 `target/app.jar`，然后 COPY 进 Docker：

```dockerfile
# FROM 选择基础环境，RUN 在构建时执行，CMD 或 ENTRYPOINT 决定容器启动方式。
FROM openjdk:17-jdk-slim
COPY target/app.jar /app.jar
ENTRYPOINT ["java", "-jar", "/app.jar"]
```

- **方案B（多阶段构建）**：构建阶段用 Maven + JDK，运行阶段只复制 JAR 并保留 JRE；最终镜像不会包含构建阶段的 Maven 和源码。

### 📌 场景2：如何用 Maven 管理不同环境配置（dev/prod）？

- 使用 `profiles`：

```xml
<!-- 按 XML 层级合并配置，核对根节点、目标属性和实际生效文件。 -->
<profiles>
    <profile>
        <id>dev</id>
        <properties>
            <env>dev</env>
        </properties>
    </profile>
    <profile>
        <id>prod</id>
        <properties>
            <env>prod</env>
        </properties>
    </profile>
</profiles>
```

构建时选择 Maven profile：`mvn clean package -Pdev`。上例只设置 Maven 属性 `env`，需要资源过滤或插件引用才会影响产物；不会自动激活 Spring profile。

运行时激活 Spring profile：`java -jar target/app.jar --spring.profiles.active=dev`（将路径换为实际可执行 JAR）。

### 📌 场景3：为什么 Spring Boot 打包后 JAR 很大？

- Spring Boot 插件会将所有依赖（包括 Tomcat）打成一个 **fat jar**。容器化部署时很合适，不需要外置 Tomcat

---

## 9. 常见错误及解决

| 错误信息 | 原因 | 解决方案 |
| --------- | ------ | --------- |
| `Could not find artifact` | 依赖下载失败 | 检查 mirror 配置，或手动下载到本地仓库 |
| `Unsupported class file major version 61` | 工具或字节码解析库不支持 Java 17 字节码；旧 JVM 运行新字节码通常报 `UnsupportedClassVersionError` | 用 `mvn -v` 检查构建 JDK，核对运行 JDK并升级相关插件/解析库；降低目标字节码前确认依赖和框架允许 |
| `Main class not found` | 未指定启动类 | 在 `<properties>` 增加 `<start-class>` 或正常放置 `@SpringBootApplication` |
| `Package XXX does not exist` | 依赖未引入或 scope 错误 | 运行 `mvn dependency:tree` 检查 |

---

## 10. **核心记忆口诀**

> [!TIP]
> **坐标**定项目，**父工程**管版本，**依赖**看 scope，**打包**靠插件，**排错**用 tree，**跳过**加 `-DskipTests`

---

参考链接：[https://www.runoob.com/maven/maven-tutorial.html](https://www.runoob.com/maven/maven-tutorial.html)
