---
markmap:
  initialExpandLevel: 2
---

# Spring Boot 后端开发核心知识框架

> **版本说明**：基于 v3.0 全面优化，基于 Spring Boot 3.3.x + Java 21，最后更新 2026-07
> 补全了全章节面试问答闭环，修正了 RestTemplate/WebClient 技术描述，新增分布式定时、配置加密、优雅停机、Security 6 新写法等生产必备知识。Mermaid 时序图替代 ASCII，避坑指南增加"发现办法"列

---

## 一、Spring Boot 核心机制

### 1.1 自动配置原理（Auto-Configuration）

#### 1.1.1 本章核心定位

Spring Boot 的"灵魂机制"，位于框架启动层。上游依赖 Spring Framework 的 `@Import` 与条件化装配，下游支撑所有 Starter 的零配置开箱即用

#### 1.1.2 核心原理

- **通俗版：** Spring Boot 启动时扫描 `classpath` 下所有 `jar` 包中的 `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports` 文件，读取自动配置类。每个配置类带条件注解（如 `@ConditionalOnClass`），满足条件就注册 `Bean`，不满足就跳过

- **底层版：**
  1. 入口：`@SpringBootApplication` → `@EnableAutoConfiguration` → `@Import(AutoConfigurationImportSelector.class)`
  2. `AutoConfigurationImportSelector` 在 `getAutoConfigurationEntry()` 中调用 `getCandidateConfigurations()`，通过 `ImportCandidates.load(AutoConfiguration.class, classLoader)` 读取 `AutoConfiguration.imports`；`SpringFactoriesLoader` 用于加载自动配置过滤器、监听器等扩展
  3. `ConditionEvaluator` 对每个配置类执行条件评估
  4. 通过评估的配置类注册为 `BeanDefinition`，由 `BeanFactory` 实例化
  5. 自动配置 `Bean` 通常带 `@ConditionalOnMissingBean`，用户自定义 `Bean` 优先级更高

