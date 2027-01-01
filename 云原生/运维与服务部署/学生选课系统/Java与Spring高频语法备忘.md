# Java 与 Spring 高频语法备忘

> 只记自己在真实项目里写过、踩过坑、面试高频追问的可迁移知识点。

---

## 一、Java 核心语法

### 1. `private` 与 `private final` 的区别

- **`private`（私有、可改）**：类外部不能访问，本类代码可以反复重新赋值。
  - 适用：需要变化的实体状态（如 `Student.enrollmentStatus`）、测试类里每次 `@BeforeEach` 重建的 `studentId`。
- **`private final`（私有、只能赋值一次）**：只能在定义时或构造器里赋值，对象建好后不可再改指向。
  - 适用：
    1. **Spring 注入的依赖组件**（Service / Mapper / Clock / ObjectMapper）——运行期不该被改，且编译器会强制检查构造器有没有漏注入（Lombok `@RequiredArgsConstructor` 也只认 `final` 字段）。
    2. **不可变对象/异常/枚举字段**（如 `BusinessException.errorCode`）。

---

### 2. 带字段的 `enum`（枚举）5 条规矩 & 为什么不能用 `@Data`

```java
public enum ErrorCode {
    INVALID_ARGUMENT(HttpStatus.BAD_REQUEST, "请求参数不合法"),
    CONFLICT(HttpStatus.CONFLICT, "业务规则冲突"); // 最后一个枚举项后必须加分号 ;

    private final HttpStatus httpStatus;
    private final String defaultMessage;

    // 构造器不能写 public（默认就是 private），防止外部随便 new
    ErrorCode(HttpStatus httpStatus, String defaultMessage) {
        this.httpStatus = httpStatus;
        this.defaultMessage = defaultMessage;
    }

    public HttpStatus getHttpStatus() { return httpStatus; }
    public String getDefaultMessage() { return defaultMessage; }
}
```
- 所有 `enum` 默认继承 `java.lang.Enum`，天生自带 `name()` 方法，直接返回枚举名字符串（如 `"INVALID_ARGUMENT"`）。
- **为什么 `enum` 不能贴 `@Data`？**
  `@Data` 会同时生成 `@Setter`、`@EqualsAndHashCode` 和 `public` 构造器；但父类 `Enum` 的 `equals/hashCode` 是 `final` 禁止重写的，且 `enum` 禁止 `public` 构造器，所以会直接编译报错。想省事最多只贴 `@Getter`。

---

### 3. `record`、紧凑构造器、静态工厂方法 `of/from` 与方法重载

- **`record`**：一行声明自动生成 `private final` 字段、全参构造器、同名读取方法（不带 `get`，如 `identity.activeRole()`）以及 `equals`/`hashCode`/`toString`。适合只读 DTO/响应对象和会话快照（如 `StudentResponse`、`LoginIdentity`）；需要改字段或给 MyBatis 映射的实体用普通 `class`。
- **紧凑构造器**：在 `record` 里不写参数列表的构造器（如 `public LoginIdentity { roles = Set.copyOf(roles); }`），会在字段自动赋值前先执行校验或不可变拷贝。
- **不可变对象“换新不改旧”**：`record` 没有 setter，需要改值（如切换角色）时直接 `new` 一个新对象替换进 Session，避免多线程读到改了一半的脏状态。
- **嵌套 `record`**：只服务于主类的小数据结构（如 `ApiErrorResponse.FieldErrorItem`），直接写在主类里面，避免文件太碎。
- **静态工厂方法（`of` / `from`）**：不是 Java 关键字，只是行业起名习惯（单参数转换常叫 `from`，多参数组装常叫 `of`），本质是自己写的 `public static` 工具方法，封装重复构造细节。
- **方法重载（Overload）**：同一个类里方法名相同，但**参数个数或类型不同**；调用时编译器按实参自动匹配。

---

### 4. Java 异常家族树与 `super(...)`

