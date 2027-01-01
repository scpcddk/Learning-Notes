# MyBatis进阶篇

> **Java 后端主链路 10/18**
>
> 上一站：[MyBatis-Plus](MyBatis基础篇/MyBatis-Plus.md)　·　下一站：[MyBatis深度篇](MyBatis深度篇.md)

> 以下内容针对评价中提到的“原理深度偏浅”“批量与性能建议不足”“进阶主题未覆盖”等方向进行补充。所有内容仍以 **Java 17+、Spring Boot 3.x、MyBatis 3.5.x、mybatis-spring-boot-starter 3.x、MySQL 8.x** 为基准。

---

# 补充篇一：版本兼容性与依赖管理

## 1.1 mybatis-spring-boot-starter 版本矩阵

根据官方仓库的说明，各版本要求如下：

| Starter 版本 | MyBatis | MyBatis-Spring | Spring Boot | Java |
|---|---|---|---|---|
| 4.0.x | 3.5 | 4.0 | 4.0 | 17+ |
| 3.0.x | 3.5 | 3.0 | 3.2 – 3.5 | 17+ |
| 2.3.x | 3.5 | 2.1 | 2.5 – 2.7 | 8+ |

> ⚠️ 版本兼容性以官方兼容矩阵为准，生产项目建议通过父工程或 BOM 统一管理版本，避免在子模块中写死过旧版本。Spring Boot 3.x 必须使用 starter 3.x，底层要求 Java 17 和 Jakarta EE 9+。

## 1.2 MyBatis-Plus 与 Spring Boot 3.x 的版本匹配

从 Spring Boot 3.x 开始，推荐使用 MyBatis 3.5.x 系列。MyBatis-Plus 3.5.x 是与 Spring Boot 3.x 系列兼容的最佳选择。在实际项目中，需确保 MyBatis-Plus 依赖的 MyBatis 版本与 mybatis-spring-boot-starter 引入的 MyBatis 版本一致，否则可能报 `NoSuchMethodError`。

## 1.3 各进阶功能所需额外依赖

| 功能 | 需额外引入的依赖 | 说明 |
|---|---|---|
| Redis 二级缓存 | `org.mybatis.caches:mybatis-redis` | 兼容 MyBatis 3.4+ |
| `@MybatisTest` 切片测试 | `org.mybatis.spring.boot:mybatis-spring-boot-starter-test` | 提供 `mybatis-spring-boot-test-autoconfigure` |
| ShardingSphere 分库分表 | `org.apache.shardingsphere:shardingsphere-jdbc-core-spring-boot-starter` | 5.x 版本，支持 JDK17 |
| dynamic-datasource | `com.baomidou:dynamic-datasource-spring-boot-starter` | 提供 `@DS` 注解切换数据源 |

---

# 补充篇二：参数传递的精确边界

上一轮评价指出“单参数时 `#{}` 内名称可以任意”需要限定前提。精确结论如下：

| 参数类型 | `#{}` 内如何写 | 示例 |
|---|---|---|
| 单个简单类型（String、Integer、Long 等） | 任意名称，MyBatis 忽略 | `selectById(Long id)` → `#{anything}` |
| 单个对象（POJO / Map） | 必须写属性名或 Map key | `selectByStudent(Student s)` → `#{name}`、`#{age}` |
| 多参数（无 `@Param`） | `arg0/arg1`、`param1/param2`，或开启 `-parameters` 后用真实参数名 | `#{param1}`、`#{param2}` |
| 多参数（有 `@Param`） | 使用 `@Param` 指定的名称 | `@Param("name")` → `#{name}` |

核心原则：**多参数一律加 `@Param`**，不依赖编译器行为和隐式命名规则。

---

# 补充篇三：Executor 三种类型源码级区别

## 3.1 三种 Executor 对比

| 类型 | 触发方式 | Statement 策略 | 适用场景 |
|---|---|---|---|
| `SIMPLE`（默认） | `openSession()` | 每次执行新建 PreparedStatement，用完关闭 | 常规查询 |
| `REUSE` | `openSession(ExecutorType.REUSE)` | 以 SQL 为 key 缓存 Statement，复用同一 SQL 的 Statement | 同一 SQL 反复执行 |
| `BATCH` | `openSession(ExecutorType.BATCH)` | 攒批，调用 JDBC `addBatch`，直到 commit 或触发查询才批量执行 | 大批量写操作 |

## 3.2 执行器在调用链中的位置

