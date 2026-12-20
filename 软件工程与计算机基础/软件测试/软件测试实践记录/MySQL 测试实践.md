# MySQL 测试实践

> **Java 后端主链路 16/18**
>
> 上一站：[Java与Spring Boot测试实践](Java与Spring%20Boot测试实践.md)　·　下一站：[陌生项目接手](../../../编程语言/JAVA/实战日志/陌生项目接手.md)

---

## 1. 案例归档

### 1.1 案例 001｜`student` 默认值与字段约束

> [!note] 实践信息
> - **环境**　MySQL 开发库 `course_selection_dev`
> - **证据**　用户提供的 `mysql>` 输出

#### 测试准备

- 在同一事务中创建临时专业，并插入学生 `20269911`。省略 `enrollment_status` 后查得默认值 `1`。这条学生记录也用于重复学号测试。
- 外键反例使用 `major.id = -1`。插入前查询确认该 ID 的匹配记录数为 `0`。

#### 反例设计

> [!important] 按约束名称验收
> 每条反例只违反一项约束。多个 `CHECK` 约束都返回 `3819`，要看约束名才能确认触发了哪条规则。

以年份一致性为例，学号保持八位纯数字，前四位为 `2026`，入学年份设为 `2025`。这样可以单独验证两个字段的一致性。

```sql
INSERT INTO student (student_no, name, major_id, entry_year)
VALUES ('20269914', '年份测试', @test_major_id, 2025);
```

#### 实测结果

**七条反例均由预期约束拒绝。**

| 反例 | 错误码 | 命中的约束或索引 |
| --- | :---: | --- |
| 重复学号 `20269911` | `1062` | `student.uk_student_no` |
| 含字母 `2026A912`、仅七位 `2026913` | `3819` | `chk_student_no_format` |
| 学号年份与入学年份不一致 | `3819` | `chk_student_no_entry_year` |
| 姓名全是空格 | `3819` | `chk_student_name_not_blank` |
| 学籍状态为 `5` | `3819` | `chk_student_enrollment_status` |
| 引用不存在的专业 `-1` | `1452` | `fk_student_major` |

> [!note] 回滚验证范围
> `ROLLBACK` 返回 `Query OK`。回滚后的数据状态尚待查询核实。

---

### 1.2 案例 002｜选课系统种子数据与约束验证

> [!note] 实践状态
> 重跑验收通过。证据为 `course_selection_test` 上的 `verify_seed.sql` 终端输出。

**首次执行遇到 `1698 (28000)`。** `mysql -u root -p` 登录被拒绝，建库语句未执行。若 Ubuntu 本地 MySQL `root` 使用 `auth_socket`，改用 `sudo mysql -u root`。`sudo` 提示时输入当前 Ubuntu 用户的密码。 [Ubuntu MySQL 用户设置](https://ubuntu.com/server/docs/how-to/databases/install-mysql/#user-setup)

重跑前从 `~` 切换到 Ubuntu 里的项目根目录，因为 `< database/schema.sql` 等相对路径由终端从当前目录解析。

#### 初始化与正向校验

1. 在空测试库运行 `schema.sql`。验证输出确认当前库是 `course_selection_test`，共有 11 张基础表。
2. `seed.sql` 用 `START TRANSACTION` 开启事务，按外键依赖顺序写入样例，最后用 `COMMIT` 提交。插入父记录后，在同一连接用 `LAST_INSERT_ID()` 取得刚生成的自增主键，存入会话变量供子表引用。 [MySQL `LAST_INSERT_ID()`](https://dev.mysql.com/doc/refman/8.0/en/information-functions.html#function_last-insert-id)
3. `verify_seed.sql` 查得数据库原理 `01` 班首次上课日为 `2027-03-03`，授课周为 `1、3、5`。三个示例账号分别关联 `ADMIN`、`STUDENT`、`TEACHER`，各有一条 `GRANT` 流水，`operator_id` 均为 `NULL`。

**示例账号的密码字段。** `SET @demo_hash = '…'` 保存预先生成的 PBKDF2 测试哈希，供三条账号插入语句填充 `password_hash`。草案中的字符串按 `算法:迭代次数:盐:派生值` 组织。

#### 约束反例与回滚

先按课程、学期、班号和时段定位有效的 `meeting_id`，并确认用于外键反例的 `-1` 在父表中不存在。每条反例只改变目标条件。

| `meeting_week` 写入反例 | 实测错误码 | 实际命中的约束 |
| --- | :---: | --- |
| 对同一时段重复插入第 `3` 周 | `1062` | `meeting_week.PRIMARY`，重复键值 `1-3` |
| 对有效时段插入第 `19` 周 | `3819` | `chk_meeting_week_no` |
| 对不存在的时段 `-1` 插入第 `1` 周 | `1452` | `fk_meeting_week_meeting` |

三条反例均被目标约束拒绝。`mysql --force` 让批处理继续执行到 `ROLLBACK` 后的查询，实测授课周仍为 `1、3、5`。 [MySQL 客户端 `--force`](https://dev.mysql.com/doc/refman/8.0/en/mysql-command-options.html#option_mysql_force)

---

### 1.3 案例 003｜新增学生实库验收排错

> [!note] 实践信息
> - **环境**　MySQL 测试库 `course_selection_test`
> - **证据**　授权步骤来自排错记录，接口结果来自 PowerShell 终端输出

#### 1.3.1 首次执行与定位

最初两次请求均使用 `majorId = 2`。

- 第一次是 `curl: (7)`，客户端未能连接 `localhost:8080`。具体原因待根据当时的启动日志和端口监听记录确认。
- 第二次收到 HTTP `500`，应用在开启数据库事务时抛出 `Could not open JDBC Connection for transaction`。管理员会话能写入测试库，应用使用的 `'student_app'@'localhost'` 缺少该库的访问权限。

#### 1.3.2 修正与重跑

在 MySQL 管理员会话中为应用账号补齐测试库的读写权限，授权范围为 `course_selection_test`。

```sql
GRANT SELECT, INSERT, UPDATE, DELETE ON course_selection_test.*
TO 'student_app'@'localhost';
```

`GRANT` 会自动更新 MySQL 的授权。可用同一应用账号新建连接，核对对目标库的访问权限。[MySQL 授权生效时机](https://dev.mysql.com/doc/refman/8.4/en/privilege-changes.html)

在 PowerShell 中再次显式设置 `majorId = 2`，向同一接口发送新增请求，学号保持 `20269901`。新增成功后，原样重发同一请求验证重复提交。

```powershell
$studentCheckRequest.majorId = 2
$studentCheckRequest | ConvertTo-Json -Compress |
    curl.exe -sS -i -H 'Content-Type: application/json' --data-binary '@-' `
        'http://localhost:8080/api/v1/admin/students'
```

#### 1.3.3 实测结果

| 复验操作 | HTTP 状态 | 响应结果 |
| --- | --- | --- |
| 新增学生 `20269901` | `201` | `id` 为 `2`，`enrollmentStatus` 为 `NORMAL` |
| 原样重发同一请求两次 | 两次均为 `409` | 两次响应均为 `Conflict` |

> [!note] 验证范围
> 已核对 HTTP 响应。数据库行数、落库状态码和并发停招结果待核对。