```text
Throwable（能被 throw 的老祖宗）
├── Error（JVM 致命错误，如 OutOfMemoryError）
└── Exception
    ├── 受检异常 Checked Exception（直接继承 Exception，如 IOException、SQLException）
    └── RuntimeException（非受检/运行时异常，如 BusinessException）
```
- **自定义业务异常为什么必须继承 `RuntimeException`？（面试高频）**
  1. 继承 `Exception` 会强迫整条调用链层层声明 `throws` 或 `try-catch`；
  2. **最关键**：Spring `@Transactional` **默认只对 `RuntimeException` 和 `Error` 自动回滚**；继承受检异常如果没显式写 `rollbackFor = Exception.class`，抛错时数据库事务不会回滚！
- **`super(...)`**：在子类构造器**第一行**调用父类构造器（如 `super(message, cause)`），既保存错误消息，也保留原始异常链方便后台排障。

---

### 5. Lambda `() ->`、方法引用 `::` 与 Stream 固定 4 步流水线

- **Lambda `() -> { ... }`**：只有一个抽象方法的接口（如 `Callable`）的简写形式。`()` 是参数，`->` 是执行，`{ ... }` 是方法体；如果接口有返回值，大括号内必须 `return`，整句赋值末尾别忘 `;`。
- **方法引用 `::`**：Lambda 的再简写：
  - 静态方法：`StudentResponse::from` 等价于 `s -> StudentResponse.from(s)`；
  - 当前对象实例方法：`this::toFieldErrorItem` 等价于 `e -> this.toFieldErrorItem(e)`。
- **Stream 固定 4 步顺序（覆盖 95% 场景）**：
  ```java
  List<String> labels = apples
          .stream()                           // 1. 上传送带（固定开头）
          .filter(a -> a.getSweetness() > 80) // 2. 先筛掉不要的（可选）
          .map(a -> "精品:" + a.getName())     // 3. 再加工变形（可选）
          .toList();                          // 4. 打包成新 List（固定收尾）
  ```

---

### 6. `try-with-resources` 与 `AutoCloseable`

```java
try (ExecutorService pool = Executors.newFixedThreadPool(2)) {
    // 干活...
} // 离开大括号时（无论正常结束还是抛异常），自动调用 pool.close()
```
- **本质**：编译器自动帮你补上 `finally { pool.close(); }`，防止文件/数据库连接/线程泄漏。
- **准入条件**：只有实现了 `AutoCloseable` 接口（有 `close()` 方法）的类才能写进 `try (...)` 圆括号里。
- **JDK 21 加分点**：JDK 19 起 `ExecutorService` 实现了 `AutoCloseable`，老版本 JDK 8/17 只能手写 `finally { pool.shutdown(); }`。

---

## 二、Java 并发与工具

### 7. `ExecutorService` / `Executors` / `ThreadPoolExecutor` 关系

- `ExecutorService`：**线程池接口**（定义 `submit`、`shutdown`/`close`）；
- `Executors`：**工厂工具类**（如 `Executors.newFixedThreadPool(2)`）；
- `ThreadPoolExecutor`：背后真正干活的**实现类**。
- **面试追问**：测试里用 `Executors.newFixedThreadPool` 很方便，但**线上高并发不推荐直接用**——因为它默认使用无界任务队列，请求暴涨时任务无限堆积可能导致内存溢出（OOM），线上应手动 `new ThreadPoolExecutor(...)` 限制队列上限。

---

### 8. `Callable` vs `Runnable` 与 `Future`

- `Runnable.run()`：无返回值，不能直接抛出受检异常；
- `Callable<V>.call()`：有返回值 `V`，能抛异常；
- **`Future<V>`（取餐小票）**：`pool.submit(task)` 立即返回一张凭证，不阻塞主线程；主线程调用 `future.get(10, TimeUnit.SECONDS)` 可以：① 等待完成并防死锁超时、② 拿返回值、③ **把子线程里的异常抛到主线程**（防止 JUnit 并发测试“子线程挂了主线程却绿灯”的假通过）。

