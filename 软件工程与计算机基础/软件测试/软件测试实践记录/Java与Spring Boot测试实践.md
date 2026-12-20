# Java 与 Spring Boot 测试实践

---

## 1. 案例归档

实际运行过的练习按 `1.1 案例 001｜名称` 的格式追加。每个案例记录验证目标、运行环境、执行命令、关键断言、实际结果和证据位置。项目测试代码放在对应项目仓库，在这里记录可复用的做法并链接原案例。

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