```text
MapperProxy.invoke()
  → SqlSession.selectOne/insert/update
    → CachingExecutor.query/update   （二级缓存包装层）
      → SimpleExecutor / ReuseExecutor / BatchExecutor
        → StatementHandler
          → ParameterHandler + JDBC PreparedStatement
```

`CachingExecutor` 是所有 Executor 的外层包装，负责二级缓存查询和写入，内部委托给真正的 Executor。

---

# 补充篇四：MyBatis 插件（Interceptor）机制

## 4.1 可拦截的四大组件

| 拦截目标 | 接口 | 典型用途 |
|---|---|---|
| Executor | `org.apache.ibatis.executor.Executor` | 分页、读写分离、SQL 重写、执行时间统计 |
| StatementHandler | `org.apache.ibatis.executor.statement.StatementHandler` | SQL 改写、参数加工 |
| ParameterHandler | `org.apache.ibatis.executor.parameter.ParameterHandler` | 参数加密、参数校验 |
| ResultSetHandler | `org.apache.ibatis.executor.resultset.ResultSetHandler` | 结果集脱敏、字段填充 |

## 4.2 自定义 SQL 执行时间统计拦截器

```java
@Intercepts({
    @Signature(type = Executor.class, method = "update",
               args = {MappedStatement.class, Object.class}),
    @Signature(type = Executor.class, method = "query",
               args = {MappedStatement.class, Object.class,
                       org.apache.ibatis.session.RowBounds.class,
                       org.apache.ibatis.session.ResultHandler.class})
})
public class SqlExecuteTimeInterceptor implements Interceptor {

    @Override
    public Object intercept(Invocation invocation) throws Throwable {
        long start = System.currentTimeMillis();
        try {
            return invocation.proceed();
        } finally {
            long elapsed = System.currentTimeMillis() - start;
            MappedStatement ms = (MappedStatement) invocation.getArgs()[0];
            if (elapsed > 500) { // 慢 SQL 阈值
                System.err.println("慢 SQL [" + ms.getId() + "] 耗时 " + elapsed + "ms");
            }
        }
    }

    @Override
    public Object plugin(Object target) {
        return Plugin.wrap(target, this);
    }

    @Override
    public void setProperties(Properties properties) {
        // 可从配置读取阈值
    }
}
```

注册方式（Spring Boot）：

```java
@Configuration
public class MyBatisPluginConfig {

    @Bean
    public SqlExecuteTimeInterceptor sqlExecuteTimeInterceptor() {
        return new SqlExecuteTimeInterceptor();
    }
}
```

MyBatis 的插件基于 JDK 动态代理实现：`Plugin.wrap(target, interceptor)` 为目标对象生成代理，调用链经过 `InterceptorChain` 时依次执行 `intercept()`。`@Intercepts` 中的 `@Signature` 精确指定拦截哪个类的哪个方法。

---

# 补充篇五：批量操作性能优化

## 5.1 两种批量插入方式对比

| 方式 | 原理 | 优点 | 缺点 |
|---|---|---|---|
| `<foreach>` 拼多值 INSERT | 一条 SQL 插入多行 | 简单，无额外配置 | 数据量大时 SQL 极长，受 `max_allowed_packet` 限制 |
| `ExecutorType.BATCH` | 攒批，JDBC `addBatch` | 分批可控，内存友好 | 需手动管理 SqlSession 和分批提交 |

```java
// ExecutorType.BATCH 方式
try (SqlSession session = sqlSessionFactory.openSession(ExecutorType.BATCH)) {
    StudentMapper mapper = session.getMapper(StudentMapper.class);
    int batchSize = 500;
    for (int i = 0; i < list.size(); i++) {
        mapper.insert(list.get(i));
        if ((i + 1) % batchSize == 0) {
            session.flushStatements();
        }
    }
    session.commit();
}
```

## 5.2 关键性能参数

在 JDBC URL 中添加：

```text
jdbc:mysql://localhost:3306/db?rewriteBatchedStatements=true
```

`rewriteBatchedStatements=true` 让 MySQL 驱动将多条 INSERT 合并为一条高效的多值 INSERT。不配这个参数时，`ExecutorType.BATCH` 的性能通常远低于理论值，可能差一个数量级。配合 `ExecutorType.BATCH` 使用效果最明显。

## 5.3 大批量写入的推荐策略