---

### 9. `CountDownLatch`（双门闩同步起跑）

- `.await(...)`：卡住当前线程，直到计数器归 `0` 才放行；
- `.countDown()`：计数器减 `1`，不停步。
- **双门闩配合（避免两线程启动先后导致没撞上锁竞争）**：
  - `ready = new CountDownLatch(2)`：**拦主线程**（2 个子线程各 `ready.countDown()` 后放行主线程）；
  - `start = new CountDownLatch(1)`：**拦 2 个子线程**（主线程确认 2 人到齐后按一次 `start.countDown()`，2 个子线程同一瞬间冲出去抢数据库行锁）。

---

### 10. `ThreadLocalRandom.current()`

- 给每个线程独立维护随机数种子，不像多线程共享单个 `Random` 那样抢锁，也不用反复 `new Random()`，并发安全且高效。
- `nextInt(1000, 9990)` 是左闭右开 `[1000, 9990)`。

---

## 三、Spring Boot / Security / 测试高频坑

### 11. 为什么并发数据库测试方法上**不能**加 `@Transactional`？

- 单线程测试加 `@Transactional` 时，所有查询共享同一个数据库连接，能看见未提交数据且测完自动回滚。
- 多线程测试里，每个子线程会从连接池拿**独立的新数据库连接**；在 MySQL 隔离级别下，新连接**看不见主线程未提交的数据**（直接报 404）。
- 正确做法：并发测试不加 `@Transactional`，前置数据真实提交，测试结束用 `@AfterEach` 按外键顺序主动清理。

---

### 12. 为什么 `@RestControllerAdvice` 拦不到 Spring Security 的 `401 / 403`？（面试高频）

- Spring Security 是运行在 `DispatcherServlet` **之前**的 Servlet 过滤器链；未登录（`401`）和无权限/缺 CSRF（`403`）在进入 Controller 之前就被拦下了，根本走不到 `@RestControllerAdvice`。
- **解法**：编写组件实现两个接口并注册进 `SecurityFilterChain.exceptionHandling(...)`：
  - `AuthenticationEntryPoint.commence(request, response, authException)` → 写统一 `401` JSON；
  - `AccessDeniedHandler.handle(request, response, accessDeniedException)` → 写统一 `403` JSON。
- 接口规定的 3 个参数签名不能删，但方法体里只按需使用 `response`，**绝不把内部异常信息吐给前端**。

---

### 13. 为什么后端用 SLF4J `Logger` 而不用 `System.out.println`？

- `private static final Logger log = LoggerFactory.getLogger(当前类.class);`（Lombok 可简写为 `@Slf4j`）。
- `Logger` 支持时间、级别开关（`INFO/WARN/ERROR`）、`{}` 占位符、自动打印异常堆栈 `log.error("msg", ex)` 与日志文件按天归档；`System.out.println` 没级别、不可关、且带同步锁影响高并发性能。

---

### 14. `List` vs `Set` 与防包装类自动拆箱空指针（NPE）

- **`List` vs `Set`**：`List` 有序、允许重复；`Set` 无序、自动去重，且 `HashSet.contains(...)` 查找快（适合存角色集合）。`Set.copyOf(roles)` 生成只读集合，防止外部误篡改。
- **防拆箱 NPE 铁律**：数据库查不到记录时，包装类 `Integer` 返回 `null`。写 `status != 1` 会触发自动拆箱 `null.intValue()` 直接炸 `NullPointerException`；写 `status.equals(1)` 同样炸空指针。
- **正确写法**：永远把**确定不为 `null` 的常量**放在 `.equals(...)` 左边：
  ```java
  !Integer.valueOf(1).equals(status) // status 为 null 时安全返回 false，绝不空指针
  "ADMIN".equals(role)               // 字符串同理
  ```

---

