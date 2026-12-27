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

### 3. `record`、不可变替换、嵌套类型、静态工厂方法与重载

- **`record`**：自动生成 `private final` 字段、全参构造器和同名读取方法（如 `item.field()`）。适合只读 DTO、响应对象与会话快照（如 `UserSession`、`PageResult<T>`）。
- **不可变“换新不改旧”与 `Set.copyOf(...)`**：
  - `record` 字段天生 `final` 无 setter，更新某个字段时**不改旧对象，而是 `new` 一个新实例替换旧引用**，避免同一账号并发请求时读到改了一半的脏状态。
  - 唯一且无需保留顺序的集合（如角色集合）优先用 `Set` 而非 `List`（自动去重、`contains()` 平均 `O(1)`），在构造时用 `Set.copyOf(roles)` 生成只读快照；外部尝试 `.add()` 会直接抛 `UnsupportedOperationException`（详见 [Java集合框架](../../../编程语言/JAVA/Java基础语法/核心语法/Java集合框架.md) 与 [JDK新特性](../../../编程语言/JAVA/Java基础语法/补充理解/JDK新特性.md#14-紧凑构造方法)）。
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

### 14. Spring Security 登录或切换角色后，为什么必须调用 `saveContext(...)`？

```java
var auth = UsernamePasswordAuthenticationToken.authenticated(updatedSession, null, List.of());
var context = SecurityContextHolder.createEmptyContext();
context.setAuthentication(auth);
SecurityContextHolder.setContext(context);                 // 1. 写入当前请求线程
contextRepository.saveContext(context, request, response); // 2. 持久化到 HttpSession（核心）
```

- `SecurityContextHolder.setContext(context)` 只作用于**当前请求线程**；`contextRepository.saveContext(...)` 才会把新的安全上下文写进 `HttpSession`。
- **高频静默坑**：不仅登录成功，**切换角色或刷新会话身份**后也必须补全这 4 步；若漏掉 `saveContext(...)`，本次请求仍返回 `200`，但下一次请求进来时 Session 恢复的仍是切换前的旧身份（详见 [Spring Boot §12.2.7](../../../编程语言/JAVA/Spring/Spring%20Boot/Spring%20Boot.md#1227-登录身份保存与授权判断)）。