```text
数据量 < 1000 条：  <foreach> 多值 INSERT 即可
数据量 1000 – 1万： ExecutorType.BATCH + rewriteBatchedStatements=true，分批 flush
数据量 > 1万：      生成 CSV 后 LOAD DATA INFILE，或分片写入
```

同时注意：增大 MySQL `max_allowed_packet`；批量插入期间可临时关闭非必要索引，插入后重建；设置 `flushCache=true` 避免一级缓存干扰。

---

# 补充篇六：缓存生产实践深化

## 6.1 二级缓存一致性挑战

MyBatis 二级缓存以 **Mapper namespace** 为单位。当多表关联查询时，跨 namespace 更新会导致脏读：

```text
OrderMapper 缓存了包含用户信息的订单
UserMapper 更新了用户信息
→ OrderMapper 缓存不会自动失效 → 脏读
```

解决方案：使用 `<cache-ref>` 让关联 Mapper 共享缓存刷新：

```xml
<!-- OrderMapper.xml -->
<cache/>
<cache-ref namespace="com.example.mapper.UserMapper"/>
```

这样 UserMapper 的任何写操作都会同时刷新 OrderMapper 的缓存。但需注意：`cache-ref` 共享缓存虽然能解决跨 namespace 脏读，也会让缓存依赖更复杂，需谨慎使用。

## 6.2 分布式场景：Redis 二级缓存

MyBatis 原生二级缓存基于 JVM 本地内存，集群环境下各节点缓存不共享。集成 Redis 需要额外引入依赖：

```xml
<dependency>
    <groupId>org.mybatis.caches</groupId>
    <artifactId>mybatis-redis</artifactId>
    <version>1.0.0-beta2</version>
</dependency>
```

然后在 Mapper 上配置：

```java
@CacheNamespace(implementation = RedisCache.class)
public interface IUserMapper { ... }
```

同时需要在 `resources` 根目录添加 `redis.properties` 配置文件：

```properties
host=localhost
port=6379
password=
database=0
```

实体类必须实现 `Serializable`。Redis 缓存使所有节点共享同一缓存区域，解决分布式一致性问题。

## 6.3 缓存副作用防控

| 风险 | 场景 | 对策 |
|---|---|---|
| 长会话脏读 | 一级缓存中 SqlSession 生命周期过长 | 设置 `local-cache-scope: statement` |
| 批量处理读到过期数据 | 循环中重复查询相同数据 | `@Options(flushCache = TRUE)` |
| 缓存击穿 | 热点 key 失效瞬间大量请求打到数据库 | 互斥锁重建缓存 |
| 缓存雪崩 | 大量 key 同时过期 | 过期时间加随机偏移 |

```yaml
mybatis:
  configuration:
    local-cache-scope: statement   # 每次查询后清空一级缓存
```

## 6.4 生产环境建议

**不要盲目开启二级缓存。** 数据更新频繁、多表关联复杂、分布式环境下，二级缓存带来的不一致风险往往大于收益。如果确实需要缓存，优先考虑在 Service 层使用 Spring Cache + Redis，控制粒度更精细，与业务逻辑耦合更清晰。

---

# 补充篇七：事务生产细节

## 7.1 传播行为速查

| 传播行为 | 含义 | 典型场景 |
|---|---|---|
| `REQUIRED`（默认） | 有事务加入，无则新建 | 绝大多数业务方法 |
| `REQUIRES_NEW` | 总是新建事务，挂起当前 | 日志记录、审计 |
| `NESTED` | 嵌套事务，可独立回滚 | 批量操作中单条失败不影响其他 |
| `SUPPORTS` | 有则加入，无则非事务执行 | 只读查询 |
| `NOT_SUPPORTED` | 非事务执行，挂起当前 | 耗时操作不占用事务 |

> ⚠️ `NESTED` 传播行为依赖 JDBC savepoint，不是所有数据库/驱动都支持，使用前需确认数据库兼容性。

## 7.2 隔离级别与只读事务

```java
@Transactional(
    isolation = Isolation.READ_COMMITTED,
    readOnly = true,
    timeout = 30
)
public Student getById(Long id) {
    return studentMapper.selectById(id);
}
```