### 15. Spring Security 会话存储：`SecurityContextHolder` 与 `saveContext`

- **三层结构**：`SecurityContextHolder`（底层 `ThreadLocal`，当前请求线程储物柜）→ `SecurityContext`（安全信封）→ `Authentication`（`UsernamePasswordAuthenticationToken.authenticated(principal, null, List.of())` 盖章后的已认证通行证，凭据填 `null` 不留密码）。
- **为什么必须调 `contextRepository.saveContext(context, request, response)`？** `SecurityContextHolder` 只在当前线程有效；调 `saveContext` 才会把身份持久化进 `HttpSession`，后续请求才能自动恢复身份并注入 `@AuthenticationPrincipal`。
- **登出三步**：`SecurityContextHolder.clearContext()` + 清空 CSRF 令牌 + `session.invalidate()` 销毁服务端会话。

---

### 16. MockMvc 测试中 `GET` vs `POST` 差异与 `jsonPath` 常用技巧

- **`GET` 只需 `.session(session)`**：约定只读，Spring Security 不要求 CSRF 令牌。
- **`POST / PATCH` 必带 CSRF 头**：除 `.session(...)` 外，必须带 `.header(csrf.headerName(), csrf.token())` 防 CSRF 攻击；传 JSON 请求体时补上 `.contentType(MediaType.APPLICATION_JSON)` 与 `.content(...)`。登录成功后旧 CSRF 令牌已清空，须重新 `GET /api/v1/auth/csrf`。
- **`jsonPath` 常用写法**：`$` 代表返回 JSON 的最外层根节点（如 `$.activeRole` 或 `$.data.activeRole`）；断言无序 `Set` 对应的 JSON 数组时，用 Hamcrest 的 `containsInAnyOrder("TEACHER", "ADMIN")`，不写死下标 `[0]`。
- **`objectMapper.readTree(jsonStr)`**：把纯文本 JSON 解析成 `JsonNode` 树，用 `.required("token").asString()` 取字段值（字段缺失会立即报错）。

---

### 17. `Set.of(...)` 白名单的 `null` 坑与现代 `switch` 表达式

- **`Set.of(...)` 不允许 `null`**：调 `Set.of("A", "B").contains(null)` 会直接抛 `NullPointerException`！使用前必须先判 `str == null || str.isBlank()` 并 `.trim()`。
- **现代 `switch` 表达式（Java 14+）**：用 `case "GRANT" -> { ... }` 写法，**自动防穿透、不需要写 `break`**；如果在返回非 `void` 的方法里每个分支都 `return`，必须补上 `default -> throw ...` 保证完备性，否则编译器会报缺少 `return` 或把后面语句标成不可达。

---

### 18. 集合校验前复制原集合（`new HashSet<>(currentRoles)`）

- 在“现有角色 + 新角色”联合做互斥校验时，**千万不要 `new HashSet<>()` 建空集合只塞新角色**，否则会丢掉旧角色导致互斥检查失效、响应列表缺数据。
- 正确做法：用 `new HashSet<>(currentRoles)` 复制一份副本再 `.add(newRole)` 去做完整组合校验；撤销删除数据库记录后，也要同步对返回的集合执行 `.remove(roleCode)`。

---

### 19. MySQL 联合主键 vs 自增主键 + 联合唯一键

- **联合主键（复合主键）**：把多列绑成一个整体主键（如 `PRIMARY KEY (user_id, role_code)`）。单列允许各自重复，但**组合不能重复**，且每列均不能为 `NULL`。
- **怎么选**：
  - **纯关系表（无子表引用它）**：用联合主键（如 `app_user_role`、`meeting_week`），省掉无用 `id` 列，且 InnoDB 按最左列聚簇存放，按 `user_id` 查所有角色极快；
  - **核心业务实体（会被别的表外键引用）**：用自增 `id` 主键 + `UNIQUE(...)`（如 `course_section`），子表只需引用一个 `section_id`，不用拖着 3 列外键。