条件装配的判定顺序与 `@Import` 链路的逐层推导见 [Spring Core 四.3 自动配置原理](../Spring%20Core/Spring%20Core(IOC+AOP).md#3--spring-boot-自动配置原理)。

#### 1.1.3 核心知识点清单

| 考点 | 内容 |
| ------ | ------ |
| 自动配置加载文件 | 3.x: `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports`；2.x: `META-INF/spring.factories` |
| 核心类 | `AutoConfigurationImportSelector`、`ImportCandidates`、`ConditionEvaluator` |
| 条件注解族 | `@ConditionalOnClass`、`@ConditionalOnMissingBean`、`@ConditionalOnProperty`、`@ConditionalOnWebApplication` |
| 排除自动配置 | `@SpringBootApplication(exclude = {...})` 或 `spring.autoconfigure.exclude` |
| 查看匹配详情 | 启动加 `--debug` 或 `debug=true`，看 `Positive matches` / `Negative matches` |

#### 1.1.4 面试高频问答

**Q：Spring Boot 自动配置原理是什么？**

- 答：通过 `@EnableAutoConfiguration` 导入 `AutoConfigurationImportSelector`，读取 `AutoConfiguration.imports` 获取所有自动配置类。`ConditionEvaluator` 进行条件评估，满足条件的注册为 `BeanDefinition` 并实例化

**Q：如何查看哪些自动配置生效了？**

- 答：启动时加 `--debug` 参数，或在 `application.yml` 中设置 `debug: true`，控制台会输出 `Positive matches`（生效）和 `Negative matches`（未生效）的完整列表

---

### 1.2 Starter 机制

#### 1.2.1 本章核心定位

`Spring Boot` 生态的"插件化标准"，是自动配置的工程化封装。企业级开发中，自定义 `Starter` 是封装公共组件的标准方式

#### 1.2.2 核心原理

`Starter` 是一个普通 `Maven` 模块，通过`pom.xml`引入所需依赖，并在`META-INF/spring/`下注册自动配置类。当用户引入 `Starter` 依赖后，`Spring Boot` 自动扫描并加载其中的自动配置

#### 1.2.3 典型代码模板

```java
// 配置属性类
@Data
@ConfigurationProperties(prefix = "myapp.aiservice")
public class AiServiceProperties {
    private String apiKey;
    private String baseUrl = "https://api.openai.com";
    private Integer timeout = 30;
    private Integer maxRetries = 3;
}

// 自动配置类
@AutoConfiguration
@EnableConfigurationProperties(AiServiceProperties.class)
@ConditionalOnProperty(prefix = "myapp.aiservice", name = "api-key")
public class AiServiceAutoConfiguration {
    @Bean
    @ConditionalOnMissingBean
    public AiClient aiClient(AiServiceProperties properties) {
        return new AiClient(properties.getApiKey(), properties.getBaseUrl(), 
                          properties.getTimeout(), properties.getMaxRetries());
    }
}
```

**`META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports`：**

```text
com.myapp.aiservice.AiServiceAutoConfiguration
```

#### 1.2.4 面试高频问答

**Q：如何自定义一个 Starter？Spring Boot 如何识别你的自动配置类？**

- 答：① 创建 Maven 模块，引入 `spring-boot-autoconfigure` 依赖；② 编写 `xxxProperties` 配置属性类 + `xxxAutoConfiguration` 自动配置类；③ 在 `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports` 中注册自动配置类全限定名；④ 用户引入 Starter 后，Spring Boot 通过 `SpringFactoriesLoader` 读取该文件并加载配置

**Q：自定义 Starter 时，为什么要加 `@ConditionalOnMissingBean`？**

- 答：防止与用户自定义的同名 Bean 冲突，保证用户自定义 Bean 优先级更高，体现"约定大于配置，配置大于默认"的原则

---

### 1.3 启动生命周期与初始化

#### 1.3.1 本章核心定位

应用启动完成后执行初始化逻辑的"标准钩子"，解决 `Bean` 创建完但应用未就绪"的时序问题

#### 1.3.2 核心原理

Spring Boot 应用启动完成后，会查找容器中所有 `CommandLineRunner` 和 `ApplicationRunner` 接口的实现类，按 `@Order` 排序后依次执行

| 方式 | 执行时机 | 适用场景 |
| ------ | ---------- | ---------- |
| `@PostConstruct` | 当前 Bean 创建完 | Bean 内部初始化（如配置校验） |
| `CommandLineRunner` | **整个应用启动完** | 需要数据库连接等全局初始化（预热缓存、加载字典） |
| `ApplicationRunner` | 整个应用启动完 | 同 `CommandLineRunner`，但参数为 `ApplicationArguments` |

#### 1.3.3 典型代码模板

```java
@Component
@Order(1)  // 数字越小越先执行
public class CacheWarmupRunner implements CommandLineRunner {
    @Override
    public void run(String... args) {
        log.info("应用启动完成，执行缓存预热...");
        // 加载热点数据到 Redis、初始化布隆过滤器等
    }
}

@Component
@Order(2)
public class DictLoaderRunner implements ApplicationRunner {
    @Override
    public void run(ApplicationArguments args) {
        // args.containsOption("debug") 可解析命令行参数
        log.info("加载系统字典...");
    }
}
```

#### 1.3.4 面试高频问答

**Q：`@PostConstruct` 和 `CommandLineRunner` 有什么区别？**

- 答：`@PostConstruct` 在当前 `Bean` 初始化完成后立即执行，此时应用可能尚未完全启动（如数据库连接池未就绪）；`CommandLineRunner` 在整个 `Spring Boot` 应用启动完成后执行，适合需要依赖其他组件就绪的全局初始化任务

---

## 二、外部化配置体系

### 2.1 YAML/Properties 配置与加载优先级

配置文件绑定到对象的规则与优先级判定见 [Spring Core 四、配置文件与条件装配](../Spring%20Core/Spring%20Core(IOC+AOP).md#四配置文件与条件装配)。

#### 2.1.1 核心原理

Spring Boot 从 17 个位置加载配置，按优先级高到低覆盖。`application.yml`用**缩进**表示层级，多环境通过`spring.profiles.active`切换

**配置源优先级（高→低）：** 命令行参数 > JNDI > System 属性 > 环境变量 > `application-{profile}.yml` > `application.yml` > `@PropertySource`

#### 2.1.2 典型代码模板

```yaml
# application.yml（主配置）
spring:
  profiles:
    active: @spring.profiles.active@  # Maven占位符，需在pom.xml中配置resources过滤
  profiles:
    group:
      dev: dev,common   # 2.4+ 支持分组配置
      prod: prod,common
```

- **YAML 语法要点**：
  - 缩进只能用空格（禁用 `Tab`），冒号后必须加空格
  - 列表用 `- 元素` 表示
  - 多文档用 `---` 分隔不同 `Profile`（2.4+ 用 `spring.config.activate.on-profile`）

#### 2.1.3 多环境文件结构（推荐）

```text
resources/
├── application.yml           # 主配置（含 group 定义）
├── application-common.yml    # 通用配置
├── application-dev.yml       # 开发环境专属
└── application-prod.yml      # 生产环境专属
```

**加载顺序：** 激活 `dev` 时，`application.yml` → `application-dev.yml` → `application-common.yml`（后者覆盖前者）

#### 2.1.4 **Maven 多环境与资源过滤完整配置**

为了让 `application.yml` 中的 `@spring.profiles.active@` 占位符在打包时被正确替换，需在 `pom.xml` 中同时完成三件事：

① 定义默认环境属性
② 开启资源过滤
③ 声明多环境 Profile

**可直接复制到项目 `pom.xml` 的核心配置模板（含详细注释）：**

```xml
<!-- ========================================================== -->
<!-- 第一步：属性定义（<properties>）                            -->
<!-- 位置：<parent> 之后，<dependencies> 之前                    -->
<!-- 作用：定义全局变量，供 Maven 生命周期及占位符引用           -->
<!-- ========================================================== -->
<properties>
    <!-- JDK 版本（Spring Boot 3.x 强制 Java 17+，推荐 21 LTS） -->
    <java.version>21</java.version>
    
    <!-- ★★★ 核心配置：默认激活的环境 ★★★                       -->
    <!-- 占位符格式：@...@ 是 Maven 资源过滤专用语法             -->
    <!-- 默认值设为 dev：不加 -P 参数打包时，自动使用 dev 环境   -->
    <spring.profiles.active>dev</spring.profiles.active>
</properties>

<!-- ========================================================== -->
<!-- 第二步：构建配置（<build>）                                 -->
<!-- 位置：<dependencies> 之后，<profiles> 之前                  -->
<!-- ========================================================== -->
<build>
    <!-- ★★★ 资源过滤配置（<resources>） ★★★                    -->
    <!-- 作用：决定哪些文件在打包时进行占位符（@xxx@）替换       -->
    <resources>
        <!-- 资源块 1：开启过滤的资源（仅针对 yml 配置文件）     -->
        <resource>
            <!-- 资源目录（标准 Maven 结构）                      -->
            <directory>src/main/resources</directory>
            
            <!-- filtering=true：开启变量替换，将 @xxx@ 替换为    -->
            <!-- pom.xml 中 <properties> 或命令行传入的值          -->
            <filtering>true</filtering>
            
            <!-- includes：只处理 Spring Boot 的核心配置文件      -->
            <includes>
                <include>application.yml</include>
                <include>application-*.yml</include>
            </includes>
        </resource>
        
        <!-- 资源块 2：不开启过滤的资源（其他所有文件）          -->
        <resource>
            <directory>src/main/resources</directory>
            
            <!-- filtering=false：直接原样拷贝到 target/classes，-->
            <!-- 不对任何占位符做替换。对静态资源（图片、字体、Mapper XML 等）必须设为 false，否则会导致文件损坏 -->
            <filtering>false</filtering>
            
            <!-- excludes：排除刚才已经过滤过的 yml 文件，避免重复处理或被错误覆盖                             -->
            <excludes>
                <exclude>application.yml</exclude>
                <exclude>application-*.yml</exclude>
            </excludes>
        </resource>
    </resources>

    <!-- 插件配置（保留您关心的 spring-boot-maven-plugin）       -->
    <plugins>
        <plugin>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-maven-plugin</artifactId>
            <!--          配置说明：排除 lombok                  -->
            <!-- 作用：防止 lombok 在运行时因代理/类加载问题影响   -->
            <configuration>
                <excludes>
                    <exclude>
                        <groupId>org.projectlombok</groupId>
                        <artifactId>lombok</artifactId>
                    </exclude>
                </excludes>
            </configuration>
        </plugin>
    </plugins>
</build>

<!-- ========================================================== -->
<!-- 第三步：多环境 Profile 定义（<profiles>）                   -->
<!-- 位置：<build> 之后，</project> 结束标签之前                 -->
<!-- 作用：根据激活条件（如 -P 参数）动态覆盖 properties 的值    -->
<!-- ========================================================== -->
<profiles>
    <!-- Profile 1：开发环境（dev） -->
    <profile>
        <id>dev</id>
        <properties>
            <!-- 覆盖 <properties> 中的默认值，强制设为 dev -->
            <spring.profiles.active>dev</spring.profiles.active>
        </properties>
        <!-- activation.activeByDefault=true：如果不加 -P 参数， -->
        <!-- 默认激活此 Profile，方便本地开发直接打包              -->
        <activation>
            <activeByDefault>true</activeByDefault>
        </activation>
    </profile>

    <!-- Profile 2：测试环境（test） -->
    <profile>
        <id>test</id>
        <properties>
            <spring.profiles.active>test</spring.profiles.active>
        </properties>
        <!-- 无 activation，必须显式激活：mvn package -P test -->
    </profile>

    <!-- Profile 3：生产环境（prod） -->
    <profile>
        <id>prod</id>
        <properties>
            <spring.profiles.active>prod</spring.profiles.active>
        </properties>
        <!-- 必须显式激活：mvn package -P prod -->
    </profile>
</profiles>
```

**使用方式速查表：**

| 场景 | 命令 | 说明 |
| ------ | ------ | ------ |
| 默认打包（开发环境） | `mvn clean package` | 自动激活 dev |
| 打包测试环境 | `mvn clean package -P test` | 替换为 test |
| 打包生产环境 | `mvn clean package -P prod` | 替换为 prod |
| **运行时覆盖（最佳实践）** | `java -jar app.jar --spring.profiles.active=prod` | 无需重新打包，一份 `jar` 通吃所有环境 |

⚠️ **必读避坑提醒（与文档附录 B 联动）**

1. **IDE 直接运行 `main` 方法时**：Maven 资源过滤**不会生效**，`@spring.profiles.active@` 原样保留，不会被替换。  
   - **本地调试解决方案**：在 IDEA `VM options` 中添加 `-Dspring.profiles.active=dev`，或直接在 `application.yml` 中写死 `active: dev`
2. **生产部署建议**：虽然 Maven 过滤能打出不同环境的包，但更推荐**只打一个通用 jar**，启动时通过 `--spring.profiles.active=prod` 或环境变量 `SPRING_PROFILES_ACTIVE=prod` 切换。这样做符合 **12-Factor App** 原则（配置与代码严格分离），且能避免因环境不同而产生不同构建产物带来的发布风险
3. **`@Value` 陷阱**：不支持松散绑定（如 `api-key` 需写 `@Value("${app.ai.api-key}")）；`配置缺失且无默认值会启动报错，建议加默认值（如 `@Value("${test.hello:默认}")`）

---

### 2.2 配置绑定（@ConfigurationProperties）

#### 2.2.1 核心原理

`ConfigurationPropertiesBindingPostProcessor` 拦截带 `@ConfigurationProperties` 的类，调用 `Binder` 递归绑定属性，支持松散绑定和 `JSR-303` 校验

#### 2.2.2 典型代码模板

- **方式一：Setter 绑定（传统，可变）**

```java
@Data
@Validated
@ConfigurationProperties(prefix = "app.ai")
public class AiProperties {
    @NotBlank(message = "API Key不能为空")
    private String apiKey;
    @Pattern(regexp = "^https?://.*", message = "必须以http/https开头")
    private String baseUrl = "https://api.openai.com";
    @Min(1) @Max(60)
    private Integer timeout = 30;
}
```

- **方式二：构造函数绑定（推荐，不可变，线程安全）**

```java
@Validated
@ConstructorBinding
@ConfigurationProperties(prefix = "app.ai")
public class AiProperties {
    @NotBlank
    private final String apiKey;
    @Pattern(regexp = "^https?://.*")
    private final String baseUrl;
    @Min(1) @Max(60)
    private final Integer timeout;
    
    public AiProperties(String apiKey, String baseUrl, Integer timeout) {
        this.apiKey = apiKey;
        this.baseUrl = baseUrl == null ? "https://api.openai.com" : baseUrl;
        this.timeout = timeout == null ? 30 : timeout;
    }
    // Getter only，无 Setter
}
```

- **激活构造函数绑定：**

```java
@Configuration
@EnableConfigurationProperties(AiProperties.class)  // 必须显式注册
public class AiConfig { }
```

#### 2.2.3 面试高频问答

**Q：`@ConfigurationProperties` 和 `@Value` 的区别？什么时候必须用构造器绑定？**
> 答：`@Value` 适合单个属性注入，不支持松散绑定和校验；`@ConfigurationProperties` 适合批量绑定复杂对象，支持松散绑定和 JSR-303 校验。构造器绑定适用于：① 需要不可变配置（`final` 字段）；② 多线程安全要求高的场景；③ 构造时进行完整性校验。

---

### 2.3 配置属性元数据（★ v4.0 新增）

#### 2.3.1 本章核心定位

让自定义 Starter 在 IDE（如 IntelliJ IDEA）中提供自动提示和配置补全，提升开发体验。

#### 2.3.2 典型代码模板

在 `src/main/resources/META-INF/spring-configuration-metadata.json` 中定义：

```json
{
  "groups": [
    {
      "name": "myapp.aiservice",
      "type": "com.myapp.aiservice.AiServiceProperties",
      "sourceType": "com.myapp.aiservice.AiServiceProperties"
    }
  ],
  "properties": [
    {
      "name": "myapp.aiservice.api-key",
      "type": "java.lang.String",
      "description": "AI 服务 API Key",
      "sourceType": "com.myapp.aiservice.AiServiceProperties"
    },
    {
      "name": "myapp.aiservice.timeout",
      "type": "java.lang.Integer",
      "description": "请求超时时间（秒）",
      "defaultValue": 30
    }
  ],
  "hints": []
}
```

> [!TIP]
> **工程建议**：使用 `spring-boot-configuration-processor` 注解处理器，编译时自动生成该文件，无需手写

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-configuration-processor</artifactId>
    <optional>true</optional>
</dependency>
```

---

### 2.4 配置文件加密（Jasypt）（★ v4.0 新增）

密钥不进仓库、只通过环境注入的做法见 [CI/CD 五、变量、Secrets 与输出传递](../../../../云原生/DevOps/CI-CD.md#五变量secrets-与输出传递)。

#### 2.4.1 本章核心定位

生产环境敏感信息（数据库密码、API Key）不应明文存储，Jasypt 提供透明加密方案

#### 典型代码模板

```xml
<dependency>
    <groupId>com.github.ulisesbocchio</groupId>
    <artifactId>jasypt-spring-boot-starter</artifactId>
    <version>3.0.5</version>
</dependency>
```

```yaml
jasypt:
  encryptor:
    password: ${JASYPT_PASSWORD}  # 通过环境变量传入，绝不写死在配置中

spring:
  datasource:
    password: ENC(加密后的密文)
```

```java
// 加密工具
@Autowired private StringEncryptor encryptor;

public String encrypt(String plain) {
    return encryptor.encrypt(plain);  // 生成 ENC(...) 格式密文
}
```

> **安全原则**：加密密钥必须通过环境变量或 K8s Secret 注入，绝不可与密文一同存储在代码仓库中。

---

## 三、==常用注解速查体系==

### 3.1 **请求映射与参数获取**

| 注解 | 作用 | 示例 |
| ------ | ------ | ------ |
| `@GetMapping` | 处理 GET | `@GetMapping("/users")` |
| `@PostMapping` | 处理 POST | `@PostMapping("/users")` |
| `@PutMapping` | 全量更新 | `@PutMapping("/users/{id}")` |
| `@PatchMapping` | 局部更新 | `@PatchMapping("/users/{id}")` |
| `@DeleteMapping` | 删除 | `@DeleteMapping("/users/{id}")` |
| `@RequestParam` | URL `?` 参数 | `@RequestParam(defaultValue = "1") int page` |
| `@PathVariable` | 路径 `/` 参数 | `@PathVariable Long id` |
| `@RequestBody` | 请求体 JSON | `@RequestBody @Valid UserDTO dto` |
| `@RequestHeader` | 请求头 | `@RequestHeader("Authorization") String token` |
| `@AuthenticationPrincipal` | 认证上下文中的当前登录身份 | `@AuthenticationPrincipal LoginIdentity identity` |

### 3.2 **Bean 注入与生命周期**

三种注入方式的取舍、循环依赖的化解见 [Spring Core 三.1 依赖注入三种方式](../Spring%20Core/Spring%20Core(IOC+AOP).md#1-依赖注入三种方式)。

| 注解 | 说明 | 推荐使用场景 |
| ------ | ------ | ------------- |
| `@Autowired` | 按**类型**注入（Spring 专属） | 配合 `@Qualifier` 使用 |
| `@Resource` | 按**名称**注入（JDK 标准） | 推荐，降低与 Spring 耦合 |
| `@Qualifier` | 配合 `@Autowired` 指定 Bean 名称 | 多实现类区分 |
| `@Primary` | 标注优先注入的实现类 | 多实现类默认注入 |

> [!WARNING] **构造器依赖的 Bean 不存在时，应用启动即失败**
> 报错形如 `Parameter 0 of constructor in ...AccountService required a bean of type 'java.time.Clock' that could not be found`。这不是业务代码问题，而是"谁负责注册这个对象"没有落实：`Clock` 要靠自己的 `@Bean` 提供，Mapper 接口则靠 `@Mapper`/`@MapperScan` 交给 MyBatis 生成代理。排查顺序：先确认类型确实在容器里（`@Bean` 方法是否被扫描到、启动类或 `@Configuration` 类是否在扫描路径内），再确认依赖它的类本身有没有被扫描到。

启动类上的 `@SpringBootApplication` 既是配置入口（读取其中的 `@Bean` 方法），也是扫描起点（从所在包向下发现 `@Service` 等组件），所以把少量 `@Bean` 直接写在启动类里最省事；配置变多再拆到独立的 `@Configuration` 类，效果相同。

### 3.3 **分层架构注解**

| 注解 | 作用 | 与 `@Component` 区别 |
| ------ | ------ | --------------------- |
| `@Service` | 业务层 | 语义化，无功能差异 |
| `@Repository` | 数据层 | 自动转换持久化异常为 `DataAccessException` |
| `@Controller` | 控制层（返回视图名） | 配合视图解析器使用 |
| `@RestController` | 控制层（返回数据） | `@Controller + @ResponseBody` |
| `@Component` | 通用组件 | 无特殊语义 |

### 3.4 **核心功能注解**

`@Transactional` 的代理机制、失效清单与编程式写法见 [Spring Core 六、声明式事务](../Spring%20Core/Spring%20Core(IOC+AOP).md#六声明式事务)。

| 注解 | 作用 |
| ------ | ------ |
| `@Configuration` | 声明配置类（含 `@Component`） |
| `@Bean` | 在配置类中手动注册 Bean |
| `@Value` | 读取配置文件单个值 |
| `@Valid` | 开启参数校验（JSR-303） |
| `@Transactional` | 声明式事务 |
| `@Async` | 异步执行 |
| `@Scheduled` | 定时任务 |
| `@Cacheable` | 方法结果缓存 |
| `@CacheEvict` | 清除缓存 |

<details><summary>补充</summary>

- 无论你选逻辑删除还是物理删除，只要用了 `@Cacheable` 却没配合 `@CacheEvict`，就一定会产生“脏数据”问题
  - **只要方法上写了 `@Cacheable`，所有涉及增、删、改的操作，都必须配套 `@CacheEvict` 或 `@CachePut`** 
  - **删除操作永远用 `@CacheEvict`（驱逐），绝不用 `@CachePut`（更新），因为删除后缓存里不应再有该 Key**
</details>

#### 3.4.1 用 Clock 管理时间（可测试的时间源）

业务代码里直接写 `LocalDateTime.now()` 会让时间不可控：测试无法固定当前时刻，不同时区部署也容易写乱。

```java
// 启动类或配置类里注册一次
@Bean
public Clock applicationClock() {
    return Clock.systemUTC();
}
```

```java
// 业务方法里注入，按统一时区取值
private final Clock clock;

LocalDateTime changedAt = LocalDateTime.ofInstant(clock.instant(), ZoneOffset.UTC);
```

- 注入 `Clock` 后，测试可用 `Clock.fixed(Instant.parse("2026-03-01T00:00:00Z"), ZoneOffset.UTC)` 固定时间，断言流水时间不必再容差。
- **不要把 `Clock.systemUTC()` 直接写在 Service 里**：那样运行时能取到时间，但测试走到这一行仍然用真实时钟，无法验证"时间恰好是某个值"。差别不在能否取时间，而在时钟由谁创建。
- `Clock.systemUTC()` 让取到的时间基准统一为 UTC，本地展示时再转时区，避免服务器时区变化影响落库值。
- **同一业务动作共用一个时间戳变量**：一次操作需要同时写主记录和审计流水表时，只从 `clock` 取一次 `LocalDateTime now` 传入多条写入，避免多次调用产生毫秒级偏差，导致主记录时间与审计日志时间对不上。
- 配合 `@RequiredArgsConstructor`，`private final Clock clock;` 会自动加入构造器，不需要手写注入。
- `java.time` 常用类型与 `Clock.fixed` 复现截止时刻的用法见 [JDK 新特性 13.4 使用 Clock 复现截止时刻](../../Java基础语法/补充理解/JDK新特性.md#134-使用-clock-复现截止时刻)。

### 3.5 条件注解速查表（★ v4.0 新增）
| 注解 | 条件 | 典型使用场景 |
| ------ | ------ | ------------- |
| `@ConditionalOnClass` | classpath 存在指定类 | 有 MySQL 驱动才配置数据源 |
| `@ConditionalOnMissingBean` | 容器中不存在该 Bean | 用户自定义优先 |
| `@ConditionalOnProperty` | 配置项满足指定值 | `myapp.feature.enabled=true` |
| `@ConditionalOnWebApplication` | 是 Web 应用 | 区分 Web 和非 Web 配置 |
| `@ConditionalOnExpression` | SpEL 表达式成立 | 复杂组合条件 |
| `@ConditionalOnBean` | 容器中存在指定 Bean | 依赖其他 Starter 的 Bean |

### 3.6 @Controller vs @RestController

| 注解 | 返回 `String` 时 | 适用场景 |
| ------ | ------------------ | ---------- |
| `@Controller` | 解析为**页面名**（如 `index.html`） | 服务端渲染（Thymeleaf） |
| `@RestController` | 直接作为**文本/JSON**返回 | REST API / 前后端分离 |

> **工程建议**：纯 API 项目全部使用 `@RestController`，避免混淆。

---

## 四、数据访问层

### 4.1 MyBatis-Plus 快速集成与标准化 CRUD

#### 核心原理
`BaseMapper` 通过 Java 动态代理生成代理对象，根据泛型 `Entity` 解析表名、主键、字段映射，方法名映射到 `AbstractMethod` 子类生成 SQL。

通用方法的条件构造、分页与逻辑删除的逐项用法见 [MyBatis-Plus 7. 常用 CRUD 方法](../../MyBatis/知识笔记/MyBatis基础篇/MyBatis-Plus.md#7-常用-crud-方法)。

#### 典型代码模板

```java
// 配置类
@Configuration
public class MyBatisPlusConfig {
    @Bean
    public MybatisPlusInterceptor mybatisPlusInterceptor() {
        MybatisPlusInterceptor interceptor = new MybatisPlusInterceptor();
        interceptor.addInnerInterceptor(new PaginationInnerInterceptor(DbType.MYSQL));
        interceptor.addInnerInterceptor(new OptimisticLockerInnerInterceptor());
        return interceptor;
    }
}

// 实体类
@Data
@TableName("sys_user")
public class User {
    @TableId(type = IdType.ASSIGN_ID)
    private Long id;
    private String username;
    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createTime;
    @TableLogic
    private Integer deleted;
    @Version
    private Integer version;
}
```

---

### 4.2 Spring Data JPA 极简入门

#### 本章核心定位
"定义接口，自动生成 SQL" 的快速数据访问方案，适合简单 CRUD 场景，与 MyBatis-Plus 形成互补。

#### 4.2.1 典型代码模板

```java
// 1. 实体
@Entity
@Table(name = "sys_user")
public class User {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(nullable = false, length = 50)
    private String username;
}

// 2. 仓库（零实现，方法名即查询）
public interface UserRepository extends JpaRepository<User, Long> {
    Optional<User> findByUsername(String username);
    List<User> findByUsernameContainingAndStatus(String username, Integer status);
}

// 3. 使用
@Service
@RequiredArgsConstructor
public class UserService {
    private final UserRepository userRepository;

    @Transactional
    public User create(User user) {
        return userRepository.save(user);
    }
}
```

<details><summary>@Column</summary>

在 Java 持久化（JPA/Hibernate）中，`@Column` 注解用于将**实体类（Entity）中的字段**映射到**数据库表中的列**。它允许你精细控制列名、数据类型、长度、约束以及 DDL 生成策略

以下是 `@Column` 的完整使用指南，涵盖核心属性、代码示例及常见陷阱

**最常用核心属性**:

| 属性 | 类型 | 说明 |
| :--- | :--- | :--- |
| **`name`** | String | 指定数据库表的列名（默认与字段名相同，如 `userName` -> `user_name` 取决于命名策略）。 |
| **`nullable`** | boolean | 是否允许为 `null`（默认 `true`）。生成 DDL 时会添加 `NOT NULL` 约束。 |
| **`length`** | int | 列长度（默认 255）。仅对 `String` 类型有效，生成 `VARCHAR(length)`。 |
| **`unique`** | boolean | 是否为唯一约束（默认 `false`）。常用于业务唯一键（如手机号、邮箱）。 |
| **`columnDefinition`** | String | **优先级最高**，直接写 SQL 片段定义列。会覆盖 `length`、`nullable` 等属性。 |
| **`insertable`** | boolean | 是否允许该列出现在 INSERT 语句中（默认 `true`）。常用于自动生成的时间戳字段。 |
| **`updatable`** | boolean | 是否允许该列出现在 UPDATE 语句中（默认 `true`）。常用于“创建时间”字段。 |
| **`precision`** | int | 数字总位数（默认 0）。用于 `BigDecimal` 或数值类型。 |
| **`scale`** | int | 小数位数（默认 0）。用于 `BigDecimal`。 |

**`@Column` vs `@Basic`**:

| 注解 | 作用范围 | 主要用途 |
| :--- | :--- | :--- |
| **`@Column`** | **DDL（数据库结构）** | 控制列名、类型、长度、约束、是否可插入/更新。 |
| **`@Basic`** | **JPA 运行时行为** | 控制字段是否懒加载（`fetch = LAZY`）以及是否可为空（仅影响 ORM 运行时，不影响 DDL）。 |

通常 `@Column` 与 `@Basic` 可共存，但大多数场景下**仅使用 `@Column`** 即可满足需求
</details>

> [!TIP]
> **JPA 懒加载陷阱**：`LazyInitializationException` 是因为 Session 已关闭。推荐方案：① 使用 `JOIN FETCH` 或 `EntityGraph` 在查询时加载关联数据；② 避免 `OpenEntityManagerInView`（会导致长事务和连接泄露）。

```java
@Query("SELECT u FROM User u LEFT JOIN FETCH u.department WHERE u.id = :id")
Optional<User> findByIdWithDepartment(@Param("id") Long id);
```

> [!TIP]
> **选型建议**：复杂 SQL、多表关联用 MyBatis-Plus；简单单表 CRUD、快速原型用 JPA。Repository 查询单个可能为空的结果时，`Optional` 的链式转换与 `orElseThrow` / `orElseGet` 区别见 [JDK 新特性 7. Optional](../../Java基础语法/补充理解/JDK新特性.md#7-optional可能为空的结果--jdk-8)。

#### 4.2.2 事务传播行为（@Transactional 必知）

| 传播行为 | 说明 | 适用场景 |
|----------|------|----------|
| `REQUIRED`（默认） | 当前有事务则加入，无则新建 | 常规业务方法 |
| `REQUIRES_NEW` | 始终新建事务，挂起当前事务 | 独立日志记录、不因主事务回滚而回滚 |
| `NESTED` | 当前有事务则嵌套（保存点），无则新建 | 局部回滚不影响外层 |
| `SUPPORTS` | 当前有则加入，无则以非事务执行 | 只读查询 |
| `NOT_SUPPORTED` | 以非事务执行，挂起当前事务 | 不需要事务的辅助操作 |
| `MANDATORY` | 必须已有事务，否则抛异常 | 强制事务上下文 |
| `NEVER` | 必须非事务执行，否则抛异常 | 禁止事务的场景 |

`REQUIRES_NEW` 挂起外层事务、`NESTED` 依赖保存点，这两者在真实连接上的提交与回滚表现见 [MyBatis 事务补充理解 五、事务结束——提交还是回滚](../../MyBatis/知识笔记/MyBatis基础篇/补充理解/事务补充理解.md#五第四阶段事务结束提交还是回滚)。

**隔离级别速查：**

| 隔离级别 | 脏读 | 不可重复读 | 幻读 |
|----------|:----:|:----------:|:----:|
| `READ_UNCOMMITTED` | ✅ | ✅ | ✅ |
| `READ_COMMITTED`（多数 DB 默认） | ❌ | ✅ | ✅ |
| `REPEATABLE_READ`（MySQL 默认） | ❌ | ❌ | ✅ |
| `SERIALIZABLE` | ❌ | ❌ | ❌ |

**代码示例：**

```java
@Transactional(propagation = Propagation.REQUIRES_NEW, 
               isolation = Isolation.READ_COMMITTED,
               timeout = 3,           // 超时 3 秒自动回滚
               rollbackFor = Exception.class)
public void doCriticalBusiness() {
    // 独立事务，外层回滚不影响此操作
}
```

> ⚠️ **坑**：同类中 A 方法调用 B 方法（B 带 `@Transactional`），事务不生效。必须通过代理调用（注入自身或拆分到不同 Service）。
>
> 这里的「不生效」仅指 B 的注解被忽略、不新建事务。若 A 本身已在事务中，B 的读写仍属于同一笔事务，不算失败；只有外层本来没有事务时才是真正的无事务执行。判定规则见 [Spring Core 六.2 事务失效清单](../Spring%20Core/Spring%20Core(IOC+AOP).md#2-事务失效清单面试必问)。

---

## 五、分层架构规范

### 5.1 Controller / Service / DAO / 工具类分层封装

#### 5.1.1 核心知识点清单

| 层级 | 职责 | 禁止行为 |
|------|------|----------|
| Controller | 接收 HTTP 请求、参数校验、调用 Service、封装统一返回结果 | 禁止写业务逻辑、禁止直接调用 Mapper |
| Service | 业务逻辑编排、事务管理、DTO 与 Entity 转换 | 禁止处理 HTTP 相关对象、禁止返回 VO |
| Mapper/DAO | 数据访问、SQL 执行 | 禁止写业务逻辑 |
| DTO | 层间数据传输 | 禁止包含持久化相关注解 |
| VO | 返回给前端的视图对象 | 禁止包含敏感字段 |

#### 5.1.2 请求 DTO 与持久化实体分离

普通 CRUD 可用同一个 `Account` 实体完成新增、查询和更新。请求 DTO 按各场景允许提交的字段与校验规则设计。

| 对比项 | 请求 DTO `CreateAccountRequest` | 持久化实体 `Account` |
| --- | --- | --- |
| 职责 | 定义调用方可提交的字段 | 表示待持久化的数据 |
| 主键 `id` | 省略 | 由数据库生成 |
| 账号状态 | 字符串 `"ACTIVE"`，可省略 | 数字状态码 `1` |

- **字段映射。** Service 只映射允许写入的字段，校验并转换账号状态，省略时按业务规则补默认值。
- **状态双向映射。** API 使用含义明确的字符串，数据库存固定数字码。请求入库时把字符串转为数字码，组装响应时把数字码转回接口约定的字符串。两个方向共用枚举中显式定义的映射，数据库编码保持独立于常量的声明顺序。
- **新增与部分更新。** `CreateAccountRequest` 要求账号编号必填。部分更新可用路径里的 `{id}` 定位账号，`UpdateAccountRequest` 只声明可修改的字段。若编号不可改，更新 DTO 省略 `code`。
- 用不可变数据载体定义请求/响应 DTO 见 [JDK 新特性 1. record（记录类）](../../Java基础语法/补充理解/JDK新特性.md#1-record记录类--jdk-16)；枚举类的核心规则见 [Java 补充理解 二.3 枚举](../../Java基础语法/补充理解/补充理解.md#3-枚举enum)。

> **未知 JSON 字段。** Spring Boot 3 默认忽略。启用 `spring.jackson.deserialization.fail-on-unknown-properties` 可拒绝额外字段。[Jackson 配置](https://docs.spring.io/spring-boot/3.4/how-to/spring-mvc.html#howto.spring-mvc.customize-jackson-objectmapper)

#### 5.1.3 响应对象与敏感字段

持久化实体直接作为响应返回时，所有被 getter 暴露的字段都会经 Jackson 序列化进入 JSON；`@Data` 生成的 `toString()` 也会把全部字段写入日志。含密码哈希、令牌等凭证的实体（如账号）需要同时处理这两条泄露路径。

`@Data` 是 `@Getter`、`@Setter`、`@ToString`、`@EqualsAndHashCode`、`@RequiredArgsConstructor` 五个注解的组合 [@Data 文档](https://projectlombok.org/features/Data)，其中 `@ToString` 是日志泄露的来源：

```java
@Data
public class AppUser {
    private Long id;
    private String username;
    private String passwordHash;
}
// System.out.println(appUser) 输出：
// AppUser(id=10, username=demo, passwordHash=$2a$10$...)
```

| 泄露路径 | 触发方式 | 有效处理 |
| --- | --- | --- |
| 日志 | `@Data` 生成的 `toString()` | 敏感字段加 `@ToString.Exclude`，或实体改为按需生成 `@Getter`、`@Setter` |
| JSON 响应 | Jackson 按 getter 序列化 | 返回专用响应对象，或敏感字段加 `@JsonIgnore` |

- **`@ToString.Exclude` 只影响 `toString()`**，不阻止 Jackson 序列化，不能单独作为防护。
- **账号这类凭证实体优先用 `@Getter` + `@Setter`**，不生成 `toString()`，避免调试输出带出凭证。
- **登录等接口返回专用响应对象**，只声明需要返回的字段，从结构上排除密码哈希。

#### 5.1.4 面试高频问答

**Q：为什么要分层？如果项目很小，可以不分层吗？**
> 答：分层的核心目的是**职责隔离和可测试性**。Controller 只关心 HTTP 协议转换，Service 只关心业务规则，Mapper 只关心数据持久化。即使项目很小，也建议至少保留 Controller + Service + Mapper 三层，否则业务逻辑散落在 Controller 中会导致：① 单元测试困难（需要启动 Web 容器）；② 代码复用率低；③ 后期扩展时重构成本极高。

**Q：状态变更为什么写成一对同名重载方法？**
> 状态变更可以提供两个入口。字符串版本校验输入并转换为枚举，再委托给接收枚举的版本执行状态转换和写入。在默认代理模式下，同类内部调用不会再次经过事务代理。若外层方法已经开启事务，内部写入通常沿用该事务。见 [Spring Core 事务失效清单](../Spring%20Core/Spring%20Core(IOC+AOP).md#2-事务失效清单面试必问)。

**Q：如何设计状态变更接口？**
> 如果每次状态变更都要产生一条流水，可以把它建模为子资源，例如 `POST /accounts/{id}/status-changes`。目标状态由请求提供，操作人从认证上下文取得。接口可约定参数无效返回 `400`，账号不存在返回 `404`，状态转换冲突返回 `409`。

---

### 5.2 MapStruct 类型安全映射

#### 核心原理
编译期 APT 扫描 `@Mapper` 注解，根据方法签名和字段名匹配规则生成 `MapperImpl` 实现类，纯 Java 方法调用。

#### 典型代码模板

```java
@Mapper(componentModel = "spring")
public interface UserMapper {
    UserMapper INSTANCE = Mappers.getMapper(UserMapper.class);
    
    @Mapping(target = "password", ignore = true)
    @Mapping(target = "createTime", source = "createTime", dateFormat = "yyyy-MM-dd HH:mm:ss")
    UserVO entityToVo(User entity);
    
    @Mapping(target = "id", ignore = true)
    @Mapping(target = "createTime", ignore = true)
    User dtoToEntity(UserAddDTO dto);
    
    List<UserVO> entityListToVoList(List<User> entities);
}
```

#### 面试高频问答

**Q：MapStruct 和 `BeanUtils.copyProperties` 的底层差异？性能差距有多大？**
> 答：MapStruct 在**编译期**通过 APT 生成 `MapperImpl` 实现类，本质是纯 Java 方法调用（`getter/setter` 直接赋值），零反射开销；`BeanUtils.copyProperties` 在**运行时**通过反射获取字段并赋值，每次调用都有反射性能损耗。实测 MapStruct 性能约为 BeanUtils 的 **5-10 倍**，且 MapStruct 在编译期就能发现字段名不匹配、类型不兼容等问题，避免运行时隐蔽 Bug。

---

### 5.3 全局异常处理与参数校验

#### 5.3.1 核心原理

`@RestControllerAdvice` + `@ExceptionHandler` 全局拦截异常，配合 `spring-boot-starter-validation` 实现请求参数自动校验。

异常向上抛到哪一层被接住、多个处理器的匹配顺序与优先级见 [Spring MVC 8. 全局异常处理](../Spring%20MVC/Spring%20MVC.md#8-全局异常处理)。

- **重复键与 HTTP `409`。** 并发写入的唯一性由数据库唯一约束保证，两次请求可能同时通过写入前的查重。MyBatis-Spring 可将重复键错误翻译为 `DuplicateKeyException`，它涵盖主键和唯一键冲突。请求与已有数据冲突时可返回 `409 Conflict`。确认冲突对应的约束后，再返回具体字段的重复提示。[MyBatis-Spring 异常翻译](https://mybatis.org/spring/apidocs/org/mybatis/spring/MyBatisExceptionTranslator.html) · [Spring DuplicateKeyException](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/dao/DuplicateKeyException.html) · [RFC 9110 §15.5.10](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.10)
- **更新零行与 HTTP `404`。** 普通 `UPDATE` 在 MySQL Connector/J 中默认返回匹配行数。设置 `useAffectedRows=true` 后返回实际变更行数，重复写入相同值也可能返回 `0`。更新接口需要返回资源时，可在同一事务内按主键回读。查不到资源时返回 `404`，查到时可用 `200` 返回当前资源。[Connector/J 连接属性](https://dev.mysql.com/doc/connector-j/en/connector-j-connp-props-connection.html) · [MySQL `ROW_COUNT()`](https://dev.mysql.com/doc/refman/8.4/en/information-functions.html#function_row-count)

> [!important] 为什么设计 `ErrorCode`，而不是直接返回 `HttpStatus`
>
> - **HTTP 状态码只表示大类，业务原因需要稳定的机器码。** 同一个 `409` 可能分别代表权限不足、时间冲突、重复报名、报名未开放，前端与自动化测试只能按 `code` 分支处理；如果靠中文文案判断，文案一改前端就崩。
> - **错误码收口在一个枚举里。** 状态码、错误码名、默认提示集中定义，避免同类错误有人抛 `400`、有人抛 `409`。
> - **Service 与 Web 协议解耦。** Service 只抛业务事实（`BusinessException` 携带 `ErrorCode`），响应 JSON 的组装、`timestamp`、错误日志统交由 `GlobalExceptionHandler` 处理。
>
> 一句话：**状态码给网关与监控看，`code` 才是给前端和测试用的接口契约。**

#### 5.3.2 典型代码模板

```java
@RestControllerAdvice
public class GlobalExceptionHandler {

    // 参数校验失败（@NotBlank 等触发）
    @ExceptionHandler(MethodArgumentNotValidException.class)
    public Result<Void> handleValid(MethodArgumentNotValidException e) {
        String msg = e.getFieldErrors().stream()
            .map(error -> error.getField() + ":" + error.getDefaultMessage())
            .collect(Collectors.joining(", "));
        return Result.error(msg);
    }

    // 业务异常
    @ExceptionHandler(BusinessException.class)
    public Result<Void> handleBusiness(BusinessException e) {
        return Result.error(e.getMessage());
    }

    // 兜底
    @ExceptionHandler(Exception.class)
    public Result<Void> handleException(Exception e) {
        log.error("系统异常", e);
        return Result.error("系统繁忙");
    }
}
```

**参数校验示例：**

```java
@Data
public class UserDTO {
    @NotBlank(message = "用户名不能为空")
    @Size(min = 2, max = 20, message = "长度 2-20")
    private String username;

    @Email(message = "邮箱格式错误")
    private String email;
}

// Controller 中使用
@PostMapping
public Result<User> create(@RequestBody @Valid UserDTO dto) {
    // 校验失败自动抛异常，被 GlobalExceptionHandler 捕获
}
```

#### 5.3.3 **@Valid 与 @Validated 深度辨析**

`@Valid` 由 Bean Validation 规范定义，Spring Boot 3 使用 `jakarta.validation.Valid`。`@Validated` 由 Spring 提供，可为校验入口指定分组。

| 对比维度 | `@Valid`（JSR-303 标准） | `@Validated`（Spring 专属） |
| ---------- | -------------------------- | ----------------------------- |
| **所属规范** | Jakarta Bean Validation 标准 | Spring 框架扩展注解 |
| **核心功能** | 触发校验 | 触发校验 + 分组校验（groups） |
| **指定校验组** | 注解本身没有分组参数。级联校验沿用入口传入的组，可用 `@ConvertGroup` 转换。 | 使用 `value` 指定组，例如 `@Validated(CreateGroup.class)` |
| **支持嵌套校验** | ✅ 支持（对象内部包含对象时，用 `@Valid` 标记嵌套属性） | ❌ 不直接支持嵌套，需在嵌套属性上额外加 `@Valid` |
| **可标注位置** | 方法、字段、构造器、参数、类型使用位置等 | 类、方法、方法参数；类级标注用于启用代理式方法校验，不会自动校验 `@PostConstruct` / `@PreDestroy` 生命周期回调 |
| **触发异常类型** | 由校验入口决定，MVC 请求体校验通常抛 `MethodArgumentNotValidException` | 同样由入口决定：MVC 请求体校验通常抛 `MethodArgumentNotValidException`，AOP 方法校验默认抛 `ConstraintViolationException`；Spring MVC 6.1+ 内置方法校验抛 `HandlerMethodValidationException` |

**典型用法一：Controller 层请求体校验（最常用，推荐 `@Valid`）**

```java
// 使用 @Valid 校验 RequestBody（JSR-303 标准写法）
@PostMapping("/users")
public Result<User> create(@RequestBody @Valid UserCreateDTO dto) {
    // 校验失败自动抛出 MethodArgumentNotValidException
    // 由 GlobalExceptionHandler 统一处理
}
```

**典型用法二：Controller 层简单参数校验（如 `@RequestParam` / `@PathVariable`）**

若使用 AOP 方法校验，对 `@RequestParam` / `@PathVariable` 的约束可通过 Controller 类上的 `@Validated` 启用。Spring MVC 6.1+ 也支持内置方法校验；使用该方式时应移除类级 `@Validated`，由 MVC 直接处理方法参数约束：

```java
@Validated          // 本示例选择 AOP 方法校验；使用 MVC 6.1+ 内置方法校验时移除此注解
@RestController
public class UserController {

    @GetMapping("/users/{id}")
    public Result<User> getById(
        @PathVariable @Min(1) Long id,                      // 校验路径参数必须 >= 1
        @RequestParam @NotBlank @Size(max = 10) String type // 校验查询参数非空、长度 <= 10
    ) {
        // 校验失败抛出 ConstraintViolationException
    }
}
```

**典型用法三：Service 层方法参数校验（避免手动 if-else）**:

> [!TIP]
> ✅ **工程建议**：将校验前置到 Controller 层，Service 层默认信任 Controller 传过来的合法数据。但若 Service 层也可能被其他 Service 调用，则可在 Service 层加二次校验保证健壮性

```java
@Service
@Validated          // ★ 必须加在类上
public class UserService {

    // 校验方法参数（DTO 内部字段用 @Valid 触发嵌套校验）
    public void updateUser(@Valid @NotNull UserUpdateDTO dto) {
        // 校验失败抛出 ConstraintViolationException
    }

    // 校验普通参数
    public User getById(@NotNull @Min(1) Long id) {
        // ...
    }
}
```

**典型用法四：在 Controller 中选择校验组**

同一个 DTO 在“新增”和“更新”时有不同校验规则（例如新增时 ID 必须为空，更新时 ID 必须不为空），用分组校验解决：

```java
// 1. 定义标记接口
interface CreateGroup {}
interface UpdateGroup {}

// 2. DTO 中按组标记校验规则
@Data
public class UserDTO {
    @Null(groups = CreateGroup.class, message = "新增时 ID 必须为空")
    @NotNull(groups = UpdateGroup.class, message = "更新时 ID 不能为空")
    private Long id;

    @NotBlank(groups = {CreateGroup.class, UpdateGroup.class})
    @Size(min = 2, max = 20, groups = {CreateGroup.class, UpdateGroup.class})
    private String username;
}

// 3. Controller 中使用 @Validated 指定组
@PostMapping("/users")
public Result create(@RequestBody @Validated(CreateGroup.class) UserDTO dto) {
    // 只会校验 CreateGroup 分组下的规则（id 必须为 null）
}

@PutMapping("/users")
public Result update(@RequestBody @Validated(UpdateGroup.class) UserDTO dto) {
    // 只会校验 UpdateGroup 分组下的规则（id 必须不为 null）
}
```

**全局异常处理增强（适配 `@Validated` 的异常类型）**

```java
@RestControllerAdvice
public class GlobalExceptionHandler {

    // 原有的 @Valid（@RequestBody）校验失败
    @ExceptionHandler(MethodArgumentNotValidException.class)
    public Result<Void> handleValid(MethodArgumentNotValidException e) {
        String msg = e.getFieldErrors().stream()
            .map(error -> error.getField() + ":" + error.getDefaultMessage())
            .collect(Collectors.joining(", "));
        return Result.error(msg);
    }

    // ★ 新增：处理 @Validated（方法参数校验）失败
    @ExceptionHandler(ConstraintViolationException.class)
    public Result<Void> handleConstraintViolation(ConstraintViolationException e) {
        String msg = e.getConstraintViolations().stream()
            .map(violation -> violation.getPropertyPath() + ":" + violation.getMessage())
            .collect(Collectors.joining(", "));
        return Result.error("参数校验失败：" + msg);
    }

    // 兜底...
}
```

**避坑速查**:

| 坑 | 现象 | 解决 |
| ---- | ------ | ------ |
| 仅在方法上加 `@Validated` 未触发 AOP 方法校验 | 方法参数上的 `@NotNull`/`@Size` 未触发校验 | AOP 模式需在类上标注 `@Validated` 并经过代理；MVC 6.1+ 内置方法校验无需类级 `@Validated` |
| 嵌套对象为 null 时不校验 | 只有 `@Valid`，但嵌套对象本身为空 | `@Valid` 会跳过 null；要求对象非空需同时加 `@NotNull`：`@Valid @NotNull private Address address;` |
| 分组校验传了多个组 | `@Validated({CreateGroup.class, UpdateGroup.class})` | 合法，需满足所有被选组中的约束；默认不保证组间执行顺序，需要顺序时使用 `@GroupSequence` |

组标记需要用接口。显式选择 `CreateGroup` 或 `UpdateGroup` 时，仅属于 `Default` 组的约束不会被执行，因此示例中的用户名长度约束也声明了这两个组。[Jakarta Bean Validation 规范](https://jakarta.ee/specifications/bean-validation/3.0/jakarta-bean-validation-spec-3.0.html#constraintdeclarationvalidationprocess-groupsequence) · [Spring MVC 校验文档](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-validation.html)

#### 5.3.4 常用校验注解速查

| 注解 | 适用类型 | 说明 |
| ------ | ---------- | ------ |
| `@NotNull` | 任意类型 | 值不能为 `null` |
| `@Null` | 任意类型 | 值必须为 `null` |
| `@NotBlank` | `CharSequence` | 非 `null` 且至少有一个非空白字符。校验保留原字符串，去除首尾空白需另行处理 |
| `@NotEmpty` | `CharSequence`、`Collection`、`Map`、数组 | 非 `null` 且大小 > 0 |
| `@Size(min, max)` | `CharSequence`、`Collection`、`Map`、数组 | 长度或大小在指定闭区间内。`null` 通过校验 |
| `@Min(value)` | `BigDecimal`、`BigInteger`、`byte`、`short`、`int`、`long` 及包装类 | ≥ 指定值 |
| `@Max(value)` | 同上 | ≤ 指定值 |
| `@DecimalMin(value)` | 同上（支持高精度） | ≥ 指定值（字符串形式，适合金额） |
| `@DecimalMax(value)` | 同上（支持高精度） | ≤ 指定值 |
| `@Digits(integer, fraction)` | 同上 | 限制整数位数和小数位数 |
| `@AssertTrue` | `Boolean`、`boolean` | 必须为 `true` |
| `@AssertFalse` | `Boolean`、`boolean` | 必须为 `false` |
| `@Email` | `String` | 符合邮箱格式 |
| `@Pattern(regexp)` | `CharSequence` | 整个值匹配正则表达式。`null` 通过校验 |
| `@Past` | 日期类型（`Date`、`LocalDate` 等） | 必须为过去时间 |
| `@Future` | 日期类型 | 必须为未来时间 |

**使用示例：**

```java
@Data
public class UserDTO {
    @NotBlank(message = "用户名不能为空")      // 字符串必填
    @Size(min = 3, max = 20)                  // 长度 3-20
    private String username;

    @NotNull(message = "年龄不能为空")
    @Min(1) @Max(120)
    private Integer age;

    @Email
    @NotBlank
    private String email;

    @DecimalMin("0.00") @DecimalMax("999999.99")
    private BigDecimal salary;

    @Digits(integer = 3, fraction = 2)        // 如 100.50
    private BigDecimal score;

    @Pattern(regexp = "^1[3-9]\\d{9}$")
    private String phone;
}
```

##### 5.3.4.1 用 `@Pattern` 校验定长编号

定长编号需要保留前导零，适合用 `String` 接收。Spring Boot 3 项目可引入 `spring-boot-starter-validation`，从 `jakarta.validation.constraints` 导入以下约束。

```java
@NotBlank(message = "编号不能为空")
@Pattern(regexp = "[0-9]{8}", message = "编号必须为 8 位数字")
private String code;
```

`[0-9]` 匹配一个 ASCII 数字，`{8}` 要求前面的字符类恰好重复 8 次。Hibernate Validator 对整个值执行 [`matches()`](https://github.com/hibernate/hibernate-validator/blob/main/engine/src/main/java/org/hibernate/validator/internal/constraintvalidators/bv/PatternValidator.java)，这里可以省略首尾锚点 `^` 和 `$`。

| 传入值 | `@NotBlank` | `@Pattern` | 判断依据 |
| --- | --- | --- | --- |
| `null` | 失败 | 通过 | 正则约束允许空引用 |
| `""` 或纯空格 | 失败 | 失败 | 缺少非空白字符，也不符合八位数字格式 |
| `"00123456"` | 通过 | 通过 | 前导零保留，仍为八位 |
| `"1234567"`、`"123456789"` | 通过 | 失败 | 长度不符 |
| `"1234567a"`、`"12345678 "` | 通过 | 失败 | 含字母或额外空格 |

若编号是可选筛选条件，启用 Spring MVC 6.1+ 内置方法校验后，可在 Controller 方法参数上直接声明格式约束。

```java
@RequestParam(name = "code", required = false)
@Pattern(regexp = "[0-9]{8}") String code
```

> [!TIP]
> **省略参数与传入空串的结果不同。** 默认绑定下，省略参数得到 `null`，传入 `?code=` 得到空串，后者校验失败。若配置了空串转 `null`，则按转换后的值校验。

单独写 `@Validated @RequestParam String code` 没有声明格式约束。`message` 指定约束违反时的提示，客户端能否看到该提示取决于异常处理器如何组装响应。[Jakarta Bean Validation 3.0 规范](https://jakarta.ee/specifications/bean-validation/3.0/jakarta-bean-validation-spec-3.0.html) · [Spring MVC 参数校验](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-validation.html)

##### 5.3.4.2 新增请求的字段校验与业务校验

以创建账号为例，先验证请求本身，再处理字段之间的关系和依赖数据库的业务规则。

| 校验层次 | 示例规则 | 如何验证 |
| --- | --- | --- |
| 单个字段 | 编号符合 §5.3.4.1 的格式，名称非空白且不超过 100 个字符 | 用 MockMvc 分别提交缺失、空白、超长和合法输入 |
| 字段组合 | 若同时指定生效和失效时间，失效时间必须晚于生效时间 | 让两个字段单独合法，再覆盖相等、逆序和正序 |
| 业务状态 | 指定的所属组织必须存在且可用 | 执行真实 Service 逻辑，分别验证组织存在、缺失和停用 |

Controller 用 `@Valid @RequestBody CreateAccountRequest request` 触发 DTO 校验。跨字段规则可以用类级约束或 Service 校验。若测试替换了整个 Service，就无法证明其中的业务判断正确。[Spring MockMvc 文档](https://docs.spring.io/spring-framework/reference/testing/mockmvc.html)

> [!TIP]
> **明确长度校验与规范化的先后顺序。** 若只在 Service 调用 `trim()`，DTO 的 `@Size` 会先计入首尾空格。如果接口按去除首尾空格后的长度校验，应在校验前完成规范化。

字段校验失败通常返回 `400`。业务异常可由统一异常处理器映射，也可使用 [`ResponseStatusException`](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/web/servlet/mvc/annotation/ResponseStatusExceptionResolver.html)。Spring Boot 3 默认错误响应是否包含消息由 [`server.error.include-message`](https://docs.spring.io/spring-boot/3.5/appendix/application-properties/#application-properties.server.server.error.include-message) 控制，默认值为 `never`。

##### 5.3.4.3 查询 DTO 的可选条件与分页默认值

设计请求 DTO 时，先确定**每个参数省略时意味着什么**。当新增和查询对同一字段的必填规则或默认值有不同要求时，分别定义 DTO，可以让两套规则独立变化。

| 参数 | 新增时省略 | 查询时省略 |
| --- | --- | --- |
| 名称 `name` | 若为必填字段，拒绝请求 | 不按名称筛选 |
| 启用状态 `enabled` | 可按业务规则设置初始状态 | 同时查询启用和停用的记录 |
| 页码 `page`、每页条数 `size` | 无需提供 | 使用接口约定的分页默认值 |

GET 接口可用 `@Valid @ModelAttribute ListQuery query` 接收查询参数。示例用 Lombok 生成访问方法。Spring MVC 创建对象后按名称绑定参数，再执行校验。[模型属性绑定与校验](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-methods/modelattrib-method-args.html)

```java
@Getter @Setter
public class ListQuery {
    @Size(max = 100) private String name;
    private Boolean enabled;
    @NotNull @Min(1) private Integer page = 1;
    @NotNull @Min(1) @Max(100) private Integer size = 20;
}
```

- **可选文本**。省略 `name` 时保留 `null`。`@Size(max = 100)` 允许 `null` 和空串。若约定空白输入表示不筛选，查询前应将空白字符串统一转为 `null`。
- **分页参数**。省略时保留字段初始值，`?page=3&size=50` 则覆盖为第 3 页、每页 50 条。`@Min` 和 `@Max` 包含边界，也允许 `null`。若显式传空经绑定得到 `null`，由 `@NotNull` 拒绝。

> [!WARNING]
> **可选布尔条件需要区分三种状态。** `Boolean` 的 `null` 表示不筛选，`true` 表示只查启用项，`false` 表示只查停用项。若使用基本类型 `boolean`，省略参数时默认得到 `false`，会意外漏掉启用项。
>
> MyBatis 动态 SQL 应用 `<if test="enabled != null">` 判断是否追加条件。若只判断 `enabled` 是否为真，用户显式传入的 `false` 就会被忽略。

**超过分页上限如何处理？** 本例选择严格校验，`size=500` 违反 `@Max(100)`，按 [Spring MVC 默认异常映射](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/web/servlet/mvc/support/DefaultHandlerExceptionResolver.html) 返回 `400`，便于调用方发现错误。若接口约定自动截到 100，需在范围校验前完成调整，响应中也应返回实际采用的页容量。

偏移量计算与筛选条件复用见 [MyBatis §55.1 手动分页](../../MyBatis/知识笔记/MyBatis基础篇/MyBatis基础篇.md#551-手动分页)。

---

### 5.4 Spring AOP 切面编程

代理方式的选择、切点表达式与自调用失效的完整推导见 [Spring Core 五、AOP（面向切面编程）](../Spring%20Core/Spring%20Core(IOC+AOP).md#五aop面向切面编程)。

#### 5.4.1 核心概念速查

| 术语 | 说明 |
|------|------|
| `@Aspect` | 标注切面类 |
| `@Before` | 方法执行前增强 |
| `@After` | 方法执行后增强（无论是否异常） |
| `@AfterReturning` | 方法正常返回后增强 |
| `@AfterThrowing` | 方法抛异常后增强 |
| `@Around` | 环绕增强（最强大，可控制是否执行目标方法） |
| `@Pointcut` | 定义切点表达式，复用匹配规则 |

#### 5.4.2 典型代码（统一日志 + 接口耗时）

```java
@Slf4j
@Aspect
@Component
public class LogAspect {

    // 切点：匹配 com.example.service 下所有类所有方法
    @Pointcut("execution(* com.example.service..*.*(..))")
    public void servicePointcut() {}

    // 环绕增强：记录耗时
    @Around("servicePointcut()")
    public Object around(ProceedingJoinPoint joinPoint) throws Throwable {
        long start = System.currentTimeMillis();
        String method = joinPoint.getSignature().toShortString();
        try {
            Object result = joinPoint.proceed();  // 执行目标方法
            log.info("{} 执行成功，耗时 {}ms", method, System.currentTimeMillis() - start);
            return result;
        } catch (Throwable e) {
            log.error("{} 执行异常，耗时 {}ms", method, System.currentTimeMillis() - start, e);
            throw e;
        }
    }

    // 自定义注解 + AOP（推荐，灵活精准）
    @Target(ElementType.METHOD)
    @Retention(RetentionPolicy.RUNTIME)
    public @interface Monitor {}

    @Around("@annotation(monitor)")
    public Object aroundMonitor(ProceedingJoinPoint pjp, Monitor monitor) throws Throwable {
        // 只对打了 @Monitor 的方法生效
        return pjp.proceed();
    }
}
```

**切点表达式常用写法：**

| 表达式 | 说明 |
|--------|------|
| `execution(* com.example.service.*.*(..))` | service 包下所有类所有方法 |
| `execution(* com.example.service..*.*(..))` | service 包及其子包 |
| `@annotation(com.example.Monitor)` | 所有带 `@Monitor` 的方法 |
| `within(com.example..*)` | 包级拦截 |

---

## 六、Web 层进阶：拦截器与跨域

### 6.1 拦截器（HandlerInterceptor）

#### 6.1.1 本章核心定位

请求进入 Controller 前的"安检门"，用于鉴权、日志、限流等横切逻辑。

拦截器在请求链路中的位置、与 `HandlerExecutionChain` 的配合方式见 [Spring MVC 7. 拦截器](../Spring%20MVC/Spring%20MVC.md#7-拦截器)。

#### 6.1.2 典型代码模板

```java
@Component
public class AuthInterceptor implements HandlerInterceptor {
    @Override
    public boolean preHandle(HttpServletRequest req, HttpServletResponse res, Object handler) {
        String token = req.getHeader("Authorization");
        if (token == null || !token.startsWith("Bearer ")) {
            res.setStatus(401);
            return false;  // 拦截
        }
        // 解析 token，放入 ThreadLocal
        return true;  // 放行
    }
}

@Configuration
public class WebConfig implements WebMvcConfigurer {
    @Autowired private AuthInterceptor interceptor;

    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(interceptor)
            .addPathPatterns("/api/**")
            .excludePathPatterns("/api/auth/**", "/api/public/**");
    }
}
```

#### 6.1.3 面试高频问答

**Q：拦截器和过滤器的执行顺序？如何让一个请求不被拦截器拦截？**
> 答：执行顺序：**Filter（Servlet 层）→ Interceptor（Spring MVC 层）→ Controller**。Filter 在请求进入 DispatcherServlet 前执行，Interceptor 在 HandlerMapping 之后、Controller 之前执行。让请求不被拦截：① 在 `addInterceptors` 中用 `excludePathPatterns` 排除路径；② 在 `preHandle` 中根据条件动态 `return false`；③ 使用 `@Order` 控制多个拦截器的优先级。

#### 6.1.4 Filter vs Interceptor vs AOP 对比

| 对比项 | `Filter`（Servlet 规范） | `Interceptor`（Spring MVC） | `AOP`（Spring） |
|--------|--------------------------|-----------------------------|-----------------|
| 层级 | Servlet 容器层 | Spring MVC 层（HandlerMapping 后） | Spring Bean 层（方法级） |
| 执行时机 | **请求进入 DispatcherServlet 前** | Controller **之前/之后** | 方法执行前后（可精确到任意 Bean） |
| 能否获取 Spring Bean | ❌ 需要额外配置 | ✅ | ✅ |
| 适用场景 | 字符编码、XSS 过滤、日志 | 鉴权、日志、跨域 | 事务、缓存、监控、重试 |

**执行顺序图（请求路径）：**

```
Client Request 
    → Filter（doFilter） 
        → DispatcherServlet 
            → Interceptor（preHandle） 
                → AOP（@Around 前置） 
                    → Controller 执行 
                → AOP（@Around 后置） 
            → Interceptor（postHandle / afterCompletion） 
        → 返回响应 
    → Filter（返回后）
```

> **工程建议**：鉴权用 `Interceptor`（可精准匹配路径），日志用 `Filter` 或 `Interceptor`，性能监控/重试用 `AOP`（可精确到方法）。

---

### 6.2 全局跨域（CORS）

#### 典型代码模板

```java
@Configuration
public class CorsConfig {
    @Bean
    public CorsFilter corsFilter() {
        CorsConfiguration config = new CorsConfiguration();
        config.addAllowedOriginPattern("*");  // 生产环境写具体域名
        config.addAllowedHeader("*");
        config.addAllowedMethod("*");
        config.setAllowCredentials(true);

        UrlBasedCorsConfigurationSource source = new UrlBasedCorsConfigurationSource();
        source.registerCorsConfiguration("/**", config);
        return new CorsFilter(source);
    }
}
```

> **安全提醒**：生产环境 `allowedOrigins` 必须指定具体域名，禁止 `*` + `allowCredentials=true` 同时使用。

---

## 七、外部服务调用：HTTP 客户端封装

### 7.1 RestClient / WebClient 封装 AI 接口

#### 核心原理
`WebClient` 基于 Reactor Netty，非阻塞 I/O，适合高并发。`RestClient`（Spring Boot 3.2+）是同步客户端，替代已标记为弃用的 `RestTemplate`。不依赖 Spring 框架时的 JDK 标准库调用方式见 [JDK 新特性 14. HttpClient](../../Java基础语法/补充理解/JDK新特性.md#14-httpclient--jdk-11)。

#### 典型代码模板

```java
// WebClient 配置（企业级）
@Configuration
public class WebClientConfig {
    @Bean
    public WebClient aiWebClient(AiProperties aiProperties) {
        HttpClient httpClient = HttpClient.create()
                .option(ChannelOption.CONNECT_TIMEOUT_MILLIS, 5000)
                .responseTimeout(Duration.ofSeconds(30))
                .maxConnections(200)
                .pendingAcquireTimeout(Duration.ofSeconds(10));
        
        return WebClient.builder()
                .clientConnector(new ReactorClientHttpConnector(httpClient))
                .baseUrl(aiProperties.getBaseUrl())
                .defaultHeader(HttpHeaders.AUTHORIZATION, "Bearer " + aiProperties.getApiKey())
                .filter(loggingFilter())
                .filter(retryFilter())
                .build();
    }
    
    private ExchangeFilterFunction retryFilter() {
        return (request, next) -> next.exchange(request)
                .retryWhen(Retry.backoff(3, Duration.ofSeconds(1))
                        .filter(throwable -> {
                            if (throwable instanceof WebClientResponseException wex) {
                                return wex.getStatusCode().is5xxServerError();
                            }
                            return throwable instanceof TimeoutException;
                        }));
    }
}
```

**同步调用（Service 层）：**

```java
@Service
@RequiredArgsConstructor
public class AiService {
    private final WebClient aiWebClient;
    
    public String generateText(String prompt) {
        return aiWebClient.post()
                .uri("/v1/chat/completions")
                .bodyValue(Map.of("model", "gpt-4", "messages", List.of(Map.of("role", "user", "content", prompt))))
                .retrieve()
                .bodyToMono(String.class)
                .timeout(Duration.ofSeconds(30))
                .block();  // 同步阻塞
    }
}
```

> **⚠️ 重要提示**：若项目整体为**同步架构**（Spring MVC），优先使用 `RestClient`（Spring Boot 3.2+）；只有在全面异步（WebFlux）时才推荐全程使用 `WebClient`。在同步架构中滥用 `WebClient.block()` 会阻塞线程池，降低吞吐量，且可能引发线程饥饿。

---

## 八、测试策略

### 8.1 集成测试：MockMvc（不启动整个应用）

切片装配范围、请求构造与断言写法见 [软件测试体系 3.2 用 MockMvc 验证 GET 与 POST](../../../../软件工程与计算机基础/软件测试/知识笔记/软件测试体系.md#32-用-mockmvc-验证-get-与-post)。

#### 本章核心定位
测试 Web 层的"轻量级方案"，只启动 Spring 上下文，通过 Mock 对象模拟 HTTP 请求，验证接口行为。

- **使用 Mapper 替身。** 保留真实 Controller 和 Service 时，可断言传给 Mapper 的参数、响应 JSON，以及模拟数据访问异常后返回的 HTTP 状态。使用真实数据库的集成测试可进一步验证唯一约束、驱动异常翻译与事务回滚。[Spring MockMvc 文档](https://docs.spring.io/spring-framework/reference/testing/mockmvc.html)

#### 典型代码模板

```java
@SpringBootTest
@AutoConfigureMockMvc
class UserControllerTest {
    @Autowired
    private MockMvc mockMvc;

    @Test
    void shouldGetUser() throws Exception {
        mockMvc.perform(get("/api/users/1"))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.code").value(200))
            .andExpect(jsonPath("$.data.username").value("Tom"));
    }

    @Test
    void shouldCreateUser() throws Exception {
        mockMvc.perform(post("/api/users")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"username\":\"Tom\"}"))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.data.id").exists());
    }
}
```

#### 面试高频问答

**Q：单元测试和集成测试的本质区别是什么？如何决定 Mock 还是真实依赖？**
> 答：**单元测试**只测一个类，所有外部依赖（Mapper、Redis、HTTP 客户端）全部 Mock，验证被测单元的内部逻辑；**集成测试**测多个组件的协作，使用真实 Spring 上下文和部分真实依赖。决定原则：① 测业务逻辑 → 单元测试 + Mockito；② 测接口契约、参数校验、异常处理 → 集成测试 + MockMvc；③ 测数据库交互 → `@DataJpaTest` 或 `@MybatisPlusTest`。

---

### 8.2 单元测试：Mockito（只测 Service 层）

测试替身的选型、`when`/`verify` 的边界与常见误用见 [软件测试体系 2.6 Mockito 的行为与边界](../../../../软件工程与计算机基础/软件测试/知识笔记/软件测试体系.md#26-mockito-的行为与边界)。

#### 核心原理
使用 Mockito 模拟依赖对象（Mapper/Repository），隔离被测单元，验证业务逻辑。

#### 典型代码模板

```java
@ExtendWith(MockitoExtension.class)
class UserServiceTest {
    @Mock private UserMapper userMapper;
    @InjectMocks private UserService userService;

