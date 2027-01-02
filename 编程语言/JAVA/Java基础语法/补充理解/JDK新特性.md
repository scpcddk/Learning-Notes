# JDK 新特性

> **Java 后端主链路 3/18**
>
> 上一站：[Java集合框架](../核心语法/Java集合框架.md)　·　下一站：[Java补充理解](补充理解.md)

> **适用范围**　以 JDK 21 为开发环境，按 Java 后端的使用场景组织 Java 8～21 的常用特性。第六部分单独介绍 JDK 22～25 的变化。版本号表示相应特性正式可用的版本，混合示例统一按 JDK 21 编写。

---

## 学习顺序

| 优先级 | 先学什么 | 掌握到什么程度 |
| --- | --- | --- |
| **A · 能独立编写** | 1～8、10～11、13 | 能定义请求与响应类型，处理集合、空结果、时间与状态分支，能解释代码的边界行为 |
| **B · 能读懂并改写** | 9、12、14～17 | 能读懂类型匹配、文件与网络调用、异步代码，知道何时使用虚拟线程 |
| **C · 遇到问题能定位** | 18～20 | 能核对项目版本、识别常见迁移问题、选择合适的诊断工具，了解升级后可用的特性 |

**建议先读第 1～7 节。** 这几节可以串成一个常见的后端流程，从数据库或接口取得一批记录，筛选、排序、转换为响应对象，再处理查询结果为空的情况。

---

## 按问题查阅

| 想解决的问题 | 对应章节 |
| --- | --- |
| 如何定义结构固定的对象，防止传入的集合被修改，或安全边遍历边删除？ | 1. record · 2. 集合工厂、防御性拷贝与 `removeIf` |
| 如何把判断条件、排序规则或转换逻辑当作参数传递与组合？ | 3. Lambda 与 `@FunctionalInterface` · 4. 方法引用与接口方法 |
| 如何筛选、分组、去重、汇总并处理空结果？ | 5. Stream · 6. Collectors · 7. Optional |
| 如何简化分支、类型判断和多行字符串？ | 8. switch · 9. 模式匹配与密封类型 · 10. var · 11. 字符串与文本块 |
| 如何计算截止时间、读取文件、调用外部接口？ | 12. 文件与资源 · 13. 日期时间 · 14. HttpClient |
| 如何组合异步任务、控制并发和等待结果？ | 15. CompletableFuture · 16. 虚拟线程 · 17. 并发边界 |
| 项目能否直接使用某个特性？如何排查运行问题？ | 18. 版本与迁移 · 19. 使用 JDK 工具排障 · 20. JDK 22～25 |
| 如何把常用特性组合起来？ | 附录 A · 可独立运行的课程查询示例 |

**示例约定**　每段代码默认独立阅读。普通语句放在 `main` 方法中，成员声明放在类体中。按需导入 `java.io`、`java.net`、`java.time.format`、`java.util`、`java.util.function`、`java.util.stream`、`java.time`、`java.nio.file`、`java.net.http`、`java.util.concurrent` 等包中的类型。涉及受检异常的演示可以在 `main` 上声明 `throws Exception`，实际服务按异常类型处理。附录 A 包含完整导入和运行命令。

---

## 第一部分　数据载体与集合

---

### 1. record（记录类） · JDK 16

`record` 用于定义一组数据及其含义。编译器根据组件声明生成保存、读取、比较和打印数据所需的成员。适合表示查询结果、接口参数、响应对象和状态快照。

#### 1.1 声明、创建与读取

```java
record Article(String title, Set<String> tags) {}

Article article = new Article("Java 入门", Set.of("Java"));
String title = article.title();     // "Java 入门"
Set<String> tags = article.tags();  // 包含 "Java"
```

`String title` 和 `Set<String> tags` 各是一个**记录组件**。创建对象时按声明顺序传参，读取数据时调用与组件同名的方法。

| 自动提供的成员 | 示例 | 用途 |
| --- | --- | --- |
| 每个组件对应的私有字段 | `private final String title` | 保存组件值 |
| 规范构造方法 | `Article(String title, Set<String> tags)` | 一次初始化全部组件 |
| 每个组件对应的公开访问方法 | `title()`、`tags()` | 读取组件值，默认没有 `get` 前缀 |
| `equals(Object)`、`hashCode()` | `a.equals(b)`、`a.hashCode()` | 按组件比较并计算哈希值 |
| `toString()` | `System.out.println(article)` | 输出类名、组件名及组件值 |

#### 1.2 默认的相等性

```java
record Article(String title, Set<String> tags) {}

Article a = new Article("Java 入门", Set.of("Java", "基础"));
Article b = new Article("Java 入门", Set.of("基础", "Java"));

System.out.println(a == b);                      // false
System.out.println(a.equals(b));                 // true
System.out.println(a.hashCode() == b.hashCode()); // true
```

`==` 比较引用。默认的 `equals()` 要求两个对象属于同一个记录类，并且对应组件都相等。这里两个集合包含相同元素，`Set.equals()` 不关心顺序。如果换成 `List`，元素顺序也参与比较。

**两个容易忽略的细节：**

- 数组沿用自身的相等性规则。两个分别创建的 `int[]` 即使内容相同，默认也按引用比较。需要按内容比较时，优先考虑合适的集合类型，或成对实现 `equals()` 和 `hashCode()`。
- 默认 `toString()` 会输出组件值。请求对象若包含密码、令牌等敏感信息，应明确选择可记录的字段，避免直接打印整个对象。

#### 1.3 浅不可变

`final` 限制字段重新赋值。字段指向可变对象时，仍可能通过其他引用修改该对象。

```java
record Article(String title, Set<String> tags) {}

Set<String> source = new HashSet<>(Set.of("Java"));
Article article = new Article("Java 入门", source);

source.add("后端");
System.out.println(article.tags().contains("后端")); // true

article.tags().add("基础");
System.out.println(source.contains("基础"));         // true
```

`source` 和 `article.tags()` 指向同一个集合。若此时把 `article` 用作 `HashMap` 的键，再修改标签，哈希值可能变化，导致之后按键查找失败。

#### 1.4 紧凑构造方法

创建对象时常需要统一校验、规范化输入或执行防御性拷贝。**紧凑构造方法**省略了完整参数列表，形参由组件声明确定。

```java
record Article(String title, Set<String> tags) {
    Article {
        if (title == null || title.isBlank()) {
            throw new IllegalArgumentException("标题不能为空");
        }
        title = title.strip();
        tags = Set.copyOf(tags);
    }
}

Set<String> source = new HashSet<>(Set.of("Java"));
Article article = new Article("  Java 入门  ", source);
source.add("后端");

System.out.println(article.title());                 // Java 入门
System.out.println(article.tags().contains("后端")); // false
// article.tags().add("基础");  // 抛出 UnsupportedOperationException
```

执行顺序如下。

1. 调用构造方法，将传入的值赋给形参 `title` 和 `tags`。
2. 执行构造方法体，校验标题、去除首尾空白、取得不可修改的标签集合。
3. 方法体正常执行完毕后，编译器生成的代码依次把形参最终值写入 `this.title` 和 `this.tags`。

因此，`tags = Set.copyOf(tags)` 修改的是形参。在紧凑构造方法体内直接给 `this.tags` 赋值会编译失败。如果记录类声明为 `public`，显式声明的规范构造方法也必须是 `public`。

编译器会把上面的紧凑构造方法等价展开为完整规范构造方法：方法体原样保留，末尾自动补上把形参写入字段的语句。因此紧凑构造方法里**不能再手写** `this.title = title;`，也**不能调用 `this(...)` 委托其他构造方法**。一个 record 只能有一个紧凑构造方法，但可以额外再写完整参数列表的普通构造方法。

**紧凑构造方法与完整规范构造方法对比：**

| 特性 | 紧凑构造方法 | 完整规范构造方法 |
|---|---|---|
| 参数列表 | 省略，形参由组件声明确定 | 必须写全 |
| 赋值语句 | 编译器在方法体末尾自动补 | 必须手写 |
| 适用 | record 的规范构造方法 | record 额外构造方法 |
| 能否调用 `this(...)` | 不能 | 可以 |

**与 Bean Validation 配合：**

注解校验默认作用在组件（字段）本身，例如 `@NotBlank`、`@Pattern`；紧凑构造方法适合写跨字段、跨组件的业务约束，例如两个数值组件的大小关系、两个字符串组件的组合规则。二者可以并用：注解负责单字段格式，紧凑构造方法负责整体一致性。在 Spring 中，把 record 作为 `@RequestBody` 参数并加 `@Valid`，即可触发注解校验；跨字段规则仍由紧凑构造方法兜底。

**需要拷贝的组件：**

- 只有可变类型的组件才需要防御性拷贝。集合用 `Set.copyOf`、`List.copyOf`、`Map.copyOf`，数组用 `clone()`。
- 不可变类型直接赋值即可：`String`、包装类型（`Long`、`Integer` 等）、`BigDecimal`、`LocalDate`、`Instant` 等，调用方无法修改这些值。
- `clone()` 只复制一层。数组元素本身是可变对象时，元素内部状态仍与原数组共享，需要更深的拷贝。

#### 1.5 使用限制与选择

- record 隐式为 `final`，直接父类固定为 `java.lang.Record`，可以实现接口。
- 类体中不能添加额外实例字段，可以定义静态字段、静态方法和实例方法。
- 需要改变某个组件时，采用**“换新不改旧”**模式：不修改原对象，而是构造一个新实例替换旧引用。当同一份状态快照（如会话身份）可能被多个并发请求同时读取时，这种不可变替换能避免一个线程只改了一半、另一个线程读到中间脏数据。

  ```java
  record UserSession(long userId, Set<String> roles, String activeRole) {}

  // 切换当前角色时构造新实例替换旧引用，不原地修改
  UserSession updated = new UserSession(current.userId(), latestRoles, "ADMIN");
  ```

  如果需要长期维护同一个对象并频繁原地修改其内部状态，普通类更自然。
- 用作框架映射对象时，确认框架能按构造方法映射参数。依赖无参构造和 Setter 逐项赋值的写法不能直接照搬：
  - **Jackson（2.12+，Spring Boot 3 默认内置）**：原生支持 `record` 序列化与反序列化，可直接用作 `@RequestBody` / 响应 DTO；
  - **MyBatis（3.5.7+）**：支持通过规范构造方法映射 `record`（编译需保留参数名 `-parameters`，或在 XML 中显式配置 `<constructor>`）；
  - **JPA `@Entity`**：不能使用 `record`（JPA 规范要求非 `final` 类、无参构造器和可变字段）；可用 `record` 承接投影查询（DTO Projection）结果。

---

#### 1.6 嵌套 record 与静态工厂方法

**嵌套 record**：只为外层结构服务的“小数据块”可以写在外层类型里，不必单独建文件。

```java
public record ApiErrorResponse(String code, String message, List<FieldErrorItem> errors) {
    public record FieldErrorItem(String field, String reason) {}
}
```

外部引用时写全名 `ApiErrorResponse.FieldErrorItem`；转 JSON 后就是 `errors` 数组里的 `{ "field": "size", "reason": "…" }`。嵌套 record 同样是隐式 `static`，不持有外层实例。

**静态工厂方法**：把构造时重复的动作（拼错误码、空集合兜底）收进一个 `static` 工厂，调用处只需 `ApiErrorResponse.of(...)`。

```java
public static ApiErrorResponse of(ErrorCode code, String message) {
    return new ApiErrorResponse(code.name(), message, List.of(), Instant.now());
}
```

- 两个同名 `of` 靠**方法重载**区分：参数个数/类型不同即视为不同方法，编译器自动选；参数个数相同但类型相近时（如 `int` / `Integer`）才会有歧义。
- 常见命名：`of` 组装本类、`from` 从其他类型转换、`valueOf` 解析字符串；名字一致但语义不同的工厂不要混用。`of` **不是 Java 关键字**，改成 `create`、`build` 效果完全相同，叫 `of` 只是与 JDK 的 `List.of(...)` 保持一致的命名习惯。
- 构造器私有 + 静态工厂的好处是能返回缓存实例或子类型，也能把 `List.of()` 这类兜底逻辑只写一次。

---

### 2. 集合工厂、视图与 Map 操作 · JDK 8、9、10、21

#### 2.1 创建集合