- **列顺序原则（最左前缀）**：把最常单独拿来做 `WHERE` 查询的列放最左边（如 `user_id` 放 `role_code` 前面）。

---

### 20. SQL 判断“是否存在”：`SELECT EXISTS(SELECT 1 ...)` vs `COUNT(*)`

- `SELECT EXISTS(SELECT 1 FROM course_section WHERE teacher_id = #{teacherId})`：只要找到第 1 条匹配记录就**短路立即返回 `1`（MyBatis 映射为 `true`）**，找不到返回 `0`（`false`）；`SELECT 1` 只是最轻占位符，不取整行字段。
- **`COUNT(*) > 0` 的缺点**：必须把所有符合条件的行从头数到尾（即使有上万行），数据量大时远不如 `EXISTS` 高效。

---

### 21. 统一业务错误码 `ErrorCode` vs 裸 `HttpStatus` 的 3 大价值

1. **细分同状态码下的多种业务失败**：同样是 HTTP `409`，靠 `ErrorCode` 能精准区分 `INSUFFICIENT_WEIGHT`（余额不足）、`ENROLLMENT_TIME_CONFLICT`（课表冲突）、`ROLE_ASSIGNMENT_CONFLICT`（角色互斥），前端和自动化测试直接按稳定 `code` 分支，不依赖易变的中文文案。
2. **收口成单一字典**：HTTP 状态码、业务码、默认提示集中在一个枚举里管理，防止多人/多模块写散写乱。
3. **Service 与 Web 协议解耦**：Service 层只抛业务异常 `BusinessException`，统一 JSON 包装与日志留给 `GlobalExceptionHandler`。

---

### 22. MyBatis 一级缓存：`local-cache-scope`（`session` vs `statement`）

- **`session`（默认）**：整个事务（`SqlSession`）期间缓存同 SQL + 同参数查询结果；若期间被外部并发事务或 `JdbcTemplate` 改库，二次查询不会发 SQL 而直接返回陈旧脏数据。
- **`statement`（并发/强一致项目标配）**：单条语句执行完立刻清空本地缓存，每次查询都直连数据库获取最新状态，彻底杜绝一级缓存脏读问题。

---

### 23. Spring Security 过滤器链洋葱模型与 `OncePerRequestFilter`

- **`SecurityContextHolderFilter`（一进一出）**：
  - **进门时**：按 `HttpSessionSecurityContextRepository` 从 Session 取出 `LoginIdentity`，放入当前线程的 `SecurityContextHolder`（`ThreadLocal`）；
  - **出门时（`finally`）**：等里面所有过滤器和 Controller 执行完毕原路返回后，自动 `clearContext()` 清空当前线程，防止 Tomcat 线程池复用把上一位用户的身份串给下一个请求。
- **洋葱嵌套模型**：过滤器不是“A 跑完销毁再跑 B”，而是 A 内部调用 `filterChain.doFilter(...)` 嵌套进入 B → C → Controller，全部 `return` 退回 A 后才执行 A 的 `finally`。
- **自定义过滤器位置与防重复注册**：
  - 须插在 `SecurityContextHolderFilter` 之后（才能读到 `LoginIdentity`）、`AuthorizationFilter` 之前（清空停用身份后才能统一由权限关口返 `401`）；
  - **不要给自定义 Security Filter 贴 `@Component`**，否则 Spring Boot 会把它同时注册进外层 Servlet 过滤链和 Security 过滤链导致执行两次；应在 `WebSecurityConfig` 中手动 `new` 并用 `.addFilterBefore(..., AuthorizationFilter.class)` 注册。

---

### 24. Spring 可选依赖注入：`ObjectProvider<T>` 与 `getIfAvailable()`