    @Test
    void shouldFindUser() {
        when(userMapper.selectById(1L)).thenReturn(new User("Tom"));
        
        UserVO result = userService.findById(1L);
        
        assertEquals("Tom", result.getUsername());
        verify(userMapper, times(1)).selectById(1L);
    }
}
```

---

### 8.3 持久层测试与测试库校验

#### 8.3.1 核心定位

使用真实 Spring 上下文和真实数据库验证 Mapper 的 SQL 行为。测试前先确认连接的是测试库，避免误连开发库写坏数据；`JdbcTemplate` 只用来校验环境，被测代码仍然通过 Mapper 调用。

#### 8.3.2 典型代码模板

```java
@SpringBootTest
class AppUserMapperTest {

    @Autowired
    private JdbcTemplate jdbc;          // 使用本次测试配置的数据源

    @Autowired
    private AppUserMapper appUserMapper;

    @BeforeEach
    void verifyTestDatabase() {
        String actualDatabase = jdbc.queryForObject("SELECT DATABASE()", String.class);
        assertEquals("app_test", actualDatabase);
    }

    @Test
    void returnsNullForMissingAccount() {
        AppUser actualUser =
                appUserMapper.selectByUsername("__missing_user__");
        assertNull(actualUser);
    }
}
```

#### 8.3.3 逐段读法

- **`@Autowired` 注入。** `JdbcTemplate` 由 Spring 按当前测试上下文的数据源构造后赋给字段，字段名 `jdbc` 只是变量名；之后通过 `jdbc.queryForObject(...)` 执行 SQL。
- **`@BeforeEach`。** JUnit 在本类每个 `@Test` 方法执行前调用一次 `verifyTestDatabase()`，无返回值写作 `void`。
- **`queryForObject(sql, String.class)`。** 执行查询并读取单行单列结果；`SELECT DATABASE()` 返回当前连接使用的库名，`String.class` 指定按字符串接收。
- **`assertEquals(期望值, 实际值)`。** 期望值在前、实际值在后。若实际连到 `app_dev`，断言失败，后续测试方法不会执行。
- **`assertNull(实际值)`。** MyBatis 单条查询查不到记录时返回 `null`，用于验证"查不到即返回空"这一契约；测试用户名使用刻意构造的哨兵值，避免与示例数据冲突。
- **断言对象选择。** 校验数据库环境用 `JdbcTemplate`；验证账号查询逻辑调用 `appUserMapper`，因为 Mapper 才是被测代码。

#### 8.3.4 `queryForObject` 的参数与返回值

| 位置 | 写什么 | 示例 |
| --- | --- | --- |
| 第一个参数 | SQL 语句，`?` 是占位符 | `SELECT COUNT(*) FROM account_event WHERE account_id = ?` |
| 第二个参数 | 结果类型 `Xxx.class` | `Integer.class` |
| 之后的参数 | 按 `?` 出现顺序绑定实参 | `accountId` |

- **占位符按顺序绑定。** 几个 `?` 就依次传几个值，由驱动负责转义，不把变量拼进字符串。两个占位符对应 `queryForObject(sql, Integer.class, accountId, 3)`。
- **类型按列选。** 姓名为 `String.class`，主键为 `Long.class`，状态码和计数为 `Integer.class`。`.class` 取的是类型的 `Class` 对象，框架据此把结果集的值转成目标类型。
- **返回值可自动拆箱。** `queryForObject` 返回 `Integer`，方法声明为 `int` 时 Java 直接拆箱，因此能 `return` 一句写完；若该列可能为 `NULL`，先用 `Integer` 接住再判空，否则拆箱抛 `NullPointerException`。
- **要求恰好一行。** 0 行抛 `EmptyResultDataAccessException`，多行抛 `IncorrectResultSizeDataAccessException`。无分组和 `HAVING` 的简单 `COUNT(*)` 即使没有匹配行也返回一行，按主键查询则最多一行；可能查不到时改用 `query` 系列或先确认记录存在。

#### 8.3.5 `JdbcTemplate` 常用方法与测试中的定位

`JdbcTemplate` 是 Spring 对原生 JDBC 的封装，代管连接获取、SQL 执行、结果映射与资源释放。测试里用它准备数据、独立核对结果。

| 方法 | 作用 | 返回 | 优先级 |
| --- | --- | --- | --- |
| `queryForObject()` | 查单个值或单行单列 | 指定类型的对象 | 先掌握 |
| `update()` | 增、改、删 | 受影响行数 `int` | 先掌握 |
| `queryForList()` | 查多行 | `List<T>`，或 `List<Map<String,Object>>` | 常用 |
| `query()` | 自定义 `RowMapper` 映射 | 通常为 `List<T>` | 常用 |
| `queryForMap()` | 查一条记录的所有列 | `Map<String,Object>` | 按需 |
| `batchUpdate()` | 批量增改删 | 通常为 `int[]` | 按需 |
| `execute()` | 执行 DDL 等语句 | 视重载方法而定 | 了解 |

**`queryForList` 的两种取法。**

```java
// 单列多行：每行一个 String
List<String> names = jdbc.queryForList(
        "SELECT name FROM account", String.class);

