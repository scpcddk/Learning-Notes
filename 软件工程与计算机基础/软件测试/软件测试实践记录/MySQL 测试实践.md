# MySQL 测试实践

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