- **痛点场景**：多 profile 启动时（如本项目的 `mysql` 模式与无数据库 `standalone` 模式），未贴 `@Profile("mysql")` 的通用配置（如 `WebSecurityConfig`）如果直接注入 `AppUserMapper` 或 `AdminAccessService`，在无数据库模式下会因找不到 Bean 直接启动崩溃（`NoSuchBeanDefinitionException`）。
- **解法**：注入 **`ObjectProvider<T>`**（Spring 提供的可选 Bean 延迟查找器），启动时即使容器里没有该 Bean 也能正常启动。
- **使用方式**：实际执行时调用 **`provider.getIfAvailable()`**——容器里有就返回真实 Bean，没有就安全返回 `null`（不抛异常），配合 `if (bean != null)` 按需跳过即可。

---

### 25. Java 16 模式匹配 `instanceof` 与 MySQL `COLLATE` 排序规则统一

- **模式匹配 `instanceof`**（全小写关键字）：
  ```java
  // 以前要写两行：先判断类型，再手动强转
  // 现在一行完成判断 + 自动声明强转变量 identity：
  if (authentication.getPrincipal() instanceof LoginIdentity identity) {
      Long userId = identity.userId();
  }
  ```
- **MySQL 表排序规则 `COLLATE` 必须全库统一**：MySQL 8.0 建表不写 `COLLATE` 时默认 `utf8mb4_0900_ai_ci`，若部分表显式写了 `utf8mb4_unicode_ci`，未来跨表对字符串列做 `JOIN` 或 `=` 比较会直接抛出 **`ERROR 1267: Illegal mix of collations`**。全库统一显式声明 `DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci` 可根治。

---

### 26. `BigDecimal` 精确小数校验与比较四条铁律（学分 / 金额必考）

- **为什么不用 `double`？** 二进制浮点存在精度误差（如 `0.1 + 0.2 != 0.3`）；学分、权重、金额一律用 `BigDecimal`。
- **① 构造必须传字符串**：写 `new BigDecimal("0.5")`，**严禁**写 `new BigDecimal(0.5)`（把不精确的 `double` 传进去会直接带进误差）。
- **② 比较数值大小用 `compareTo`，绝不用 `equals`**：
  - `new BigDecimal("2.0").equals(new BigDecimal("2.00"))` 返回 **`false`**（因为小数位数不同）；
  - `a.compareTo(b)` 只比数学大小：`< 0` 表示 `a < b`，`== 0` 表示 `a == b`，`> 0` 表示 `a > b`。
- **③ 取余判断步长用 `remainder`**：
  - `credits.remainder(new BigDecimal("0.5")).compareTo(BigDecimal.ZERO) == 0` 等价于“除以 0.5 余数为 0”（判断是否为 0.5 的整数倍）。
- **④ 统一小数位用 `setScale(1, RoundingMode.UNNECESSARY)`**：
  - 作用是把 `2` 或 `2.00` 格式化为统一的 1 位小数 `2.0`；
  - `RoundingMode.UNNECESSARY` 表示“我确信不需要四舍五入，如果真有多余非零小数位（如 `1.25`），直接抛异常提醒我，绝不偷偷抹掉精度”。

---

### 27. MySQL 外键 `ON DELETE RESTRICT` vs `CASCADE` 与 `ENGINE=InnoDB`

- **`ON DELETE RESTRICT`（业务核心表首选）**：父表记录只要还被子表外键引用，数据库直接报错拒绝删除父记录，防止误删主数据导致关联业务悬空或静默丢失。
- **`ON DELETE CASCADE`**：删父记录时数据库自动级联删掉所有子表记录，隐蔽性强，容易造成不可逆的大范围误删（仅适合纯临时缓存/草稿附属数据）。
- **`ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`**：
  - `ENGINE=InnoDB`：MySQL 支持 **ACID 事务、行级锁（`FOR UPDATE`）与外键约束** 的默认存储引擎（显式写出避免跨环境默认配置差异）；
  - `utf8mb4` + `utf8mb4_unicode_ci`：完整 UTF-8 编码（含生僻字与 Emoji）与统一大小写不敏感排序规则。

---