// 多列多行：每行一个 Map，键为列名
List<Map<String, Object>> rows = jdbc.queryForList(
        "SELECT id, name FROM account");
```

- **`queryForList` 有两种形态。** 传 `String.class` 得到单列列表；不传类型时每行一个 `Map`，键为列名。
- **`queryForMap` 同样要求恰好一行。** 多列合成一个 `Map`，取值靠列名，元素类型是 `Object`，参与比较前先转换。
- **`update` 一名三用。** `INSERT`、`UPDATE`、`DELETE` 都走它，统一返回受影响行数，测试中可直接 `assertEquals(1, rows)`。
- **`query` 交给 `RowMapper` 映射。** `(rs, rowNum) -> {...}` 中，`rs` 是当前行结果集，`rowNum` 是行号，返回一个实体。

**多列写法为什么不用传类型。** 因为这里调的是另一个重载：`<T> List<T> queryForList(String sql, Class<T> elementType)` 靠你传入的 `String.class` 决定 `T`；而 `List<Map<String, Object>> queryForList(String sql)` 没有类型参数，返回类型由 Spring 固定成 `Map` 列表。所以左边的 `List<Map<String, Object>>` 只是变量声明，负责接收，不参与结果转换——写成 `List<Account>` 会编译失败，因为无法把 `List<Map>` 赋给 `List<Account>`。

每行对应一个 `Map`：键是列名（`"id"`、`"name"`），值是列值，统一装进 `Object`，所以取出来常是 `Long`、`String`，取第一条记录的名称写作 `rows.get(0).get("name")`。返回类型已经确定，也可以用 `var rows = jdbc.queryForList(...)` 让编译器推断。**记住分工：右边的方法决定返回什么，左边的变量只负责接住。**

**测试为什么用独立 SQL 查库。** 若 MyBatis 的 SQL 本身写错，再用同一个 Mapper 复验，错误会被同一份映射重复确认两遍；用 `JdbcTemplate` 直接查，验证依据与被测代码分离，才能发现映射或条件写错这类问题。

| 对比 | `JdbcTemplate` | MyBatis |
| --- | --- | --- |
| SQL 位置 | Java 字符串 | XML、注解或 Provider |
| 占位符 | `?` | `#{accountId}` |
| 结果映射 | 手写 `RowMapper` 或映射工具 | 自动映射、`resultMap` |
| 典型用途 | 测试数据准备、结果核对 | 正式业务的数据访问 |

---

## 九、构建与部署

### 9.1 Maven 打包与 Docker 容器化

#### 9.1.1 典型代码模板