`readOnly = true` 对 MySQL InnoDB 本身不改变读行为，但可作为语义提示，且某些连接池会据此优化。生产环境一般使用数据库默认隔离级别（MySQL 为 `REPEATABLE READ`，各隔离级别及并发异常对比见 [MySQL 12.2 事务隔离级别与并发异常](../../../../云原生/数据库与中间件/MySQL/基础知识/MySQL.md#122-事务隔离级别与并发异常)）。

## 7.3 自调用失效与解决方案

```java
@Service
public class OrderService {

    public void createOrder() {
        this.deductStock();  // ❌ 自调用，@Transactional 失效
    }

    @Transactional
    public void deductStock() { ... }
}
```

原因：Spring AOP 代理只拦截外部调用。解决方案：注入自身代理、拆分为独立 Service、或使用 `AopContext.currentProxy()`。

---

# 补充篇八：延迟加载与 N+1 问题

## 8.1 延迟加载配置

```yaml
mybatis:
  configuration:
    lazy-loading-enabled: true
    aggressive-lazy-loading: false   # 必须关闭，否则延迟加载形同虚设
```

`aggressiveLazyLoading=true`（旧版默认）会在调用任意方法时加载所有延迟属性；设为 `false` 后，只有真正调用关联属性的 getter 时才触发加载。

## 8.2 N+1 问题

```text
1 次查询班级列表
+ N 次查询每个班级的学生列表
= N+1 次查询
```

解决方案：

| 方案 | 做法 | 效果 |
|---|---|---|
| JOIN + resultMap | 用 `<collection>` 嵌套结果映射，一次 JOIN 查出所有数据 | 彻底消除 N+1 |
| 批量查询 | 先查主表，再用 `IN` 批量查关联表 | 从 N+1 降到 2 次 |
| `fetchType="eager"` | 关联数据确定常用时立即加载 | 减少触发次数，但可能浪费 |

**批量查询**这条最实用：先查主表拿到 `id` 列表 → 用 `WHERE class_id IN (...)` 一次取回所有关联行 → 在内存里按 `classId` 分组塞回 VO 的集合属性。关联数据再多也稳定只有 2 条 SQL，而且不经过 JOIN，主表分页不受影响（对比 [MyBatis 基础篇 27 collection](MyBatis基础篇/MyBatis基础篇.md#27-collection-一对多) 里 JOIN + `LIMIT` 的坑）。

这里的 `ClassVO` 是返回前端的视图对象：`id`、`name` 来自 `clazz` 表，`students` 表里没有，只能查完再塞进去，所以不能直接返回实体类。Entity / DTO / VO 的分工见 [Spring Boot 5.1.1 核心知识点清单](../../Spring/Spring%20Boot/Spring%20Boot.md#511-核心知识点清单)。

```java
List<ClassVO> classes = classMapper.selectPage(0, 10);              // 第 1 步：只在主表上分页
List<Long> classIds = classes.stream().map(ClassVO::getId).toList();
List<Student> students = studentMapper.selectByClassIds(classIds);  // 第 2 步：IN 一次查完

Map<Long, List<Student>> studentMap = students.stream()             // 第 3 步：内存分组回填
        .collect(Collectors.groupingBy(Student::getClassId));
classes.forEach(c -> c.setStudents(studentMap.getOrDefault(c.getId(), List.of())));
```

这 5 行是固定模板：**抽 ID → 分组 → 回填**。`map`、`groupingBy`、`getOrDefault` 的语法和对应的 `for` 循环写法见 [JDK 新特性 5.2 常用中间操作](../../Java基础语法/补充理解/JDK新特性.md#52-常用中间操作) 与 [6.1 分组、计数与求平均值](../../Java基础语法/补充理解/JDK新特性.md#61-分组计数与求平均值)。用 `Map` 按 `classId` 直接取值回填，替代“每遍历一个班就再扫一遍全部学生”的双层循环；`getOrDefault` 兜住查不到学生的班级（例如刚建好的空班），否则集合属性会是 `null`。

```text
第 1 步  classes     [ClassVO(1, "1班", students=null) …]                  ← 集合属性此时还是 null
第 2 步  classIds    [1, 2, 3]                                             ← 只留主键，给 IN 用
第 2 步  students    [张三(classId=1), 李四(classId=1), 王五(classId=2)]   ← 平铺一行一个学生，MySQL 不按班级分组
第 3 步  studentMap  1 → [张三, 李四]；2 → [王五]                           ← 3 班没有键
回填后   classes     [ClassVO(1, …, students=[张三, 李四]) …]               ← 3 班取到空列表
```

> [!warning] `JOIN` + `resultMap` 的边界
> 只适合**不分页、关联数据量小**的查询：主表字段会随每一行重复传输（1 个班 50 人，班级字段就传 50 遍）；如果再 JOIN 第二个一对多表，行数会相乘形成笛卡尔积，内存和数据库都扛不住。

推荐：**关联数据确定需要时用 JOIN 嵌套结果映射**；关联数据可能不需要时用延迟加载 + 批量查询兜底。

## 8.3 多子表批量组装

8.2 的模板是「一主表 + 一子表」，稳定 2 条 SQL。业务里主表常挂多个白名单子表（如课程允许的专业、允许的入学年份），按子表个数横向展开即可，SQL 条数与本页记录数 N 无关。

| 序号 | SQL | 说明 |
|---|---|---|
| 1 | `COUNT(*)` | 统计总记录数，供分页使用 |
| 2 | 主表分页 | 只查本页 N 条主记录 |
| 3 | `WHERE course_id IN (...)` 查专业白名单 | 子表 1 |
| 4 | `WHERE course_id IN (...)` 查年级白名单 | 子表 2 |

一页 1 条还是 100 条，都是这 4 条；子表多一张，只多一条 `IN` 查询。子表查询只需要「外键 + 值」两列，用一个两字段的行映射类接住即可，不必建完整实体，映射前提见 [MyBatis 基础篇 10 resultType](MyBatis基础篇/MyBatis基础篇.md#10-resulttype)。

**两个 Map 的 Key / Value 怎么定**：`Key` 永远是**子表里用来认主表的那一列**（外键），`Value` 是该子表最后要挂到主对象上的那组值。按这个规则对照本项目三张表，类型自然就出来了。

| 组装目标 | Key（认亲列） | Value（挂到主对象上的值） |
|---|---|---|
| 专业白名单 `course_allowed_major(course_id, major_id)` | `course_id` | `major_id`，即 `Map<Long, List<Long>>` |
| 年级白名单 `course_allowed_entry_year(course_id, entry_year)` | `course_id` | `entry_year`，即 `Map<Long, List<Integer>>` |

回填时遍历的是主表对象，所以每拿到一门课，就用它的主键去 `get` 对应的桶，而不是反过来拿子表值去查主表。

**SQL 不负责「按 ID 打包」**：子表查出来就是扁平的 N 行，同一个 `course_id` 重复出现多行是正常的——一门课有 3 个允许专业就是 3 行，数据库不会也不能把它合成一行。按 ID 分桶只发生在内存里，不要试图让 SQL 返回「一个 ID 对应一坨列表」的结构。

```text
SQL 返回（扁平，10 出现两次很正常）        Map 分桶后
course_id | major_id                    10 → [1, 2]
10        | 1                           11 → [1]
10        | 2                           12 不在 Map 里（无白名单行）
11        | 1
```

分桶既能用 Stream，也能写普通 `for`：

```java
// 写法一：Stream 分组
Map<Long, List<Long>> majorMap = rows.stream()
        .collect(Collectors.groupingBy(CourseMajorRow::getCourseId,
                Collectors.mapping(CourseMajorRow::getMajorId, Collectors.toList())));

// 写法二：for + computeIfAbsent，按主 ID 建桶再塞
Map<Long, List<Long>> majorMap2 = new HashMap<>();
for (CourseMajorRow row : rows) {
    majorMap2.computeIfAbsent(row.getCourseId(), k -> new ArrayList<>()).add(row.getMajorId());
}
```

> [!warning] Mapper 不会直接返回 `Map<Long, List<Long>>`
> SQL 查出来永远是扁平行（每条记录一组 `course_id | major_id`），所以批量查询方法的返回类型是 `List<行对象>`，分组只能回 Service 里做。`@MapKey` 也解决不了一对多：它把多行装成 `Map<K, 行对象>`，值是单个对象而非集合，同一个 key 出现多行时后面的会覆盖前面的。

> [!warning] 空页不能进 `IN ()`
> 分页结果为空时（`total == 0` 或页码超出总页数），主键列表也是空集合，拼进 `IN ()` 会直接语法错误。空列表判断必须放在子表查询之前，命中就返回空页。

> [!important] 组装阶段的三个坑
> - **混杂页不串课**：同一页既有子表 0 行的「双不限」记录，也有绑定了多个专业/年级的记录时，靠 Map 的 key 天然隔离；没有键的记录用 `getOrDefault(id, List.of())` 回填空列表，不能留 `null`，否则接口返回 `null` 而不是 `[]`，前端还要多一层判空。
> - **组内顺序**：`IN` 查出来的行顺序由数据库决定，不保证升序。需要升序就在子表 SQL 里显式 `ORDER BY major_id ASC` 再分桶；`ArrayList` 保留插入顺序，桶内顺序即查询顺序。
> - **主表顺序**：本页记录顺序只由第 2 条分页 SQL 决定，回填阶段只做「取 Map 塞进对象」，不要重新排序，否则分页排序会和接口契约不一致。

> [!note] 怎么确认真的没有 N+1
> 把 Mapper 所在包的日志级别调成 `debug`（`logging.level.com.example.xxx.mapper=debug`），数一次请求里 `==>  Preparing:` 出现的次数：应是 1 条 count + 1 条分页 + 每条子表 1 条，且与本页记录数无关。日志之外的排查手段见 [MyBatis 常见性能问题与排查思路](MyBatis基础篇/补充理解/常见性能问题与排查思路.md)。
>
> 实测一页 100 门课、2 张子表的课程分页：改造前是 `1 + 1 + 2 × 100 = 202` 条，改造后 4 条（查数据仅 3 条），空页只发 1 条 `COUNT` 就早退。

---

# 补充篇九：多数据源与动态数据源

## 9.1 非 MyBatis-Plus 方案

Spring Boot 原生多数据源需要：

```text
1. 禁用 DataSourceAutoConfiguration
2. 手动配置多个 DataSource Bean
3. 为每个数据源配置独立的 SqlSessionFactory 和 MapperScan
4. 通过 @Qualifier 注入对应数据源
```

```java
@Configuration
@MapperScan(basePackages = "com.example.mapper.primary",
            sqlSessionFactoryRef = "primarySqlSessionFactory")
public class PrimaryDataSourceConfig { ... }

@Configuration
@MapperScan(basePackages = "com.example.mapper.secondary",
            sqlSessionFactoryRef = "secondarySqlSessionFactory")
public class SecondaryDataSourceConfig { ... }
```

## 9.2 dynamic-datasource（第三方扩展）

Baomidou 的 `dynamic-datasource-spring-boot-starter` 提供注解切换：

```java
@Service
public class UserService {

    @DS("master")
    public void write(User user) { ... }

    @DS("slave")
    public User read(Long id) { ... }
}
```

```yaml
spring:
  datasource:
    dynamic:
      primary: master
      datasource:
        master:
          url: jdbc:mysql://master-host:3306/db
        slave:
          url: jdbc:mysql://slave-host:3306/db
```

支持数据源分组、读写分离、`@DS` 方法级/类级切换、方法级优先级高于类级。

## 9.3 读写分离实现

基于 `dynamic-datasource` 的读写分离方案：

```text
1. 配置 master 和 slave 数据源
2. 写操作使用 @DS("master")，读操作使用 @DS("slave")
3. 或使用 AOP 切面根据方法前缀（select/query/get vs insert/update/delete）自动路由
4. 在事务中强制走主库，确保“写后立即读”能读到最新数据
```

> ⚠️ 读写分离下，“写后立即读”可能因主从复制延迟而读不到最新数据。解决方案：在事务中强制走主库，或使用 `@DS("master")` 显式指定。

---

# 补充篇十：SQL 审计与监控

## 10.1 基于 Interceptor 的 SQL 审计

```java
@Intercepts({
    @Signature(type = Executor.class, method = "query",
               args = {MappedStatement.class, Object.class,
                       RowBounds.class, ResultHandler.class}),
    @Signature(type = Executor.class, method = "update",
               args = {MappedStatement.class, Object.class})
})
public class SqlAuditInterceptor implements Interceptor {

    private static final Logger log = LoggerFactory.getLogger(SqlAuditInterceptor.class);

    @Override
    public Object intercept(Invocation invocation) throws Throwable {
        MappedStatement ms = (MappedStatement) invocation.getArgs()[0];
        Object parameter = invocation.getArgs().length > 1 ? invocation.getArgs()[1] : null;
        long start = System.currentTimeMillis();
        try {
            return invocation.proceed();
        } finally {
            long cost = System.currentTimeMillis() - start;
            log.info("SQL_AUDIT | id={} | cost={}ms | param={}",
                     ms.getId(), cost, parameter);
        }
    }
}
```

拦截器可在 `intercept` 中获取 SQL 语句、参数信息、执行时间等关键数据，实现日志审计。

## 10.2 生产配置提醒

开发阶段可临时使用：

```yaml
mybatis:
  configuration:
    log-impl: org.apache.ibatis.logging.stdout.StdOutImpl
```

**生产环境不要使用 `StdOutImpl`**，应使用 SLF4J 桥接，通过日志框架控制级别和输出目标：

```yaml
logging:
  level:
    com.example.mapper: DEBUG   # 只对指定 Mapper 包开 SQL 日志
```

生产环境建议：禁止在配置中硬编码数据库账号密码，应通过环境变量或配置中心动态注入，防止敏感信息泄露到代码仓库。

## 10.3 MyBatis 语句超时控制

MyBatis 提供了 `defaultStatementTimeout` 全局配置和 Mapper 级别的 `timeout` 属性，精准控制单条 SQL 的最大执行时长：

```yaml
mybatis:
  configuration:
    default-statement-timeout: 30   # 单位：秒
```

```xml
<select id="selectLargeData" timeout="10">
    ...
</select>
```

> ⚠️ `socketTimeout` 必须大于 MyBatis 语句超时、事务超时，避免上层提前终止而网络层还未触发。

---

# 补充篇十一：测试方案

## 11.1 分层测试策略

| 层次 | 测试内容 | 工具 |
|---|---|---|
| Mapper 接口测试 | 接口与 XML 映射是否正确 | `@MybatisTest`（切片测试） |
| SQL 映射测试 | 动态 SQL 分支是否覆盖 | `@MybatisTest` + H2 |
| 数据库集成测试 | SQL 在真实 MySQL 上的行为 | `@SpringBootTest` + Testcontainers |

## 11.2 @MybatisTest 切片测试

需要引入依赖：

```xml
<dependency>
    <groupId>org.mybatis.spring.boot</groupId>
    <artifactId>mybatis-spring-boot-starter-test</artifactId>
    <version>3.0.3</version>
    <scope>test</scope>
</dependency>
```

```java
@MybatisTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class StudentMapperTest {

    @Autowired
    private StudentMapper studentMapper;

    @Test
    void selectById_shouldReturnStudent() {
        Student student = studentMapper.selectById(1L);
        assertThat(student).isNotNull();
        assertThat(student.getName()).isEqualTo("Tom");
    }
}
```

`@MybatisTest` 只加载 MyBatis 相关配置，不启动整个 Spring 上下文，速度远快于 `@SpringBootTest`。默认情况下，它配置 MyBatis 组件、Mapper 接口和内存数据库，且测试基于事务并在结尾回滚。

---

# 补充篇十二：ExecutorType.BATCH 与 `<foreach>` 的选型决策

| 维度 | `<foreach>` 多值 INSERT | `ExecutorType.BATCH` |
|---|---|---|
| SQL 长度 | 随数据量线性增长 | 恒定 |
| 内存占用 | 需一次性构建完整 SQL | 流式，内存友好 |
| 网络交互 | 1 次 | 分批 N 次（可控） |
| 主键回填 | 支持 | 支持（需 `useGeneratedKeys`） |
| 配置复杂度 | 零 | 需管理 SqlSession |
| MySQL 优化 | 依赖 `max_allowed_packet` | 依赖 `rewriteBatchedStatements` |
| 推荐数据量 | < 1000 | 1000 – 1万 |

---

# 补充篇十三：常见生产问题速查

| 问题 | 优先检查 |
|---|---|
| 批量插入慢 | `rewriteBatchedStatements=true` 是否配置；是否用了 `ExecutorType.BATCH`；是否分批 flush |
| 内存暴增 | `aggressiveLazyLoading` 是否误开；是否在循环中触发延迟加载 |
| 缓存脏读 | 二级缓存是否跨 namespace；是否用 `<cache-ref>`；是否需要改用 Redis |
| 多数据源切换失败 | `@DS` 是否生效；方法级注解是否被类级覆盖；是否在自调用中 |
| 插件不生效 | `@Intercepts` 签名是否匹配；是否注册为 Spring Bean |
| Spring Boot 3 升级报错 | starter 是否升级到 3.x；是否使用 Jakarta 命名空间 |
| N+1 查询 | 是否在循环中调用 Mapper；是否该用 JOIN + `collection` 嵌套结果映射 |
| 慢 SQL 无法定位 | 是否配置了 SQL 审计拦截器；是否只对特定 Mapper 包开了 DEBUG 日志 |

---