### 28. MyBatis `<foreach>`：批量插入与 `IN (...)` 列表查询

- **批量插入**（一次 SQL 插入多条子表记录，避免 Java 循环发 N 条 INSERT 拖慢性能）：
  ```xml
  <insert id="insertAllowedMajors">
      INSERT INTO course_allowed_major (course_id, major_id)
      VALUES
      <foreach collection="majorIds" item="majorId" separator=",">
          (#{courseId}, #{majorId})
      </foreach>
  </insert>
  ```
- **`IN` 条件批量校验存在性**（一次查出传入列表中在库里真实存在的条数，与去重后的 `size()` 比较即可判断是否混入了不存在的 ID）：
  ```xml
  <select id="countExistingMajors" resultType="long">
      SELECT COUNT(*) FROM major WHERE id IN
      <foreach collection="majorIds" item="majorId" open="(" separator="," close=")">
          #{majorId}
      </foreach>
  </select>
  ```
- **防踩坑**：调用 `<foreach>` 前，Java 层必须先判断 **`!list.isEmpty()`**，否则空列表会拼出 `VALUES ` 或 `IN ()` 导致 SQL 语法报错！

---

### 29. 消除 `N+1` 的标准套路：`List<Row>` + `Map.computeIfAbsent` + `getOrDefault`

- **什么是 `N+1`？** 分页查出 `N` 条主表数据后，在 `for` 循环里对每条主记录单独查子表，导致 1 页发 `1 + N`（甚至 `1 + 2N`）条 SQL。
- **固定 4 步改造套路**：
  1. **防空早退**：先判断 `total == 0 || page > totalPages` 与 `主表列表.isEmpty()`，空则直接返回空 `PageResult`（绝对不能把空列表传给 SQL `IN ()`）；
  2. **提取 ID + 批量 `IN` 查询**：把主表 ID 抽出 `List<Long>`，每张子表只发 **1 条** `WHERE parent_id IN (...) ORDER BY ...` 查回扁平的 `List<Row>`（每个 `Row` 只装两列：`parentId` + 子字段）；
  3. **按子表分别建 `Map` 分桶**（有几张子表就建几个独立的 `Map`，不要硬塞进一个 Map）：
     ```java
     Map<Long, List<Long>> majorMap = new HashMap<>();
     for (CourseMajorRow row : majorRows) {
         // 没有这个 key 就自动 new 一个 ArrayList 放进去并返回；已有就直接返回原 List，再 .add(...)
         majorMap.computeIfAbsent(row.getCourseId(), k -> new ArrayList<>())
                 .add(row.getMajorId());
     }
     ```
  4. **遍历主表拼最终 `List<Response>`**：
     ```java
     // 取不到 key 时安全返回不可变空列表 List.of()，避免 null
     List<Long> majorIds = majorMap.getOrDefault(course.getId(), List.of());
     ```

---

### 30. 业务状态枚举封装模式（消灭魔法数字 `1/2/3/4`）

- **痛点**：数据库常用 `TINYINT`（1/2/3/4）省空间，但 Java 业务代码里直接写 `status == 2` 或到处复制 `switch ("ENABLED" -> 1)` 极易写错。
- **推荐统一写法**（每个业务状态枚举自带 4 个小方法）：
  - `code()`：返回对应的数据库数字码（入库用）；
  - `matches(Integer dbCode)`：内部用 `Integer.valueOf(this.code).equals(dbCode)` 安全比对数据库查出来的可空 `Integer`（防 NPE）；
  - `fromCode(Integer code)`：数据库数字 → 枚举 → `.name()` 转成接口字符串（`Response` 用）；
  - `fromApiName(String raw)`：接口字符串 → 校验非空并转枚举，非法直接抛 `BusinessException(INVALID_ARGUMENT)`（`Service` 用）；
  - 状态机转换规则也可直接内聚在枚举里（如 `EnrollmentStatus.canTransitionTo(target)`）。
