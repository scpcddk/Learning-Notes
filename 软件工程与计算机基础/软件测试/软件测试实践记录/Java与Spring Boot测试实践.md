# Java 与 Spring Boot 测试实践

---

## 1. 案例归档

案例按 `1.1 案例 001｜名称` 的格式追加。已运行的案例注明结果和证据来源。只有设计或编译记录时，明确标注待验证，并将预期断言与实测结果分开。

概念和技术用法见[软件测试体系](../知识笔记/软件测试体系.md)。用例和缺陷复盘格式见[学习计划书的实践模板](../../../学习计划/未开始/软件测试体系学习计划书.md#10-关键实践模板直接复制使用)。

---

### 1.1 案例 001｜学籍变更的异常断言与生命周期

> [!note] 实践信息
> - **环境**　项目 `com.example.studentcourse`，真实 MySQL 测试库
> - **测试类**　`StudentStatusTransactionTest#rejectsGraduationForSuspendedStudent`
> - **证据**　`src/test/java/com/example/studentcourse/StudentStatusTransactionTest.java`
> - **状态**　待运行

#### 验证目标

在真实 MySQL 测试库上验证 STU-07 的两半：合法变更「在读 → 休学」成功并留下一条流水；非法变更「休学 → 毕业」被拒绝、返回 `409`，且学籍与流水都没有变化。

#### 执行命令

IDEA 中点方法左侧运行按钮单跑；或

```bash
mvn -Dtest=StudentStatusTransactionTest#rejectsGraduationForSuspendedStudent test
```

#### 步骤与断言

| 步骤 | 操作 | 断言 |
| --- | --- | --- |
| 1 | `@BeforeEach` 建在读学生 | 基线：`assertEquals(1, readStatus())`、`assertEquals(0, countEvents())` |
| 2 | 办理休学 `changeEnrollmentStatus(studentId, 3, "申请休学", operatorId)` | 成功路径：状态变 `3`，流水 `1` 条 |
| 3 | 尝试直接毕业 `changeEnrollmentStatus(studentId, 2, "申请毕业", operatorId)` | `assertThrows(ResponseStatusException.class, …)` |
| 4 | 读取返回的异常对象 | `assertEquals(HttpStatus.CONFLICT, exception.getStatusCode())` |
| 5 | 复查数据库 | 仍是 `3`，流水仍是 `1` 条 |

操作人用 `SELECT id FROM app_user WHERE username = 'demo-admin'` 查出 `operatorId`，直接传 ID，不经过登录接口。状态码 `1` 在读、`2` 毕业、`3` 休学。

两个查询辅助方法都用 `jdbc.queryForObject` 直接读库：`readStatus()` 取 `student.enrollment_status`，`countEvents()` 按 `student_id` 统计 `student_status_event`。把查询结果直接写进断言，与先赋给局部变量再断言效果相同，区别只在失败时能否在调试里看到那个中间值。

#### 异常断言的收尾

```java
ResponseStatusException exception = assertThrows(
        ResponseStatusException.class,
        () -> studentService.changeEnrollmentStatus(studentId, 2, "申请毕业", operatorId)
);
assertEquals(HttpStatus.CONFLICT, exception.getStatusCode());
```

`assertThrows` 在类型匹配后把异常对象返回，所以只断言「抛了 `ResponseStatusException`」不够——同一个类型还可能对应别的失败原因，继续断言 `409` 才锁住具体规则。

lambda 只有一个表达式时可以省略 `{}` 与结尾分号，写成 `() -> studentService.changeEnrollmentStatus(...)` 与加 `{}` 的代码块形式等价。学习阶段保留大括号形式，层次更清楚。

#### 生命周期分工

`@BeforeEach` 建在读学生，`@Test` 调业务方法并断言，`@AfterEach` 先删流水再删学生（删除顺序由外键决定，不能反）。因此每个用例都从同一份干净数据开始，不必手工准备。

#### 实际结果

待运行补录。

> [!note] 这条用例不负责证明回滚
>
> 它证明的是「非法变更被拒绝，且状态没有被改动」。事务中途写入失败后的回滚，由外键失败的那条用例单独验证——在那里构造第二次写入失败，才能观察到「先执行的学生更新也被撤销」。两件事分开，失败时才知道坏在哪一层。

---

### 1.2 案例 002｜学籍流水写入失败时回滚主表更新

> [!note] 实践信息
> - **环境**　Spring 管理的 `StudentService`、独立 MySQL 测试库
> - **证据**　[项目实库验收摘要](../../../云原生/运维与服务部署/学生选课系统/技术决策与工程实践.md#22-学籍变更与审计回滚)，涉及 `StudentStatusTransactionTest`
> - **状态**　项目记录已报告以下结果，本次未重新执行

**故障构造**　从在读且没有变更流水的临时学生开始，申请合法的休学转换。传入不存在的操作人 ID，让 Service 先更新 `student`，再在插入 `student_status_event` 时触发外键错误。等业务事务结束后，独立查询两张表。

| 场景 | 学籍状态 | 该生的变更流水 |
| --- | --- | --- |
| 操作人不存在，插入流水失败 | 仍为在读（1） | 0 条 |
| 有效操作人办理休学 | 休学（3） | 1 条，记录 `1 → 3` |
| 同一管理员会话再次提交休学 | 仍为休学（3） | 仍为 1 条，操作人与登录账号一致 |

**证据边界**　外键异常只能说明第二次写入失败，重新查库才能核对第一次更新是否撤销。连续两次 HTTP 请求均返回 `200` 且只留一条流水，支持顺序重复提交的幂等性判断。并发时是否等待行锁仍需独立事务验证。

---

<a id="case-003"></a>

### 1.3 案例 003｜撤权提交后，原管理员会话再次读取受保护资源

> [!note] 实践信息
> - **测试方法**　`revokedAdminCannotAccessWithOldSession()`
> - **证据**　开发对话中的离线编译反馈及代码审查。另见[项目会话验证记录](../../../云原生/运维与服务部署/学生选课系统/技术决策与工程实践.md#23-会话身份与管理员权限)
> - **状态**　审查时发现撤权事务缺少 `end()`。修正后的实库运行与清理结果待核实

**验证目标**　目标管理员登录后，另一名管理员撤销其角色。保持原登录会话不变，验证下一次请求是否识别已提交的撤权。

| 阶段 | 操作与预期断言 |
| --- | --- |
| 准备数据 | 在测试库创建目标管理员和操作者，断言两者 ID 不同，提交建号事务 |
| 建立基线 | 目标账号登录，保存登录后的 Session。访问已存在学生的管理查询接口，预期 `200` |
| 提交撤权 | 新事务中删除目标账号的一条 `ADMIN` 关联，并向 `app_user_role_log` 追加一条 `REVOKE` 流水，核对操作人 |
| 复用会话 | 沿用同一 Session 请求同一资源，预期 `403`。另查仅需登录的接口，确认身份仍有效 |

**审查发现**　原片段只标记了提交。下面是修正示例，需在再次请求前结束事务。

```java
TestTransaction.start();
revokeAdminRole(userId, operatorId);
TestTransaction.flagForCommit();
TestTransaction.end();
assertFalse(TestTransaction.isActive());
mockMvc.perform(get("/api/v1/admin/students/{id}", studentId).session(session))
       .andExpect(status().isForbidden());
```

**清理与复核**　建号提交后用 `try...finally` 覆盖后续操作。清理前独立核对当前授权和撤权流水。若仍有活动的测试事务，先回滚并结束，再核对测试库、两组临时 ID 和随机用户名。用 `TransactionTemplate` 依次清理本次流水、角色关联与账号，提交后确认三表均无本次残留。

**验证范围**　直接用 SQL 准备撤权状态，只覆盖旧会话的权限复核。正式撤权接口的操作人权限与两表写入回滚需另测。[测试事务与清理](../知识笔记/软件测试体系.md#443-用-testtransaction-分段提交并验证撤权)

---

<a id="case-004"></a>

### 1.4 案例 004｜撤权后的写请求排除 CSRF 与幂等干扰

> [!note] 实践信息
> - **环境**　MockMvc、Session、CSRF、学籍状态变更接口
> - **证据**　开发对话中的请求构建与目标状态选择片段
> - **状态**　用例设计，未提供本用例运行结果

**验证目标**　确认撤权后的旧会话无法修改学籍。要同时排除令牌不匹配造成的 `403` 和同状态请求本来就不会写库的情况。

1. 登录后沿用当前 Session 请求 `GET /api/v1/auth/csrf`。从响应读取请求头名和令牌，写请求携带同一 Session 及对应令牌。
2. 记录变更前的学籍和该生的流水数。限定初始状态为在读或休学，再选择相反的合法目标。

   ```java
   assertTrue(oldStatus == 1 || oldStatus == 3);
   String target = oldStatus == 1 ? "SUSPENDED" : "NORMAL";
   ```

3. 用仍有权限的管理员和等价测试记录做正向对照，确认合法转换能成功且新增一条流水。对撤权组复用原会话，预期 `403`、学籍不变、成功变更流水数不变。

若两组都返回 `403`，优先检查各自的会话与令牌是否配套。若系统提供拒绝原因，核对命中的是授权检查。[写请求的对照设计](../知识笔记/软件测试体系.md#345-撤权后的写请求如何排除假阳性)