```java
List<String> names = List.of("张三", "李四");
Set<String> roles = Set.of("ADMIN", "USER");
Map<Long, String> users = Map.of(1L, "张三", 2L, "李四");

Map<Integer, String> states = Map.ofEntries(
    Map.entry(0, "待审核"),
    Map.entry(1, "已通过")
);
```

`List.of`、`Set.of`、`Map.of` 从 JDK 9 开始提供。它们都不允许 `null`，创建后不能增删或替换元素。`Set.of` 遇到重复元素、`Map.of` 遇到重复键时会抛出 `IllegalArgumentException`。`List.of` 允许重复元素。

> **注意：** “不允许 `null`”不仅指不能存入 `null`，**查询时传入 `null` 同样会直接抛出 `NullPointerException`**（如 `Set.of("ADMIN", "USER").contains(null)`、`List.of("A").contains(null)`、`Map.of(1L, "张三").get(null)`）。这与 `HashSet`、`ArrayList`、`HashMap` 查询 `null` 时安全返回 `false` / `null` 的行为不同；入参可能为空时应先判空再查询（如 `role != null && roles.contains(role)`）。

括号里写几个值就放几个元素，不写值即零元素列表：`List.of()` 是真实对象，`size()` 为 0，可以安全调用方法；`null` 表示根本没有对象，调用任何方法都会抛 `NullPointerException`。两者在参数位置语义不同。

空列表不是可扩容的容器：`List.of()` 创建后不能 `add`，之后需要传入内容时，应重新用 `List.of(...)` 创建一份新列表再传入。元素数量可变，元素类型由声明时的泛型固定。

#### 2.2 快照、只读视图与可修改副本

```java
List<String> source = new ArrayList<>(List.of("Java"));
List<String> view = Collections.unmodifiableList(source);
List<String> snapshot = List.copyOf(source);
List<String> editable = new ArrayList<>(source);

source.add("MySQL");
editable.add("Docker");

System.out.println(view);      // [Java, MySQL]
System.out.println(snapshot);  // [Java]
System.out.println(editable);  // [Java, Docker]
```

| 写法 | 能否通过结果增删 | 原集合增删是否影响结果 | 适用场景 |
| --- | --- | --- | --- |
| `Collections.unmodifiableList(source)` | 否 | 是 | 向外提供随原集合变化的只读视图 |
| `List.copyOf(source)`，JDK 10 | 否 | 否 | 保存创建时的数据快照 |
| `new ArrayList<>(source)` | 是 | 否 | 独立编辑一份数据 |

`Set.copyOf`、`Map.copyOf` 同样适合做快照。`copyOf` 允许复用符合条件的不可修改集合，不能依赖它一定产生新对象。三种写法都可能共享元素引用，元素内部仍需单独考虑。

> **注意：用可修改副本做“变更试算”时，别漏传原集合；写库后若复用内存集合返回，记得同步变更**
>
> 需要在写库前校验“新增或移除一项后是否满足业务约束（如角色互斥）”时，应基于原集合做拷贝试算，而不是新建空集合：
>
> ```java
> // ❌ 错误：漏传 currentRoles，副本只含新角色，既绕过互斥校验又丢失原有角色
> // Set<String> nextRoles = new HashSet<>();
>
> // ✅ 正确：先拷贝原集合再试算；校验不通过时原集合也不会被污染
> Set<String> nextRoles = new HashSet<>(currentRoles);
> nextRoles.add(role); // 撤销场景对应 nextRoles.remove(role)
> validateRoleRules(nextRoles);
> ```
>
> 同理，执行删除/撤销写库后，如果不重新查库而是直接用内存集合组装返回值，必须同步从返回集合中移除该元素，否则响应结果会与数据库实际状态不一致。

#### 2.3 有序集合接口 · JDK 21

具备明确遍历顺序的集合可以使用 `SequencedCollection`、`SequencedSet` 和 `SequencedMap` 的统一操作。这里的“有序”指能确定第一个、最后一个以及遍历顺序，元素未必按大小排列。

```java
List<String> steps = new ArrayList<>(List.of("报名", "审核", "发布"));
List<String> reverse = steps.reversed();

System.out.println(steps.getFirst()); // 报名
System.out.println(steps.getLast());  // 发布
steps.addLast("归档");
System.out.println(reverse);          // [归档, 发布, 审核, 报名]
```

- `reversed()` 返回反向视图。需要独立结果时使用 `List.copyOf(steps.reversed())`。
- 空列表调用 `getFirst()`、`getLast()` 会抛出 `NoSuchElementException`。
- `LinkedHashMap` 可以通过 `firstEntry()`、`lastEntry()` 读取首尾条目。空映射返回 `null`。`HashMap` 不保证遍历顺序。
- `addFirst()`、`addLast()` 等修改操作取决于具体实现。不可修改的集合不支持这些操作。

#### 2.4 Map 的常用增强方法 · JDK 8

```java
Map<String, List<String>> byClass = new HashMap<>();
byClass.computeIfAbsent("一班", key -> new ArrayList<>()).add("张三");
byClass.computeIfAbsent("一班", key -> new ArrayList<>()).add("李四");
System.out.println(byClass.get("一班")); // [张三, 李四]

Map<String, Integer> counts = new HashMap<>();
for (String name : List.of("Java", "SQL", "Java")) {
    counts.merge(name, 1, Integer::sum);
}
System.out.println(counts.getOrDefault("Java", 0));   // 2
System.out.println(counts.getOrDefault("Docker", 0)); // 0
```

| 方法 | 适用场景 | 关键行为 |
| --- | --- | --- |
| `getOrDefault` | 读取计数 | 缺少键时返回默认值，不写入 Map。键存在且值为 `null` 时返回 `null` |
| `putIfAbsent` | 设置初始值 | 缺少键或映射值为空时才写入，实参会提前求值 |
| `computeIfAbsent` | 按需创建分组列表 | 缺少键或映射值为空时才调用函数，计算结果为空时不添加新值 |
| `computeIfPresent` | 键存在时更新值 | 键存在且原值非 `null` 时才执行计算；返回 `null` 时删除该键 |
| `merge` | 合并计数、金额或数量 | 原值缺失或为 `null` 时采用传入值，否则执行合并函数。合并结果为 `null` 时删除映射 |
| `replaceAll` | 批量更新全部值 | 按 `(key, oldValue) -> newValue` 就地替换所有条目的值 |