多阶段构建的层级顺序、依赖缓存复用与镜像瘦身的完整对照见 [Docker 5. Dockerfile 与镜像构建](../../../../云原生/Docker/Docker.md#5-dockerfile-与镜像构建)。

```dockerfile
# Dockerfile（多阶段构建 + 分层Jar）
# 阶段1：构建
FROM maven:3.9.9-eclipse-temurin-21-alpine AS build
WORKDIR /build
COPY pom.xml .
RUN mvn dependency:go-offline -B
COPY src ./src
RUN mvn clean package -DskipTests -B

# 阶段2：提取分层
FROM eclipse-temurin:21-jre-alpine AS extract
WORKDIR /extract
COPY --from=build /build/target/*.jar application.jar
RUN java -Djarmode=layertools -jar application.jar extract

# 阶段3：运行
FROM eclipse-temurin:21-jre-alpine
WORKDIR /app
RUN addgroup -S spring && adduser -S spring -G spring
COPY --from=extract /extract/dependencies/ ./
COPY --from=extract /extract/spring-boot-loader/ ./
COPY --from=extract /extract/snapshot-dependencies/ ./
COPY --from=extract /extract/application/ ./
HEALTHCHECK --interval=30s --timeout=3s --start-period=60s --retries=3 \
  CMD wget --no-verbose --tries=1 --spider http://localhost:8080/actuator/health || exit 1
USER spring:spring
EXPOSE 8080
ENTRYPOINT ["java", "-XX:+UseContainerSupport", "-XX:MaxRAMPercentage=75.0", \
            "-Djava.security.egd=file:/dev/./urandom", \
            "org.springframework.boot.loader.launch.JarLauncher"]
```

---

### 9.2 Docker Compose 健康检查

服务依赖顺序、`depends_on` 条件与自定义网络的真实行为见 [Docker 8. Docker Compose](../../../../云原生/Docker/Docker.md#8-docker-compose)。

```yaml
# docker-compose.yml（Docker Compose V2 格式，无需 version 声明）
services:
  app:
    build: .
    ports:
      - "8080:8080"
    environment:
      - SPRING_PROFILES_ACTIVE=prod
      - MYSQL_HOST=mysql
    depends_on:
      mysql:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "wget", "--no-verbose", "--tries=1", "--spider", "http://localhost:8080/actuator/health"]
      interval: 30s
      timeout: 3s
      retries: 3
      start_period: 60s
  
  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_PASSWORD}
      MYSQL_DATABASE: app_db
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost", "-u", "root", "-p${MYSQL_PASSWORD}"]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 30s
  
  redis:
    image: redis:7-alpine
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 3
```

> **说明**：Docker Compose V2 已不需要 `version: '3.8'` 声明，直接使用 services 顶层键即可

---

### 9.3 K8s 部署模板

```yaml
# k8s-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-assistant-app
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-assistant
  template:
    metadata:
      labels:
        app: ai-assistant
    spec:
      containers:
        - name: app
          image: registry.example.com/ai-assistant:latest
          ports:
            - containerPort: 8080
          env:
            - name: SPRING_PROFILES_ACTIVE
              value: "prod"
            - name: MYSQL_HOST
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: mysql.host
            - name: MYSQL_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: app-secrets
                  key: mysql.password
          resources:
            requests:
              memory: "512Mi"
              cpu: "500m"
            limits:
              memory: "1Gi"
              cpu: "1000m"
          livenessProbe:
            httpGet:
              path: /actuator/health/liveness
              port: 8080
            initialDelaySeconds: 60
            periodSeconds: 30
          readinessProbe:
            httpGet:
              path: /actuator/health/readiness
              port: 8080
            initialDelaySeconds: 30
            periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: ai-assistant-service
spec:
  selector:
    app: ai-assistant
  ports:
    - port: 80
      targetPort: 8080
  type: ClusterIP
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  mysql.host: "mysql-service"
---
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets
type: Opaque
stringData:
  mysql.password: "your-secure-password"
  ai.api-key: "sk-your-api-key"
```

---

## 十、生产监控：Actuator

### 10.1 核心端点与配置

指标从哪里取、`/actuator/prometheus` 怎么被采集见 [Prometheus 3. 让 Spring Boot 暴露指标](../../../../云原生/数据库与中间件/Prometheus+Grafana.md#3-让-spring-boot-暴露指标)。

#### 10.1.1 本章核心定位

Spring Boot 自带的"运维监控仪表盘"，提供健康检查、指标、环境、日志级别调整等生产级端点。

#### 10.1.2 典型代码模板

```yaml
management:
  endpoints:
    web:
      exposure:
        include: health,info,metrics,env,loggers,beans  # 生产环境按需暴露
  endpoint:
    health:
      show-details: always
      probes:
        enabled: true  # K8s 存活/就绪探测
  info:
    env:
      enabled: true
```

**常用端点速查：**

| 端点 | 功能 | 生产建议 |
| ------ | ------ | ---------- |
| `/actuator/health` | 健康状态 | 必须暴露，用于负载均衡检查 |
| `/actuator/health/liveness` | 存活检查 | K8s 配置 `livenessProbe` |
| `/actuator/health/readiness` | 就绪检查 | K8s 配置 `readinessProbe` |
| `/actuator/metrics` | JVM、CPU、HTTP 指标 | 对接 Prometheus |
| `/actuator/env` | 环境变量与配置 | 敏感信息需脱敏 |
| `/actuator/loggers` | 查看/修改日志级别 | 线上问题排查神器 |

#### 10.2.3 自定义健康检查

```java
@Component
public class DatabaseHealthIndicator implements HealthIndicator {
    @Autowired private DataSource dataSource;
    
    @Override
    public Health health() {
        try (Connection conn = dataSource.getConnection()) {
            if (conn.isValid(1)) {
                return Health.up().withDetail("database", "MySQL").build();
            }
        } catch (SQLException e) {
            return Health.down().withException(e).build();
        }
        return Health.down().build();
    }
}
```

---

## 十一、扩展模块

### 11.1 Spring Cache + Redis

缓存与数据库的一致性策略、热点键与失效顺序见 [MySQL 19. MySQL + Redis](../../../../云原生/数据库与中间件/MySQL/基础知识/MySQL.md#19-mysql--redis)。

#### 11.1.1 核心原理

`@EnableCaching` 注册 `CacheInterceptor`（AOP 拦截器），方法调用时生成缓存 Key，通过 `RedisCacheManager` 存取数据。

#### 11.1.2 典型代码模板

```java
@Configuration
@EnableCaching
public class CacheConfig {
    @Bean
    public CacheManager cacheManager(RedisConnectionFactory factory) {
        RedisCacheConfiguration config = RedisCacheConfiguration.defaultCacheConfig()
                .entryTtl(Duration.ofMinutes(10))
                .serializeKeysWith(RedisSerializationContext.SerializationPair
                        .fromSerializer(new StringRedisSerializer()))
                .serializeValuesWith(RedisSerializationContext.SerializationPair
                        .fromSerializer(new GenericJackson2JsonRedisSerializer()));
        
        return RedisCacheManager.builder(factory)
                .cacheDefaults(config)
                .withCacheConfiguration("user", config.entryTtl(Duration.ofMinutes(30)))
                .build();
    }
}

@Service
public class UserServiceImpl implements UserService {
    @Override
    @Cacheable(value = "user", key = "#id", unless = "#result == null")
    public UserVO getUserById(Long id) { }
    
    @Override
    @CacheEvict(value = "user", key = "#dto.id")
    @Transactional
    public void updateUser(UserUpdateDTO dto) { }
}
```

#### 11.1.3 面试高频问答

**Q：`@CachePut` 和 `@Cacheable` 的区别？缓存更新策略有哪些？**

> 答：`@Cacheable` 先查缓存，命中则直接返回，不执行方法体；`@CachePut` 始终执行方法体，并将结果写入缓存（用于更新操作）。缓存更新策略：① **Cache Aside**（旁路缓存）：先更新 DB，再删缓存（最常用）；② **Read/Write Through**：读写都经过缓存层；③ **Write Behind**：先写缓存，异步刷盘。

**Q：缓存穿透、击穿、雪崩有什么区别？怎么解决？**

> 答：① **穿透**：查询不存在的 Key，每次都打到 DB。解决：缓存空值、布隆过滤器。② **击穿**：热点 Key 过期瞬间大量请求打到 DB。解决：互斥锁、逻辑过期。③ **雪崩**：大量 Key 同时过期。解决：随机 TTL、多级缓存。

---

### 11.2 SpringDoc OpenAPI 接口文档

#### 11.2.1 Swagger

**Swagger** 是一套用于 **RESTful API 的设计、构建、文档化和调试**的开源工具集。

核心逻辑是 **“代码即文档”**：通过编写一个 YAML 或 JSON 格式的规范文件（遵循 **OpenAPI 规范**），精准描述 API 的地址、参数、请求体和返回数据。

**亮点是：**

- **生成交互式文档**：自动生成漂亮的网页文档（Swagger UI），不仅可读，还能直接在页面上**填写参数并点击“Try it out”发起真实请求**，相当于自带调试器。
- **多语言代码生成**：可根据规范自动生成 Java、Python、JavaScript 等几十种语言的客户端调用代码，省去手写 HTTP 请求的麻烦。

> [!TIP]
> Swagger **让 API 的设计、文档、调试和调用全流程自动化**，大幅提升前后端协作效率。

#### 11.2.2 模板代码

- pom.xml:

```xml
<dependency>
    <groupId>org.springdoc</groupId>
    <artifactId>springdoc-openapi-starter-webmvc-ui</artifactId>
    <version>2.8.5</version>
</dependency>
```

- 配置 SpringDoc 生成 API 文档：

```java
/**
 * SpringDoc (OpenAPI 3) 配置类，用于生成 API 文档。
 * 配置了文档的基本信息、安全认证方案（Bearer Token），
 * 使得所有带有相应安全要求的接口在 Swagger UI 中显示锁图标。
 */
@Configuration
public class SpringDocConfig {

    /**
     * 创建并配置自定义 OpenAPI 对象。
     * @return 配置好的 OpenAPI 实例，包含 API 标题、版本、安全要求及安全组件。
     */
    @Bean
    public OpenAPI customOpenAPI() {
        return new OpenAPI()
                // 设置 API 文档的标题和版本
                .info(new Info().title("AI 助手 API").version("1.0.0"))
                // 添加全局安全要求，所有接口默认需要 BearerAuth 认证（若未单独覆盖）
                .addSecurityItem(new SecurityRequirement().addList("BearerAuth"))
                // 配置安全组件，定义名为 "BearerAuth" 的 HTTP Bearer Token 认证方案（JWT 格式）
                .components(new Components()
                        .addSecuritySchemes("BearerAuth", new SecurityScheme()
                                .type(SecurityScheme.Type.HTTP)   // 认证类型为 HTTP
                                .scheme("bearer")                // 使用 bearer 方案
                                .bearerFormat("JWT")));         // Token 格式为 JWT
    }
}

/**
 * AI 对话控制器，处理与 AI 助手的对话请求。
 * 该控制器下的所有端点均被标记为 "AI对话" 分组。
 */
@Tag(name = "AI对话")
@RestController
public class ChatController {

    /**
     * 处理 POST 请求，接收用户对话消息并调用 AI 服务获取回复。
     * 该方法在 OpenAPI 文档中描述为 "发送对话"。
     *
     * @param request 对话请求体，包含用户消息等字段，需通过 @Valid 校验。
     * @return 统一响应格式，携带 AI 的回复数据（ChatResponse 对象）。
     */
    @Operation(summary = "发送对话", description = "向 AI 发送消息并获取回复")
    @PostMapping  // 映射到根路径（若未指定具体路径，则对应类级别路径或默认根路径）
    public Result<ChatResponse> chat(
            @RequestBody @Valid @Parameter(description = "对话请求") ChatRequest request) {
        // 调用业务服务处理对话，并封装成功结果返回
        return Result.ok(aiChatService.chat(request));
    }
}
```

<details><summary>@Tag</summary>

**一句话总结** ：`@Tag` 就是给 Controller **贴分类标签**，用于在 Swagger 页面上把一组接口归拢到同一个分组里。

**核心用法**：
```java
@Tag(name = "AI对话")  // name = 页面显示的分组名
@RestController
public class ChatController { ... }
```

**作用对比**：

- **不加**：页面分组名显示为 `chat-controller`（类名，不直观）
- **加了**：页面分组名显示为 **`AI对话`**（清晰明了）

**常用属性**（只用 `name` 就够了）：

- `name`：分组名称（必填，唯一标识）
- `description`：**分组描述**（选填，页面标题下方的小字说明）

**进阶用法**：也可以加在方法上，覆盖类级别的分组，但最常用的是直接标注在 Controller 类上，把整个 Controller 的所有接口归为一组。

> [!TIP]
> **`@Tag(name = "你想叫的名字")`，加在类上，改的是 Swagger 页面左边的菜单分类名。**
</details>

<details><summary>@Operation</summary>

**一句话总结**：`@Operation` 是加在**方法（接口）**上的，用于定义 Swagger 页面里**这个具体接口的标题和详细说明**。

**与 `@Tag` 的区别（一个形象的类比）**：

- **`@Tag`（类上）** = 给**文件夹**起名字（比如“AI对话”）。
- **`@Operation`（方法上）** = 给文件夹里的**具体文件**写备注（比如这个接口叫什么、是干嘛的）。

**核心属性（只用两个就够了）**：

| 属性 | 作用 |
| :--- | :--- |
| **`summary`** | 接口的**简短标题**（显示在列表项上，概括接口功能）。 |
| **`description`** | 接口的**详细描述**（点开接口后显示的说明文字）。 |
</details>

#### 11.2.3 面试高频问答

**Q：生产环境中如何保护 Swagger UI？要不要完全关闭？**

> **答**：生产环境**必须加权限控制或完全关闭**。方案：① 通过 Spring Security 限制 `/swagger-ui/**` 和 `/v3/api-docs/**` 仅允许内网 IP 或特定角色访问；② 使用 `springdoc.swagger-ui.enabled=false` 完全关闭；③ 更安全的做法：将 API 文档生成到静态文件，通过独立文档站点发布，不暴露在生产服务上。

---

### 11.3 MDC 日志链路追踪

```java
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public class TraceIdFilter extends OncePerRequestFilter {
    public static final String TRACE_ID = "traceId";
    
    @Override
    protected void doFilterInternal(HttpServletRequest request, 
                                    HttpServletResponse response, 
                                    FilterChain filterChain) throws ServletException, IOException {
        String traceId = request.getHeader(TRACE_ID);
        if (StringUtils.isBlank(traceId)) {
            traceId = UUID.randomUUID().toString().replace("-", "");
        }
        MDC.put(TRACE_ID, traceId);
        response.setHeader(TRACE_ID, traceId);
        try {
            filterChain.doFilter(request, response);
        } finally {
            MDC.clear();
        }
    }
}
```

```xml
<!-- logback-spring.xml -->
<property name="LOG_PATTERN" 
          value="%d{yyyy-MM-dd HH:mm:ss.SSS} [%thread] [%X{traceId}] %-5level %logger{36} - %msg%n"/>
```

---

### 11.4 @Async 自定义线程池（★ v4.0 新增）

异步任务逃出事务边界后数据是否还能一起回滚见 [MyBatis 事务补充理解 九、第八阶段：数据库事务与外部副作用](../../MyBatis/知识笔记/MyBatis基础篇/补充理解/事务补充理解.md#九第八阶段数据库事务与外部副作用)。

#### 11.4.1 本章核心定位

用 `@EnableAsync` 启用异步方法支持。以 [Spring Boot 3.4](https://docs.spring.io/spring-boot/3.4/reference/features/task-execution-and-scheduling.html) 为例，未自定义 `Executor` 时，默认自动配置 `ThreadPoolTaskExecutor`。在 Java 21+ 上启用虚拟线程后，改用基于虚拟线程的 `SimpleAsyncTaskExecutor`（虚拟线程原理、与平台线程对比及下游并发控制见 [JDK 新特性 16. 虚拟线程](../../Java基础语法/补充理解/JDK新特性.md#16-虚拟线程--jdk-21) 与 [17. 并发边界与项目实践](../../Java基础语法/补充理解/JDK新特性.md#17-并发边界与项目实践)）。

未指定执行器且没有自定义默认执行器时，[Spring Framework 6.2](https://docs.spring.io/spring-framework/docs/6.2.x/javadoc-api/org/springframework/scheduling/annotation/EnableAsync.html) 优先查找唯一的 `TaskExecutor`，再找名为 `taskExecutor` 的 `Executor`，都找不到时才使用 `SimpleAsyncTaskExecutor` 兜底。显式写了 `@Async("batchExecutor")` 就要提供匹配的 Bean，名称写错会导致调用失败。

#### 11.4.2 典型代码模板

```java
@Configuration
@EnableAsync
public class AsyncConfig {
    @Bean("batchExecutor")
    public ThreadPoolTaskExecutor batchExecutor() {
        ThreadPoolTaskExecutor executor = new ThreadPoolTaskExecutor();
        executor.setCorePoolSize(2);
        executor.setMaxPoolSize(4);
        executor.setQueueCapacity(20);
        executor.setThreadNamePrefix("batch-");
        executor.setRejectedExecutionHandler(new ThreadPoolExecutor.AbortPolicy());
        executor.setTaskDecorator(new MdcTaskDecorator());  // 传递 MDC 上下文
        return executor;
    }
}
```

示例先使用 2 个核心线程，再将任务排入容量为 20 的队列。队列满后才会继续增加线程，最多 4 个。线程和队列都满时拒绝提交。实际容量应结合任务耗时、数据库连接数和允许的排队时间设置。Spring 管理的 Bean 会自动初始化。

> [!WARNING]
> `CallerRunsPolicy` 在池饱和时可能让提交任务的 HTTP 请求线程直接执行耗时逻辑，导致接口迟迟无法返回。`AbortPolicy` 让调用方及时感知拒绝，提交端需处理 [`TaskRejectedException`](https://docs.spring.io/spring-framework/docs/6.2.x/javadoc-api/org/springframework/scheduling/concurrent/ThreadPoolTaskExecutor.html)。

若需跨线程关联请求日志，可用以下装饰器传递 MDC。无需传递时可省略装饰器和上面的 `setTaskDecorator`。

```java
// MDC 上下文传递
public class MdcTaskDecorator implements TaskDecorator {
    @Override
    public Runnable decorate(Runnable runnable) {
        Map<String, String> contextMap = MDC.getCopyOfContextMap();
        return () -> {
            try {
                if (contextMap == null) MDC.clear();
                else MDC.setContextMap(contextMap);
                runnable.run();
            } finally {
                MDC.clear();
            }
        };
    }
}
```

#### 11.4.3 批处理任务的提交与状态轮询

请求和响应流程见 [Nginx §13.6.2.4](../../../../云原生/数据库与中间件/Nginx/Nginx.md#13624-长任务异步提交与状态轮询)。以下片段展示单实例、进程内线程池的实现，省略依赖注入、参数校验和数据访问层实现。

##### 11.4.3.1 用业务批次防止重复提交

以同一批次只允许执行一次为例，`task_id` 供客户端查询，`batch_no` 用于识别重复请求。多租户系统若仅在租户内保证批次号唯一，应将租户 ID 一并纳入唯一约束。

```sql
CREATE TABLE batch_task (
    task_id VARCHAR(64) PRIMARY KEY,
    batch_no VARCHAR(64) NOT NULL UNIQUE,
    status VARCHAR(16) NOT NULL,
    result_summary VARCHAR(255),
    error_code VARCHAR(64),
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

##### 11.4.3.2 提交记录后再派发任务

`POST /api/batches` 调用下面的编排方法。示例中编排方法没有外层事务，`tasks.createQueued` 由另一个 Bean 在独立事务内插入 `QUEUED` 记录并提交，返回新任务 ID。这样后台线程开始读取时，任务记录已经可见。

```java
String id;
try {
    id = tasks.createQueued(batchNo);
} catch (DuplicateKeyException ex) {
    return tasks.findByBatchNo(batchNo).orElseThrow(() -> ex);
}
try {
    worker.execute(id);
} catch (TaskRejectedException ex) {
    tasks.failIfQueued(id, "POOL_FULL");
    throw ex;
}
return tasks.get(id);
```

并发插入失败后，在原事务回滚后按批次回查，复用已存在的任务，不再派发。池满时将拒绝原因落库，异常处理器可返回 `503`。重试需要显式的状态转换，重复提交同一批次只会查到原记录。

若必须与外层业务事务一起提交任务记录，可在[事务提交后](https://docs.spring.io/spring-framework/docs/6.2.x/javadoc-api/org/springframework/transaction/support/TransactionSynchronization.html#afterCommit())派发。回调中若要记录拒绝状态，应另开写事务，避免沿用已提交的事务资源。

##### 11.4.3.3 后台执行与失败记录

将下面的方法放在独立的 `@Component` 中，由提交端注入并调用。默认代理模式下，`this.execute(id)` 会绕过 Spring 代理，任务仍在调用线程中执行。

```java
@Async("batchExecutor")
public void execute(String id) {
    if (!tasks.markRunningIfQueued(id)) return;
    String result;
    try {
        result = batchService.process(id);
    } catch (Exception ex) {
        log.error("任务执行失败，taskId={}", id, ex);
        tasks.failIfRunning(id, "PROCESSING_ERROR");
        return;
    }
    tasks.succeed(id, result);
}
```

`markRunningIfQueued` 用单条条件更新将 `QUEUED` 改为 `RUNNING`，仅更新一行时继续。异步 `void` 方法执行中的异常无法返回给原请求。失败记录要能在业务回滚后独立提交，对外只返回安全的错误码。

##### 11.4.3.4 查询接口与重启恢复

| 接口 | 返回与判断 |
| :--- | :--- |
| `POST /api/batches` | 已受理的进行中任务返回 `202`、`taskId` 和指向查询接口的 `Location`。已结束的重复任务直接返回已有结果 |
| `GET /api/tasks/{taskId}` | 校验访问权限后按 ID 查询，不存在返回 `404`。有记录则返回 `200` 和状态，`QUEUED`、`RUNNING` 继续轮询，`SUCCESS`、`FAILED` 停止轮询 |

> [!WARNING]
> **任务表可以持久化，进程内队列不会随应用重启恢复。** 提交后尚未派发的任务可能停在 `QUEUED`，执行中断的任务可能停在 `RUNNING`。按 `updated_at` 筛选超时记录后，先核对工作线程心跳和业务结果。业务已提交但状态回写失败时，应补记结果，直接重跑可能重复写入。需要可靠恢复时，可用持久化任务扫描配合原子领取，并让业务写入本身支持幂等。

---

### 11.5 @Scheduled 分布式陷阱（★ v4.0 新增）

多实例抢占同一任务时的互斥手段见 [Redis 9. 并发控制练习](../../../../云原生/数据库与中间件/Redis.md#9-并发控制练习)。

#### 11.5.1 本章核心定位

单机 `@Scheduled` 在多实例部署时会重复执行，需要分布式锁或幂等设计。

#### 11.5.2 典型代码模板

```java
// 方案1：ShedLock（推荐）
@Scheduled(cron = "0 0 2 * * ?")  // 每天凌晨2点
@SchedulerLock(name = "nightlyDataSync", lockAtMostFor = "PT30M")
public void nightlySync() {
    // 只有获取到锁的实例才会执行
}

// 方案2：Redis 分布式锁（Redisson）
@Scheduled(fixedRate = 60000)
public void heartbeat() {
    RLock lock = redissonClient.getLock("heartbeat:lock");
    if (lock.tryLock(0, 30, TimeUnit.SECONDS)) {
        try {
            // 执行业务
        } finally {
            lock.unlock();
        }
    }
}
```

> **工程建议**：微服务环境下优先使用 ShedLock 或 Quartz 集群模式，避免自行实现分布式锁。

---

## 十二、Spring Boot 3.x 新特性与迁移

### 12.1 Jakarta EE 9 包名迁移

Spring Boot 3.x 基于 Jakarta EE 9，所有 `javax.*` 改为 `jakarta.*`：

| 旧（2.x） | 新（3.x） |
|-----------|-----------|
| `javax.persistence.*` | `jakarta.persistence.*` |
| `javax.validation.*` | `jakarta.validation.*` |
| `javax.servlet.*` | `jakarta.servlet.*` |
| `javax.annotation.*` | `jakarta.annotation.*` |

> **迁移建议**：使用 IntelliJ IDEA 的"迁移到 Jakarta EE"自动重构功能。

---

### 12.2 Spring Security 6 新写法（★ v4.0 新增）

#### 12.2.1 本章核心定位

Spring Security 6 已弃用 `and()` 链式写法，采用 Lambda DSL 配置，是 2.x → 3.x 迁移的常见坑点。

#### 12.2.2 典型代码模板

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {
    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
        http
            .csrf(csrf -> csrf.disable())
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/api/auth/**", "/swagger-ui/**").permitAll()
                .anyRequest().authenticated()
            )
            .sessionManagement(session -> session
                .sessionCreationPolicy(SessionCreationPolicy.STATELESS)
            )
            .addFilterBefore(jwtAuthFilter, UsernamePasswordAuthenticationFilter.class);
        return http.build();
    }
}
```

> **旧写法（已废弃）**：`http.csrf().disable().authorizeHttpRequests().anyRequest().authenticated().and()...`

#### 12.2.3 密码编码器 PasswordEncoder

`PasswordEncoder` 是 Spring Security 的密码哈希接口，只定义 `encode()` 与 `matches()` 两个方法。`Pbkdf2PasswordEncoder` 是它的一个实现，作为 `@Bean` 注册到容器后，登录服务通过构造器注入使用。

```java
@Configuration(proxyBeanMethods = false)
public class PasswordConfig {

    @Bean
    public PasswordEncoder passwordEncoder() {
        return new Pbkdf2PasswordEncoder(
                "",                                            // 应用级额外密钥，留空
                16,                                            // 16 字节随机盐
                600_000,                                       // 60 万次迭代
                Pbkdf2PasswordEncoder.SecretKeyFactoryAlgorithm.PBKDF2WithHmacSHA256);
    }
}
```

| 构造参数 | 含义 |
| --- | --- |
| `""` | 应用级额外密钥，留空；用户密码在调用 `encode()`、`matches()` 时传入 |
| `16` | 每次生成哈希时随机生成 16 字节盐，同一密码两次哈希结果也不同 |
| `600_000` | 迭代 60 万次，提高逐个猜测密码的成本；下划线只是数字分隔符，等于 `600000` |
| `PBKDF2WithHmacSHA256` | 算法选项，表示 PBKDF2 搭配 HMAC-SHA256 |

盐、应用密钥与算法的具体作用：

- **盐（`16`）。** 盐是每次生成哈希时加入的随机数据，长度按字节计。两个用户恰好用了同一个密码，系统也会为各自生成随机盐，得到不同哈希：

  ```text
  同一密码 + 随机盐 A → 哈希 A
  同一密码 + 随机盐 B → 哈希 B
  ```

  盐随哈希一起存入数据库；登录时 `matches()` 取出当初的盐，用本次输入重新计算再比较，比较结果就是它返回的 `true` 或 `false`。因此不需要为盐单独建字段。

- **应用密钥（`""`）。** 编码器允许额外传入一份由应用统一保管的秘密值。启用后，生成与校验哈希都必须使用同一份值，值不一致会导致所有已有哈希校验失败。传空串表示只依赖随机盐和用户密码，此时每次保存仍照常生成 16 字节盐。

- **`PBKDF2WithHmacSHA256`。** 名字分两层：PBKDF2 是反复计算的处理方案，配合 60 万次迭代拉高单次猜测的时间成本；HMAC-SHA256 是每一轮计算使用的底层函数。

两个调用时机：

```java
String hash = passwordEncoder.encode(rawPassword);                     // 创建账号：生成哈希入库
boolean matched = passwordEncoder.matches(inputPassword, storedHash);  // 登录：比对输入与库中哈希
```

- **生成与校验必须使用同一实现和同一参数。** 算法、盐长度、迭代次数任一不同，已有哈希都会校验失败；数据库中的哈希必须由同一个编码器生成，不能与手工拼接或不同配置生成的字符串混用。
- **`proxyBeanMethods = false`。** 配置类不生成 CGLIB 代理，`@Bean` 方法之间不能直接调用复用，只能由容器注入，适合无内部调用关系的配置类。
- **版本差异。** 不同 Spring Security 版本的 `Pbkdf2PasswordEncoder` 构造器签名存在变化，升级后以对应版本文档为准。[Pbkdf2PasswordEncoder 文档](https://docs.spring.io/spring-security/site/docs/current/api/org/springframework/security/crypto/password/Pbkdf2PasswordEncoder.html)

#### 12.2.4 登录服务实现

登录校验的标准流程是三步：查账号 → 验状态 → 验密码。每一步失败都返回相同的错误信息，避免泄露账号是否存在。

```java
@Service
public class LoginService {

    private final AppUserMapper appUserMapper;
    private final PasswordEncoder passwordEncoder;

    public LoginService(AppUserMapper appUserMapper, PasswordEncoder passwordEncoder) {
        this.appUserMapper = appUserMapper;
        this.passwordEncoder = passwordEncoder;
    }

    public Long verifyCredentials(String username, String rawPassword) {
        AppUser user = appUserMapper.selectByUsername(username);

        if (user == null || !Integer.valueOf(1).equals(user.getAccountStatus())) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "登录失败");
        }

        if (!passwordEncoder.matches(rawPassword, user.getPasswordHash())) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "登录失败");
        }

        return user.getId();
    }
}
```

- **参数位置。** 每次请求传入的参数（`username`、`rawPassword`）写在方法括号里；依赖注入的对象（`appUserMapper`、`passwordEncoder`）是类的 `private final` 字段，通过构造器注入。
- **短路求值防空调用。** 第一个 `if` 中，`user == null` 为真时，`||` 会跳过右边的 `user.getAccountStatus()`，避免对 `null` 调用方法。右边用 `Integer.valueOf(1).equals(...)` 而非 `==`，因为 `accountStatus` 是包装类型。
- **统一的失败信息。** 账号不存在、账号停用、密码错误三种情况都抛出相同的 `ResponseStatusException(HttpStatus.UNAUTHORIZED, "登录失败")`，外部无法通过错误信息判断账号是否存在。
- **返回用户 ID。** 校验通过后返回 `user.getId()`，供后续建立会话或生成令牌使用。`getId()` 必须带括号，因为它是方法调用而非字段访问。

#### 12.2.5 服务端 Session 与 Cookie 配置

登录成功后，服务端把账号 ID 和当前角色存入 `HttpSession`，只向浏览器返回一个装着会话编号的 Cookie；后续请求带上编号，服务端就能找回对应身份。三者职责可概括为：`authenticate()` 确认是谁，Session 记住是谁，Cookie 让下一次请求带上会话编号。

相关属性集中在 `application.yaml`：

```yaml
server:
  port: 8080
  servlet:
    session:
      tracking-modes: cookie
      cookie:
        http-only: true
        same-site: lax
```

| 配置项 | 作用 |
| --- | --- |
| `tracking-modes: cookie` | 会话 ID 只通过 Cookie 传递，不回退到 URL 重写（`;jsessionid=`），避免标识出现在地址栏、访问日志和 Referer 中 |
| `cookie.http-only: true` | 给 Cookie 加 `HttpOnly`，浏览器脚本读不到该值，降低 XSS 窃取会话的风险 |
| `cookie.same-site: lax` | 站内正常操作会携带；其他网站发起的跨站 POST 通常省略；从外站链接打开本站的普通页面跳转仍会携带 |

响应头大致如下：

```http
Set-Cookie: JSESSIONID=会话编号; HttpOnly; SameSite=Lax
```

- **登录成功后写入会话。** 账号校验通过后，把身份对象（如 `LoginIdentity`）放进 `HttpSession`，后续请求由容器按 Cookie 中的会话 ID 找回。
- **登录后更换会话 ID。** 认证成功时重建或替换会话 ID，防止会话固定攻击（攻击者预先给受害者一个已知 ID 再复用）。Spring Security 默认会在认证成功后更换。
- **与无状态方案的区别。** JWT 方案常用 `SessionCreationPolicy.STATELESS` 并关闭 CSRF；服务端 Session 方案不能设为 `STATELESS`，CSRF 防护也要保留——`same-site: lax` 只覆盖跨站场景，站内请求与子域仍需 token 校验（前后端分离场景下 Session 与 JWT 的选型权衡及端到端恢复链路见 [12.2.11](#12211-securitycontextholder-与-usernamepasswordauthenticationtoken-机制详解)）。[Spring Security 会话管理](https://docs.spring.io/spring-security/reference/servlet/authentication/session-management.html)

#### 12.2.6 CSRF 防护

浏览器会按 Cookie 规则自动携带会话 Cookie，其他网站因此可能借用已登录用户的身份，向本系统提交写操作。CSRF token 是服务端发给页面的随机值，用来确认请求来自本系统页面而非第三方站点。

| 请求携带的数据 | 作用 |
| --- | --- |
| 会话 Cookie | 浏览器自动发送，服务端据此找到会话 |
| CSRF token | 页面先取得，再主动放进请求头，第三方站点通常读不到 |

典型流程：

1. 页面先请求后端的 CSRF 端点，取得 token 和请求头名称。
2. 提交写操作（POST、PUT、DELETE）时把 token 放入指定请求头；缺失或不匹配返回 `403`。
3. 登录成功后旧 token 失效，页面重新获取后再提交后续请求。

职责划分：认证核对账号密码，授权核对角色权限，CSRF 校验阻止其他网站借用当前会话提交请求，三者互不替代。纯令牌认证、不依赖 Cookie 的无状态 API 可以关闭 CSRF；使用服务端 Session 的方案必须保留。[Spring Security CSRF](https://docs.spring.io/spring-security/reference/servlet/exploits/csrf.html)

#### 12.2.7 登录身份保存与授权判断

以下示例采用逐请求复核权限的策略。登录成功后保存身份，后续请求从会话恢复身份，再由授权逻辑检查账号状态和当前权限。

登录成功后，把身份放进 `SecurityContext` 并写入 Session：

```java
LoginIdentity identity = loginService.authenticate(input.getUsername(), input.getPassword());

var authentication = UsernamePasswordAuthenticationToken.authenticated(identity, null, List.of());
var context = SecurityContextHolder.createEmptyContext();
context.setAuthentication(authentication);
SecurityContextHolder.setContext(context);                 // 当前请求内可读取
contextRepository.saveContext(context, request, response); // 写入 Session，供后续请求恢复
```

`authenticated(...)` 的三个参数：

| 参数 | 含义 |
| --- | --- |
| `identity` | 校验得到的 `LoginIdentity`，之后 `getPrincipal()` 取到的就是它 |
| `null` | 密码已核对完毕，凭证字段留空 |
| `List.of()` | 空权限列表；管理员权限由 `canAccessAdmin()` 每次查询数据库判断 |

权限列表为空不代表无法访问管理接口：放行与否只取决于 `canAccessAdmin()` 的返回值，Spring Security 自带的 `authorities` 机制在这里没有使用。

**三层存储模型与 `@AuthenticationPrincipal` 注入来源：**

```text
SecurityContextHolder（当前请求线程专属容器，底层 ThreadLocal）
  └── SecurityContext（安全上下文）
        └── Authentication（认证对象，如 UsernamePasswordAuthenticationToken）
              ├── principal（当事人，如 UserSession / LoginIdentity）
              ├── credentials（凭证，验完置 null，避免内存留存明文密码）
              ├── authorities（权限集合）
              └── authenticated（是否已认证）
```

- **构造已认证对象必须用 `authenticated(...)`**（或三参构造器）：两参构造器代表“未认证”状态，误用会导致后续受保护请求仍被拦截为未登录（两种构造语义及自定义认证陷阱见下文 [12.2.11](#12211-securitycontextholder-与-usernamepasswordauthenticationtoken-机制详解)）。
- **`@AuthenticationPrincipal` 原理**：请求进入过滤链时，Spring Security 从 `HttpSession` 恢复 `SecurityContext` 放入当前线程的 `SecurityContextHolder`；Controller 参数声明 `@AuthenticationPrincipal UserSession session` 时，框架直接从中取出 `Authentication.getPrincipal()` 注入。

四步顺序：创建空上下文 → 放入认证对象 → 设为当前请求的上下文 → 保存到 Session。

登录成功后处理会话与旧 token：

```java
if (request.getSession(false) != null) {
    request.changeSessionId();                                  // 更换会话编号，防会话固定
}
csrfTokenRepository.saveToken(null, request, response);         // 清除旧 CSRF token
```

- **`getSession(false)`。** `false` 表示"没有就别创建"：有会话返回现有会话，没有返回 `null`。无参的 `getSession()` 与 `getSession(true)` 会在没有时自动创建新会话。此处判断"是否已存在会话"，获取 CSRF token 时通常已创建。
- **`changeSessionId()`。** 只能在已有会话上调用，所以先做 `null` 判断。登录前会话编号是 A，登录成功换成 B，旧编号 A 无法再访问登录后的会话，这就是防会话固定的具体实现。
- **`saveToken(null, ...)`。** 此处 `null` 的含义是清除旧 token；客户端需重新请求 CSRF 端点获取新 token 才能提交后续写操作。

管理接口的授权判断在过滤链中完成：

```java
if (user.getPrincipal() instanceof LoginIdentity identity
        && adminAccess.canAccessAdmin(identity)) {
    // 放行
}
```

- **`setContext` 与 `saveContext` 分工（Spring Security 6 变化）。** `setContext` 基于 `ThreadLocal`（默认 `MODE_THREADLOCAL` 策略）只对当前请求线程有效，请求结束线程归还线程池后即被清空；**Spring Security 6 默认改用 `SecurityContextHolderFilter`（取代旧版 `SecurityContextPersistenceFilter`），不再在请求结束时自动回写会话**，因此必须显式调用 `contextRepository.saveContext(context, request, response)` 写入 `HttpSession`，后续请求才能凭会话 Cookie 恢复身份。
- **`getPrincipal()` 返回 `Object`。** 取出后需用 `instanceof` 模式匹配确认类型并转型，匹配成功才可调用具体方法。语法见 [JDK 新特性 9.1 instanceof 模式匹配](../../Java基础语法/补充理解/JDK新特性.md#91-instanceof-模式匹配--jdk-16)。
- **即时撤权的前提。** 示例中的授权服务会在每次管理请求时读取最新的账号状态和角色。若仅依赖登录时保存的权限快照，修改数据库未必会立即影响已有会话。
- **认证与授权分离。** 登录只负责确认"是谁"，"能做什么"交给每次请求的权限判断，两者不可互相替代。

> [!WARNING] 会话内变更身份同样必须调用 `saveContext(...)`
> 不只是初次登录，凡是在已有会话中更新身份快照（例如多角色切换、刷新当前身份），都必须按上述 4 步重新写入 `SecurityContext` 并调用 `contextRepository.saveContext(context, request, response)`。
>
> 如果只调用了 `SecurityContextHolder.setContext(context)` 而漏掉 `saveContext(...)`，**本次请求依然会正常返回 `200`**（当前请求线程内能读到新身份），但下一次请求从 `HttpSession` 恢复出来的仍是修改前的旧身份，问题非常隐蔽。

**安全登出（彻底清理 3 步）：**

与登录写入对称，登出时依次清理线程上下文、CSRF token 与服务端会话，使旧 Cookie 立即失效（后续请求返回 `401`），接口返回 `204 No Content`：

```java
SecurityContextHolder.clearContext();                           // 1. 清空当前请求线程上下文
csrfTokenRepository.saveToken(null, request, response);         // 2. 清除旧 CSRF token
HttpSession session = request.getSession(false);
if (session != null) {
    session.invalidate();                                       // 3. 销毁服务端会话
}
```

> [!TIP] 当前身份查询接口（如 `GET /api/v1/me`）的两条防护习惯
> - **SQL 层只查必要列**：查询当前用户概况时显式省略 `password_hash` 等敏感字段，从持久层杜绝泄露。
> - **禁止响应缓存**：返回当前身份信息时附加 `Cache-Control: no-store`（如 `ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(profile)`），避免浏览器或中间代理缓存敏感数据。

#### 12.2.8 Security 配置中的 Lambda 与链式调用

配置方法统一是"传入一个配置对象，在 Lambda 里修改它"的形式（Lambda 语法、函数式接口与局部变量捕获规则见 [JDK 新特性 3. Lambda 表达式与函数式接口](../../Java基础语法/补充理解/JDK新特性.md#3-lambda-表达式与函数式接口--jdk-8)）：

```java
csrf(csrf -> csrf.csrfTokenRepository(csrfRepository))
```

- `->` 左边是参数，右边是要执行的代码。Spring 调用 `csrf(...)` 时把 CSRF 配置对象传进来，参数名可任意取（`csrf`、`settings` 都行）。
- 换名并展开方法体后含义不变：

```java
csrf(settings -> {
    settings.csrfTokenRepository(csrfRepository);
})
```

授权规则按"匹配哪些请求、应用什么规则"两部分读：

```java
.requestMatchers(HttpMethod.GET, "/health", "/csrf").permitAll()
.requestMatchers(HttpMethod.POST, "/login").permitAll()
.requestMatchers("/admin/**").access((authentication, context) -> { ... })
```

| 片段 | 作用 |
| --- | --- |
| `requestMatchers(...)` | 指定规则匹配的请求，可按路径和 HTTP 方法限定 |
| `.permitAll()` | 允许匿名访问，只跳过认证，不跳过 CSRF 校验 |
| `.access(...)` | 由传入的代码决定是否放行；Lambda 的两个参数分别是当前认证信息与请求上下文 |

- 规则按声明顺序匹配，先命中的规则生效，特殊路径放在通配规则之前。
- `permitAll` 只表示不需要登录身份，POST 等写操作仍要经过 CSRF 校验。
- `.access` 的 Lambda 负责给出放行决策，内部可取出 `principal` 并调用业务权限判断。

#### 12.2.9 access 权限判断的实现

```java
.access((authentication, context) -> {
    var user = authentication.get();
    boolean allowed = user != null
            && user.isAuthenticated()
            && user.getPrincipal() instanceof LoginIdentity identity
            && adminAccess != null
            && adminAccess.canAccessAdmin(identity);
    return new AuthorizationDecision(allowed);
})
```

这里有两层对象，不要混为一谈：

| 对象 | 取得方式 | 内容 |
| --- | --- | --- |
| 认证对象 `Authentication` | `authentication.get()` | Spring Security 的认证结果，记录是否已认证、权限集合 |
| `principal` | `user.getPrincipal()` | 项目自己的身份对象（如 `LoginIdentity`），含账号 ID 与当前角色 |

- `authentication` 参数是认证信息的提供者，调用 `get()` 才取得当前请求的认证对象。
- `&&` 自上而下短路：`user` 为 `null` 时不会调用 `isAuthenticated()`；只有 `getPrincipal()` 成功匹配为 `LoginIdentity`，最后才会用它调用业务权限判断。
- `new AuthorizationDecision(true)` 表示放行，请求继续进入 Controller；`false` 则在过滤链中被拦截。

#### 12.2.10 按状态码定位请求停留位置

请求先经过过滤链（CSRF 校验 → 认证 → 授权），放行后才进入 Controller（字段校验 → 业务逻辑）。联调时可根据状态码判断请求停在哪一步：

| 请求情形 | 状态码 | 停留位置 |
| --- | --- | --- |
| 提交登录漏传 CSRF token | 403 | 过滤链 CSRF 校验，登录方法未执行 |
| token 正确但请求 JSON 缺少必填字段 | 400 | Controller 的 `@Valid` 校验，Service 未执行 |
| 字段齐全但密码错误 | 401 | Service 凭证校验失败 |
| 未登录访问受保护接口 | 401 | 过滤链找不到已认证身份 |
| 已登录但角色不符访问受限接口 | 403 | 授权判断返回 false |

- **同一请求多处失败时，最先拦住的那步决定状态码。** 例如既漏传 CSRF token 又缺少密码，得到的是 403 而非 400——请求在过滤链就被拦下，还没走到字段校验。
- **排查顺序与请求路径一致**：先看是否 403（CSRF 或授权），再看 400（参数校验），最后看 401（凭证）。

#### 12.2.11 SecurityContextHolder 与 UsernamePasswordAuthenticationToken 机制详解

> [!NOTE] 一句话分工
> **`SecurityContextHolder`** 是存放当前请求认证信息的**线程级容器**；**`UsernamePasswordAuthenticationToken`** 是承载用户名/密码认证数据的**载体**（`Authentication` 接口的常用实现）。
>
> 整个认证流程的终点，就是把校验通过后的已认证 Token 放入 `SecurityContextHolder` 中。

##### 1. `SecurityContextHolder`：线程级容器与 `ThreadLocal` 生命周期

`SecurityContextHolder` 默认采用 `MODE_THREADLOCAL` 策略，通过 `ThreadLocal` 把 `SecurityContext` 绑定到当前处理请求的线程上。

- **同请求免传参**：在一次 HTTP 请求的整条调用链（Filter → Controller → Service）中，任意位置都能读取当前身份，无需将用户对象作为参数层层传递。
- **生命周期边界**：`ThreadLocal` 仅存活于当前请求线程。请求结束后过滤器会清空上下文、线程归还线程池，下一次请求到来时上下文默认为空——**这就是“只设了上下文却跨请求失效”的根源**。

| 核心 API | 作用 | 使用时机 |
| --- | --- | --- |
| `getContext()` | 获取当前线程绑定的 `SecurityContext` | 读取当前认证信息（不推荐直接原地覆盖写入） |
| `createEmptyContext()` | 创建一个全新的空 `SecurityContext` | 手动写入认证信息前创建干净容器 |
| `setContext(context)` | 将上下文绑定到当前线程 | 认证成功或自定义过滤器解析 Token 后写入 |
| `clearContext()` | 清除当前线程的上下文 | 安全登出或请求结束清理线程状态，防线程池串号 |

> [!TIP] 写入时优先用 `createEmptyContext()` 而非 `getContext().setAuthentication(...)`
> 直接修改现有 `SecurityContext` 实例在多线程/并发场景下存在竞态风险；先创建全新空容器、装入 `Authentication`，再整体调用 `setContext(context)` 替换引用，是 Spring Security 官方推荐的线程安全写法。

---

##### 2. `UsernamePasswordAuthenticationToken`：未认证（问题）vs 已认证（答案）

该类封装了 `principal`（主体）、`credentials`（凭证）、`authorities`（权限集）与 `authenticated`（是否已认证）四个要素，并用**两组构造方式**严格区分认证前后的语义：

```java
// ① 未认证（两参构造器 / unauthenticated）：isAuthenticated() == false
var unauthenticated = UsernamePasswordAuthenticationToken.unauthenticated(username, rawPassword);

// ② 已认证（三参构造器 / authenticated）：isAuthenticated() == true，验完擦除凭证
var authenticated = UsernamePasswordAuthenticationToken.authenticated(userDetails, null, authorities);
```

> [!IMPORTANT] 核心心智模型：“问题”与“答案”
> 未认证的 Token 是**“问题”**（客户端提交的待校验账号密码），已认证的 Token 是**“答案”**（校验通过后附带完整用户对象与权限的结果）。认证管理器（`AuthenticationManager`）的职责，就是把“问题”转化为“答案”。

以标准表单登录为例，二者协作链路如下：

```text
客户端提交 username / password
  └─▶ UsernamePasswordAuthenticationFilter 拦截并构造未认证 Token (authenticated=false)
        └─▶ AuthenticationManager.authenticate(token) → 委托 DaoAuthenticationProvider 查库并验密
              └─▶ 返回已认证 Token (principal=UserDetails, credentials=null, authorities, authenticated=true)
                    └─▶ 写入 SecurityContextHolder（后续授权判断、@PreAuthorize、@AuthenticationPrincipal 均从此读取）
```

---

##### 3. 自定义认证手动写入上下文（JWT / 短信 / 第三方登录）

当业务不走内置表单登录（如自定义登录接口、JWT 鉴权、短信验证码或第三方登录）时，需要在业务层校验通过后，手动构建已认证 Token 并写入当前线程上下文：

```java
// 1. 业务校验通过后，加载完整用户对象
UserDetails user = userDetailsService.loadUserByUsername(username);

// 2. 构造已认证 Token（credentials 置 null，避免内存中留存凭证）
var auth = UsernamePasswordAuthenticationToken.authenticated(user, null, user.getAuthorities());

// 3. 创建空上下文并绑定到当前线程
SecurityContext context = SecurityContextHolder.createEmptyContext();
context.setAuthentication(auth);
SecurityContextHolder.setContext(context);
```

> [!WARNING] 自定义认证最容易踩的 2 个陷阱
> - **`principal` 误传用户名字符串**：若写成 `authenticated(username, null, authorities)`，`getPrincipal()` 返回的是 `String`。下游 `@PreAuthorize` 或业务代码按 `UserDetails` / 自定义用户对象强转时，会直接抛出 `ClassCastException`。应始终放入完整用户对象。
> - **忽略 `ThreadLocal` 的单次请求边界**：在登录接口里只调 `setContext(context)` 而不做跨请求持久化，本次请求线程结束即失效；下一次请求到达时上下文为空，所有受保护接口与 `@PreAuthorize` 均会拒绝访问。

---

##### 4. 跨请求保持认证的两种架构路径：有状态 Session vs 无状态 JWT

认证语境下的**“状态”**，指的是**服务端是否单独记一份会话账本**（记录当前谁在线、角色是什么）。既然 `ThreadLocal` 无法自动跨请求存活，不同架构需要在下一次请求到达时通过对应机制恢复上下文：

- **有状态（Stateful，如 Session）**：**服务端记账**。客户端只保存无业务含义的会话编号（如 `JSESSIONID`），真实身份保存在服务端，每次请求凭编号查表还原。
- **无状态（Stateless，如纯 JWT）**：**服务端不记账**。服务端把用户标识、角色与过期时间直接写入令牌并用密钥签名发给客户端，任意节点只要验签通过且未过期即直接放行。

| 维度 | 有状态（Session 模式） | 无状态（JWT 模式） |
| --- | --- | --- |
| 跨请求恢复机制 | 登录或改身份时显式存入 `HttpSession`，后续请求由过滤链凭 Cookie 自动恢复 | 不依赖 Session，每个请求由自定义过滤器解析 JWT，验签并重建上下文 |
| 核心优劣权衡 | **控制力强**（登出/撤权/切角色可立刻生效）；多机扩容时需借助 Redis 等共享会话 | **天生适合多机集群**、不占服务端内存；但**凭证发出去在过期前收不回来**（强行做即时吊销需维护黑名单，又退回有状态） |
| 会话策略与 CSRF | 保留服务端 Session 与 CSRF 防护 | `SessionCreationPolicy.STATELESS`，无 Cookie 依赖时通常关闭 CSRF |
| 典型场景 | 同源部署的浏览器 Web 系统（含前后端分离的后台管理）/ 需支持即时登出、撤权与切角色 | 原生 App、小程序等无 Cookie 客户端 / 跨域多端接入 / 不便共享会话的多机集群 |

> [!IMPORTANT] 破除常见误区：“前后端分离” ≠ “不能用 Session”
> 前后端分离只指交互形态（前端发 JSON、后端返回 JSON，不渲染 HTML 模板），关闭的只是服务端网页表单登录页，而非 Session 认证机制。
>
> 只要是**同源部署的浏览器 Web 系统**（例如通过 Nginx 将前后端代理在同一域名下），**JSON 接口 + `HttpOnly` Cookie Session + CSRF** 就是非常规范且安全的方案。

**选型权衡：同源 Web 系统为何常优先选 Session + Cookie？**

- **即时失效更自然**：纯无状态 JWT 在过期前难以主动吊销，若要实现“立即登出 / 立即撤权 / 立即切角色”，往往仍需加 Redis 黑名单——绕一圈又变回“有状态”。服务端 Session 调用 `session.invalidate()` 或覆盖上下文即可即时生效，单机阶段零额外依赖。
- **更防 XSS 窃取凭证**：JWT 存放在前端 `localStorage` 时，一旦页面被注入恶意脚本就会直接被读走；Session ID 放在 `HttpOnly` + `SameSite=Lax` 的 Cookie 里，前端 JS 无法读取，再配合 CSRF token 防跨站伪造，安全边界更稳固。
- **单体零依赖，集群可平滑演进**：首版单实例使用内置 Session 无需引入外部组件；未来扩展多机部署时，接入 `spring-session-data-redis` 即可将会话托管至 Redis，业务代码几乎无需改动。

**有状态（Session 模式）的端到端 4 步恢复闭环：**

Spring Security 6 默认用 `SecurityContextHolderFilter` 取代了旧版 `SecurityContextPersistenceFilter`，**不再在请求结束时自动把上下文写回 Session**。手动登录或切换角色后，必须通过官方 `SecurityContextRepository.saveContext(context, request, response)` 显式持久化（不要手写 `session.setAttribute(...)` 绕开框架约定）：

```text
1. 登录存盘：saveContext(...) 写入服务端 Session → 容器生成 JSESSIONID 并下发 Set-Cookie (HttpOnly; SameSite=Lax)
2. 自动带回：浏览器后续每次向同源后端发 JSON 请求，自动附上 Cookie: JSESSIONID=...（无需前端手拼 Authorization 头）
3. 自动还原：请求进入 Security 过滤链，HttpSessionSecurityContextRepository 按 JSESSIONID 取出 SecurityContext 放入当前线程
4. 下游直用：授权过滤器直接判定权限（未登录拦 401），Controller 通过 @AuthenticationPrincipal 自动注入身份对象
```

**无状态（JWT 模式）：**

在 Security 过滤链中注册继承自 `OncePerRequestFilter` 的自定义过滤器，每次请求解析 Header 中的 JWT，校验通过后重建已认证 `UsernamePasswordAuthenticationToken` 并写入当前线程上下文：

```java
public class JwtAuthFilter extends OncePerRequestFilter {
    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                    FilterChain chain) throws ServletException, IOException {
        String token = resolveBearerToken(request);
        if (token != null && jwtService.isValid(token)
                && SecurityContextHolder.getContext().getAuthentication() == null) {
            UserDetails user = userDetailsService.loadUserByUsername(jwtService.extractSubject(token));
            var auth = UsernamePasswordAuthenticationToken.authenticated(user, null, user.getAuthorities());
            SecurityContext context = SecurityContextHolder.createEmptyContext();
            context.setAuthentication(auth);
            SecurityContextHolder.setContext(context);
        }
        chain.doFilter(request, response);
    }
}
```

> [!WARNING] 自定义 JWT 认证必须用 `OncePerRequestFilter`，不能用 Spring MVC 拦截器
> Spring Security 过滤器链运行在 `DispatcherServlet` **之前**，而 Spring MVC 的 `HandlerInterceptor` 运行在 `DispatcherServlet` **之后**。
>
> 如果把解析 JWT 与写入 `SecurityContextHolder` 放进 MVC 拦截器，执行时机已晚于 Security 过滤链的鉴权阶段，路由授权规则与 `@PreAuthorize` 都将无法生效。

---

#### 12.2.12 自定义 Security 过滤器：执行位置与重复注册

**执行顺序**：Security 过滤器链在 `DispatcherServlet` 之前运行，关键节点如下：

```text
SecurityContextHolderFilter   从 HttpSession 恢复上一次的登录态（请求一开始就已认证）
        ↓
自定义过滤器                  账号状态、租户、灰度等逐请求校验
        ↓
AuthorizationFilter           按路径与角色授权，不通过交给 EntryPoint 或 AccessDeniedHandler
```

`SecurityContextHolderFilter` 是框架内置的过滤器，配置 `.securityContext(...)` 后自动运行，不需要手写。它在一次请求的“一进一出”里各做一件事：

- **进入时**：按 `HttpSessionSecurityContextRepository` 拿着 `JSESSIONID` 去服务端 Session 取出上次保存的 `SecurityContext`，放进当前线程的 `SecurityContextHolder`（`ThreadLocal`）。它默认**延迟加载**——真正有代码调用 `getAuthentication()` 时才去读 Session。
- **离开时**：在 `finally` 中 `clearContext()` 清空当前线程，避免线程池复用时把上一个用户的身份串给下一个请求（生命周期细节见 12.2.11 第 1 节）。

这决定了自定义卡口的位置：必须排在它**之后**，才读得到 `LoginIdentity`；排在 `AuthorizationFilter` **之前**，清空身份后授权关才会统一返回 401。

**链是嵌套调用，不是顺序执行**：每个过滤器都在 `filterChain.doFilter(...)` 处“停住”，把请求交给下一层；等后面的过滤器与 Controller 全部执行完、原路返回，才继续跑自己 `doFilter` 后面的代码：

```text
门 A（SecurityContextHolderFilter）  挂上登录态 → doFilter(...) ─┐
门 B（ActiveAccountFilter）        读登录态查库 → doFilter(...) ─┤
门 C（AuthorizationFilter）        校验权限   → doFilter(...) ─┤
Controller / Service               执行业务                      │
  ← 逐层返回 ───────────────────────────────────────────────────┘
门 A finally：clearContext()
```

因此 `clearContext()` 写在 `finally` 里，一定在整条请求处理完之后才执行；而门 B 提前清空上下文后，门 C 看到的就是匿名身份，直接按未认证返回 401。Servlet Filter、Spring MVC 拦截器（`preHandle` / `postHandle` / `afterCompletion`）、AOP 切面都是同一套“先进后出”的模型。

**为什么“已登录但账号被停用”会返回 403**：`SecurityContextHolderFilter` 先把会话恢复成“已认证”，到了 `AuthorizationFilter`，按库中实时状态判断为不通过。框架只看到“已认证 + 不满足条件”，于是按“权限不足”走 `AccessDeniedHandler` 返回 403。语义上这属于“登录已失效”，应返回 401。

**卡口写法**：在授权之前检查账号状态，失效就当场清空上下文并销毁会话，后续过滤器自然按匿名处理，统一落到 `AuthenticationEntryPoint`：

```java
public class ActiveAccountFilter extends OncePerRequestFilter {   // 不加 @Component

    private final ObjectProvider<AppUserMapper> appUserMapperProvider;

    public ActiveAccountFilter(ObjectProvider<AppUserMapper> appUserMapperProvider) {
        this.appUserMapperProvider = appUserMapperProvider;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        if (authentication != null
                && authentication.isAuthenticated()
                && authentication.getPrincipal() instanceof LoginIdentity identity) {
            AppUserMapper mapper = appUserMapperProvider.getIfAvailable();
            if (mapper != null
                    && !Integer.valueOf(1).equals(mapper.selectAccountStatusById(identity.userId()))) {
                SecurityContextHolder.clearContext();          // 没收通行证
                HttpSession session = request.getSession(false);
                if (session != null) {
                    session.invalidate();                      // 旧会话作废，避免下次又被恢复
                }
            }
        }
        filterChain.doFilter(request, response);               // 无论是否清理都要交棒
    }
}
```

注册时在安全配置里 `new` 出来放进链中：`http.addFilterBefore(new ActiveAccountFilter(appUserMapperProvider), AuthorizationFilter.class);`

> [!warning] 自定义 Security 过滤器不要贴 `@Component`
> 贴上 `@Component` 后，Spring Boot 会把容器中的 `Filter` Bean **再注册进外层的 Servlet 容器过滤器链**；随后 `addFilterBefore(...)` 又把它加进 Security 链，同一个请求就会跑两遍。
>
> 只在 Security 链中生效的过滤器**不加 `@Component`**，在安全配置里 `new` 出来交给 `addFilterBefore` / `addFilterAfter` 注册即可。普通全局过滤器（如 TraceId）贴 `@Component` 是正常做法，区别只在于“挂在哪条链上”。

**三个易错点**：

- 漏写 `filterChain.doFilter(request, response)` 时，请求停在该过滤器，前端只能收到空白响应。
- 判断条件要同时满足 `authentication != null`、`isAuthenticated()`、`principal instanceof LoginIdentity`；匿名请求的 principal 是字符串 `"anonymousUser"`，直接强转会抛 `ClassCastException`。
- 用 `ObjectProvider<AppUserMapper>` 而不是直接注入：无数据库的本地启动模式下 Bean 不存在，`getIfAvailable()` 返回 `null`，可以安全跳过。

---

### 12.3 ProblemDetail：标准化错误响应（RFC 7807）

```java
@ExceptionHandler(BusinessException.class)
public ProblemDetail handleBusiness(BusinessException e) {
    ProblemDetail pd = ProblemDetail.forStatusAndDetail(HttpStatus.BAD_REQUEST, e.getMessage());
    pd.setType(URI.create("https://api.example.com/errors/business"));
    pd.setTitle("业务异常");
    pd.setProperty("code", e.getCode());
    pd.setProperty("timestamp", Instant.now());
    return pd;
}
```

**响应示例：**
```json
{
  "type": "https://api.example.com/errors/business",
  "title": "业务异常",
  "status": 400,
  "detail": "用户不存在",
  "code": 10001,
  "timestamp": "2024-01-15T08:30:00Z"
}
```

> **选型建议**：内部系统继续使用自定义 `Result<T>` 统一包裹；对外暴露的 OpenAPI 推荐使用 `ProblemDetail` 符合 RFC 规范。

#### 12.3.1 过滤器层的 401 / 403 为什么绕过全局异常处理

Spring Security 的过滤器链在 `DispatcherServlet` **之前**执行。未认证或无权限时，`ExceptionTranslationFilter` 直接在链里终止请求，请求根本没进 DispatcherServlet，`@RestControllerAdvice` 的 `HandlerExceptionResolver` 也就不会运行。所以业务异常、校验失败、404 都有统一 JSON，而 401 / 403 的响应体往往是空的。

| 情形 | 触发条件 | 默认处理器 | 默认结果 |
| --- | --- | --- | --- |
| 未登录、凭证无效或已过期 | 匿名访问受保护资源 | `AuthenticationEntryPoint#commence` | 401 |
| 已登录但权限不足；CSRF 校验失败 | 角色/权限不匹配 | `AccessDeniedHandler#handle` | 403 |
| 已登录但账号已被停用 | 会话仍是“已认证”，授权阶段按库中状态判定不通过 | `AccessDeniedHandler#handle` | 403（语义错位，应在授权前清空上下文，见 12.2.12） |

要让“门口保安”也返回同样的 JSON 结构，实现这两个接口并在 `exceptionHandling` 里注册（一个类可以同时 `implements` 多个接口，但只能 `extends` 一个类）：

```java
@Component
@RequiredArgsConstructor
public class ApiSecurityErrorHandler implements AuthenticationEntryPoint, AccessDeniedHandler {

    private final ObjectMapper objectMapper;
    private final Clock clock;

    @Override
    public void commence(HttpServletRequest request, HttpServletResponse response,
                         AuthenticationException authException) throws IOException {
        writeError(response, ErrorCode.AUTHENTICATION_REQUIRED);
    }

    @Override
    public void handle(HttpServletRequest request, HttpServletResponse response,
                       AccessDeniedException accessDeniedException) throws IOException {
        writeError(response, ErrorCode.ACCESS_DENIED);
    }

    private void writeError(HttpServletResponse response, ErrorCode errorCode) throws IOException {
        response.setStatus(errorCode.getHttpStatus().value());
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        response.setCharacterEncoding(StandardCharsets.UTF_8.name());
        var body = ApiErrorResponse.of(errorCode, errorCode.getDefaultMessage(), clock.instant());
        response.getWriter().write(objectMapper.writeValueAsString(body));
    }
}
```

```java
http.exceptionHandling(ex -> ex
        .authenticationEntryPoint(apiSecurityErrorHandler)
        .accessDeniedHandler(apiSecurityErrorHandler));
```

- 手写响应的三个设置缺一不可：`setStatus` 决定 401/403，`setContentType` 让前端按 JSON 解析，`setCharacterEncoding` 避免中文提示乱码。
- 与全局异常处理的分工：**过滤器层**用入口点/拒绝处理器输出 401、403；**进入 DispatcherServlet 之后**的业务异常、校验失败、404 才交给 `@RestControllerAdvice`。两者共用同一套 `ApiErrorResponse` 结构，前端只需按一套规则解析。
- Jackson 3（Spring Boot 4）的 `ObjectMapper` 包名是 `tools.jackson.databind.ObjectMapper`；Spring Boot 3 及更早版本是 `com.fasterxml.jackson.databind.ObjectMapper`，迁移时注意导入来源。

> [!WARNING] 单例 Bean 里不要存 `request` / `response`
> `@Component` 默认是单例，整个应用只有一个对象却要同时处理成百上千个请求。把 `HttpServletRequest` / `HttpServletResponse` 写成字段，会被并发请求互相覆盖，也可能长期持有请求对象造成泄漏；它们只能在**每次调用时作为方法参数传入**，用完即弃。
> 确实需要在其他方法里拿当前请求时，用 `RequestContextHolder.getRequestAttributes()` 或在方法签名上注入，不要存成字段。
> 另外，实现接口的方法必须把参数列表写全（少一个参数就不是同一个方法签名，编译不通过），但方法体里可以只用其中一部分：这里只用 `response` 写回 JSON，`request` 与异常对象不使用完全合法；异常信息也刻意不回传前端，避免泄露鉴权细节。

---

### 12.4 原生镜像（GraalVM）

```bash
# Gradle
./gradlew bootBuildImage

# 编译为原生可执行文件，启动毫秒级，内存占用极低
# 适合 Serverless、CLI 工具、边缘计算场景
```

---

## 十三、性能优化与日志体系

### 13.1 **日志配置与调优**

容器里日志往哪写、`docker logs` 怎么取见 [Docker 9. 监控、日志与排障](../../../../云原生/Docker/Docker.md#9-监控日志与排障)。

#### 13.1.1 **YAML 配置**

```yaml
logging:
  level:
    root: info
    com.example.demo: debug
    com.example.demo.mapper: trace  # 打印 SQL
  pattern:
    console: "%d{yyyy-MM-dd HH:mm:ss.SSS} [%thread] [%X{traceId}] %-5level %logger{36} - %msg%n"
  file:
    name: logs/app.log
  logback:
    rollingpolicy:
      max-file-size: 10MB
      max-history: 30
```

---

#### 13.1.2 **XML配置**

> [!WARNING]
> 上述 `YAML` 配置未开启异步日志，高并发下同步刷盘会阻塞业务线程。生产环境需额外创建 `src/main/resources/logback-spring.xml`，用 `AsyncAppender` 包装 `RollingFileAppender`（如下），`YAML` 与 `XML` 会**自动合并生效**

```xml
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
    <!--
        功能：引入 Spring Boot 预设的日志配置
        效果：定义了 CONSOLE_LOG_PATTERN、FILE_LOG_PATTERN 等基础变量
        注意：后续自定义的 appender 可直接复用 ${CONSOLE_LOG_PATTERN} 等占位符
    -->
    <include resource="org/springframework/boot/logging/logback/defaults.xml" />

    <!-- ==================== 1. 控制台输出 Appender ==================== -->
    <!--
        作用：将日志实时打印到终端（IDE / 容器标准输出）
        场景：开发调试、容器日志收集（如 K8s 的 kubectl logs）
    -->
    <appender name="CONSOLE" class="ch.qos.logback.core.ConsoleAppender">
        <encoder>
            <!-- 复用 Spring Boot 默认的控制台格式，包含时间、线程、日志级别等 -->
            <pattern>${CONSOLE_LOG_PATTERN}</pattern>
            <!-- 指定字符集，避免中文乱码 -->
            <charset>${CONSOLE_LOG_CHARSET}</charset>
        </encoder>
    </appender>

    <!-- ==================== 2. 文件输出 Appender ==================== -->
    <!--
        作用：将日志持久化到磁盘文件
        关键特性：支持文件滚动（按大小和时间切割）、自动归档
    -->
    <appender name="FILE" class="ch.qos.logback.core.rolling.RollingFileAppender">
        <encoder>
            <!-- 复用 Spring Boot 默认的文件格式（如无特殊要求，维持统一风格） -->
            <pattern>${FILE_LOG_PATTERN}</pattern>
            <charset>${FILE_LOG_CHARSET}</charset>
        </encoder>

        <!-- 当前日志文件路径：若 YAML 未定义 LOG_FILE，则回退到 logs/app.log -->
        <file>${LOG_FILE:-logs/app.log}</file>

        <!-- 滚动策略：按时间 + 大小双重触发（推荐替代纯 SizeBased 或 TimeBased） -->
        <rollingPolicy class="ch.qos.logback.core.rolling.SizeAndTimeBasedRollingPolicy">
            <!-- 归档文件命名格式：按日期分目录，并用 %i 区分同一日期的多个文件 -->
            <fileNamePattern>${LOG_FILE}.%d{yyyy-MM-dd}.%i.log</fileNamePattern>
            <!-- 单个日志文件最大容量：默认 10MB，超过则触发滚动 -->
            <maxFileSize>${LOG_FILE_MAX_SIZE:-10MB}</maxFileSize>
            <!-- 归档文件保留天数：默认 30 天，过期自动清理，防止磁盘爆满 -->
            <maxHistory>${LOG_FILE_MAX_HISTORY:-30}</maxHistory>
        </rollingPolicy>
    </appender>

    <!-- ==================== 3. 异步文件输出 Appender ==================== -->
    <!--
        作用：将 FILE Appender 改造为异步写入（生产者-消费者模型）
        意义：解耦业务线程和磁盘 I/O，高并发下可显著降低接口 RT（响应时间）
        警告：若此处不配置，同步刷盘会成为性能瓶颈（生产必备）
    -->
    <appender name="ASYNC_FILE" class="ch.qos.logback.classic.AsyncAppender">
        <!-- 引用已定义好的 FILE Appender，作为实际写入的“消费者” -->
        <appender-ref ref="FILE" />

        <!-- 阻塞队列容量：512 条日志。过大浪费内存，过小容易丢弃日志，建议 256~1024 -->
        <queueSize>512</queueSize>

        <!--
            丢弃阈值：0 表示队列满时永不丢弃日志（会阻塞业务线程等待队列腾出空间）
            默认策略是丢弃 TRACE/DEBUG/INFO，此处设为 0 是为了保护 ERROR 级日志必达
            注意：若极端流量下经常阻塞，可调大 queueSize 或调高阈值，需压测决定
        -->
        <discardingThreshold>0</discardingThreshold>
    </appender>

    <!-- ==================== 4. 根日志级别与 Appender 绑定 ==================== -->
    <!--
        说明：根级别（root）控制全局日志输出门限
        注意：若需针对特定包微调，在 application.yml 中配置 logging.level 即可覆盖此处的 INFO
    -->
    <root level="INFO">
        <!-- 开发/调试时保留控制台输出，方便实时查看 -->
        <appender-ref ref="CONSOLE" />
        <!-- 生产环境建议启用异步文件，替代同步 FILE（可注释掉 CONSOLE 减少 I/O） -->
        <appender-ref ref="ASYNC_FILE" />
    </root>
</configuration>
```

保存到 `src/main/resources/logback-spring.xml`，直接就能跑。YAML 里的 `logging.file.name` 和 `rollingpolicy` 会自动生效（通过 `${LOG_FILE}` 等占位符读取），不需要重复配置。

---

#### 13.1.3 **日志使用规范：**

```java
@Slf4j
@Service
public class UserService {
    public void doSomething(Long userId) {
        log.debug("调试: {}", variable);   // 占位符，比字符串拼接高效
        log.info("业务: userId={}", userId);
        log.error("错误: {}", e.getMessage(), e);  // 最后一个参数传异常对象，打印堆栈
    }
}
```

> [!note] 日志级别从低到高分为:
> **TRACE < DEBUG < INFO < WARN < ERROR**
> (SLF4J（Spring Boot 默认）不包含 FATAL)，Logback 将严重错误归入 ERROR
> Spring Boot 默认打印 INFO 及以上级别

**为什么用 `Logger` 而不是 `System.out.println`**

| 维度 | `System.out.println` | `Logger`（SLF4J + Logback） |
| --- | --- | --- |
| 元信息 | 只有内容本身 | 自带时间、线程、类名、日志级别 |
| 级别控制 | 没有 | TRACE～ERROR 分级，线上只留 INFO/ERROR |
| 输出目标 | 仅控制台 | 控制台、文件、按天归档、异步 Appender |
| 线上开关 | 只能改代码重发 | 配置或 Actuator 实时调整 |
| 性能 | 内部同步锁，高并发容易成为瓶颈 | 支持异步 Appender，`{}` 占位符按需拼接 |

- 手写 `private static final Logger log = LoggerFactory.getLogger(Xxx.class);` 与类上贴 `@Slf4j` **完全等价**：Lombok 在编译期生成的就是这一行，日志名取自当前类名，所以两种写法的输出归属一致。
- 用 `{}` 占位符而不是 `+` 拼接：级别不足时连字符串都不会创建。
- 要打印堆栈，异常对象必须作为**最后一个参数**传入（`log.error("未预期异常", e)`）；写成 `log.error("未预期异常：" + e.getMessage())` 只有一行消息，堆栈丢失。

> [!TIP]
> **生产技巧**：通过 Actuator `/actuator/loggers` 实时调整日志级别，无需重启排查线上问题
>
> ```yaml
> management:
>   endpoints:
>     web:
>       exposure:
>         include: loggers
> ```

---

#### 13.1.4 MDC 自定义日志字段

- **场景**：每条日志自动携带用户 ID、请求 ID、IP 等业务字段。
- **原理**：MDC（Mapped Diagnostic Context）是基于 `ThreadLocal` 的线程本地存储，请求入口放数据，日志打印时自动填充占位符，请求结束清除。
- **使用示例（Filter 统一注入）：**

```java
@WebFilter("/*")
public class LogFilter implements Filter {
    @Override
    public void doFilter(ServletRequest request, ServletResponse response, FilterChain chain) {
        try {
            MDC.put("reqId", UUID.randomUUID().toString().replace("-", ""));
            MDC.put("ip", request.getRemoteAddr());
            chain.doFilter(request, response);
        } finally {
            MDC.clear();  // 必须清除，防止线程复用污染
        }
    }
}
```

- **日志配置占位符：**

```xml
<pattern>%d{yyyy-MM-dd HH:mm:ss.SSS} [%X{reqId}] [%X{ip}] %-5level %logger{36} - %msg%n</pattern>
```

- **关键点：**

| 要点 | 说明 |
| ------ | ------ |
| 占位符 | `%X{key}`，key 与 `MDC.put` 保持一致 |
| 清除 | 必须 `MDC.clear()`，否则线程复用导致日志串了 |
| 子线程 | MDC 基于 ThreadLocal，子线程默认丢失，需手动传递 `MDC.getCopyOfContextMap()`（跨线程上下文与事务边界见 [JDK 新特性 17.2](../../Java基础语法/补充理解/JDK新特性.md#172-并行流共享状态与事务)） |
| 已有工具 | Spring Cloud Sleuth / Micrometer Tracing 会自动注入 traceId，无需手动编写 |

---

#### 13.1.5 TraceId 注入（让日志中的 `%X{traceId}` 生效）

```java
@WebFilter("/*")
public class TraceFilter implements Filter {
    @Override
    public void doFilter(ServletRequest request, ServletResponse response, FilterChain chain) {
        try {
            MDC.put("traceId", UUID.randomUUID().toString().replace("-", ""));
            chain.doFilter(request, response);
        } finally {
            MDC.clear();  // 必须清除，防止线程复用污染
        }
    }
}
```

---

### 13.2 性能优化速查表（★ v4.0 重构）

索引设计、回表与索引失效的判定依据见 [MySQL 4. 索引基础](../../../../云原生/数据库与中间件/MySQL/基础知识/MySQL.md#4-索引基础)。

#### 13.2.1 启动优化

| 优化项 | 配置 | 说明 |
| -------- | ------ | ------ |
| 懒初始化 | `spring.main.lazy-initialization=true` | 开发环境加速启动，**生产禁用** |
| AOT 处理 | `./gradlew bootBuildImage` | GraalVM 原生镜像，启动毫秒级 |

#### 13.2.2 请求优化

| 优化项 | 配置 | 说明 |
| -------- | ------ | ------ |
| HTTP 压缩 | `server.compression.enabled=true` | 减少传输体积 |
| JSON 忽略 null | `spring.jackson.default-property-inclusion=non_null` | 减少响应体大小 |
| 连接池调优 | HikariCP `maximum-pool-size=20` | 微服务内网/SSD 场景固定 20 左右，不建议公式化（原 PostgreSQL 公式已过时） |
| 虚拟线程 | `spring.threads.virtual.enabled=true`（Spring Boot 3.2+） | Java 21 轻量级并发，原理与适用边界见 [JDK 新特性 16. 虚拟线程](../../Java基础语法/补充理解/JDK新特性.md#16-虚拟线程--jdk-21) |

#### 13.2.3 JVM 与容器优化

| 优化项 | 配置 | 说明 |
| -------- | ------ | ------ |
| 容器内存感知 | `-XX:MaxRAMPercentage=75.0` | **注意**：Java 10+/8u191+ 已默认开启 `UseContainerSupport`，无需显式声明 |
| 优雅停机 | `server.shutdown=graceful` + `spring.lifecycle.timeout-per-shutdown-phase=30s` | K8s 滚动更新零停机 |
| 随机数优化 | `-Djava.security.egd=file:/dev/./urandom` | 容器内加速随机数生成 |

---

### 13.3 优雅停机实践（★ v4.0 新增）

```yaml
server:
  shutdown: graceful

spring:
  lifecycle:
    timeout-per-shutdown-phase: 30s  # 等待 in-flight 请求处理完毕的最大时间
```

**K8s 配合配置：**

```yaml
spec:
  template:
    spec:
      terminationGracePeriodSeconds: 60  # 必须大于 timeout-per-shutdown-phase
      containers:
        - name: app
          lifecycle:
            preStop:
              exec:
                command: ["sh", "-c", "sleep 10"]  # 给负载均衡器摘除流量留出时间
```

> **原理**：收到 SIGTERM 后，Spring Boot 停止接收新请求，等待已有请求处理完毕或超时后关闭容器。`preStop` 钩子确保在停止前负载均衡器已将该 Pod 从服务列表中移除。

---

### 13.4 数据层与缓存优化（★ v4.0 新增）

#### 13.4.1 HikariCP 连接池调优

```yaml
spring:
  datasource:
    hikari:
      maximum-pool-size: 20           # 内网/SSD 场景固定 20 左右
      minimum-idle: 10
      connection-timeout: 3000        # 获取连接超时，快速失败
      idle-timeout: 300000
      max-lifetime: 1800000
      leak-detection-threshold: 10000 # 🌟 超过 10 秒打印堆栈，定位慢 SQL 和长事务
```

#### 13.4.2 多级缓存（Caffeine + Redis）

```yaml
spring:
  cache:
    type: redis
    caffeine:
      spec: maximumSize=1000,expireAfterWrite=60s
```

```java
@Cacheable(value = "users", key = "#id", cacheManager = "caffeineCacheManager")
public User getById(Long id) { ... }
```

#### 13.4.3 事务与 SQL 超时控制

```java
@Transactional(timeout = 3)   // 强制 3 秒超时回滚
public void updateOrder() { ... }
```

```yaml
spring:
  jdbc:
    template:
      query-timeout: 5         # 全局 SQL 超时兜底
```

慢查询的定位路径、`EXPLAIN` 读法与索引失效的实际排查步骤见 [MySQL 17. 慢 SQL 优化流程](../../../../云原生/数据库与中间件/MySQL/基础知识/MySQL.md#17-慢-sql-优化流程)。

---

### 13.5 可观测性监控指标（★ v4.0 新增）

| 指标 | Prometheus 表达式 | 告警阈值 |
|------|-------------------|---------|
| GC 停顿 | `jvm_gc_pause_seconds_max` | > 200ms |
| Tomcat 线程繁忙率 | `tomcat_threads_busy / tomcat_threads_max` | > 80% |
| 连接池活跃数 | `hikaricp_connections_active` | 接近 maximum-pool-size |

---

## 十四、全栈贯通案例

### 14.1 可线上运行的完整项目（Boot + MySQL + AI + Docker）

#### 请求处理时序图（Mermaid）

```mermaid
sequenceDiagram
    participant Client
    participant TraceIdFilter
    participant Controller
    participant Service
    participant Mapper
    participant AI
    participant Redis

    Client->>TraceIdFilter: HTTP Request
    TraceIdFilter->>TraceIdFilter: MDC.put(traceId)
    TraceIdFilter->>Controller: 转发请求
    Controller->>Controller: @Valid 校验
    Controller->>Service: DTO -> Entity
    Service->>Redis: @Cacheable 查缓存
    alt 缓存命中
        Redis-->>Service: 返回缓存数据
    else 缓存未命中
        Service->>Mapper: 查询数据库
        Mapper-->>Service: 返回 Entity
        Service->>AI: 调用 AI API
        AI-->>Service: 返回 AI 结果
        Service->>Redis: 写入缓存
    end
    Service->>Service: Entity -> VO (MapStruct)
    Service-->>Controller: 返回 VO
    Controller->>Controller: 封装 Result<T>
    Controller-->>TraceIdFilter: 返回响应
    TraceIdFilter->>TraceIdFilter: MDC.clear()
    TraceIdFilter-->>Client: HTTP Response + traceId Header
```

#### 技术栈组合

| 层级 | 技术 | 说明 |
|------|------|------|
| 基础框架 | Spring Boot 3.x + Java 21 | LTS 长期支持，虚拟线程支持 |
| 数据层 | MySQL 8.0 + MyBatis-Plus 3.5.x + HikariCP | 标准 CRUD，复杂查询用 XML |
| 数据层（备选）| Spring Data JPA | 简单单表、快速原型 |
| 缓存 | Redis + Spring Cache | 热点数据缓存 |
| 外部服务 | RestClient / WebClient | AI 大模型 API |
| DTO 转换 | MapStruct | 类型安全映射 |
| 文档 | SpringDoc OpenAPI 3.0 | 自动生成接口文档 |
| 日志 | Logback + MDC | 链路追踪 |
| 监控 | Spring Boot Actuator | 健康检查、指标 |
| 部署 | Docker 多阶段构建 + K8s 模板 | 容器化交付 |
| 安全 | Spring Security 6 + JWT | 认证授权 |
| 配置加密 | Jasypt | 敏感信息加密 |

---

## 附录 A：面试速查表（v4.0 扩充）

| 问题 | 一句话答案 |
|------|-----------|
| Spring Boot 自动配置原理 | `AutoConfigurationImportSelector` 读取 `AutoConfiguration.imports`，`ConditionEvaluator` 条件评估后注册 Bean |
| `@ConstructorBinding` 优势 | `final` 字段不可变，线程安全，构造时完整性校验 |
| MapStruct vs BeanUtils | 编译期代码生成 vs 运行时反射，类型安全 vs 静默失败 |
| WebClient vs RestClient | 非阻塞响应式 vs 同步阻塞，同步架构优先用 `RestClient` |
| 缓存穿透/击穿/雪崩 | 查不存在Key/热点Key过期/大量Key同时过期 → 布隆过滤器/互斥锁/随机TTL |
| Docker 多阶段构建优势 | 编译运行环境分离，减小镜像体积，提升安全性 |
| K8s liveness vs readiness | 存活检查（失败重启）vs 就绪检查（失败摘除流量） |
| MDC 异步传递 | `TaskDecorator` 复制 `ThreadLocal` 上下文到异步线程 |
| CommandLineRunner vs @PostConstruct | 应用启动完成后执行 vs Bean 创建后执行 |
| `@Controller` vs `@RestController` | 返回视图名 vs 返回数据（含 `@ResponseBody`） |
| ProblemDetail 优势 | 符合 RFC 7807 标准，错误格式统一，利于 API 消费方处理 |
| 自定义 Starter 步骤 | 配置类 + 自动配置类 + `AutoConfiguration.imports` 注册 |
| Spring Security 6 新写法 | Lambda DSL 替代 `and()` 链式调用 |
| 优雅停机原理 | SIGTERM → 停止接收新请求 → 等待 in-flight 请求 → 关闭容器 |

---

## 附录 B：避坑指南（v4.0 重构）

| 坑 | 现象 | 发现办法（日志/报错） | 解决 |
|----|------|----------------------|------|
| **循环依赖** | Bean A 注入 B，B 注入 A，启动报错 | `BeanCurrentlyInCreationException` | 重构；或用 `@Lazy` |
| **事务不生效** | 同类方法内调用 `@Transactional` 方法 | 数据未回滚，日志无事务开启 | 拆分到另一个 Service，或注入自身代理 |
| **404 但路径对** | 启动类包层级不对，没扫描到 Controller | 日志无 `Mapped` 记录 | 启动类放根包，如 `com.example.demo` |
| **时区差 8 小时** | 数据库时间不对 | 查询结果时间比预期少 8 小时 | JDBC URL 加 `serverTimezone=Asia/Shanghai` |
| **JSON 字段为 null** | 查询结果、对象赋值、DTO 映射或序列化访问器异常 | 前端收到大量 null 值 | 检查查询结果、对象赋值、DTO 映射和 getter；`non_null` 仅用于省略空属性，不能修复数据缺失 |
| **文件上传失败** | 默认限制 1MB | `SizeLimitExceededException` | `spring.servlet.multipart.max-file-size=10MB` |
| **端口占用** | 8080 被占用 | `PortInUseException` | `server.port=8081` |
| **@Value 取不到** | 配置项拼写错误或没加载 | 字段值为 null 或默认值 | 检查 YAML 缩进；或用 `@ConfigurationProperties` |
| **JPA 懒加载异常** | `LazyInitializationException` | 访问关联对象时抛异常 | 使用 `JOIN FETCH` 或 `EntityGraph`，避免 `OpenEntityManagerInView` |
| **MyBatis-Plus 逻辑删除失效** | 自定义 SQL 未带 deleted 条件 | 查询到已删除数据 | 使用 `@TableLogic` + 避免手写 WHERE 漏掉 deleted=0 |
| **@Async 执行器容量或拒绝策略不合适** | 排队堆积或请求线程执行重任务 | 提交耗时升高、任务被拒绝 | 核对执行器、队列容量及拒绝处理，见 §11.4 |
| **@Scheduled 多实例重复** | 定时任务多实例同时执行 | 数据库出现重复数据 | 使用 ShedLock 或 Redis 分布式锁 |
| **Swagger 生产暴露** | API 文档暴露敏感接口 | 外网可访问 `/swagger-ui.html` | 加权限控制或 `springdoc.swagger-ui.enabled=false` |

---

## 附录 C：技术栈版本对照表（v4.0 更新）

| 组件 | 推荐版本 | 说明 |
|------|----------|------|
| Spring Boot | 3.3.x | Java 17+，Jakarta EE 9，虚拟线程 |
| Java | 21 LTS | 长期支持，虚拟线程原生支持 |
| MyBatis-Plus | 3.5.7+ | 支持 Spring Boot 3.x |
| MapStruct | 1.5.5.Final | 稳定版本 |
| SpringDoc | 2.8.5 | 适配 Spring Boot 3.x |
| Redis | 7.x | 缓存 + 分布式锁 |
| MySQL | 8.0+ | 数据库 |
| Docker | 24.x+ | 容器化 |
| K8s | 1.28+ | 容器编排 |
| Jasypt | 3.0.5 | 配置加密 |
| ShedLock | 5.13.0 | 分布式定时锁 |

---

> **使用建议（v4.0 版）**：本笔记按知识框架组织，每节独立完整。**复习路径建议**：① 先通读"核心原理"建立认知；② 背诵"核心知识点清单"应对面试；③ 手敲"典型代码模板"形成肌肉记忆；④ 对照"避坑指南"检查项目代码；⑤ 最后通读"全栈贯通案例"理解组件协同。**v4.0 核心改进：全章节面试问答闭环、技术描述修正、Mermaid 时序图、避坑指南增加发现办法、新增 Jasypt/ShedLock/Security6/优雅停机等生产必备知识。**

---

[参考文档](https://www.itbaima.cn/zh-CN/document/0k66v5r6slsfuog4)
[参考网课](https://www.bilibili.com/video/BV1xu4y1m7UP/?spm_id_from=333.1391.0.0&p=16&vd_source=e0c0ad2a316e90d4078b1131e8182407)

---