「分桶 + 回填」场景里这两个方法是配对使用的：写入时用 `computeIfAbsent` 保证桶一定存在，读出时用 `getOrDefault` 保证没有桶时不返回 `null`。多子表批量组装的完整模板见 [MyBatis 进阶篇 8.3 多子表批量组装](../../MyBatis/知识笔记/MyBatis进阶篇.md#83-多子表批量组装)。

这些方法需要结合具体 Map 的并发保证来使用。普通 `HashMap` 不支持无保护的并发写入。即便使用 `ConcurrentHashMap` 原子地创建某个列表，列表自身的并发修改也要单独处理。此外，**不要在 `computeIfAbsent` 的计算函数里再次修改同一个 Map**——在 `ConcurrentHashMap` 中可能触发 `IllegalStateException: Recursive update` 甚至锁死同一桶位。

#### 2.5 按条件安全删除：`Collection.removeIf` · JDK 8

在遍历集合时按条件删除元素，用 `removeIf` 可以直接替代会触发 `ConcurrentModificationException` 的 `for-each + remove`（`fail-fast` 与 `modCount` 原理见 [Java 集合框架 6.4 什么是 fail-fast 机制](../核心语法/Java集合框架.md#64-什么是-fail-fast-机制如何避免)），以及代码冗长的手动 `Iterator` 循环。

```java
entities.removeIf(entity -> entity.getHp() <= 0);
```

- `removeIf` 是 `Collection` 接口提供的默认方法，接收一个 `Predicate<? super E>`：对集合中每个元素执行判断，返回 `true` 则删除该元素，返回 `false` 则保留。
- 返回值为 `boolean`，只有实际删除了至少一个元素时才返回 `true`。

| 写法 | 风险/缺点 | 结论 |
| --- | --- | --- |
| `for (E e : list) { if (条件) list.remove(e); }` | 触发 `ConcurrentModificationException`，直接崩溃 | 禁止使用 |
| `Iterator` 手动循环 + `it.remove()` | 语法冗长，需要手动管理迭代器 | 可用但不简洁 |
| `list.removeIf(e -> 条件)` | 语法简洁；集合须支持删除，且不自动提供线程安全 | 按条件批量删除时首选 |

`Collection.removeIf` 的默认实现底层仍使用迭代器删除（`ArrayList` 等具体集合类会覆盖为更高效的实现）：

```java
// 简化版 Collection.removeIf 默认实现逻辑
public boolean removeIf(Predicate<? super E> filter) {
    Objects.requireNonNull(filter);
    boolean removed = false;
    Iterator<E> it = iterator();
    while (it.hasNext()) {
        if (filter.test(it.next())) {
            it.remove();
            removed = true;
        }
    }
    return removed;
}
```

> 不可修改集合（如 `List.of(...)`）调用 `removeIf` 会抛出 `UnsupportedOperationException`；多线程共享集合仍需配合同步或并发集合使用。

---

## 第二部分　函数式编程与数据处理

---

### 3. Lambda 表达式与函数式接口 · JDK 8

#### 3.1 把一段行为作为参数

```java
List<String> names = new ArrayList<>(List.of("Java", "SQL", "Spring"));
names.sort((a, b) -> Integer.compare(a.length(), b.length()));
System.out.println(names); // [SQL, Java, Spring]
```

`sort` 接受一个 `Comparator<String>`。Lambda 中的 `a`、`b` 是待比较的两个字符串，返回负数、零、正数分别表示前者排在前面、两者排序等价、前者排在后面。

| 写法 | 含义 |
| --- | --- |
| `() -> "OK"` | 无参数，返回一个值 |
| `() -> { System.out.println("OK"); }` | 无参数，执行语句块，不返回值（适配 `Runnable` 这类无参 void 方法） |
| `s -> s.length()` | 一个参数，返回表达式结果 |
| `(a, b) -> a + b` | 两个参数，返回相加结果 |
| `s -> { String t = s.strip(); return t.length(); }` | 多条语句，显式返回结果 |

`()`、`->`、`{}` 各管一段：`()` 里放参数（空括号就是一个都不收），`->` 分隔参数与执行内容，`{}` 包住要执行的语句。因此 `() -> { int result = 10 / 0; }` 的含义是「一段不接收参数、执行时会抛异常的代码」，它本身不会立刻运行，只有被调用时才执行——这正是它能作为参数交给 JUnit 的前提。

**大括号可以省，分号要一起省。** 只有一个表达式时，可省掉 `{}` 与结尾分号，写成 `() -> System.out.println("你好")`；一旦超过一条语句，就必须用 `{}` 包成代码块，块内每条语句照常以分号结尾。单表达式时两种写法完全等价，学习阶段保留大括号更容易看清层次。另外别把两种括号混起来：`()` 是方法调用的参数列表，`{}` 只用来包 Lambda 的执行内容。

#### 3.2 `@FunctionalInterface` 与四种常用函数式接口

函数式接口指**有且仅有一个抽象方法**的接口，是 Lambda 表达式的目标类型。标注 `@FunctionalInterface` 后，编译器会在编译期强制校验该约束，违反即报错。

**核心规则**：
1. 接口内**有且仅有一个抽象方法**；
2. 允许同时定义 `default` 默认方法、`static` 静态方法（JDK 9 起还允许 `private` 方法）；
3. 允许声明重写 `Object` 类的公有方法（如 `equals`、`toString`），不计入抽象方法数量；
4. `@FunctionalInterface` 注解本身不是强制的，但强烈建议标注，防止后续维护误加第二个抽象方法。

| 对比项 | 普通接口 | 函数式接口 |
| --- | --- | --- |
| 抽象方法数量 | 不限数量 | 有且仅有 1 个 |
| 注解校验 | 无 | 建议标注 `@FunctionalInterface` 做编译期校验 |
| 实现方式 | 实现类 / 匿名内部类 | 支持直接用 Lambda 表达式或方法引用 |
| 典型用途 | 定义对象的一组行为契约 | 表示单一行为、回调规则、流式数据处理 |

```java
@FunctionalInterface
public interface FuncDemo {
    // 唯一抽象方法
    void run();
}
```

JDK 内置的四大常用函数式接口：

| 接口 | 分类 | 核心方法 | 输入与输出 | 用途 |
| --- | --- | --- | --- | --- |
| `Predicate<T>` | 断言型 | `test(T)` | T → boolean | 判断是否满足条件 |
| `Function<T,R>` | 函数型 | `apply(T)` | T → R | 转换数据 |
| `Consumer<T>` | 消费型 | `accept(T)` | T → void | 消费数据、执行操作 |
| `Supplier<T>` | 供给型 | `get()` | 无输入 → T | 按需生成数据 |

```java
Predicate<Integer> passed = score -> score >= 60;
Function<String, Integer> length = s -> s.length();
Consumer<String> print = s -> System.out.println(s);
Supplier<List<String>> factory = () -> new ArrayList<>();

System.out.println(passed.test(75)); // true
System.out.println(length.apply("Java")); // 4
print.accept("OK");
List<String> names = factory.get();
```

`BiFunction<T,U,R>` 接受两个参数并返回一个结果。`UnaryOperator<T>` 的输入输出类型相同。`IntPredicate`、`ToIntFunction<T>` 等接口用于减少基本类型与包装类型之间的转换。

**函数式接口的链式组合**：内置函数式接口自带默认组合方法，可以把简单规则拼装为复合规则：

```java
Predicate<String> notBlank = s -> s != null && !s.isBlank();
Predicate<String> isJava = s -> s.contains("Java");
Predicate<String> valid = notBlank.and(isJava);           // and / or / negate

Function<String, String> trim = String::strip;
Function<String, Integer> len = String::length;
Function<String, Integer> trimThenLen = trim.andThen(len); // 先 trim 再 len（compose 顺序相反）

Consumer<String> log = s -> System.out.println("LOG: " + s);
Consumer<String> audit = s -> System.out.println("AUDIT: " + s);
log.andThen(audit).accept("提交订单");
```

#### 3.3 捕获局部变量

```java
int cutoff = 60;
Predicate<Integer> passed = score -> score >= cutoff;
// cutoff = 70;  // 取消注释后编译失败
System.out.println(passed.test(65)); // true
```

Lambda 捕获的外部局部变量必须是 `final` 或**事实上不可变（effectively final）**，否则编译报错：

```java
int killCount = 0;
// 编译报错：Variable used in lambda expression should be final or effectively final
entities.removeIf(entity -> {
    if (entity.getHp() <= 0) {
        killCount++; // ❌ 不允许在 Lambda 内修改外部局部变量
        return true;
    }
    return false;
});
```

**原因与替代方案**：
- **捕获的是值的拷贝**：局部变量存放在栈帧上，Lambda 捕获基本类型的数值拷贝或引用类型的引用拷贝，因此禁止对局部变量重新赋值；但通过捕获的对象引用仍可修改对象内部状态，这条语言规则不能自动保证无副作用或线程安全。
- **需要在 Lambda 内计数或累加时**：
  - 单线程场景：将计数器定义为**类的成员变量**（对象在堆上，Lambda 捕获对象引用），或使用单元素数组；
  - 多线程场景：使用 `AtomicInteger`（如 `count.incrementAndGet()`，底层基于 CAS 保证原子更新，避免普通 `count++` 丢失更新）。

---

### 4. 方法引用与接口方法 · JDK 8、9

#### 4.1 方法引用

当 Lambda 只是把参数交给已有方法时，可以用 `::` 简写。编译器会根据目标函数式接口推断参数与返回值。

| 类型 | Lambda | 方法引用 |
| --- | --- | --- |
| 静态方法 | `s -> Integer.parseInt(s)` | `Integer::parseInt` |
| 指定对象的实例方法 | `s -> System.out.println(s)` | `System.out::println` |
| 由第一个参数提供调用对象 | `s -> s.length()` | `String::length` |
| 当前对象的实例方法 | `e -> this.toItem(e)` | `this::toItem` |
| 构造方法 | `() -> new ArrayList<>()` | `ArrayList::new` |
| 数组构造 | `len -> new int[len]` | `int[]::new` |

```java
record Student(long id, String name, int score) {}

List<Student> students = new ArrayList<>(List.of(
    new Student(2, "李四", 90),
    new Student(1, "张三", 90),
    new Student(3, "王五", 75)
));
students.sort(Comparator.comparingInt(Student::score)
    .reversed()
    .thenComparingLong(Student::id));

System.out.println(students.stream().map(Student::name).toList());
// [张三, 李四, 王五]
```

这里先让分数降序，再让同分学生按 ID 升序。若把 `reversed()` 放在整个组合比较器的末尾，两个排序条件都会反转。普通实体有 `getScore()` 时写 `Student::getScore`，record 默认写 `Student::score`。

#### 4.2 接口中的默认、静态和私有方法

```java
@FunctionalInterface
interface ScoreRule {
    boolean matches(int score);

    default boolean accepts(int score) {
        return inRange(score) && matches(score);
    }

    static ScoreRule atLeast(int min) {
        return score -> score >= min;
    }

    private static boolean inRange(int score) {
        return score >= 0 && score <= 100;
    }
}
```

- `default` 方法在 JDK 8 中提供默认实现，实现类可以覆盖。两个无继承关系的接口提供冲突的默认实现时，实现类需要显式解决冲突。
- 接口的 `static` 方法通过接口名调用。例如 `ScoreRule.atLeast(60).accepts(75)` 返回 `true`。
- JDK 9 允许接口定义私有方法，用于复用内部逻辑。它们不属于实现类对外提供的接口。


---

### 5. Stream API · JDK 8

#### 5.1 数据源、中间操作与终止操作

Stream 用来描述如何处理一批数据。集合负责保存元素，流负责组织计算过程。

| 核心特性 | 说明 |
| --- | --- |
| **不存储数据** | Stream 不是集合，而是数据计算的“管道” |
| **不改变源数据** | 操作后原集合内容不变，返回新结果 |
| **惰性求值** | 中间操作不会立刻执行，遇到终止操作才触发 |
| **一次性消费** | 流只能消费一次，用完即关闭；再次计算需重新建流 |
| **函数式链式调用** | 参数多为 Lambda 或方法引用，支持流水线组合 |

```text
+--------------------+       +--------+   +--------+   +-----+   +---------+
| stream of elements +-----> | filter +-> | sorted +-> | map +-> | collect |
+--------------------+       +--------+   +--------+   +-----+   +---------+
```

**常见建流方式**：

```java
// 1. 集合（最常用）
list.stream();
list.parallelStream();                              // 并行流

// 2. 数组
Arrays.stream(array);
Arrays.stream(array, from, to);                     // 指定范围

// 3. 直接创建与无限流
Stream.of("a", "b", "c");
Stream.empty();                                     // 空流
Stream.iterate(0, n -> n + 2).limit(10);            // 0, 2, 4, 6...
Stream.generate(Math::random).limit(5);             // 5 个随机数

// 4. 其他来源
"abc".chars();                                      // IntStream
Files.lines(Paths.get("file.txt"));                 // 文件逐行（需配合 try-with-resources 关闭）
Pattern.compile(",").splitAsStream("a,b,c");        // 正则切分为流
```

```java
record Student(String name, int score) {}

List<Student> students = List.of(
    new Student("张三", 85),
    new Student("李四", 58),
    new Student("王五", 92)
);

List<String> names = students.stream()
    .filter(s -> s.score() >= 60)
    .sorted(Comparator.comparingInt(Student::score).reversed())
    .map(Student::name)
    .toList();

System.out.println(names); // [王五, 张三]
```

| 阶段 | 本例操作 | 这一阶段的结果 |
| --- | --- | --- |
| 数据源 | `stream()` | 从学生列表建立流 |
| 筛选 | `filter` | 保留张三、王五 |
| 排序 | `sorted` | 王五在前，张三在后 |
| 转换 | `map` | 从每个学生取出姓名，类型变为 `Stream<String>` |
| 终止 | `toList` | 收集为 `List<String>` |

中间操作通常是惰性的，终止操作触发计算。每个流只能消费一次，需要再次计算时从数据源重新创建流。中间操作可能被优化掉，避免用 `peek` 执行必须发生的写库、计数或审计操作。

**日常固定的流水线顺序**：

```text
集合 → .stream() → .filter(...) → .map(...) → .toList()
       建流        先筛掉不要的     再把元素变成另一种类型   打包成新集合
```

顺序按“先筛后改”写即可：先把范围缩小，再对留下的元素做转换，能少做无用计算。业务代码 95% 的用法都落在这条链上，其余中间操作（`sorted`、`distinct`、`flatMap`）按需插在 `filter` 与 `map` 之间。

写不动时不必硬凑：先用普通 `for` 循环写通，再在 IDE 里把光标放到循环上按 `Alt + Enter`，选择转换为 Stream（IntelliJ 提供 “Replace with collect/toList” 一类意图操作），对照生成结果看几遍即可熟悉映射关系。

#### 5.2 常用中间操作

| 方法 | 作用 | 容易忽略的地方 |
| --- | --- | --- |
| `filter(predicate)` | 保留满足条件的元素 | 返回元素类型不变 |
| `map(function)` | 逐个转换元素 | 可改变元素类型 |
| `flatMap(function)` | 将各元素生成的流合并为一个流 | 适合展开嵌套集合 |
| `distinct()` | 去重 | 依赖元素相等性，按 ID 去重需另行定义规则 |
| `sorted(comparator)` | 排序 | 通常需要先看到全部输入 |
| `peek(consumer)` | 遍历查看（常用于调试打印） | 中间操作可能被优化跳过，不要用来做必须执行的业务副作用 |
| `skip(n)`、`limit(n)` | 跳过、截取 | 先排序再截取才有确定的排名含义 |
| `takeWhile`、`dropWhile`，JDK 9 | 取出、跳过满足条件的连续前缀 | 对有序流只检查开头的连续部分 |

```java
List<List<String>> groups = List.of(
    List.of("Java", "MySQL"),
    List.of("Java", "Docker")
);
List<String> skills = groups.stream()
    .flatMap(List::stream)
    .distinct()
    .toList();
System.out.println(skills); // [Java, MySQL, Docker]

List<Integer> scores = List.of(90, 55, 85);
System.out.println(scores.stream().takeWhile(s -> s >= 60).toList()); // [90]
System.out.println(scores.stream().filter(s -> s >= 60).toList());    // [90, 85]
```

`map(List::stream)` 得到的是包含多个流的流。`flatMap(List::stream)` 会把每个子列表中的元素送入同一个结果流。

#### 5.3 终止操作与基本类型流

```java
List<Integer> scores = List.of(80, 90, 100);
int sum = scores.stream().mapToInt(Integer::intValue).sum();                        // IntStream
long count = scores.stream().mapToLong(Long::valueOf).count();                      // LongStream
double avg = scores.stream().mapToDouble(Double::valueOf).average().orElseThrow();  // DoubleStream
int total = scores.stream().reduce(0, Integer::sum);

// 数值流转回对象流（装箱）
Stream<Integer> boxed = IntStream.range(1, 100).boxed();

System.out.println(sum);   // 270
System.out.println(avg);   // 90.0
System.out.println(total); // 270
```

| 方法 | 返回值或语义 |
| --- | --- |
| `collect(collector)` | 按收集器汇总为集合、Map、字符串或统计对象（最常用） |
| `toArray()` | 转为 `Object[]`（或 `toArray(String[]::new)` 转为指定类型数组） |
| `count()` | 返回 `long` 类型的元素数 |
| `findFirst()`、`findAny()` | 取得第一个或任意一个元素，可能为空 |
| `anyMatch`、`allMatch`、`noneMatch` | 判断至少一个、全部、全部不满足。空流分别返回 `false`、`true`、`true` |
| `min`、`max` | 返回可能为空的最小值或最大值 |
| `mapToInt`、`mapToLong`、`mapToDouble` | 转为基本类型流，可直接调用 `sum`、`average` 等 |
| `reduce` | 用同一种运算归并元素。带初始值时要选择该运算的单位元，如加法用 0 |
| `forEach` | 按元素执行操作。并行流若要保持已有顺序，可用 `forEachOrdered` |

空流的总和为 0，平均值为空。业务上“无人参加考试”和“平均分为 0”可能含义不同，使用 `orElse(0)` 之前应先确定规则。

#### 5.4 如何得到可修改的列表

| 写法 | 版本 | 结果 |
| --- | --- | --- |
| `stream.toList()` | 16 | 不可修改，允许保留流中的 `null` |
| `stream.collect(Collectors.toList())` | 8 | 规范未保证具体实现和可修改性 |
| `stream.collect(Collectors.toUnmodifiableList())` | 10 | 不可修改，拒绝 `null` |
| `stream.collect(Collectors.toCollection(ArrayList::new))` | 8 | 明确得到可修改的 `ArrayList` |

**项目取舍**　已经在内存中的少量数据适合用流转换。大表的筛选、排序、聚合和分页通常优先交给数据库执行，避免把全表取回 JVM 后再做 `skip` 和 `limit`。需要提前跳出、多步状态变化或逐项处理异常时，普通循环往往更清楚。

#### 5.5 常用代码模板与注意事项

**1. 列表逐个转换（替代 `for` 循环）**

```java
// 每个元素交给已有的转换方法，结果仍是列表
List<UserResponse> responses = users.stream()
    .map(UserResponse::from)   // 方法引用，等价于 u -> UserResponse.from(u)
    .toList();                 // JDK 16+，返回不可修改列表
```

等价的传统写法：

```java
List<UserResponse> responses = new ArrayList<>();
for (User user : users) {
    responses.add(UserResponse.from(user));
}
```

两种写法得到的元素内容相同，区别只在 `toList()` 的结果不能增删。转换后还要继续追加、删除元素时，用 `new ArrayList<>(...)` 包一层或改用 `collect(Collectors.toCollection(ArrayList::new))`。

**2. 常用业务模板速查**

```java
// (1) 过滤 + 转换 + 去重排序
List<String> names = users.stream()
    .filter(u -> u.getAge() >= 18)
    .map(User::getName)
    .distinct()
    .sorted()
    .toList();

// (2) 取 Top N
List<User> top3 = users.stream()
    .sorted(Comparator.comparing(User::getScore).reversed())
    .limit(3)
    .toList();

// (3) 拼接 ID 字符串 -> "1,2,3,4"
String ids = userList.stream()
    .map(u -> String.valueOf(u.getId()))
    .collect(Collectors.joining(","));

// (4) 查找首个匹配项并防空值
User first = users.stream()
    .filter(u -> u.getAge() > 18)
    .findFirst()
    .orElse(null);  // 或 orElseThrow() / ifPresent()

// (5) 大数据量并行求和（评估后再用）
long total = numbers.parallelStream()
    .mapToLong(Long::longValue)
    .sum();
```

**3. Stream 使用注意事项**

| 注意点 | 说明 |
| --- | --- |
| **流只能消费一次** | 终止操作后流即关闭，再次遍历需重新 `stream()` |
| **避免在流中修改外部变量** | Lambda 要求捕获的局部变量为 `final` 或 effectively final |
| **谨慎使用并行流** | 数据量小、涉及线程安全或要求严格有序时不要用 `parallelStream()` |
| **不要在 Stream 中直接抛受检异常** | 标准函数式接口不支持直接抛出 checked exception，需封装处理或改用普通循环 |
| **复杂逻辑适当拆分** | 链式调用过长时拆成多步或提取命名方法，保证可读性 |
| **优先使用方法引用** | `map(User::getName)` 比 `map(u -> u.getName())` 更简洁 |
| **`toList()` 返回不可修改列表** | 结果不能增删；需后续修改时用 `new ArrayList<>(...)` 或 `Collectors.toCollection(ArrayList::new)` |

---

### 6. Collectors（收集器） · JDK 8

#### 6.1 分组、计数与求平均值

```java
record Student(String name, String group, int score) {}

List<Student> students = List.of(
    new Student("张三", "一班", 80),
    new Student("李四", "一班", 90),
    new Student("王五", "二班", 55)
);

Map<String, List<Student>> groups = students.stream()
    .collect(Collectors.groupingBy(Student::group));

Map<String, Long> counts = students.stream()
    .collect(Collectors.groupingBy(Student::group, Collectors.counting()));

Map<String, Double> averages = students.stream()
    .collect(Collectors.groupingBy(
        Student::group, Collectors.averagingInt(Student::score)));

System.out.println(groups.get("一班").size()); // 2
System.out.println(counts.get("二班"));        // 1
System.out.println(averages.get("一班"));      // 85.0
```

`groupingBy` 的第一个参数决定按什么分组，第二个参数决定每组如何处理。省略第二个参数时，默认把每组元素收集为列表。默认产生的 Map 不保证键的遍历顺序。

按外键分组后回填对象集合属性的完整用法（先查主表、`IN` 批量查子表、内存分组）见 [MyBatis 进阶篇 8.2 N+1 问题](../../MyBatis/知识笔记/MyBatis进阶篇.md#82-n1-问题)。

#### 6.2 转成 Map 时处理重复键

```java
record Attempt(long studentId, int score) {}
List<Attempt> attempts = List.of(
    new Attempt(1, 75), new Attempt(1, 88), new Attempt(2, 91)
);

Map<Long, Integer> best = attempts.stream()
    .collect(Collectors.toMap(
        Attempt::studentId,
        Attempt::score,
        Integer::max
    ));
System.out.println(best.get(1L)); // 88
```

`toMap` 的三个参数分别决定键、值和重复键的合并方式。只有两个参数时，出现重复键会抛出 `IllegalStateException`。**注意：`Collectors.toMap` 不允许映射出的 value 为 `null`**（内部调用 `HashMap.merge`，遇到 `null` 值直接抛 `NullPointerException`），允许空值时需改用 `forEach` 或 `collect(HashMap::new, (m, e) -> m.put(k, v), HashMap::putAll)`。

| 业务要求 | 处理方式 |
| --- | --- |
| 一个 ID 只允许对应一条记录 | 使用双参数 `toMap`，让不符合约束的数据暴露出来 |
| 同一学生保留最高分 | 使用 `Integer::max` |
| 同一学生保留全部成绩 | 使用 `groupingBy` 配合 `mapping` |
| ID 对应整个对象 | 值映射使用 `Function.identity()` |

#### 6.3 二分、映射与拼接

```java
List<Integer> scores = List.of(80, 55, 90);
Map<Boolean, List<Integer>> result = scores.stream()
    .collect(Collectors.partitioningBy(s -> s >= 60));
System.out.println(result.get(false)); // [55]

String text = scores.stream()
    .map(String::valueOf)
    .collect(Collectors.joining(", "));
System.out.println(text); // 80, 55, 90
```

`partitioningBy` 固定产生 `true` 和 `false` 两组，即使某组没有元素也会保留该键。`Collectors.mapping` 可以在分组后只提取需要的字段，例如 `groupingBy(Student::group, mapping(Student::name, toList()))`，这里假设已静态导入对应的收集器方法。

#### 6.4 常用收集器速查

```java
// 1. 收集为指定集合类型
Set<User> userSet = users.stream().collect(Collectors.toSet());
LinkedList<User> linked = users.stream().collect(Collectors.toCollection(LinkedList::new));

// 2. 数值统计（计数、求和、平均、一次性汇总全部统计信息）
long count = users.stream().collect(Collectors.counting());
int totalAge = users.stream().collect(Collectors.summingInt(User::getAge));
double avgAge = users.stream().collect(Collectors.averagingInt(User::getAge));
IntSummaryStatistics stats = users.stream().collect(Collectors.summarizingInt(User::getAge));
// stats 提供 getCount() / getSum() / getAverage() / getMin() / getMax()

// 3. 最值与归约
Optional<User> oldest = users.stream()
    .collect(Collectors.maxBy(Comparator.comparing(User::getAge)));
int ageSum = users.stream()
    .collect(Collectors.reducing(0, User::getAge, Integer::sum));

// 4. 字符串拼接的三种重载
names.stream().collect(Collectors.joining());                 // "abc"
names.stream().collect(Collectors.joining(", "));             // "a, b, c"
names.stream().collect(Collectors.joining(", ", "[", "]"));   // "[a, b, c]"

// 5. collectingAndThen：收集完成后再做一次收尾转换
List<String> unmodifiable = names.stream()
    .collect(Collectors.collectingAndThen(Collectors.toList(), Collections::unmodifiableList));

// 6. teeing（JDK 12）：一次遍历同时完成两个收集器并合并结果，避免把流遍历两遍
record Range(int min, int max) {}
Range range = Stream.of(80, 55, 92, 70).collect(Collectors.teeing(
    Collectors.minBy(Integer::compareTo),
    Collectors.maxBy(Integer::compareTo),
    (min, max) -> new Range(min.orElse(0), max.orElse(0))
)); // Range[min=55, max=92]
```

---

### 7. Optional（可能为空的结果） · JDK 8

`Optional<T>` 用返回类型表达“可能有一个结果，也可能没有结果”。适合按 ID 查询、查找首个匹配项、取最大值等场景。

#### 7.1 创建与转换

```java
record User(long id, String name) {}

User user = null;
Optional<User> result = Optional.ofNullable(user);
String name = result.map(User::name)
    .map(String::strip)
    .filter(s -> !s.isEmpty())
    .orElse("匿名用户");

System.out.println(name); // 匿名用户
```

| 方法 | 行为 |
| --- | --- |
| `Optional.of(value)` | 要求值非空，传入 `null` 立即抛出异常 |
| `Optional.ofNullable(value)` | 允许传入 `null`，此时得到空 Optional |
| `Optional.empty()` | 直接表示无结果 |
| `map(fn)` | 有值时转换，转换结果为 `null` 时变为空 |
| `flatMap(fn)` | 转换函数本身返回 Optional 时，避免形成嵌套 |
| `filter(predicate)` | 有值且满足条件时保留，否则变为空 |
| `isPresent()` | 判断是否有值 |
| `ifPresent(action)` | 有值时执行操作 |
| `ifPresentOrElse(action, emptyAction)`，JDK 9 | 有值执行前者，无值执行后者，替代 `if (opt.isPresent()) ... else ...` |
| `or(supplier)`，JDK 9 | 无值时惰性返回另一个 `Optional`（适合一级缓存未命中再查二级数据源） |
| `orElseThrow(supplier)` | 无值时按需创建并抛出指定异常 |
| `stream()`，JDK 9 | 将 Optional 转为含零个或一个元素的流 |
| `isEmpty()`，JDK 11 | 判断是否无值 |

#### 7.2 orElse 与 orElseGet

```java
Optional<String> cached = Optional.of("缓存命中");
Supplier<String> fallback = () -> {
    System.out.println("加载备用数据");
    return "备用数据";
};

String first = cached.orElse(fallback.get()); // 会打印
String second = cached.orElseGet(fallback);   // 不打印
System.out.println(first.equals(second));     // true
```

Java 调用方法之前会先求实参的值。`orElse(fallback.get())` 即使已有值也会执行 `get()`。`orElseGet(fallback)` 传递的是生成结果的行为，只有无值时才调用。默认值涉及查询、网络请求或复杂计算时尤其要注意。

#### 7.3 按业务语义处理空结果

- 查询单个必需对象时，可用 `orElseThrow(() -> new NoSuchElementException("用户不存在"))`，再由应用层统一处理。
- 查询列表没有记录时，通常直接返回空集合。只有需要区分“未查询”和“已查询但无数据”等状态时，才考虑再包一层。
- 已声明返回 `Optional<T>` 的方法应返回有效的 Optional 实例。对空 Optional 直接调用 `get()` 会抛出异常。
- JDK 的 `Optional` 主要面向方法返回值。普通实体字段、接口入参和序列化对象应结合框架约定决定是否使用。

---

## 第三部分　分支、类型与字符串

---

### 8. switch 表达式 · JDK 14

#### 8.1 通过分支返回值

```java
enum Status { DRAFT, SUBMITTED, REVIEWING, APPROVED, REJECTED }

Status status = Status.REVIEWING;
String label = switch (status) {
    case DRAFT -> "草稿";
    case SUBMITTED, REVIEWING -> "处理中";
    case APPROVED -> "已通过";
    case REJECTED -> "未通过";
};
System.out.println(label); // 处理中
```

- `case ... ->` 不会继续执行下一个分支，无需写 `break`。
- 多个常量可以共用一个分支。
- 作为表达式时必须覆盖所有可能的正常取值。列全枚举常量后可以省略 `default`，这样新增枚举常量时，重新编译会提示遗漏。
- 赋值语句结束时，右花括号后要写分号。

#### 8.2 多行分支与 yield

```java
int round = 2;
int hours = switch (round) {
    case 1 -> 72;
    case 2, 3 -> {
        int days = 4 - round;
        yield days * 24;
    }
    default -> throw new IllegalArgumentException("无效轮次");
};
System.out.println(hours); // 48
```

`yield` 把当前分支的值交给 switch 表达式。`return` 用于从方法返回，`break` 用于跳出相应语句或循环。简单常量映射直接用箭头返回即可。

#### 8.3 `return switch`、穷尽性检查与旧式 switch 对比

`switch` 表达式可以直接跟在 `return` 后，先按条件命中分支，再把该分支算出的值作为方法返回值（末尾分号属于 `return` 语句）：

```java
private boolean isAllowed(int oldStatus, int newStatus) {
    return switch (oldStatus) {
        case 1 -> newStatus == 2 || newStatus == 3 || newStatus == 4;
        case 3 -> newStatus == 1 || newStatus == 4;
        default -> false;
    };
}
```

传入 `1 → 3` 时，先选中 `case 1`，再计算 `false || true || false`，最终返回 `true`。

**穷尽性检查避免漏分支**：相比多个 `if` 各自 `return` 容易遗漏兜底路径导致编译报错 `missing return statement`：

```java
// 编译报错：传入 2 → 3 时三个 if 都不命中，方法缺少返回值
private boolean isAllowed(int oldStatus, int newStatus) {
    if (oldStatus == 1 && newStatus == 3) return true;
    if (oldStatus == 3 && newStatus == 1) return true;
    if (oldStatus == 3 && newStatus == 4) return true;
}
```

使用 `return switch` 时，编译器强制要求覆盖所有可能取值（或提供 `default`），既保证穷尽性，也不必在方法末尾额外补写 `return false`。

| 对比维度 | 旧式 `case X:` | 箭头 `case X ->` |
| --- | --- | --- |
| 是否贯穿 | 会贯穿，需要手写 `break` | 不会贯穿，不需要 `break` |
| 能否作为表达式 | 不能（只能配合 `return` / 赋值语句） | 能，可直接 `return switch (...)` 或赋值 |
| 多语句分支 | 直接写多条语句 | 用花括号 `{ ... }` 包裹，并用 `yield` 返回本分支值 |

---

### 9. 模式匹配与密封类型 · JDK 16、17、21

#### 9.1 instanceof 模式匹配 · JDK 16

```java
Object value = " Java ";
if (value instanceof String text && !text.isBlank()) {
    System.out.println(text.strip()); // Java
}

if (!(value instanceof String name)) {
    throw new IllegalArgumentException("需要字符串");
}
System.out.println(name.length()); // 6
```

类型匹配成功后，编译器会在能够确定匹配成立的范围内提供变量。`&&` 的右侧只在左侧成立时执行，因此可以使用 `text`。原值为 `null` 时，`instanceof` 返回 `false`。

#### 9.2 sealed 限制继承范围 · JDK 17

当某类业务结果只有有限几种形式，而且每种结果携带的数据不同，可以使用密封接口配合 record。

```java
sealed interface Result permits Accepted, Rejected {}

record Accepted(long courseId) implements Result {}
record Rejected(String reason) implements Result {}
```

`permits` 指定允许直接实现或继承的类型。直接子类通常需要选择 `final`、`sealed` 或 `non-sealed` 中的一种。record 隐式为 `final`。密封类型与其允许的直接子类型必须位于同一命名模块内，使用未命名模块时必须在同一包内。

**如何选择**　状态只有名称和统一属性时，枚举通常更简单。成功携带课程 ID，失败携带原因，而且希望调用方分别处理时，密封接口与记录类的组合更合适。

#### 9.3 switch 模式匹配与 record 解构 · JDK 21

下例使用上面的 `Result`、`Accepted`、`Rejected`。

```java
static String describe(Result result) {
    return switch (result) {
        case null -> "未返回结果";
        case Accepted(long id) -> "已选课程 " + id;
        case Rejected(String reason) when reason == null || reason.isBlank()
            -> "未提供拒绝原因";
        case Rejected(String reason) -> "未通过，原因是" + reason;
    };
}
```

- `case Accepted(long id)` 同时匹配记录类型并取出组件值，这种写法称为 **record 模式**。
- `when` 在模式匹配成功后增加条件。带条件的分支通常放在同类型的无条件分支之前，否则可能被前面的分支完全覆盖而无法编译。
- 直接子类型全部覆盖后，可以省略 `default`。未来增加新的结果类型时，重新编译能发现遗漏。
- 普通 `default` 不会接住 `null`。允许空值时显式写 `case null`，也可以在进入 switch 前拒绝空值。

---

### 10. var 局部变量类型推断 · JDK 10

```java
var name = "Java";                          // String
var scores = new ArrayList<Integer>();       // ArrayList<Integer>
var groups = new HashMap<String, List<Long>>();
scores.add(90);
// scores.add("90"); // 编译失败
```

编译器根据初始化表达式推断变量的静态类型。推断完成后，赋值和方法调用仍受该类型约束。

- 适合右侧已经明确给出类型、左侧泛型较长的局部变量。
- 普通局部变量必须有可推断类型的初始化表达式。`var x = null`、`var f = s -> s.length()` 都缺少足够的类型信息。
- 字段、普通方法参数和方法返回值不能这样声明。JDK 11 允许对 Lambda 形参统一使用 `var`，常见用途是添加参数注解。
- `var list = new ArrayList<>()` 会推断为 `ArrayList<Object>`。希望存放字符串时写 `new ArrayList<String>()`，或在左侧声明 `List<String>`。
- 不确定实际类型时看等号右边：字面量一眼可见；右边是方法调用时，跳到方法定义查看返回类型，例如 `SecurityContextHolder.createEmptyContext()` 返回 `SecurityContext`。

---

### 11. 字符串方法与文本块 · JDK 11、15

#### 11.1 常用字符串方法

| 方法 | 版本 | 示例结果 |
| --- | --- | --- |
| `isBlank()` | 11 | `"  ".isBlank()` 为 `true`，而 `isEmpty()` 为 `false` |
| `strip()` | 11 | 按 `Character.isWhitespace` 去除首尾空白 |
| `stripLeading()`、`stripTrailing()` | 11 | 分别处理开头、结尾的空白 |
| `lines()` | 11 | 按行生成 `Stream<String>` |
| `repeat(n)` | 11 | `"ab".repeat(2)` 得到 `"abab"` |
| `indent(n)` | 12 | 按行增减缩进空格并在末尾规范换行 |
| `transform(fn)` | 12 | 将字符串交给函数转换，便于链式调用：`" java ".transform(String::strip).transform(String::toUpperCase)` |
| `formatted(args)` | 15 | `"第%d轮".formatted(2)` 得到 `"第2轮"` |

`trim()` 处理首尾编码值不超过 U+0020 的字符。`strip()` 的空白判断覆盖更多 Unicode 空白字符。拼接多个字符串还可直接使用 JDK 8 的 `String.join(", ", List.of("A", "B"))`。调用任何实例方法前都要考虑引用本身是否为 `null`。

#### 11.2 文本块 · JDK 15

```java
String sql = """
    SELECT id, name, score
    FROM student
    WHERE class_name = ?
      AND score >= ?
    ORDER BY score DESC, id ASC
    """;

System.out.println(sql.endsWith("\n")); // true
```

文本块适合多行 SQL、JSON 和测试文本。开头的三个双引号后必须换行。编译器以各非空行和结束分隔符 `"""` 中最左边的列作为公共缩进基准并剥离；结束分隔符单独占一行时，末尾会保留一个换行符。

**两个实用转义符（JDK 15）**：
- 行尾 `\`：连接下一行、抑制换行符（适合超长文本在源码里折行，但运行时仍为单行）；
- `\s`：转换为普通空格并阻止编译器剥离该行末尾的空白字符（常用于固定宽度对齐文本）。

```java
String singleLine = """
    Hello \
    World"""; // "Hello World"（无换行）
```

这里的 `?` 是 JDBC 参数占位符，需通过 `PreparedStatement` 绑定实际值。MyBatis 映射语句使用其参数绑定语法，例如 `#{className}`。文本块只负责表达字符串，动态输入仍应通过参数绑定传递。


---

## 第四部分　文件、时间与网络

---

### 12. 文件读写与资源关闭 · JDK 9、11

#### 12.1 Path 与 Files

`Path` 用来表示路径，`Files` 负责执行文件操作。两者自 JDK 7 提供。JDK 11 增加的 `Path.of`、`readString` 和 `writeString` 简化了常见写法。

```java
Path dir = Path.of("logs");
Path log = dir.resolve("app.log");
System.out.println(log.getFileName()); // app.log
System.out.println(log.toAbsolutePath());
```

创建一个 `Path` 对象不会创建磁盘文件。`resolve` 可以按当前平台组合路径。相对路径由进程的工作目录决定，IDE、命令行和 Docker 容器的工作目录可能不同。

```java
Path file = Files.createTempFile("jdk-demo-", ".txt");
try {
    Files.writeString(file, "INFO 启动\nERROR 连接失败\n");
    String content = Files.readString(file);
    System.out.println(content.contains("ERROR")); // true

    try (Stream<String> lines = Files.lines(file)) {
        long count = lines.filter(s -> s.startsWith("ERROR")).count();
        System.out.println(count); // 1
    }
} finally {
    Files.deleteIfExists(file);
}
```

- `readString` 和 `writeString` 不指定字符集时使用 UTF-8。默认的 `writeString` 会创建文件或截断已有文件，追加时需选择 `StandardOpenOption.APPEND` 等选项。二进制文件可用 `Files.readAllBytes` / `Files.write`。
- 小文件可一次读成字符串。大日志可用 `Files.lines` 逐行处理，并用 try-with-resources 及时关闭文件。
- `Files.list` 和 `Files.walk` 返回的流也可能持有打开的目录资源。集合上的 `list.stream()` 通常无需显式关闭。
- **流拷贝与文件对比（JDK 9 / 12）**：
  - `inputStream.transferTo(outputStream)`（JDK 9）：直接将输入流全部拷贝到输出流，替代手写 `byte[8192]` 缓冲循环；
  - `Files.mismatch(path1, path2)`（JDK 12）：比较两个文件内容，内容完全一致返回 `-1L`，否则返回首个不同字节的偏移位置。

#### 12.2 try-with-resources 的改进

```java
var reader = new java.io.StringReader("Java");
try (reader) {
    System.out.println((char) reader.read()); // J
}
```

JDK 7 已支持自动关闭实现 `AutoCloseable` 的资源。JDK 9 允许直接引用外部已声明且未再次赋值的资源变量。只有实现了 `AutoCloseable`（唯一方法 `void close() throws Exception`）的类型才能写进圆括号，普通对象放进去会直接编译报错。多个资源按声明顺序的逆序关闭。业务逻辑和关闭操作同时抛出异常时，关闭异常通常可以从主异常的 `getSuppressed()` 读取。

---

### 13. 日期与时间 API · JDK 8

#### 13.1 先确定要表达的时间含义

| 类型 | 含义 | 后端场景 |
| --- | --- | --- |
| `LocalDate` | 日期，不含时分秒 | 生日、入学日期 |
| `LocalTime` | 一天中的时间 | 每天上课时间 |
| `LocalDateTime` | 日期和本地时间，不含时区 | 业务输入的本地排期 |
| `Instant` | 时间线上的一个确定时刻 | 事件发生时刻、跨系统时间比较 |
| `ZoneId` | 地区时区及其规则 | `Asia/Shanghai` |
| `ZonedDateTime` | 带地区时区的日期时间 | 将本地排期换算成确定时刻 |
| `OffsetDateTime` | 带 UTC 偏移量的日期时间 | 接口中的 `+08:00` 时间 |
| `Duration` | 按秒和纳秒计算的时长 | 超时、提前两小时截止 |
| `Period` | 按年、月、日计算的日期间隔 | 一个月后、下一学年 |
| `Clock` | 可替换的当前时间来源 | 固定测试时间，复现边界条件 |

```java
ZoneId zone = ZoneId.of("Asia/Shanghai");
LocalDateTime local = LocalDateTime.of(2027, 3, 1, 8, 0);
Instant point = local.atZone(zone).toInstant();
System.out.println(point); // 2027-03-01T00:00:00Z

LocalDateTime restored = LocalDateTime.ofInstant(point, zone);
System.out.println(restored.equals(local)); // true
```

本地时间需要附加时区或偏移量才能确定对应时刻。涉及夏令时的地区还可能出现不存在或重复的本地时间。核心日期时间类型不可变，`plusDays`、`minusHours` 等方法返回计算结果，调用方需要保存返回值。

**常见间隔计算与旧 API 互转**：

```java
// 1. 计算差值：日期间隔用 Period / ChronoUnit，时间差用 Duration
long days = ChronoUnit.DAYS.between(LocalDate.of(2027, 3, 1), LocalDate.of(2027, 3, 10)); // 9
Period period = Period.between(LocalDate.of(2027, 1, 15), LocalDate.of(2027, 3, 20));     // P2M5D
long millis = Duration.between(Instant.EPOCH, Instant.now()).toMillis();

// 2. 与旧 java.util.Date 互转（桥接旧库或 JDBC）
Date legacy = Date.from(point);
Instant fromLegacy = legacy.toInstant();
```

> `Duration.between` 需要带时间部分的对象（如 `Instant`、`LocalDateTime`），传 `LocalDate` 会抛 `UnsupportedTemporalTypeException`；`Period.between` 则专用于 `LocalDate`。落库时需与表字段类型对齐：存全球唯一时刻优先用 UTC 的 `Instant` / `OffsetDateTime`，存本地排期用 `LocalDateTime` 并明确业务约定。
>
> `ChronoUnit.DAYS.between`、`Duration.toMillis` 返回的都是 `long`，直接赋给 `Integer` 会因「可能损失精度」编译失败，必须显式强转，强转前先确认取值范围（例如已判断落在 0～139 天内再用 `(int)`）。

#### 13.2 格式化与严格解析

```java
DateTimeFormatter fmt = DateTimeFormatter
    .ofPattern("uuuu-MM-dd HH:mm:ss")
    .withResolverStyle(ResolverStyle.STRICT);

LocalDateTime time = LocalDateTime.parse("2027-03-01 08:30:00", fmt);
System.out.println(time.plusHours(2).format(fmt)); // 2027-03-01 10:30:00
```

- `uuuu` 表示年份，`yyyy` 表示纪元内年份，`YYYY` 表示基于周的年份。严格解析普通日期时常用 `uuuu`。
- `MM` 表示月份，`mm` 表示分钟。`HH` 使用 24 小时制。
- `DateTimeFormatter` 不可变且线程安全，可作为静态常量复用。严格解析可以拒绝 2 月 30 日等无效日期。

#### 13.3 用两个时间点表示报名截止与轮次结束

假设一轮总周期为 72 小时，最后 2 小时只用于结算。报名与撤回的可用时间为 70 小时，轮次计划结束时间保持不变。以下示例约定起点可操作，截止时刻起停止受理。

```java
Instant start = Instant.parse("2027-03-01T00:00:00Z");
Instant end = start.plus(Duration.ofHours(72));
Instant cutoff = end.minus(Duration.ofHours(2));

Predicate<Instant> canApply = now ->
    !now.isBefore(start) && now.isBefore(cutoff);

System.out.println(canApply.test(start));                // true
System.out.println(canApply.test(cutoff.minusNanos(1))); // true
System.out.println(canApply.test(cutoff));               // false
System.out.println(canApply.test(end));                  // false
```

| 所处区间 | 判断条件 | 含义 |
| --- | --- | --- |
| 开始前 | `now < start` | 未开始 |
| 可操作期 | `start ≤ now < cutoff` | 接受报名与撤回 |
| 结算期 | `cutoff ≤ now < end` | 停止受理，等待或执行结算 |
| 计划结束后 | `now ≥ end` | 已到计划结束时间，实际结算成功与否另看业务状态 |

同一规则用于 48 小时和 24 小时轮次时，可操作时间分别为 46 小时和 22 小时。实际项目需统一应用和数据库的时间精度，避免纳秒比较与毫秒存储之间产生边界差异。

#### 13.4 使用 Clock 复现截止时刻

```java
Instant cutoff = Instant.parse("2027-03-03T22:00:00Z");
Clock clock = Clock.fixed(cutoff, ZoneOffset.UTC);
Instant now = Instant.now(clock);

System.out.println(now.isBefore(cutoff)); // false
```

业务方法可以接收 `Clock`，运行时传入 `Clock.systemUTC()`，测试时传入 `Clock.fixed(...)`（在 Spring Boot 中注册为 `@Bean` 并构造器注入的写法见 [Spring Boot 3.4.1 用 Clock 管理时间](../../Spring/Spring%20Boot/Spring%20Boot.md#341-用-clock-管理时间可测试的时间源)）。这样无需修改系统时间，也无需真的等待几十个小时。测量某段代码的实际耗时则适合用两次 `System.nanoTime()` 的差值。

**按业务时区取「今天」**：注入 `Clock` 后仍要显式指定时区，不要写 `LocalDate.now()`——它读的是 JVM 默认时区，服务器时区一变结果就飘（云主机默认 UTC 时，北京时间 `00:00～08:00` 这一段会取到前一天），测试也没法固定日期。

```java
ZoneId zone = ZoneId.of("Asia/Shanghai");
LocalDate today = clock.instant().atZone(zone).toLocalDate();
```

这条链分三步：`instant()` 取 UTC 绝对时刻 → `atZone(...)` 套上东八区得到 `ZonedDateTime` → `toLocalDate()` 只留年月日。例如 `2027-02-28T16:30:00Z` 加 8 小时后是 `2027-03-01T00:30:00+08:00`，取到的日期是 **3 月 1 日**，而不是 UTC 那一侧的 2 月 28 日——跨日、跨年边界都由此自动处理。

- `LocalDate.getDayOfWeek()` 返回 `DayOfWeek` 枚举，`getValue()` 是 `1 = 周一 ~ 7 = 周日`（ISO-8601）。MySQL 两个周函数的基准并不相同：`WEEKDAY()` 返回 `0 = 周一`，`DAYOFWEEK()` 返回 `1 = 周日`，混用就会出现整周错位。
- 同一套业务里周基准只能有一个。数据库与 Java 统一成周一开周后，`weekStart + (weekNo - 1) * 7 + (dayOfWeek - 1)` 这类线性推导才成立，否则要到处补 `% 7`，且极易差 7 天。
- `plusDays(n)` 返回新对象；「第 1 天起共 30 天」的到期日是 `startDate.plusDays(29)`，写成 30 会多算一天。

---

### 14. HttpClient · JDK 11

#### 14.1 一次 HTTP 调用中的三个对象

| 类型 | 负责的内容 |
| --- | --- |
| `HttpClient` | 连接复用、连接超时、重定向策略等 |
| `HttpRequest` | URI、请求方法、请求头、请求体、请求超时 |
| `HttpResponse<T>` | 状态码、响应头、响应体 |

> 在 Spring Boot 项目中调用外部 HTTP 接口时，更常使用封装层 [Spring Boot 7.1 RestClient / WebClient](../../Spring/Spring%20Boot/Spring%20Boot.md#71-restclient--webclient-封装-ai-接口)。

下面的方法将客户端作为参数传入，便于在多次调用中复用同一个客户端。

```java
static String fetch(HttpClient client, URI uri)
        throws IOException, InterruptedException {
    HttpRequest request = HttpRequest.newBuilder(uri)
        .timeout(Duration.ofSeconds(5))
        .header("Accept", "application/json")
        .GET()
        .build();

    HttpResponse<String> response =
        client.send(request, HttpResponse.BodyHandlers.ofString());

    int status = response.statusCode();
    if (status < 200 || status >= 300) {
        throw new IOException("HTTP 请求失败，状态码 " + status);
    }
    return response.body();
}
```

创建客户端与构造 POST 请求的写法如下。此段只构造请求，不发送数据。

```java
try (HttpClient client = HttpClient.newBuilder()
        .connectTimeout(Duration.ofSeconds(2))
        .build()) {
    HttpRequest request = HttpRequest.newBuilder(URI.create("https://example.com/items"))
        .timeout(Duration.ofSeconds(5))
        .header("Content-Type", "application/json")
        .POST(HttpRequest.BodyPublishers.ofString("""
            {"name":"Java"}
            """))
        .build();
    System.out.println(request.method()); // POST
}
```

`HttpClient` 在 JDK 21 才实现 `AutoCloseable`，这里用 try-with-resources 演示独立程序的生命周期。常驻服务中通常复用长生命周期的客户端，随服务关闭而清理。

#### 14.2 错误处理与异步调用

- `connectTimeout` 限制建立新连接所允许的等待时间，复用已有连接时不会重新建连。请求级 `timeout` 单独配置。
- 服务端返回 404、429、500 仍可能正常获得 `HttpResponse`。程序需要自行判断状态码。连接失败、超时等则可能抛出 `IOException` 的子类。
- `send` 阻塞当前调用线程。`sendAsync` 返回 `CompletableFuture<HttpResponse<T>>`，可以继续组合处理步骤。
- `BodyHandlers.ofString()` 得到字符串。把 JSON 变成 Java 对象仍需选择 JSON 库，并检查数据结构。
- 重试前先判断操作可否安全重复。对 429 可结合 `Retry-After` 与总等待预算。创建订单或提交报名等操作需先考虑重复提交的影响。

---

## 第五部分　异步与并发

---

### 15. CompletableFuture · JDK 8

#### 15.1 串联任务与组合结果

```java
try (ExecutorService pool = Executors.newFixedThreadPool(2)) {
    CompletableFuture<Integer> score =
        CompletableFuture.supplyAsync(() -> 85, pool);
    CompletableFuture<String> name =
        CompletableFuture.supplyAsync(() -> "张三", pool);

    CompletableFuture<String> summary = score
        .thenApply(s -> s >= 60 ? "通过" : "未通过")
        .thenCombine(name, (result, n) -> n + " " + result);

    System.out.println(summary.join()); // 张三 通过
}
```

两个任务先分别提交。成绩返回后独立计算是否及格，最终组合姓名和判断结果。`ExecutorService` 从 JDK 19 起支持 try-with-resources，因此整段示例需要 JDK 19 或更高版本。

**为什么必须关**：`newFixedThreadPool` 创建的核心线程默认不会因空闲而销毁，任务跑完后仍驻留等新任务；只创建不关闭，线程越攒越多，就是**线程泄漏**（与文件流、数据库连接不释放同理）。

**JDK 19 之前**：`ExecutorService` 未实现 `AutoCloseable`，只能手写 `finally { pool.shutdown(); }`。现在的 `close()` 等价于先 `shutdown()`（不再接收新任务）再等待已提交任务结束，等待被中断时转为 `shutdownNow()`。

| 方法 | 用途 |
| --- | --- |
| `runAsync`、`supplyAsync` | 提交无结果或有结果的任务 |
| `thenApply` | 将结果 T 转换成 U |
| `thenAccept` | 消费结果，不再提供业务返回值 |
| `thenCompose` | 下一步依赖上一步且本身返回异步结果，展开嵌套 |
| `thenCombine` | 等两个结果都正常完成后，将它们合并 |
| `allOf` | 等待一组任务全部结束，返回 `CompletableFuture<Void>` |
| `anyOf` | 等待一组任务中**最先完成**的那个，返回 `CompletableFuture<Object>` |
| `exceptionally` | 仅在异常时计算替代结果 |
| `handle` | 同时接收结果和异常，生成新结果 |
| `whenComplete` | 观察完成情况，适合记录耗时或错误 |

#### 15.2 thenApply 与 thenCompose

```java
Function<Long, CompletableFuture<String>> findName =
    id -> CompletableFuture.completedFuture("用户" + id);

CompletableFuture<Long> id = CompletableFuture.completedFuture(8L);
CompletableFuture<CompletableFuture<String>> nested = id.thenApply(findName);
CompletableFuture<String> flat = id.thenCompose(findName);

System.out.println(nested.join().join()); // 用户8
System.out.println(flat.join());          // 用户8
```

如果转换函数只返回普通值，优先用 `thenApply`。如果转换函数本身就返回异步阶段，使用 `thenCompose` 通常更直接。

**并发汇总多个同类任务（`allOf` 取结果模板）**：`CompletableFuture.allOf` 本身返回 `Void`，应在 `allOf` 完成后再逐个读取各子任务的结果：

```java
List<CompletableFuture<String>> tasks = List.of(
    CompletableFuture.supplyAsync(() -> "用户信息", pool),
    CompletableFuture.supplyAsync(() -> "订单列表", pool),
    CompletableFuture.supplyAsync(() -> "优惠券", pool)
);

List<String> results = CompletableFuture
    .allOf(tasks.toArray(CompletableFuture[]::new))
    .thenApply(ignored -> tasks.stream().map(CompletableFuture::join).toList())
    .join(); // [用户信息, 订单列表, 优惠券]
```

> 此时所有任务均已结束，`thenApply` 里的 `CompletableFuture::join` 不会阻塞，且能保持与提交顺序一致的结果列表。若只需取最快返回的一个镜像源结果，可用 `CompletableFuture.anyOf(...)`。

#### 15.3 超时、异常与线程选择

```java
CompletableFuture<String> task = new CompletableFuture<>();
String result = task.orTimeout(50, TimeUnit.MILLISECONDS)
    .exceptionally(error -> "未取得结果")
    .join();
System.out.println(result); // 未取得结果
```

- `orTimeout` 和 `completeOnTimeout` 从 JDK 9 提供，分别以异常和给定值完成原 Future。Future 超时后，底层网络请求或数据库操作仍可能在运行。
- `join()` 和 `get()` 都可能等待。计算失败时 `join()` 通常抛出非受检的 `CompletionException`，`get()` 通常抛出受检的 `ExecutionException`，后者等待时还可能收到 `InterruptedException`。
- 不带 `Async` 的后续阶段可能在完成前一阶段的线程上执行，也可能由其他参与完成操作的线程执行。带 `Async` 且未指定执行器时，常见默认选择是公共 `ForkJoinPool`。
- 阻塞任务宜明确选择执行器并控制并发。必要数据查询失败时，应保留失败原因，避免统一返回空列表让调用方误判为没有数据。

---

### 16. 虚拟线程 · JDK 21

#### 16.1 虚拟线程解决什么问题

平台线程通常与操作系统线程一一对应。虚拟线程由 JVM 调度，可以在较少的平台线程上运行大量任务。虚拟线程执行很多阻塞 I/O 操作时，JVM 可以暂时释放承载它的平台线程，让其他任务运行。

典型场景是大量并发请求都需要等待数据库或外部 HTTP 响应。虚拟线程有助于提高这类工作负载的并发能力，单次 SQL 的执行时间仍取决于数据库和查询本身。

| 对比维度 | 传统平台线程 | 虚拟线程（JDK 21） |
| --- | --- | --- |
| 创建方式 | `new Thread(task).start()` | `Thread.ofVirtual().start(task)` / `Thread.startVirtualThread(task)` |
| 资源开销 | 大（绑定操作系统线程） | 极小（由 JVM 调度管理） |
| 数量上限 | 通常几千级 | 轻松几十万级 |
| 适用场景 | CPU 密集或少量长生命周期任务 | 高并发、大量等待 I/O 的短任务 |

```java
Thread thread = Thread.startVirtualThread(() -> {
    System.out.println(Thread.currentThread().isVirtual()); // true
});
thread.join();
```

`join()` 等待演示线程执行完毕。虚拟线程属于守护线程，独立程序的主线程提前结束可能使任务来不及完成。

#### 16.2 每个任务使用一个虚拟线程

```java
try (ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor()) {
    Future<String> a = executor.submit(() -> "课程信息");
    Future<String> b = executor.submit(() -> "教师信息");

    System.out.println(a.get() + " / " + b.get());
}
```

先提交两个任务，再读取各自结果，两个独立任务才有机会并发执行。若每提交一个任务就立刻 `get()`，下一项通常要等前一项结束后才会提交。

#### 16.3 与其他机制的关系

| 机制 | 主要解决的问题 |
| --- | --- |
| 平台线程池 | 复用平台线程，管理任务队列和工作线程数量 |
| 虚拟线程 | 降低大量等待型任务占用平台线程的成本 |
| `CompletableFuture` | 描述结果依赖、异常传播和任务组合 |
| 数据库连接池 | 管理和限制同时使用的数据库连接 |
| `Semaphore` | 限制同一时间进入某段操作的任务数 |

CPU 密集型计算仍受 CPU 核数约束。虚拟线程通常按任务创建，限制下游并发时可用信号量或连接池。JDK 21 中，在 `synchronized` 保护区内执行长时间阻塞操作可能导致虚拟线程固定在承载线程上（`synchronized` 原理与锁升级见 [Java 补充理解 五.3 synchronized 关键字](补充理解.md#3-synchronized-关键字)）。JDK 24 改进了这一行为，升级后要按实际版本分析。Spring Boot 3.2+ 启用虚拟线程及 `@Async` 线程池配置见 [Spring Boot 11.4 @Async 自定义线程池](../../Spring/Spring%20Boot/Spring%20Boot.md#114-async-自定义线程池-v40-新增)。

---

### 17. 并发边界与项目实践

#### 17.1 控制下游并发

以下示例允许最多 10 个任务同时执行受保护的操作。实际值应结合连接池、下游配额和压测结果确定。

```java
Semaphore permits = new Semaphore(10);
try (ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor()) {
    List<Future<Integer>> tasks = new ArrayList<>();
    for (int i = 0; i < 30; i++) {
        tasks.add(executor.submit(() -> {
            permits.acquire();
            try {
                return 1; // 这里代表一次受限制的调用
            } finally {
                permits.release();
            }
        }));
    }

    int completed = 0;
    for (Future<Integer> task : tasks) {
        completed += task.get();
    }
    System.out.println(completed); // 30
}
```

`acquire()` 成功后才进入 `try`，可避免获取许可时被中断却错误释放许可。多个请求要共享同一限制时，信号量也要共享。它限制的是同时执行的数量，每秒允许的请求数需要单独设计。

#### 17.2 并行流、共享状态与事务

- `parallelStream()` 适合评估可拆分、互不依赖且计算量较大的内存任务。先测量再决定，少量数据可能被任务拆分和合并的开销抵消。
- 避免从多个线程向同一个普通 `ArrayList` 执行 `add`。可使用 `map(...).toList()` 让流完成结果收集。
- `ThreadLocal` 把值绑定到当前线程。把工作提交到另一个线程时，不能假设原线程的登录信息、日志上下文或事务资源自动可用（通过 `TaskDecorator` 跨线程传递 MDC 上下文的示例见 [Spring Boot 11.4 @Async 自定义线程池](../../Spring/Spring%20Boot/Spring%20Boot.md#114-async-自定义线程池-v40-新增)）。
- 使用 Spring 常规命令式事务时，外层方法的事务通常绑定在当前线程。异步任务中的写入可能另行提交。若报名记录和名额变更要求同时成功或回滚，应先明确事务边界，避免直接拆给两个线程（详见 [MyBatis 事务补充理解 九、第八阶段：数据库事务与外部副作用](../../MyBatis/知识笔记/MyBatis基础篇/补充理解/事务补充理解.md#九第八阶段数据库事务与外部副作用)）。
- 连接池只有 20 个可用连接时，创建 1,000 个虚拟线程也不会增加连接数。先排查具体耗时来自等待连接、SQL 执行、锁等待还是网络请求。


---

## 第六部分　项目版本、工具与升级

---

### 18. 版本与迁移

#### 18.1 常用特性版本速查

| JDK | 优先记住的变化 |
| --- | --- |
| **8 (LTS)** | Lambda、方法引用、函数式接口、Stream、Optional、`Collection.removeIf`、接口默认方法、Map 增强、`java.time`、`CompletableFuture` |
| 9 | 模块系统、JShell、集合 `of`、接口私有方法、资源关闭语法改进、`InputStream.transferTo`、流与 `Optional.ifPresentOrElse`/`or`、`CompletableFuture.orTimeout` |
| 10 | 局部变量 `var`、集合 `copyOf`、不可修改收集器 |
| **11 (LTS)** | 标准 `HttpClient`、字符串与文件 API（`isBlank`/`strip`/`readString`/`writeString`）、运行单文件源码、Lambda 形参 `var`、OpenJDK 内置 JFR |
| 12 | `Collectors.teeing`、`String.indent`/`transform`、`Files.mismatch` |
| 14 | `switch` 表达式、更具体的空指针异常信息（Helpful NPE） |
| 15 | 文本块（`"""`）、`String.formatted` |
| 16 | `record`、`instanceof` 模式匹配、`Stream.toList()` |
| **17 (LTS)** | 密封类和密封接口（`sealed`）、JDK 内部 API 强封装 |
| 18 | 标准 Java API 默认字符集统一为 UTF-8，控制台 I/O 可能使用其他编码 |
| 19 | `ExecutorService` 支持自动关闭（`AutoCloseable`） |
| **21 (LTS)** | 虚拟线程、有序集合接口（`SequencedCollection`）、`switch` 模式匹配、`record` 模式、`HttpClient` 自动关闭、分代 ZGC |

表中选取后端常用的正式特性。企业项目通常优先选择 **LTS（长期支持）版本**（8 → 11 → 17 → 21 → 25）；某个版本里出现过预览语法，不代表项目可以在默认编译选项下使用。

#### 18.2 为什么装了 JDK 21，项目仍然无法编译

在 Windows PowerShell 中先检查实际使用的工具。

```powershell
Get-Command java -All
Get-Command javac -All
$env:JAVA_HOME
java -version
javac -version
mvn -version
```

如果项目自带 Maven Wrapper，可在项目根目录执行 `.\mvnw.cmd -version`。最后还要查看 IDE 的项目 SDK、语言级别、Maven 运行 JDK，以及 Docker 运行镜像里的 `java -version`。

| 层次 | 需要核对的内容 |
| --- | --- |
| 编译工具 | 编译器能否理解所用语法 |
| 项目目标版本 | Maven 或 Gradle 设置的 release 是否允许使用该 API |
| 运行环境 | JVM 能否加载编译后的 class 文件 |
| 第三方工具 | 注解处理器、字节码工具、测试插件是否支持这个 JDK |

使用继承 Spring Boot 常用父 POM 的项目时，通常在 `properties` 中设置 `java.version`。普通 Maven 项目可以使用支持 `release` 的编译插件并配置 `maven.compiler.release`。要以实际生效的构建配置为准。

```xml
<properties>
    <maven.compiler.release>21</maven.compiler.release>
</properties>
```

`javac --release 17` 会约束源语言级别、目标 class 文件版本和可用的标准 API。即使编译器是 JDK 21，目标为 17 时也不能直接调用 `List.getFirst()`。

| 现象 | 优先检查 |
| --- | --- |
| `release version 21 not supported` | 实际编译器版本、工具链配置、安装是否完整 |
| `cannot find symbol`，找不到 `getFirst()` | 编译目标是否过低，变量声明的接口是否提供该方法 |
| `UnsupportedClassVersionError` | 运行 JVM 低于 class 文件要求。Java 8、11、17、21 对应主版本号 52、55、61、65 |
| `InaccessibleObjectException` | 旧依赖是否反射访问了未开放的模块包，先检查兼容版本 |

#### 18.3 模块系统与依赖升级 · JDK 9 起

模块通过 `module-info.java` 声明依赖与开放范围。普通 classpath 项目可以先理解这些关键词，遇到模块相关错误再深入。

| 关键词 | 用途 |
| --- | --- |
| `requires` | 声明依赖的模块 |
| `exports` | 允许其他可读该模块的代码正常使用指定包中的公开 API |
| `opens` | 允许对指定包进行深层反射访问 |

JDK 11 移除了原来随 JDK 分发的部分 Java EE 与 CORBA 模块，例如 JAXB。升级旧项目时，缺失的依赖需要由项目明确提供。JDK 17 的强封装也可能暴露旧框架的反射兼容问题。遇到错误时，先从异常中的模块名、包名和依赖版本定位原因。

#### 18.4 单文件运行与 JShell

- JDK 11 起可以用 `java CourseDemo.java` 直接运行单文件示例，适合验证一小段独立逻辑。
- 需要查看编译结果时，使用 `javac CourseDemo.java`，再执行 `java CourseDemo`。
- JDK 9 引入的 `jshell` 适合临时验证表达式。输入 `List.of(1, 2, 3).reversed()` 查看结果，使用 `/exit` 退出。
- JDK 14 改进了 JVM 产生的空指针异常信息（Helpful NullPointerExceptions），会精确指明链式调用中哪一段为空：

```text
// JDK 14+ 精确指出是 order.getUser() 返回了 null，而不只停留在行号
NullPointerException: Cannot invoke "User.getName()" because the return value of "Order.getUser()" is null
```

排查时先读异常指出的空引用，再结合堆栈中的第一处业务代码定位数据来源。

---

### 19. 使用 JDK 工具排障

#### 19.1 从进程到线程与堆

以下命令用于具备诊断工具的 JDK 环境。将示例进程号 `12345` 替换为目标 Java 进程号，确保有权限访问该进程。精简运行镜像可能没有 `jcmd` 或 `jfr`。

```powershell
jcmd -l
jcmd 12345 VM.version
jcmd 12345 VM.flags
jcmd 12345 GC.heap_info
jcmd 12345 Thread.print
jcmd 12345 Thread.dump_to_file -format=json threads.json
```

| 问题 | 优先观察什么 |
| --- | --- |
| 本地能启动，容器里启动失败 | 运行 JDK 版本、启动参数、字符集和工作目录 |
| 接口慢，CPU 却很低 | 线程是否在等待数据库连接、网络返回或锁 |
| CPU 持续偏高 | 间隔采集线程栈，配合 JFR 查看热点方法 |
| 内存持续增长 | 同时观察堆使用趋势、GC 后存活量及进程总内存 |
| 大量虚拟线程等待 | 使用支持虚拟线程的 `Thread.dump_to_file`，结合 JFR 事件检查等待原因 |

线程转储反映采样瞬间的状态。一次看到 `WAITING` 无法直接判定程序卡死。导出文件由目标 JVM 写入，尤其在容器中要确认目标进程可见的目录和写入权限。

#### 19.2 JFR（Java Flight Recorder）

JFR 可以在一段时间内记录方法采样、对象分配、线程等待、垃圾回收等运行事件。JDK 11 起在 OpenJDK 中可用。以下命令示例录制 30 秒，待录制完成后再读取文件。

```powershell
jcmd 12345 JFR.start name=demo settings=profile duration=30s filename=demo.jfr
jcmd 12345 JFR.check
```

录制完成后，在文件所在目录执行以下命令。

```powershell
jfr summary demo.jfr
jfr print --events jdk.VirtualThreadPinned demo.jfr
```

`profile` 配置会收集较丰富的信息，实际使用时需考虑额外开销。诊断文件可能包含线程名、路径和业务信息，分享前应检查内容。

#### 19.3 垃圾收集器需要先掌握什么

| 概念 | 学习重点 |
| --- | --- |
| G1 | JDK 9 起在常见服务器配置上默认使用。优先理解分区、年轻代回收、混合回收和停顿目标 |
| ZGC | 重点关注低停顿目标及相关资源开销。JDK 21 引入分代 ZGC |
| GC 日志 | JDK 9 起使用统一日志。可在实验环境中用 `java -Xlog:gc* -jar app.jar` 观察回收行为 |
| 容器内存 | Java 堆只是进程内存的一部分，线程栈、直接内存、元空间等也会占用容器额度 |

先判断是否存在频繁回收、长停顿或存活对象持续增长，再决定是否需要调整参数。比较不同配置时保持业务负载一致，并同时观察吞吐量和请求延迟。

---

### 20. JDK 22～25 值得了解的变化

本节只提供升级时的查阅线索。正文和附录中的 Java 示例均可在 JDK 21 默认语言级别运行。

| 版本 | 特性 | 实际意义 |
| --- | --- | --- |
| 22 | 未命名变量与模式 | 用 `_` 表示明确不会读取的变量或模式位置，减少无意义的局部变量名 |
| 22 | 外部函数与内存 API（FFM） | Java 与本地库交互、访问堆外内存。普通业务后端按需学习 |
| 24 | Stream Gatherers | 将固定分批、滑动窗口等操作表示为可组合的流中间操作 |
| 24 | 虚拟线程与 `synchronized` | 减少因监视器相关阻塞而固定承载线程的情况。分析线程问题时要区分 JDK 21 与 24 的实现 |
| 25 | Scoped Values | 在有限调用范围内向下层方法传递上下文，适合了解请求上下文的设计 |
| 25 | 灵活的构造方法体 | 可以在显式 `super(...)` 或 `this(...)` 之前进行受限制的参数校验与准备工作 |
| 25 | 模块导入、紧凑源文件与实例 main 方法 | 简化小程序、教学代码和部分导入声明，普通后端项目按需采用 |

**JDK 22～25 语法速览**（以下片段仅作查阅示意，需对应版本 JDK 编译）：

```java
// 1. 未命名变量 _（JDK 22）：明确表示忽略异常变量或 Lambda 参数
try {
    int n = Integer.parseInt(input);
} catch (NumberFormatException _) {
    // 不需要命名用不到的异常变量
}
map.forEach((_, value) -> System.out.println(value));

// 2. Stream Gatherers（JDK 24）：原生按固定大小分批
List<List<Integer>> batches = Stream.of(1, 2, 3, 4, 5)
    .gather(Gatherers.windowFixed(2))
    .toList(); // [[1, 2], [3, 4], [5]]

// 3. 灵活构造方法体（JDK 25）：在 super(...) 之前先做参数校验，避免无效对象构造
class PositiveRange extends Range {
    PositiveRange(int start, int end) {
        if (start < 0 || end < start) {
            throw new IllegalArgumentException("区间不合法");
        }
        super(start, end);
    }
}
```

**正式与预览要分开。** 结构化并发在 JDK 21 和 JDK 25 中都属于预览功能，API 也有变化。JDK 21 教程中的字符串模板同样属于当时的预览功能。当前项目无需为学习这些内容打开预览开关。

---

## 附录 A　综合示例：按剩余名额查询可报名课程

本例把记录类、参数校验、时间边界、集合筛选、排序、响应转换和空结果处理放在同一个程序里。只读查询不负责真正扣减名额，正式提交仍需在写入时校验资格、时间与并发约束。

**业务约定**

- 轮次开始后允许报名，计划结束前 2 小时停止报名。
- 只展示有剩余名额的课程，按剩余名额降序排列。名额相同时按课程 ID 升序排列。
- 没有符合条件的课程时返回空列表，页面提示“暂无可报名课程”。

将以下代码保存为 `CourseDemo.java`。

```java
import java.time.Duration;
import java.time.Instant;
import java.util.Comparator;
import java.util.List;

public class CourseDemo {
    record Round(Instant start, Instant end) {
        Round {
            if (start == null || end == null
                    || !end.isAfter(start.plus(Duration.ofHours(2)))) {
                throw new IllegalArgumentException("轮次必须留出可报名时间");
            }
        }

        Instant cutoff() {
            return end.minus(Duration.ofHours(2));
        }

        boolean accepts(Instant now) {
            return !now.isBefore(start) && now.isBefore(cutoff());
        }
    }

    record Course(long id, String name, int capacity, int enrolled) {
        Course {
            if (name == null || name.isBlank()) {
                throw new IllegalArgumentException("课程名不能为空");
            }
            name = name.strip();
            if (enrolled < 0 || capacity < enrolled) {
                throw new IllegalArgumentException("课程人数不合法");
            }
        }

        int remaining() {
            return capacity - enrolled;
        }
    }

    record CourseView(long id, String name, int remaining) {}

    static List<CourseView> available(
            List<Course> courses, Round round, Instant now) {
        if (!round.accepts(now)) {
            return List.of();
        }
        return courses.stream()
            .filter(c -> c.remaining() > 0)
            .sorted(Comparator.comparingInt(Course::remaining)
                .reversed()
                .thenComparingLong(Course::id))
            .map(c -> new CourseView(c.id(), c.name(), c.remaining()))
            .toList();
    }

    static String firstName(List<CourseView> courses) {
        return courses.stream()
            .findFirst()
            .map(CourseView::name)
            .orElse("暂无可报名课程");
    }

    public static void main(String[] args) {
        Instant start = Instant.parse("2027-03-01T00:00:00Z");
        Round round = new Round(start, start.plus(Duration.ofHours(72)));
        List<Course> courses = List.of(
            new Course(3, "操作系统", 50, 48),
            new Course(2, "数据库", 40, 40),
            new Course(1, "计算机网络", 30, 28),
            new Course(4, "Java", 60, 55)
        );

        List<CourseView> open = available(courses, round, start);
        System.out.println(open.stream().map(CourseView::name).toList());
        System.out.println(firstName(open));
        System.out.println(firstName(available(courses, round, round.cutoff())));
    }
}
```

**运行命令**

```powershell
java CourseDemo.java
```

**预期输出**

```text
[Java, 计算机网络, 操作系统]
Java
暂无可报名课程
```

**如何核对结果**

1. 数据库课程已经满员，筛选后不出现。
2. Java 课程剩余 5 个名额，排在首位。计算机网络和操作系统都剩 2 个名额，按 ID 升序排列。
3. 恰好到达截止时刻，查询返回空列表。`firstName` 通过 Optional 提供提示语。

这里为了展示 Stream 使用内存列表。实际使用 MyBatis 查询大量课程时，可以让数据库完成剩余名额筛选、排序和分页，让 Java 负责时间规则及响应转换。

---

## 附录 B　复习与自查

| 能独立完成的操作 | 对应章节 |
| --- | --- |
| 解释 record 的浅不可变性、与 Jackson/JPA 的适配边界，并防止外部修改传入集合 | 1、2 |
| 用 `removeIf` 替代遍历删除，用 `computeIfAbsent`/`merge` 完成分组与计数 | 2 |
| 解释 Lambda 变量捕获限制，把学生列表按成绩降序、ID 升序排序并只返回姓名 | 3～5 |
| 按班级统计人数和平均分，按学生 ID 保留最高分，用 `teeing` 一次遍历算最值 | 6 |
| 区分未查询到记录、空集合和真实的数值 0，用 `or` / `ifPresentOrElse` 处理空值分支 | 5、7 |
| 写出穷尽的 `return switch` 分支，理解密封接口和模式匹配的组合 | 8、9 |
| 判断 `var` 的实际类型，正确书写多行 SQL 与文本块缩进 | 10、11 |
| 统计日志中特定行数、用 `transferTo` 拷贝流并自动关闭文件 | 12 |
| 计算日期/时间差，验证截止前、恰好截止、截止后三种时间条件 | 13 |
| 区分 HTTP 非成功状态与超时，用 `CompletableFuture.allOf` 并发汇总多任务结果 | 14、15 |
| 解释虚拟线程、连接池、事务绑定和并发上限之间的关系 | 16、17 |
| 查出正在编译和运行项目的 JDK 版本（及 LTS 选型），选择合适的排障命令 | 18、19 |

## 参考资料

- [Oracle · JDK 8 新特性](https://www.oracle.com/java/technologies/javase/8-whats-new.html) · [Java 21 各版本语言变化](https://docs.oracle.com/en/java/javase/21/language/java-language-changes-release.html)
- [Java 语言规范 §8.10 · 记录类](https://docs.oracle.com/javase/specs/jls/se21/html/jls-8.html#jls-8.10) · [不可修改集合](https://docs.oracle.com/en/java/javase/21/core/creating-immutable-lists-sets-and-maps.html) · [SequencedCollection](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/SequencedCollection.html)
- [Stream](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/Stream.html) · [Collectors](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/Collectors.html) · [Optional](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Optional.html)
- [java.time](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/time/package-summary.html) · [Files](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/nio/file/Files.html) · [HttpClient](https://docs.oracle.com/en/java/javase/21/docs/api/java.net.http/java/net/http/HttpClient.html)
- [CompletableFuture](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/CompletableFuture.html) · [Java 21 虚拟线程指南](https://docs.oracle.com/en/java/javase/21/core/virtual-threads.html) · [Spring 事务与线程绑定](https://docs.spring.io/spring-framework/docs/6.1.x/javadoc-api/org/springframework/transaction/annotation/Transactional.html)
- [JDK 21 迁移指南](https://docs.oracle.com/en/java/javase/21/migrate/preparing-migration.html) · [javac](https://docs.oracle.com/en/java/javase/21/docs/specs/man/javac.html) · [jcmd](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html) · [垃圾收集器](https://docs.oracle.com/en/java/javase/21/gctuning/available-collectors.html)
- [Java 25 各版本语言变化](https://docs.oracle.com/en/java/javase/25/language/java-language-changes-release.html) · [Gatherers](https://docs.oracle.com/en/java/javase/24/docs/api/java.base/java/util/stream/Gatherers.html) · [Scoped Values](https://docs.oracle.com/en/java/javase/25/core/scoped-values.html) · [结构化并发](https://docs.oracle.com/en/java/javase/25/core/structured-concurrency.html)

---
