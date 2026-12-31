---
markmap:
  initialExpandLevel: 3
---

# MySQL 架构师进阶手册

---

# 第一篇 MySQL 基础认知

## 1. MySQL 整体架构

### 1.1 Server 层与存储引擎层

MySQL 分为 **Server 层** 和 **存储引擎层**：

- **Server 层**：

  连接器、分析器、优化器、执行器，以及内置函数（日期、数学、加密等），所有**跨存储引擎的功能**都在这一层实现。
- **存储引擎层**：

  负责数据的存储和提取，采用**插件式架构**，常见的有 InnoDB、MyISAM、Memory 等。**InnoDB 从 MySQL 5.5.5 开始成为默认存储引擎**。

---

### 1.2 InnoDB 架构全景

```
+---------------------------+
|      MySQL Server 层      |
| 连接器/分析器/优化器/执行器 |
| Binlog（复制与数据恢复）    |
+----------------+----------+
                 |
+----------------v------------------+
|          InnoDB 存储引擎层         |
| Buffer Pool / Change Buffer / AHI |
|       Redo Log / Undo Log         |
|         表空间 / 页 / 区 / 段      |
+-----------------------------------+
```

**核心组件**：

- **Buffer Pool**：缓存数据页和索引页，减少磁盘 IO。
- **Change Buffer**：针对非唯一二级索引的写缓冲。
- **Adaptive Hash Index (AHI)**：自动建立的热点哈希索引。
- **Redo Log**：物理日志，保证持久性。
- **Undo Log**：逻辑日志，用于回滚和 MVCC。
- **Binlog**：Server 层逻辑日志，用于主从复制和数据恢复。

---

### 1.3 SQL 执行流程

执行一条更新语句的完整流程：

1. 连接器建立连接，校验权限。
2. 分析器进行词法、语法分析。
3. 优化器选择索引、生成执行计划。
4. 执行器调用 InnoDB 接口：
   - 写 Undo Log（记录旧值）
   - 修改内存页（Buffer Pool）
   - 写 Redo Log（prepare 阶段）
   - 写 Binlog
   - 提交事务，Redo Log 标记 commit（两阶段提交）

---

## 2. SQL 基础

**参考资料**

- [SQL 基础参考网课](https://www.bilibili.com/video/BV1AX4y147tA/?p=10&spm_id_from=333.1007.top_right_bar_window_history.content.click&vd_source=e0c0ad2a316e90d4078b1131e8182407)
- [WSL2-Ubuntu MySQL操作手册](<系统操作手册/WSL2-Ubuntu MySQL操作手册.md>)
- [Linux系统操作手册](系统操作手册/Linux系统操作手册.md)
- [Windows系统操作手册](系统操作手册/Windows系统操作手册.md)

---

### 2.0 前置知识

#### 2.0.1 前置：MySQL 客户端连接标准命令

```bash
# 标准登录（本地）
mysql -u root -p

# 指定IP和端口（远程）
mysql -h 192.168.1.100 -P 3306 -u root -p
```

- 输入命令后，按提示输入密码即可进入 `mysql>` 交互终端。
- `-D 库名`（`--database=库名`）在连接时选定默认库。例如 `mysql -u app_user -p -D app_dev`，登录后用 `SELECT DATABASE();` 核对。它的作用相当于连接后执行 `USE app_dev;`。 [MySQL 客户端选项](https://dev.mysql.com/doc/refman/8.0/en/mysql-command-options.html#option_mysql_database)
- **架构师须知**：

  生产环境**严禁在命令行直接明文写密码**（如 `-p<明文口令>`），必须用 `-p` 交互式输入，避免密码泄露至操作历史。

---

#### 2.0.2 SQL 语言四大分类（总纲）

| 分类 | 全称 | 对应命令 | 一句话解释 |
|------|------|----------|------------|
| **DDL** | 数据**定义**语言 | `CREATE`, `DROP`, `ALTER`, `TRUNCATE` | 操作**表结构/库结构**（比如建表、删字段） |
| **DML** | 数据**操作**语言 | `INSERT`, `UPDATE`, `DELETE`, `CALL` | 操作**表里的数据行**（增删改） |
| **DQL** | 数据**查询**语言 | `SELECT` | 查询数据（最常用） |
| **DCL** | 数据**控制**语言 | `GRANT`, `REVOKE` | 管理**权限/用户**（DBA 专用） |

> [!important]
> **区分 DDL 与 DML 的关键**：
> 
> - **DML**：普通数据修改通常可以在提交前回滚。
> - **DDL**：MySQL 通常会隐式提交，不能依赖普通事务回滚撤销结构变更。

> [!tip]
>
> - `TRUNCATE` 虽然清空数据，但属于 **DDL**（实质为重建表结构，触发隐式提交，无法通过普通事务 `ROLLBACK` 撤销）；
> - `DELETE` 虽然也是删除数据，但属于 **DML**（逐行删除，在 InnoDB 事务中提交前可回滚）。

| 对比项 | `DELETE` | `TRUNCATE` |
| :--- | :--- | :--- |
| **SQL 类型** | DML | DDL |
| **支持 `WHERE` 条件** | 支持 | 不支持 |
| **删除范围** | 指定行或全表行 | 全部记录 |
| **InnoDB 事务回滚** | 未提交前可 `ROLLBACK` | 隐式提交，不可用普通 `ROLLBACK` 撤销 |
| **自增计数器（`AUTO_INCREMENT`）** | 通常不重置 | 重置为初始值（通常为 1） |

---

#### 2.0.3 库表基础操作（DDL 完整链路）

##### 2.0.3.1 查看所有数据库（验库）

```sql
-- 查询当前对象、权限或诊断信息，先确认所在连接和库。
SHOW DATABASES;
```

`SHOW DATABASES` 列出当前账号可见的数据库。拥有全局 `SHOW DATABASES` 权限时，可查看全部数据库。 [MySQL `SHOW DATABASES`](https://dev.mysql.com/doc/refman/8.0/en/show-databases.html)

##### 2.0.3.2 创建数据库（生产标准）

```sql
-- 指定字符集和排序规则，避免乱码
CREATE DATABASE IF NOT EXISTS `order_db` 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_bin;
```

> [!note]
> NOT 代表取反

- **必须加** `IF NOT EXISTS`（重跑脚本不报错）。  
- **字符集**必须用 `utf8mb4`（支持表情符号），排序规则用 `utf8mb4_bin`（大小写敏感）或 `utf8mb4_general_ci`（大小写不敏感）。

##### 2.0.3.3 进入/切换数据库

```sql
-- 切换当前连接的默认数据库，后续未限定库名的语句在该库执行。
USE order_db;
```

> [!TIP]
> **架构师提示**：生产环境复杂的 SQL 脚本中，建议直接用 `库名.表名`（如 `order_db.t_order`）代替 `USE`，避免跨库查询时搞混当前上下文。

```sql
SELECT DATABASE(); -- 查看当前数据库
```

登录后如果还未选定默认数据库，`DATABASE()` 返回 `NULL`。执行 `USE 库名` 后再查，即可确认当前连接选中了哪个库。 [MySQL `DATABASE()`](https://dev.mysql.com/doc/refman/8.0/en/information-functions.html#function_database)

##### 2.0.3.4 查看当前库所有表（验表）

```sql
-- 查询当前对象、权限或诊断信息，先确认所在连接和库。
SHOW TABLES;
```

##### 2.0.3.5 创建表（标准模板）

```sql
-- 建表时关注字段类型、主键和约束如何限制后续写入。
CREATE TABLE IF NOT EXISTS `t_order` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `user_id` BIGINT NOT NULL COMMENT '用户ID',
    `amount` DECIMAL(10,2) NOT NULL COMMENT '金额',
    `status` TINYINT NOT NULL DEFAULT 0 COMMENT '状态：0待支付 1已支付',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin COMMENT='订单表';
```

> [!NOTE]
> **建表右括号后的选项作用于整张表。**
>
> - **`ENGINE` 决定存储引擎。** InnoDB 支持事务和外键。省略 `ENGINE` 时取 `default_storage_engine`。 [MySQL 8.0 建表选项](https://dev.mysql.com/doc/refman/8.0/en/create-table.html)
> - **`CHARACTER SET` 决定文本编码，`COLLATE` 决定比较和排序。** `CHARSET` 是 `CHARACTER SET` 的简写。模板中的 `utf8mb4` 支持中文和表情符号。 [MySQL 8.0 utf8mb4](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-utf8mb4.html)
>
> **默认值逐级继承。** 字符集和排序规则都省略时，表继承数据库设置，字符列继承表设置。只指定字符集时，使用该字符集的默认排序规则。 [MySQL 8.0 表字符集和排序规则](https://dev.mysql.com/doc/refman/8.0/en/charset-table.html) · [列字符集](https://dev.mysql.com/doc/refman/8.0/en/charset-column.html)
>
> **排序规则不一致会让跨表比较直接报错。** MySQL 8.0 的默认排序规则是 `utf8mb4_0900_ai_ci`，排序规则名末尾的 `ci` 表示不区分大小写（Case Insensitive）。若同库中部分表用默认值、部分表显式写成 `utf8mb4_unicode_ci`，对两个字符串列做 `JOIN` 或 `=` 比较时会报 `1267 Illegal mix of collations`，因此库、表、列应统一指定同一个 `COLLATE`。

| 约束 / 属性 | 核心作用 | 边界与注意事项 |
| :--- | :--- | :--- |
| **`PRIMARY KEY`** | 唯一标识每一行，不可重复且不可为 `NULL` | 每张表只能有一个主键（单列或联合主键，语法见 2.0.6） |
| **`NOT NULL`** | 禁止该列存储 `NULL` | 严格模式下显式传入 `NULL` 会报错 |
| **`UNIQUE`** | 要求单列值或多列值的组合唯一 | 允许多个 `NULL`，单列必填且唯一时写 `NOT NULL UNIQUE`。多列规则见 2.0.3.10「联合唯一约束」 |
| **`CHECK`** | 检查行中的值是否满足指定条件 | MySQL 8.0.16 起支持强制校验，添加语法见 2.0.3.8 |
| **`DEFAULT`** | `INSERT` 省略该列或显式写 `DEFAULT` 时取默认值 | 对可空列，显式写 `NULL` 会存入 `NULL` 而非默认值 |
| **`AUTO_INCREMENT`** | 为主键等列自动生成递增数字 ID | 不保证连续（`INSERT` 执行失败或事务回滚都不会回退计数器） |

**列级定义跟在列名和类型后，表级定义是独立条目。** 单列唯一可写成 `列名 类型 UNIQUE`。显式命名时，可用表级写法 `CONSTRAINT 约束名 UNIQUE (列名)`，与其他条目用逗号分隔，通常集中放在列定义之后。 [MySQL 8.0 CREATE TABLE 语法](https://dev.mysql.com/doc/refman/8.0/en/create-table.html)

##### 2.0.3.6 查看表结构（验表结构 - 必做动作）

```sql
-- 查询当前对象、权限或诊断信息，先确认所在连接和库。
DESC t_order;
```

执行结果会展示字段、类型、空值、键、默认值、额外属性。若需查看**完整建表语句**（含引擎、字符集），使用：

```sql
-- 查看实际生效的建表定义，重点核对引擎、字符集和约束。
SHOW CREATE TABLE t_order\G
```

##### 2.0.3.7 修改表结构与删除（ALTER / DROP - DDL 核心）

```sql
-- ① 添加列（最常用）
ALTER TABLE `t_order` ADD COLUMN `channel` VARCHAR(20) NOT NULL DEFAULT 'APP' COMMENT '下单渠道';

-- ② 修改列类型（改数据类型）
ALTER TABLE `t_order` MODIFY COLUMN `channel` VARCHAR(50) NOT NULL DEFAULT 'APP' COMMENT '下单渠道';

-- ③ 重命名列（改字段名 + 类型）
ALTER TABLE `t_order` CHANGE COLUMN `channel` `source` VARCHAR(20) NOT NULL DEFAULT 'APP' COMMENT '来源';

-- ④ 删除列（生产环境慎用！）
ALTER TABLE `t_order` DROP COLUMN `source`;

-- ⑤ 重命名表
RENAME TABLE `t_order` TO `t_order_old`;

-- ⑥ 彻底删除表（立即回收空间，不可回滚）
DROP TABLE IF EXISTS `t_order_old`;

-- ⑦ 删除数据库（极度危险，生产环境需审批）
DROP DATABASE IF EXISTS `order_db`;
```

**语法要点**

- **标识符与字符串值的区别**：

  表名和列名是标识符。上例的 `channel` 可以直接写，也可以用反引号写成 `` `channel` ``。单引号用来写字符串值，例如 `DEFAULT 'APP'`，放在 `ADD COLUMN` 的列名位置会报语法错误。 [MySQL 8.0 标识符规则](https://dev.mysql.com/doc/refman/8.0/en/identifiers.html)
- **修改列要重写属性**：

  使用 `MODIFY COLUMN` 或 `CHANGE COLUMN` 时，要在新定义中重写需要保留的列属性，例如 `NOT NULL`、`DEFAULT` 和 `COMMENT`。上例把 `channel` 扩到 50 个字符时，原有的非空约束、默认值和注释都显式写在新定义里。修改后可用 `SHOW CREATE TABLE` 核对。[MySQL 8.0 列定义修改规则](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)

> [!TIP]
> **安全规范**：生产环境建议将 `DROP` 命令权限对应用账号收回，仅 DBA 持有。本地开发时，删库前务必确认 `SHOW DATABASES;` 列表，防止手滑。

> [!danger] 🚨 架构师生产红线（ALTER 三大铁律）
> 
> 1. **严禁随意加列位置**：MySQL 8.0.12 起支持部分 INSTANT 加列；8.0.29 起支持任意位置加列及部分即时删列，受行格式等限制。显式指定 ALGORITHM=INSTANT 时不支持的操作会报错，不能断言 AFTER 必然重建或锁表数小时。
> 2. **大表 DDL 禁用 `ALTER` 直跑**：千万级数据执行 `ADD INDEX` 或 `MODIFY` 会导致主从延迟雪崩。生产环境按版本、操作类型与负载选择原生 Online DDL、**`pt-online-schema-change`** 或 **`gh-ost`**；这些方案在元数据锁和切换阶段仍可能等待或短暂阻塞（详见本手册第 25.5 节）。
> 3. **DROP COLUMN 代价极大**：删除列是否重建取决于版本与操作；8.0.29+ 部分场景支持 INSTANT，即时删列不会立即回收已有数据页空间。**设计阶段多花 5 分钟想清楚字段，比上线后删列救命省 5 小时**。

##### 2.0.3.8 给已有表添加 UNIQUE 和 CHECK 约束

> [!IMPORTANT]
> **新增约束也会验证已有数据。** `UNIQUE` 检查键值是否重复，启用的 `CHECK` 逐行校验条件。已有数据违反规则时，添加约束会失败。 [InnoDB 唯一索引校验](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html) · [MySQL 8.0 ALTER TABLE](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)

**添加约束的三个要点**

- **`DEFAULT` 提供缺省值，`CHECK` 校验取值**：

  `INSERT` 省略该列而采用默认值时，写入的行仍需满足 `CHECK`。 [MySQL 8.0 列默认值](https://dev.mysql.com/doc/refman/8.0/en/data-type-defaults.html) · [CHECK 约束](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html)
- **约束名用来定位规则**：

  省略 `CHECK` 名称时，MySQL 会自动生成。显式命名后，可用报错中的名称在 `SHOW CREATE TABLE` 里找到规则，也可用 `DROP CHECK` 按名删除。`UNIQUE` 名称对应唯一索引名，主键索引名固定为 `PRIMARY`。 [CHECK 命名](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html) · [索引命名](https://dev.mysql.com/doc/refman/8.0/en/create-table.html)
- **添加语法与报错定位**：

  `ALTER TABLE` 中用 `ADD CONSTRAINT 约束名 UNIQUE (列名)` 或 `ADD CONSTRAINT 约束名 CHECK (条件)` 添加约束；核对表定义的方法见 2.0.3.6。常见约束报错及定位方法见 2.0.7「MySQL 8.0 常见错误码速查」。 [MySQL 8.0 ALTER TABLE](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)

##### 2.0.3.9 用 CHECK 校验字段格式与列间关系

**校验规则**

- **容量与格式分工**：

  字符串类型限制容量，`CHECK` 校验实际格式。`VARCHAR(n)` 给出字符数上限。需要固定长度时用 `CHAR_LENGTH()`，需要限制字符范围时用正则表达式。`NOT REGEXP '[^0-9]'` 可以排除含有非 ASCII 数字的字符串。 [字符串类型](https://dev.mysql.com/doc/refman/8.0/en/char.html) · [正则匹配](https://dev.mysql.com/doc/refman/8.0/en/regexp.html)
- **必填姓名**：

  可用 `NOT NULL` 配合 `CHECK (CHAR_LENGTH(TRIM(name)) > 0)`。前者拒绝 `NULL`，后者拒绝空字符串和仅由普通空格组成的字符串。 [MySQL 8.0 字符串函数](https://dev.mysql.com/doc/refman/8.0/en/string-functions.html#function_trim)
- **跨列比较**：

  表级 `CHECK` 可比较同一行的多列。比较文本片段和数值时，可以用 `LEFT(str, n)` 截取前缀，再用 `CAST(value AS CHAR)` 把待比较的数值转为文本。 [字符串函数](https://dev.mysql.com/doc/refman/8.0/en/string-functions.html) · [类型转换](https://dev.mysql.com/doc/refman/8.0/en/cast-functions.html)
- **条件必填用 `OR` 表达**：

  允许留空的状态直接通过，其余状态必须满足非空条件。若 `is_active` 必填且只取 `0` 或 `1`，可用 `CHECK (is_active = 0 OR activated_at IS NOT NULL)`。启用时如果还没有时间，在同一条 `UPDATE` 中写入状态和时间，使更新后的行满足约束。 [MySQL 8.0 CHECK 约束](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html)

> [!IMPORTANT]
> **`CHECK` 只拒绝结果为 `FALSE` 的行。** `TRUE` 和 `UNKNOWN` 都会通过。可空列与常量做 `IN` 或大小比较时可能得到 `UNKNOWN`，因此必填字段要声明 `NOT NULL`。 [MySQL 8.0 CHECK 校验规则](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html)
>
> **验证单条规则时**，先确认合法数据能写入，再构造一条只违反目标规则的数据，用报错中的约束名核对。

##### 2.0.3.10 联合唯一约束

**联合唯一约束的四个要点**

- **冲突判定**：

  联合 `UNIQUE` 把多列组成一个唯一键。对于 `UNIQUE (a, b)`，插入或更新时，如果两行的 `a` 和 `b` 都非空且分别相等，就会发生冲突。只相同一列可以通过。 [MySQL 8.0 唯一索引](https://dev.mysql.com/doc/refman/8.0/en/create-table.html)
- **唯一范围由组合决定**：

  如果 `a` 表示所属范围，`b` 只需在同一个 `a` 下唯一。分别声明 `UNIQUE (a)` 和 `UNIQUE (b)` 时，每列的非 `NULL` 值都要在全表唯一。

> [!IMPORTANT]
> **任一参与列为 `NULL`，该组合就可以重复。** 要求每行都受唯一约束限制时，所有参与列都声明为 `NOT NULL`。 [MySQL 8.0 唯一索引](https://dev.mysql.com/doc/refman/8.0/en/create-table.html)

- **索引的列顺序影响查询**：

  MySQL 用联合唯一索引实现这条约束，普通联合索引允许组合重复。`UNIQUE (a, b)` 和 `UNIQUE (b, a)` 判定冲突的规则相同，分别支持从 `a` 和 `b` 开始的最左前缀查找（见 4.4）。 [MySQL 8.0 多列索引](https://dev.mysql.com/doc/refman/8.0/en/multiple-column-indexes.html)
- **已有表先查重，再加约束**：

  排除含 `NULL` 的行，按全部参与列分组，用 `HAVING COUNT(*) > 1` 找出冲突组合。添加方法见 2.0.3.8，把参与列写在同一组括号内。从全表唯一改为范围内唯一时，还需移除旧的单列唯一索引（见 4.0.3）。 [MySQL 8.0 ALTER TABLE](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html) · [InnoDB 唯一索引校验](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html)

---

#### 2.0.4 数据操作与查询（DML / DQL 基础语法）

> **对应关系**：增（INSERT）删（DELETE）改（UPDATE）查（SELECT），是日常开发使用频率最高的 SQL 命令。

> [!note] `LIMIT` 分页
>
> - `LIMIT offset, row_count` 先跳过 `offset` 行，再最多返回 `row_count` 行。`LIMIT n` 等价于 `LIMIT 0, n`。
> - 页码从 1 开始时，先算出 `offset = (页码 - 1) × 每页条数`，再把整数写入 SQL 或通过预处理语句绑定。每页 10 条取第 3 页，写 `LIMIT 20, 10` 或 `LIMIT 10 OFFSET 20`，两种写法都跳过 20 行、最多取 10 行。 [MySQL 8.0 SELECT 语法](https://dev.mysql.com/doc/refman/8.0/en/select.html)
> - 分页前用 `ORDER BY` 明确顺序。主排序列可能有相同值时，加唯一键作为次排序列。偏移量很大时，参见 17.2「深分页优化」。 [MySQL 8.0 分页排序](https://dev.mysql.com/doc/refman/8.0/en/limit-optimization.html)
>
> ```sql
> -- 查询金额为 100～500 的待支付或已支付订单，取第 3 页
> SELECT id, status, amount
> FROM t_order
> WHERE status IN (0, 1) AND amount BETWEEN 100 AND 500
> ORDER BY amount DESC, id ASC
> LIMIT 20, 10;
> ```

##### 2.0.4.1 增（INSERT）—— 写入数据

**`LAST_INSERT_ID()` 读取当前连接生成的自增 ID。** 它返回当前连接最近一次成功生成自增值的 `INSERT` 所产生的第一个 `AUTO_INCREMENT` 值。单行插入时，这就是新行的自增 ID。 [MySQL 8.0 `LAST_INSERT_ID()`](https://dev.mysql.com/doc/refman/8.0/en/information-functions.html#function_last-insert-id)

**`SET @变量名 = 表达式` 给当前连接的用户变量赋值。** 同一连接中的后续语句可以引用它，连接结束时变量会清除。 [MySQL 8.0 用户变量](https://dev.mysql.com/doc/refman/8.0/en/user-variables.html)

初始化父子表时，插入订单记录成功后执行 `SET @order_id = LAST_INSERT_ID()`，再用 `@order_id` 填写订单明细表的外键。后续插入也可能生成新的自增值，因此**每个需要引用的 ID 都应在对应的插入成功后立即保存到各自的变量**。

```sql
-- ============================================
-- 写法一：标准插入（指定列名，最推荐）
-- ============================================
-- 命令结构：
-- INSERT INTO 表名 (列名1, 列名2, ...) VALUES (值1, 值2, ...);
-- 说明：前面括号里写你要填哪几列，后面 VALUES 里按相同顺序写这一行的具体数据。
INSERT INTO `t_order` (`user_id`, `amount`, `status`) 
VALUES (1001, 99.50, 0);

-- ============================================
-- 写法二：批量插入（生产高性能写法）
-- ============================================
-- 命令结构：
-- INSERT INTO 表名 (列名1, 列名2, ...) VALUES 
-- (第1行数据),   -- 对应前面列名的值
-- (第2行数据),   -- 对应前面列名的值
-- (第3行数据);   -- 对应前面列名的值
-- 说明：一条 INSERT 插入多行数据，比逐条插入快 10 倍以上。
INSERT INTO `t_order` (`user_id`, `amount`, `status`) VALUES 
(1002, 50.00, 0),
(1003, 30.00, 1),
(1004, 20.00, 0);

-- ============================================
-- 写法三：插入或更新（存在则改，避免先查后改）
-- ============================================
-- 命令结构：
-- INSERT INTO 表名 (列名1, 列名2, ...) VALUES (值1, 值2, ...)
-- ON DUPLICATE KEY UPDATE 列名A = VALUES(列名A), 列名B = VALUES(列名B);
-- 
-- 大白话执行逻辑：
-- ① 先尝试插入新行。
-- ② 如果主键或唯一索引冲突（这行数据已经存在），
--    就改成执行 UPDATE，把括号里 VALUES(列名) 对应的新值更新进去。
-- ③ 如果没有冲突，正常插入，UPDATE 部分不执行。
--
-- 适用场景：幂等写入、同步数据、防止并发重复插入。
INSERT INTO `t_order` (`id`, `user_id`, `amount`, `status`) 
VALUES (1, 1005, 200.00, 1)
ON DUPLICATE KEY UPDATE 
    `amount` = VALUES(`amount`),   -- 冲突时，把 amount 改成这次想插入的新值（200.00）
    `status` = VALUES(`status`);   -- 冲突时，把 status 改成这次想插入的新值（1）
```

> [!WARNING]
> **🚨 架构师红线**：
> - **必须指定字段名**（如 `user_id, amount`），严禁使用 `INSERT INTO t_order VALUES (...)`，表结构变更（如加列）会导致脚本直接报错。
> - 批量插入（`VALUES` 后跟多行）比逐条 `INSERT` 快 10 倍以上，**单批次建议控制在 500~1000 行**，过大可能导致事务日志暴涨。

##### 2.0.4.2 删（DELETE）—— 删除数据

```sql
-- ============================================
-- 写法一：标准删除（必须带条件，锁定具体行）
-- ============================================
-- 命令结构：
-- DELETE FROM 表名 WHERE 列名 = 值;
-- 说明：删除表中“某一列等于某个值”的那些行。
--       如果 WHERE 条件命中了多行，会全部删除，务必确认条件！
DELETE FROM `t_order` WHERE `id` = 1;

-- ============================================
-- 写法二：生产标准写法（WHERE + LIMIT 双保险）
-- ============================================
-- 命令结构：
-- DELETE FROM 表名 WHERE 列名 = 值 LIMIT 行数上限;
-- 说明：即使 WHERE 条件命中了 10000 行，也最多只删 LIMIT 指定的行数。
-- 
-- 为什么要加 LIMIT（架构师红线）：
-- ① 防手滑：就算 WHERE 条件写错了（比如忘写条件），也只会删掉前 100 行，
--    不会把整张表清空。
-- ② 分批并及时提交可缩短锁持有时间；是否扫描很多记录或产生复制延迟仍需检查。
-- ③ 可中断：循环执行 DELETE ... LIMIT 100，随时可以停止，不影响业务。
DELETE FROM `t_order` WHERE `status` = 0 LIMIT 100;
```

> [!WARNING]
> **🚨 架构师红线**：
> 
> - **生产删除应先核对 WHERE、执行计划及影响行数**；大批量删除可分批 LIMIT 并及时提交。LIMIT 只约束删除数量，不保证扫描或锁定记录少，也不保证不会产生复制延迟。
> - `DELETE` 在 InnoDB 事务中可于提交前回滚，清理大表应分批评估。TRUNCATE 通常更快并重置自增值，但隐式提交、不可由普通 ROLLBACK 撤销，且受外键等限制；按业务语义选择，不能一律替换。

##### 2.0.4.3 改（UPDATE）—— 更新数据

```sql
-- ============================================
-- 写法一：标准更新（带 WHERE 条件，锁定具体行）
-- ============================================
-- 命令结构：
-- UPDATE 表名 SET 列名 = 新值 WHERE 列名 = 值;
-- 说明：把“某一列等于某个值”的那些行中的指定列，改成新值。
--       如果 WHERE 条件命中了多行，会全部更新，务必确认条件！
UPDATE `t_order` SET `status` = 1 WHERE `id` = 2;

-- ============================================
-- 写法二：生产标准写法（WHERE + LIMIT 1 双保险）
-- ============================================
-- 命令结构：
-- UPDATE 表名 SET 列名 = 新值 WHERE 列名 = 值 LIMIT 更新行数上限;
-- 说明：即使 WHERE 条件命中了多行，也最多只更新 LIMIT 指定的行数。
-- 
-- 为什么要加 LIMIT 1（架构师红线）：
-- ① 防手滑：如果 WHERE 条件写错了（比如忘写条件），只会更新 1 行，
--    不会把整张表全部改错。
-- ② LIMIT 1 只限制匹配/更新数量；锁范围仍取决于索引、扫描路径和隔离级别。
-- ③ 通过唯一键（如 id）更新时，加 LIMIT 1 是冗余但安全的职业习惯。
UPDATE `t_order` SET `status` = 1 WHERE `id` = 2 LIMIT 1;

-- ============================================
-- 写法三：原子计算（无需先查再算，避免并发覆盖）
-- ============================================
-- 命令结构：
-- UPDATE 表名 SET 列名 = 列名 + 数值 WHERE 列名 = 值;
-- 说明：直接在数据库里读取旧值，加上或减去某个数，再写回去。
--       整个过程是原子操作，不会被打断。
-- 
-- 为什么要用原子计算（架构师红线）：
-- ❌ 错误做法：Java 先 SELECT 查出 amount（比如 100），
--    在代码里算成 110，再 UPDATE 写回去。
--    → 并发场景下，两个请求同时读到 100，都算成 110，本该是 120 却丢了 10。
-- ✅ 正确做法：直接在 SQL 里做 SET amount = amount + 10，
--    数据库自己加锁，保证每次累加都是准确的。
UPDATE `t_order` SET `amount` = `amount` + 10 WHERE `id` = 2;

-- ============================================
-- 写法四：重置列为默认值（SET 列名 = DEFAULT）
-- ============================================
-- 命令结构：
-- UPDATE 表名 SET 列名 = DEFAULT WHERE 条件;
-- 
-- 大白话解释：
-- 把指定列的值，改回建表时定义的默认值（即 CREATE TABLE 时 DEFAULT 后面写的那个值）。
-- 比如 status 建表时默认是 0，你把它改成了 5，想恢复成 0，就用这招。
--
-- 适用场景：
-- ① 状态回滚（订单从“异常”状态恢复为“待处理”初始状态）。
-- ② 积分/计数清零（将积分列重置为默认的 0）。
-- ③ 测试数据恢复（把乱填的值一键刷回默认值）。
--
-- 和 INSERT 中 DEFAULT 的区别（面试/考试常考）：
-- INSERT 中的 DEFAULT：插入新行时，让该列使用默认值。
-- UPDATE 中的 DEFAULT：更新已有行时，把该列改回默认值。
UPDATE `t_order` SET `status` = DEFAULT WHERE `id` = 2;
```

> [!WARNING]
> **🚨 架构师红线**：
> - **更新前核对 WHERE、索引和影响行数**。唯一键等值更新最多匹配一行，LIMIT 1 通常冗余；LIMIT 不能修复错误索引，也不能保证只锁一行。
> - **禁止先 `SELECT` 查出数据，在 Java 里算完再 `UPDATE`**（并发下会覆盖）。必须在 SQL 里做原子运算（如 `SET count = count - 1`），或使用乐观锁（`version` 字段）。

##### 2.0.4.4 查（SELECT）—— 查询数据（最核心）

写查询时逐项核对 `SELECT` 的输出列、`WHERE` 的筛选条件、`ORDER BY` 的排序优先级和 `LIMIT` 的页码与条数。业务要求限定多个状态或分组时，也要把这项范围写进 `WHERE`。

```sql
-- ============================================
-- 写法一：基础查询（只取必要列）
-- ============================================
-- 命令结构：
-- SELECT 列名1, 列名2, ... FROM 表名 WHERE 列名 = 值;
-- 说明：从表中取出“某一列等于某个值”的那些行，只返回你指定的列。
--       如果 WHERE 条件命中了多行，会全部返回。
--
-- 为什么不能写 SELECT *（架构师红线）：
-- ① 用 * 会把表里所有列都拖出来，浪费网络带宽和内存。
-- ② 如果表里有大字段（TEXT/BLOB），会拖垮 IO。
-- ③ 查询所有列通常难以利用二级索引覆盖，是否回表取决于实际列和索引。
-- ④ 表结构一变（加列），应用代码可能报错，埋下隐患。
SELECT `id`, `user_id`, `amount` FROM `t_order` WHERE `user_id` = 1001;

-- ============================================
-- 写法二：查询 + 排序（生产务必加 LIMIT）
-- ============================================
-- 命令结构：
-- SELECT 列名1, 列名2 FROM 表名 
-- WHERE 列名 = 值 
-- ORDER BY 排序列名 DESC(降序)/ASC(升序) 
-- LIMIT 返回行数上限;
--
-- 大白话执行逻辑：
-- ① 先按 WHERE 条件过滤出所有符合条件的行。
-- ② 再按 ORDER BY 指定的列做排序（降序 DESC 表示从大到小）。
-- ③ 最后只取前 LIMIT 行返回给客户端。
--
-- 为什么要加 LIMIT（架构师红线）：
-- ① 防内存溢出：如果没有 LIMIT，查询可能返回几百万行，直接把 Java 内存打爆。
-- ② 降低数据库压力：告诉数据库“我只要前 20 行”，数据库优化器会更高效地执行。
-- ③ 即使是排序，LIMIT 也能让数据库在排序后提前截断，减少排序代价。
SELECT `id`, `amount` FROM `t_order` 
WHERE `status` = 0 
ORDER BY `id` DESC 
LIMIT 20;

-- ============================================
-- 写法三：统计查询（COUNT 优化要点）
-- ============================================
-- 命令结构：
-- SELECT COUNT(*) FROM 表名 WHERE 列名 = 值;
-- 说明：返回满足 WHERE 条件的行数（即有多少行）。
--
-- COUNT(*) 与 COUNT(列名) 的区别（面试常考）：
-- COUNT(*) ：统计所有行，包括值为 NULL 的行。
-- COUNT(列名)：只统计该列不为 NULL 的行。
-- 业务上通常用 COUNT(*)，因为主键不可能为 NULL，结果最准确。
--
-- 为什么加 WHERE 条件能加速（架构师红线）：
-- ① InnoDB 无 WHERE 的 COUNT(*) 通常扫描最小可用二级索引；无二级索引时才扫描聚簇索引。
-- ② 加上 WHERE 条件后，如果能命中二级索引，MySQL 会走体积更小的二级索引，
--    扫描行数少，速度更快。
-- ③ 如果 WHERE 条件过滤后数据量极大（如 status=1 占 80%），
--    MySQL 可能仍会走全表扫描（优化器判断回表成本太高），
--    此时可考虑创建(status)单列索引或(status, id)覆盖索引。
SELECT COUNT(*) FROM `t_order` WHERE `status` = 1;
```

> [!TIP]
> **特别提醒**：生产环境 COUNT 的终极避坑
>
> ❌ **错误做法**：在业务接口里实时 SELECT COUNT(*) 查询总行数（尤其是千万级大表）。
> 每次查询都全表扫描或二级索引全扫描，CPU 和 IO 瞬间飙高。
> ✅ **正确做法**：单独维护一张“计数汇总表”，每次增删数据时同步更新汇总表的行数。
> 或者使用 Redis 的 INCR/DECR 维护实时计数，查询时直接读 Redis，不查 MySQL。


> [!WARNING]
> **🚨 架构师红线**：
> 
> - **严禁使用 `SELECT *`**。必须手写字段名，**理由**：① 利用覆盖索引减少回表；② 避免 `TEXT/BLOB` 大字段拖垮 IO；③ 防止表结构变更导致应用报错。
> - 列表查询按需分页或 LIMIT；COUNT(*) 等单行聚合加外层 LIMIT 不能减少参与统计的行数。根据精确性要求、索引与实测成本选择实时统计或汇总。

> [!abstract] 总结（一句话记忆）
>
> - **增**：指定字段 + 批量提交。
> - **删**：写全 `WHERE` 条件，按需分批删除。
> - **改**：写全 `WHERE` 条件，增减数值时在 `SET` 里直接计算。
> - **查**：按需取列 + 按业务限制结果集 + 用执行计划核对索引。

**核对更新与删除范围**

例如只处理用户 `1001` 的待支付订单，`WHERE` 要**同时写用户和状态**。只写 `status = 0` 会把其他用户的待支付订单也纳入。**执行 `UPDATE` 或 `DELETE` 前，可用相同的 `WHERE` 先查询待处理记录**。

```sql
SELECT id, user_id, status
FROM t_order
WHERE user_id = 1001 AND status = 0;
```

如果样例里恰好只有用户 `1001` 有待支付订单，漏写用户条件时也会查到同一批记录。验证筛选条件时，可以准备一条其他用户的待支付订单，确认这条记录被排除。

如果业务要求某列为 `NULL`，用 `IS NULL` 判断，并用 `AND` 接上用户、分组等其他范围条件。

---

#### 2.0.5 数据的导入与导出（生产级方案）

> **架构师认知**：`INSERT` 一条条插是开发干的；线上快速导数（几百MB甚至GB级），必须用下面这几种“批量武器”。

##### 2.0.5.1 导出（SELECT ... INTO OUTFILE）

```sql
-- 命令结构：
-- SELECT 列名1, 列名2 INTO OUTFILE '/绝对路径/文件名.csv' 
-- FIELDS TERMINATED BY ',' ENCLOSED BY '"' 
-- LINES TERMINATED BY '\n'
-- FROM 表名 WHERE 条件;

-- 实战示例：导出订单数据为 CSV（比 mysqldump 快 10 倍以上）
SELECT `id`, `user_id`, `amount`, `create_time`
INTO OUTFILE '/tmp/order_export.csv'
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
FROM `t_order`
WHERE `create_time` >= '2024-01-01';
```

> [!WARNING]
> **🚨 架构师红线**：
> - **导出目录必须是 MySQL 进程有写权限的路径**（如 `/tmp`），且必须写**绝对路径**。
> - 文件由 MySQL 服务端创建，实际可读性取决于文件及目录权限；同时需要 FILE 权限，路径还受 secure_file_priv 限制，目标文件不能已存在。
> - 远程客户端也可发起 INTO OUTFILE，但文件写到数据库服务器文件系统，不会直接下载到客户端。

##### 2.0.5.2 导入（LOAD DATA INFILE）

```sql
-- 命令结构：
-- LOAD DATA INFILE '/绝对路径/文件名.csv' 
-- INTO TABLE 表名 
-- FIELDS TERMINATED BY ',' ENCLOSED BY '"' 
-- LINES TERMINATED BY '\n'
-- (列名1, 列名2, ...);  -- 可选：指定映射列

-- 实战示例：将 CSV 导入订单表（比 INSERT 批量插入快 20 倍以上）
LOAD DATA INFILE '/tmp/order_export.csv'
INTO TABLE `t_order`
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
(`id`, `user_id`, `amount`, `create_time`);
```

> [!WARNING]
> **🚨 架构师红线（性能调优三板斧）**：
> 在导入千万级数据前，执行以下设置可**提升 5~10 倍速度**：
> ```sql
> SET @old_autocommit = @@autocommit;
> SET autocommit = 0;                 -- 关闭自动提交，事务批量提交
> SET unique_checks = 0;              -- 临时关闭唯一索引校验（确保数据本身无重复）
> SET foreign_key_checks = 0;         -- 临时关闭外键校验（确保数据参照完整性无误）
> -- 执行 LOAD DATA INFILE ...
> COMMIT;                             -- 手动一次性提交
> SET unique_checks = 1;              -- 恢复校验
> SET foreign_key_checks = 1;         -- 恢复校验；不会自动重新验证导入期间写入的数据
> SET autocommit = @old_autocommit;   -- 恢复原会话设置
> ```

##### 2.0.5.3 mysqldump（逻辑导出/导入 - 跨版本迁移神器）

```sql
-- 命令结构（在 Linux Shell 中执行，不是 MySQL 客户端内）：
-- 导出：mysqldump -u 用户名 -p 数据库名 > /路径/备份.sql
-- 导入：mysql -u 用户名 -p 数据库名 < /路径/备份.sql

-- 生产级导出参数（防锁表 + 记录位点）：
mysqldump -u root -p --single-transaction --master-data=2 --triggers --routines --events order_db > /backup/order_db.sql

-- 导入（先建好空库，再用 < 重定向）：
mysql -u root -p order_db < /backup/order_db.sql
```

> [!WARNING]
> **🚨 架构师红线**：
> - **`--single-transaction`**：对于 InnoDB 表，使用一致性读导出，**不锁表**（生产导出必须加）。
> - **`--master-data=2`**：在备份文件中记录 Binlog 位点，用于搭建从库或 PITR 时间点恢复。
> - 大库备份按恢复时间目标选择 mysqldump、mydumper 或物理备份，没有 1GB 的硬性禁用线。OUTFILE 仅导出查询数据，不包含完整表结构、触发器及一致性恢复信息，不能等同于完整备份。

##### 2.0.5.4 工具选型总结（架构师决策表）

| 场景 | 推荐方案 | 速度 | 是否锁表 | 跨版本兼容 |
| :--- | :--- | :--- | :--- | :--- |
| **小表备份（< 100MB）** | `mysqldump` | 一般 | 加参数可不锁 | ✅ 兼容性好 |
| **大表快速导出（同库迁移）** | `SELECT INTO OUTFILE` | 极快（纯IO） | 不加锁（快照读）| ❌ 不兼容（CSV需重新映射） |
| **大表快速导入（同库恢复）** | `LOAD DATA INFILE` | 极快（比INSERT快20倍）| 加写锁（短暂） | ❌ 需清理表再导 |
| **超大库物理备份（TB级）** | `xtrabackup`（详见备份章节）| 物理拷贝 | 热备不锁 | ❌ 必须同版本 |

---

#### 2.0.6 主键与外键

##### 2.0.6.1 创建表时（CREATE TABLE）

| 约束类型 | 列级定义（写在列定义中） | 表级定义（独立于列定义） |
| :--- | :--- | :--- |
| **主键** | `id INT PRIMARY KEY` | `PRIMARY KEY (id, dept_id)` （联合主键） |
| **外键** | `dept_id INT REFERENCES dept(id)` ⚠️ **（MySQL 会忽略该语法，不生效）** | `CONSTRAINT fk_name FOREIGN KEY (dept_id) REFERENCES dept(id)` **（必须使用此方式）** |

**外键定义在子表。** `FOREIGN KEY` 指明本表的引用列，`REFERENCES` 指明被引用的父表和列。 [MySQL 8.0 外键语法](https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html)

**外键列必须走索引，缺失时 MySQL 会自动补一个。** 建表时若外键列上没有可用索引（或已有索引的第一列不是该外键列），InnoDB 会自动以该列创建索引，因此 `SHOW CREATE TABLE` 里可能出现建表语句中没写的 `KEY`；若该列已是某个联合索引的最左列，则直接复用，不会重复建。 [外键与索引的关系](https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html)

**推荐表级定义示例：**

```sql
-- ============================
-- 1. 部门表（父表 / 被引用表）
-- ============================
CREATE TABLE dept (
    -- 主键列：唯一标识一个部门，不可为空且不可重复
    id INT PRIMARY KEY,          
    -- 部门名称（普通业务字段）
    name VARCHAR(20)             
) ENGINE=InnoDB;                 
-- ⚠️ 关键注释：MySQL 必须使用 InnoDB 存储引擎，外键约束才会物理生效！
-- 若使用 MyISAM 引擎，SQL 语法能通过但外键不生效（形同虚设）。


-- ============================
-- 2. 员工表（子表 / 引用表）
-- ============================
CREATE TABLE emp (
    -- 主键列：唯一标识一名员工
    id INT PRIMARY KEY,          
    
    -- 员工姓名
    name VARCHAR(20),           
    
    -- 外键列：存储员工所属部门的 ID
    -- 普通 INT 列省略 NOT NULL 时允许存入 NULL
    dept_id INT,                 
    
    -- ========================================
    -- 外键表级约束（惯例放在列定义后，不要求必须处于末尾）
    -- ========================================
    CONSTRAINT fk_emp_dept        -- ① 约束名称（删除外键时必须使用此名称）
    FOREIGN KEY (dept_id)         -- ② 指定本表的外键列
    REFERENCES dept(id)           -- ③ 指向父表的哪一列（父表该列必须有主键或唯一约束）
    -- 可选级联规则（根据业务需求解除注释即可生效）：
    -- ON DELETE CASCADE   -- 如果部门被删除，该部门下的所有员工记录自动删除
    -- ON UPDATE CASCADE   -- 如果部门的 ID 发生变化，员工表中的 dept_id 自动跟随更新
    -- ON DELETE SET NULL  -- 如果部门被删除，该部门下员工的 dept_id 自动置为 NULL
) ENGINE=InnoDB;                 
-- ⚠️ 关键注释：子表也必须使用 InnoDB，且 dept_id 与 dept(id) 的数据类型（INT）、
-- 整数类型与符号等属性须兼容；非二进制字符串需匹配字符集和排序规则，字符串长度不必相同。
```

##### 2.0.6.2 修改表时（ALTER TABLE）

- **给已有子表加外键**：

  缺少引用列就先用 `ADD COLUMN` 定义该列，再添加外键约束。启用外键检查时，`emp.dept_id` 的非 `NULL` 值必须匹配已有的 `dept.id`。 [MySQL 8.0 外键约束](https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html)
- **用 `NULL` 表示未分配**：允许 `NULL` 时，可用它表示员工尚未分配部门。

| 操作 | 语法 |
| :--- | :--- |
| **添加主键**（字段需提前为 NOT NULL） | `ALTER TABLE emp ADD PRIMARY KEY (id);` |
| **删除主键** | `ALTER TABLE emp DROP PRIMARY KEY;` |
| **添加外键** | `ALTER TABLE emp ADD CONSTRAINT fk_name FOREIGN KEY (dept_id) REFERENCES dept(id);` |
| **删除外键** | `ALTER TABLE emp DROP FOREIGN KEY fk_name;` （注意：这里必须用约束名） |

##### 2.0.6.3 进阶语法（级联操作）

外键约束可附加 **ON DELETE** 和 **ON UPDATE** 规则，放在 `REFERENCES` 之后：

> [!NOTE]
> **引用动作决定如何处理仍被引用的父表键。** `ON DELETE RESTRICT` 会拒绝删除该父记录，`ON UPDATE RESTRICT` 会拒绝修改该键值。省略相应子句时默认使用 `NO ACTION`，在 InnoDB 中与 `RESTRICT` 的行为相同。 [MySQL 8.0 外键引用动作](https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html)

```sql
-- 示例：删除部门时，员工表的 dept_id 自动设为 NULL
FOREIGN KEY (dept_id) REFERENCES dept(id) ON DELETE SET NULL;

-- 示例：更新部门 ID 时，员工表的 dept_id 自动跟随更新
FOREIGN KEY (dept_id) REFERENCES dept(id) ON UPDATE CASCADE;
```

**引用动作怎么选：先问业务上父记录是否允许物理删除。**

| 场景 | 推荐 | 理由 |
| :--- | :--- | :--- |
| 父表是基础档案，业务规则只停用不删 | `RESTRICT` | 数据库层兜底，误删报 `1451` 拦住 |
| 父记录允许物理删除，子记录依附其生命周期、无独立价值 | `CASCADE` | 父记录删后子记录无意义，省去手动清理 |

> [!WARNING]
> **`CASCADE` 是静默连带删除**：误删父记录会一并删光所有引用它的子表行且不留痕迹。业务上若用状态列标记停用而不物理删除，外键应统一 `RESTRICT`（报错码 `1451`，见 [2.0.7](#207-mysql-80-常见错误码速查)）。

##### 2.0.6.4 ⚠️ 关键避坑点（针对 MySQL）

1. 新设计应引用 PRIMARY KEY 或 UNIQUE。MySQL 8.0 InnoDB 曾允许非唯一引用索引这一非标准扩展，较新版本已限制/弃用，不能依赖。
2. **外键列类型须兼容**：

   整数大小与符号要一致，非二进制字符串的字符集与排序规则要一致，字符串长度不必相同。
3. MySQL 常用的 InnoDB 支持外键，NDB 也支持（有其限制），MyISAM 引擎会解析语法但不生效。

---

#### 2.0.7 MySQL 8.0 常见错误码速查

| 错误码 | 含义 | 常见场景 | 定位方法 |
| --- | --- | --- | --- |
| `1045` | 登录被拒绝 | 密码错误，或账号配置的来源主机与实际连接不符 | 核对用户名、密码、目标实例和账号的 `user@host`。 |
| `1046` | 未选择数据库 | 连接后直接查询未限定库名的表 | 用 `SELECT DATABASE()` 检查当前库，再执行 `USE 库名` 或写全 `库名.表名`。 |
| `1048` | 列不允许 `NULL` | 显式向 `NOT NULL` 列写入 `NULL` | 按报错中的列名检查实际绑定值和表定义。 |
| `1049` | 数据库不存在 | 连接参数或 `USE` 中的库名有误 | 核对连接的实例和库名。 |
| `1052` | 列名有歧义 | JOIN 的两张表都有 `id`，查询只写 `id` | 写明表或别名，例如 `s.id`。 |
| `1054` | 找不到指定列 | 列名拼错，或在 `WHERE` 中使用同一查询块的 `SELECT` 别名 | 核对表结构、别名和列所在的查询块。 |
| `1055` | 分组查询中的非聚合列不符合 `ONLY_FULL_GROUP_BY` 规则 | 按客户分组，却直接取组内某笔订单的金额 | 确认结果粒度，再决定聚合、调整分组还是改写查询。 |
| `1062` | 主键或唯一键重复 | 插入已存在的唯一订单号 | 根据报错中的键名找到冲突的唯一索引或 `PRIMARY`。 |
| `1064` | SQL 语法错误 | 漏逗号、引号未闭合，或使用当前版本不支持的语法 | 从报错的 `near` 位置往前检查，并核对 MySQL 版本。 |
| `1136` | 列数与值数不匹配 | `INSERT` 列出了 3 列，但某一行只提供 2 个值 | 按报错行号逐项核对列清单与对应的 `VALUES`。 |
| `1146` | 表不存在 | 表名写错，或表建在另一个库 | 核对报错中的库名、表名及其大小写。 |
| `1175` | 安全更新模式拦截写入 | 启用 `sql_safe_updates` 时，执行没有条件和 `LIMIT` 的 `UPDATE` | 检查会话设置和执行计划，用主键等索引键精确限定目标行。 |
| `1205` | 锁等待超时 | 更新另一事务尚未释放锁的行 | 等待期间用 `sys.innodb_lock_waits` 查阻塞方及其事务。 |
| `1213` | 检测到死锁 | 两个事务以相反顺序锁定相同的两行 | 用 `SHOW ENGINE INNODB STATUS` 查看死锁记录。需要重试时，重跑被回滚的整个事务。 |
| `1264` | 数值超出列类型范围 | 向有符号 `TINYINT` 写入 `200` | 检查列类型、是否为 `UNSIGNED`、精度和会话 `sql_mode`。 |
| `1267` | 排序规则不一致 | 两列 `COLLATE` 不同，`JOIN` 或 `=` 比较字符串时触发 | 用 `SHOW CREATE TABLE` 核对两列，统一字符集与排序规则。 |
| `1292` | 值的格式或类型转换不合法 | 向 `DATE` 列写入无效日期 `2026-02-30` | 检查报错里的原始值、目标类型和隐式转换。 |
| `1364` | 列没有默认值 | `INSERT` 省略无默认值且必须赋值的列 | 对照列清单与 `SHOW CREATE TABLE`，为该列提供合法值。 |
| `1366` | 列值无法按目标类型写入 | 向 `INT` 列写入 `'abc'` | 检查报错中的列名、输入值和应用的参数类型。 |
| `1406` | 数据超过列长度 | 向 `VARCHAR(8)` 写入 9 个字符 | 核对列定义和实际输入长度。 |
| `1451` | 外键阻止删除或更新父表记录 | 尝试删除仍被订单明细引用的订单，且外键限制删除 | 按外键名找出引用的子表记录，核对级联或限制规则。 |
| `1452` | 写入子表时找不到被引用的父表记录 | 订单明细引用不存在的订单 ID | 按外键名核对引用字段和值，再查对应的父表记录。 |
| `1698` | 账号认证被拒绝 | 用密码方式连接采用 `auth_socket` 的 Ubuntu 本地 `root` | 核对认证方式。若 `root` 使用 `auth_socket`，从本地终端试用 `sudo mysql -u root`。 |
| `2002` | 无法通过本地 Unix socket 连接 MySQL | 服务未启动，或客户端使用了错误的 socket 路径 | 检查服务状态和客户端、服务端使用的 socket 路径。 |
| `2003` | 无法通过 TCP 连接指定主机和端口 | 服务未监听该端口，或网络路径不通 | 检查主机、端口、服务监听地址和网络连通性。 |
| `3819` | 违反 `CHECK` 约束 | 数量为零，违反 `CHECK (quantity > 0)` | 多条 `CHECK` 共用此码，按报错中的约束名查 `SHOW CREATE TABLE`。 |

**写入测试应记录 `@@SESSION.sql_mode`。** 因为部分缺省值和类型转换问题在非严格模式下可能只产生警告。

**错误处理分两类。** InnoDB 行锁等待超时默认回滚失败的语句，死锁则回滚被选中的整个事务。 [MySQL 8.0 服务端错误码](https://dev.mysql.com/doc/mysql-errors/8.0/en/server-error-reference.html) · [客户端错误码](https://dev.mysql.com/doc/mysql-errors/8.0/en/client-error-reference.html) · [SQL 模式](https://dev.mysql.com/doc/refman/8.0/en/sql-mode.html) · [InnoDB 错误处理](https://dev.mysql.com/doc/refman/8.0/en/innodb-error-handling.html)

---

### 2.1 常用数据类型选择原则

#### 2.1.0 MySQL 全数据类型速查总表（架构师完整版）

> [!TIP]
> **速记口诀**：`整型用 INT`，`金额上 DECIMAL`，`变长用 VARCHAR`，`时间用 DATETIME`，`字符集必 utf8mb4`，`大文件存 OSS`。

##### 2.1.0.1 数值类型（Integer / Fixed-Point / Floating-Point）

| 分类 | 类型 | 字节 | 有符号范围 | 无符号范围 | **生产实战场景** | **⚠️ 架构师致命陷阱** |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **整数** | `TINYINT` | 1 | -128 ~ 127 | 0 ~ 255 | **状态码**（订单状态 0/1/2）、性别、开关标识。 | 别拿它存年龄（够用，但语义不清）；按实际取值范围选择，5 种状态不是改用 SMALLINT 的门槛。 |
| | `SMALLINT` | 2 | -32768 ~ 32767 | 0 ~ 65535 | **省市区编码**、**评分（1~100）**、小范围枚举。 | 无符号最大 65535，别用它存用户ID（分分钟溢出）。 |
| | `MEDIUMINT` | 3 | -838万 ~ 838万 | 0 ~ 1677万 | **博客阅读量**、**点赞数**（中小型网站）。 | 8 百万行以上的表不要用它做主键，留给 `INT`。 |
| | `INT` | 4 | ±21亿 | 0 ~ 42亿 | **普通业务主键**（单表 < 21亿行）、用户ID、订单量不大的流水号。 | **能用 INT 绝不用 BIGINT**！主键变大会增加二级索引条目大小，但整个二级索引不一定直接翻倍，Buffer Pool 命中率下降。 |
| | `BIGINT` | 8 | ±922亿亿 | 0 ~ 1844亿亿 | **雪花ID主键**、**大厂订单号**、**分库分表全局ID**。 | 分布式系统必选；如果用了自增ID，分库分表后可用雪花、号段或不重叠的 ID 分配方案保证全局唯一，不必强制雪花。 |
| **定点数** | `DECIMAL(M,D)` | 变长 | 高精度十进制 | 高精度十进制 | **金额、价格、税率、汇率**（一切涉及钱的字段）。 | **🔴 绝对禁止用 `FLOAT`/`DOUBLE` 存金额！** 0.1+0.2 ≠ 0.3 是浮点数的天坑，金融系统会直接炸。 |
| **浮点数** | `FLOAT` | 4 | 约 7 位精度 | 约 7 位精度 | **科学计算、温度、经纬度粗略值**。 | 业务系统**几乎禁用**，除非你明确知道自己在做纯数学计算。 |
| | `DOUBLE` | 8 | 约 15 位精度 | 约 15 位精度 | **高精度科学计算**（如天文、物理模拟）。 | 比 FLOAT 精度高，但依然有误差。**严禁用于货币累计**。 |

##### 2.1.0.2 字符串类型（String / Text）

| 分类 | 类型 | 最大长度 | 存储特点 | **生产实战场景** | **⚠️ 架构师致命陷阱** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **定长字符串** | `CHAR(n)` | 255 字符 | 固定长度，不够补空格 | **MD5（32位）**、**身份证（18位）**、固定长度编码。 | 长度必须精确，否则浪费空间；查询时 MySQL 会自动去掉尾部空格，存密码哈希没问题。 |
| **变长字符串** | `VARCHAR(n)` | 65,535 字节（行限制） | 实际长度 + 1~2 字节前缀 | **用户名、标题、地址、邮箱**（长度波动大的文本）。 | **🔴 误区澄清**：`VARCHAR(255)` 不代表占用 255 字节，只代表最大限制，实际存多长占多长。但索引最大长度受限（MySQL 8.0 已移除 innodb_large_prefix；默认 16KB 页且 DYNAMIC 行格式时键长度上限通常为 3072 字节），超长字段必须用前缀索引。 |
| **极短文本** | `TINYTEXT` | 255 字节 | 需要长度前缀 | 极少用，可被 `VARCHAR(255)` 完全替代。 | 建议直接弃用，统一用 `VARCHAR`。 |
| **标准文本** | `TEXT` | 65,535 字节（64KB） | 单独存储，回表查询 | **商品详情、文章摘要、中等长度评论、富文本源码**。 | 不能设置默认值（8.0 之前）；普通 SELECT TEXT 不会必然创建临时表；是否拆表取决于访问频率、行格式与性能实测。 |
| **中长文本** | `MEDIUMTEXT` | 16,777,215 字节（16MB） | 单独存储 | **博客正文、JSON 大对象、日志片段**。 | 超过 16MB 就别往 MySQL 里放了，改用 OSS 存文件路径。 |
| **超长文本** | `LONGTEXT` | 4,294,967,295 字节（4GB） | 单独存储 | **超大文档、Base64 图片（极不推荐）**。 | **🔴 生产环境禁用**。会彻底拖垮 Buffer Pool 和主从延迟，请用对象存储。 |
| **枚举** | `ENUM('a','b')` | 1~2 字节 | 内部存储为整数索引 | **固定选项（如性别、星期、季节）**，存储极省。 | **🔴 绝对禁忌**：新增选项需要 ALTER TABLE；末尾追加且存储大小不变时可有原地/即时优化，是否阻塞取决于操作和版本。频繁变化的业务枚举可用数值编码或字典表。 |
| **集合** | `SET('a','b')` | 1~8 字节 | 位图存储，可多选 | **用户爱好、标签组合**（允许同时选多个值）。 | 查询语法反人类（`FIND_IN_SET` 无法走索引），**互联网项目基本弃用**，改用 JSON 或关联表。 |

##### 2.1.0.3 日期与时间类型（Date & Time）

| 类型 | 字节 | 范围 | 精度 | **生产实战场景** | **⚠️ 架构师致命陷阱** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `DATE` | 3 | 1000-01-01 ~ 9999-12-31 | 天 | **生日、合同到期日、统计日期（按天聚合）**。 | 没有时间部分，存 `DATETIME` 也可以，但 DATE 更省空间。 |
| `TIME` | 3 | -838:59:59 ~ 838:59:59 | 秒 | **时长统计（如视频播放时长）、上班打卡时间**。 | 可以表示大于 24 小时的时间间隔（如 `838:59:59`）。 |
| `YEAR` | 1 | 1901 ~ 2155 | 年 | **用户注册年份、年份维度统计**。 | 仅存 4 位数字，范围有限，**目前多数业务直接用 `DATETIME` 替代**，避免千年虫重演。 |
| `DATETIME` | 5（无小数秒，MySQL 5.6.4+；小数秒另加 0~3 字节） | 1000-01-01 00:00:00 ~ 9999-12-31 23:59:59 | 可选 0~6 位小数秒（MySQL 5.6.4+） | **业务时间（订单创建时间、支付时间）**，**跨时区业务**。 | **🏆 推荐优先使用**。存储字面量，时区无关。存 UTC 时间，应用层转时区，永远不出错。 |
| `TIMESTAMP` | 4（小数秒另加 0~3 字节） | 1970-01-01 00:00:01 UTC ~ 2038-01-19 03:14:07 UTC | 可选 0~6 位小数秒 | **自动记录修改时间**（`ON UPDATE CURRENT_TIMESTAMP`）。 | **🔴 2038 年问题（Y2K38）**！这是该类型在所述 MySQL 版本中的范围限制，不能认为换成 64 位操作系统即可消除。且受 `time_zone` 影响，迁移时区可能时间错乱。**新项目建议全用 `DATETIME`**。 |

##### 2.1.0.4 二进制类型（Binary & Blob）

| 类型 | 最大长度 | 特点 | **生产实战场景** | **⚠️ 架构师致命陷阱** |
| :--- | :--- | :--- | :--- | :--- |
| `BINARY(n)` / `VARBINARY(n)` | 255 / 65535 字节 | 定长/变长原始字节流 | **存储加密后的数据、哈希摘要、UUID（去横杠后的16字节）**。 | 不要用来存文本，那是 `VARCHAR` 的活。 |
| `TINYBLOB` | 255 字节 | 极少用 | 略（被 `VARBINARY` 替代）。 | 建议弃用。 |
| `BLOB` | 65,535 字节（64KB） | 二进制大对象 | **序列化对象、小图片缩略图、加密证书**。 | **图片/视频存 OSS，库里只存路径！** BLOB 会拖垮 Buffer Pool 命中率。 |
| `MEDIUMBLOB` | 16MB | 二进制大对象 | **中等体积附件**。 | 同 BLOB，生产慎用。 |
| `LONGBLOB` | 4GB | 超大二进制 | **绝对不推荐**。 | **🔴 生产禁用**，理由同 LONGTEXT。 |

##### 2.1.0.5 空间数据与 JSON（Spatial & Document）

| 类型 | 字节 | 说明 | **生产实战场景** | **⚠️ 架构师致命陷阱** |
| :--- | :--- | :--- | :--- | :--- |
| `GEOMETRY` / `POINT` / `LINESTRING` / `POLYGON` | 变长 | 存储地理坐标、形状 | **LBS 位置服务（附近的人）、GIS 地图围栏、轨迹存储**。 | 需要专用函数（`ST_Distance_Sphere`），索引要用 `SPATIAL`（MyISAM 支持，InnoDB 从 5.7 起支持）。查询复杂，**非专业 GIS 团队不建议乱用**，可考虑 ES 或 PostGIS。 |
| `JSON` | 变长 | 存储 JSON 文档（二进制格式，8.0 优化） | **动态扩展字段（如支付回调参数）、无 Schema 的业务数据、临时配置**。 | **不要用 JSON 替代列设计！** JSON 路径查询可按版本使用生成列、函数索引或多值索引；是否覆盖、回表和性能如何取决于具体表达式及执行计划，不能由 JSON 列数量直接判断。 |

> [!TIP]
> **三条铁律**
>
> 1. **主键铁律**：**单库单表用 `INT`，分库分表用 `BIGINT`（雪花ID）**。**绝对禁止 `UUID` 做主键**（随机插入导致 B+ 树页分裂，性能直接腰斩）。
> 2. **字符集铁律**：库/表/列统一指定 `CHARSET=utf8mb4`，**严禁使用 `utf8`**（MySQL 的 `utf8` 是阉割版，最多 3 字节，存不了 Emoji 和生僻字，这是祖传大坑）。
> 3. **时间铁律**：**新项目全部使用 `DATETIME`（存 UTC 时间）**，彻底绕开 `TIMESTAMP` 的 2038 年问题和时区混乱问题。需要自动更新时间戳就用 `ON UPDATE`，不要依赖 `TIMESTAMP` 的隐式特性。

---

#### 2.1.1 INT vs BIGINT

| 类型 | 字节数 | 有符号范围 | 适用场景 |
|------|--------|------------|----------|
| `INT` | 4 | -2,147,483,648 ~ 2,147,483,647 | 用户量、普通状态、数量 |
| `BIGINT` | 8 | -9,223,372,036,854,775,808 ~ 9,223,372,036,854,775,807 | 流水号、大额订单、雪花 ID |

**核心结论**：

- 能用 `INT` 不用 `BIGINT`：主键变大会放大二级索引空间、Buffer Pool 占用和磁盘 IO。  
- 业务增长不确定时，主键、订单号、金额累计等建议直接 `BIGINT`。

---

#### 2.1.2 VARCHAR vs CHAR

| 类型 | 存储 | 特点 | 适用 |
|------|------|------|------|
| `VARCHAR(n)` | **变长**，长度前缀 1~2 字节 | 省空间，更新可能引起页分裂 | 姓名、地址、可变长文本 |
| `CHAR(n)` | **定长**，补空格存储 | 查询效率略高，空间固定 | 两位国家代码（`CHAR(2)`）、固定长度枚举码 |

**避坑**：

- 手机号是标识符。号码长度可能变化时可用 `VARCHAR` 保存原始字符，避免转为整数时丢掉前导 `0`。
- `VARCHAR(255)` 别随便用：不代表省空间，只是最大长度，实际按使用长度存储。  
- 索引前缀长度受限制，长字段建立索引需配合前缀索引。

---

#### 2.1.3 DATETIME vs TIMESTAMP

| 类型 | 字节 | 范围 | 时区 | 特点 |
|------|------|------|------|------|
| `DATETIME` | 5（无小数秒，MySQL 5.6.4+；小数秒另加 0~3 字节） | 1000-01-01 ~ 9999-12-31 | 不受时区影响 | 存储字面时间 |
| `TIMESTAMP` | 4 | 1970-01-01 00:00:01 UTC ~ 2038-01-19 | 受 `time_zone` 影响 | 按显式声明支持自动初始化和更新，DATETIME 也支持 |

**生产建议**：

- 业务时间跨时区时，推荐 `DATETIME` 存 UTC 或 `BIGINT` 存毫秒时间戳，由应用层转换。  
- 避免依赖 `TIMESTAMP` 的自动更新，隐式行为容易在 ORM 中产生脏数据。

**随时间变化的值可按基准日期计算。** 保存原始日期，查询时用 `TIMESTAMPDIFF(YEAR, start_date, as_of_date)` 计算完整年数。结果随基准日期变化。查当前值时用 `CURDATE()` 取会话时区的今天，重跑历史统计时传入原统计日期。 [MySQL 8.0 日期时间函数](https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html)

---

#### 2.1.4 DECIMAL 精确计算

**参数含义**：`DECIMAL(M,D)` 中，`M` 是总位数，`D` 是小数位数，整数部分最多 `M - D` 位。`DECIMAL(10,2)` 最多存 8 位整数和 2 位小数，最大正值为 `99999999.99`。[MySQL 8.0 DECIMAL 精度与小数位数](https://dev.mysql.com/doc/refman/8.0/en/fixed-point-types.html)

> [!IMPORTANT]
> **精度、小数位数和业务取值是不同的限制。** `DECIMAL` 决定可表示的范围，`NOT NULL` 要求必填，`CHECK` 约束值是否符合业务规则。要求正数时，用 `CHECK (amount > 0)`。 [MySQL 8.0 CHECK 约束](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html)

**固定步长用余数检查。** `MOD(amount, step) = 0` 表示 `amount` 是正步长 `step` 的整数倍。零和负倍数也会通过，要求正数时还要加 `amount > 0`，用 `AND` 合并。 [MySQL 8.0 MOD 函数](https://dev.mysql.com/doc/refman/8.0/en/mathematical-functions.html#function_mod)

> [!WARNING]
> **MySQL 先舍入到列的小数位数，再执行 `CHECK`。** 即使是严格模式，原值也可能在舍入后满足步长约束。若业务要求原值本身符合步长，应在入库前验证。 [MySQL 8.0 写入时的舍入规则](https://dev.mysql.com/doc/refman/8.0/en/precision-math-rounding.html)

```sql
-- 创建订单表，金额字段使用 DECIMAL 类型
CREATE TABLE `order` (
  id BIGINT PRIMARY KEY,
  amount DECIMAL(10,2) NOT NULL COMMENT '金额，最多8位整数，2位小数'
);

-- 浮点数运算存在精度误差，禁止用 FLOAT/DOUBLE 存金额
SELECT 0.1 + 0.2; -- MySQL 将这些精确数值字面量按 DECIMAL 运算，结果为 0.3
-- FLOAT/DOUBLE 或科学计数法字面量才进入近似值运算，存在二进制舍入误差。
```

**存储方式**：`DECIMAL(M,D)` 使用**压缩的十进制定点表示**。整数部分和小数部分分别打包，每满 9 位占 4 字节，剩余位数按表占 1～4 字节。在列的精度与小数位数范围内，可精确存储十进制值。[MySQL DECIMAL 存储规则](https://dev.mysql.com/doc/refman/8.4/en/precision-math-decimal-characteristics.html)

---

### 2.2 建表规范：三范式 vs 反范式

> 建表分两步：**先用 ER 建模确定有哪些实体、怎么关联，再用三范式/反范式决定字段如何拆分**。顺序反了，容易在写 SQL 时才发现实体划分错误。

#### 2.2.0 ER 建模（实体—关系模型）

ER（Entity-Relationship，实体—关系）建模，就是在写 `CREATE TABLE` 之前先回答三个问题：**有哪些实体、每个实体记录什么、实体之间怎么关联**。产出是 ER 图和实体关系清单，**不涉及字段类型**（类型属于物理设计，见 2.1）。

##### 2.2.0.1 三要素

| 要素 | 含义 | 关键注意点 |
| :--- | :--- | :--- |
| **实体** | 需要独立建表的业务对象（客户、订单、商品） | 判断标准：是否需要单独描述、单独关联。一个属性一旦要记录负责人、方案等附加信息，就该升级为实体 |
| **属性** | 实体的字段 | 主键（唯一标识）、复合属性（地址 → 省/市/区）、多值属性（多个电话 → 必须拆表）、派生属性（年龄 → 由生日计算，不落库） |
| **关系** | 实体之间的关联 | 必须标全三件事：**基数**（1:1 / 1:N / M:N）、**参与度**（强制 / 可选）、**关系自身的属性**（如订单明细中的购买数量和成交单价） |

##### 2.2.0.2 关系转表的三条规则

| 关系类型 | 落地方式 | 示例 |
| :--- | :--- | :--- |
| **1:N** | 在「多」端加外键，指向「一」端 | `orders.customer_id` 引用客户主键 |
| **M:N** | 用中间表保存两端的外键。若每单同款商品只保留一行，可用这两个外键作联合主键 | `order_item(order_id, product_id)` |
| **1:1** | 在从表中使用唯一外键或共享主键 | 客户与客户扩展资料 |

##### 2.2.0.3 三个阶段不能混做

```
概念模型（ER 图）    只画实体、关系、基数，不写字段类型
      ↓
逻辑模型（表结构）   定主键、外键、唯一约束、中间表
      ↓
物理模型（DDL）      定数据类型、字符集、索引、存储引擎
```

> [!WARNING]
> **关系设计的四个检查点**
> - **基数。** 只在订单表放一个 `product_id`，一张订单就只能直接指向一种商品。要支持多种商品，可引入订单明细表。
> - **关系属性。** 购买数量取决于哪张订单购买了哪种商品，应放在明细行。
> - **主键。** 业务编号可能变更时，可用稳定的内部 ID 关联其他表，另用唯一约束保证业务编号不重复。
> - **历史快照。** 若历史订单需要展示成交时的价格，应在明细行记录成交单价，避免商品调价后历史金额跟着变化。

##### 2.2.0.4 评审 ER 的四问

- 每个实体都有唯一主键吗？
- 每条关系两端基数、强制/可选都标清了吗？
- 有没有属性其实该升级为实体？
- 有没有 M:N 关系漏建中间表？

---

#### 2.2.1 三范式（3NF）

- **1NF**：列不可再分，保证原子性。  
- **2NF**：消除非主属性对主键的**部分依赖**。  
- **3NF**：消除非主属性对主键的**传递依赖**。

**示例**：

```
用户表（用户ID，姓名）  
订单表（订单ID，用户ID，金额）  
地址表（地址ID，用户ID，省市区）
```

---

#### 2.2.2 反范式设计（空间换时间）

互联网高并发场景经常**故意冗余**，减少 JOIN：

```sql
-- 订单表冗余用户昵称，避免查询订单列表时 JOIN 用户表
CREATE TABLE `order` (
  id BIGINT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  user_nickname VARCHAR(64) DEFAULT '' COMMENT '冗余用户昵称',
  amount DECIMAL(10,2)
);
```

**权衡**

- 三范式：数据一致性高，写入简单，但多表关联查询性能差。  
- 反范式：查询快，但数据冗余，更新需维护一致性。

**怎么选择？**

**核心查询频繁且 JOIN 过多的字段**（如订单列表展示用户昵称、商品标题），适合冗余；非核心或变化频繁的字段建议保留关联。

---

#### 2.2.3 主键选择原则：自增 ID vs 雪花算法 Snowflake

| 方案 | 优点 | 缺点 | 适用 |
|------|------|------|------|
| 自增 ID | 有序、紧凑、插入性能高 | 单机局限，分布式冲突 | 单库或通过号段分配 |
| 雪花算法 | 全局唯一，趋势递增 | 长整型，依赖机器时钟 | 分布式、分库分表 |

**B+ 树视角**  
自增主键顺序插入，叶子页单向追加，页分裂最少；随机主键（如 UUID）会导致大量页分裂、空间碎片、Buffer Pool 污染。

**Java 实现雪花 ID 注意事项**：

- 时钟回拨需处理，可使用 `Leaf`、`UidGenerator` 或数据库号段方案。  
- 若分库分表，主键必须是全局唯一，单纯自增不够。

---

#### 2.2.4 联合主键（复合主键）的设计与选型

**联合主键（Composite Primary Key）** 将两列或多列绑定为一个整体作为表的主键，常见于 M:N 关联中间表（见 2.2.0.2）：

```sql
CREATE TABLE user_role (
  user_id BIGINT NOT NULL,
  role_code VARCHAR(16) NOT NULL,
  created_at DATETIME(6) NOT NULL,
  PRIMARY KEY (user_id, role_code)
);
```

##### 2.2.4.1 判重规则与空值约束

| `user_id` | `role_code` | 能否写入 | 原因 |
| :--- | :--- | :--- | :--- |
| `10` | `EDITOR` | ✅ 可以 | 组合 `(10, EDITOR)` 首次出现 |
| `10` | `ADMIN` | ✅ 可以 | 单列 `user_id` 重复但组合 `(10, ADMIN)` 全新 |
| `11` | `ADMIN` | ✅ 可以 | 单列 `role_code` 重复但组合 `(11, ADMIN)` 全新 |
| `10` | `ADMIN` | ❌ 拒绝（`1062`） | 组合 `(10, ADMIN)` 已存在，违反主键唯一性 |

> [!IMPORTANT]
> **联合主键两条铁律**：① 单列各自允许重复，但**多列组合绝对不能重复**；② 参与联合主键的**每一列都不能为 `NULL`**（区别于联合 `UNIQUE` 允许含 `NULL` 组合重复，详见 [2.0.3.10 联合唯一约束](#20310-联合唯一约束)）。

##### 2.2.4.2 选型对比：联合主键 vs 自增 `id` + 联合唯一键

| 维度 | 联合主键 `PRIMARY KEY (a, b)` | 自增 `id` 主键 + `UNIQUE (a, b)` |
| :--- | :--- | :--- |
| **典型适用表** | 纯关联关系表（如 `user_role`、`order_item`），**无其他子表用外键引用它** | 核心业务实体表（如商品 SKU、排班/班次），**会被多个子表引用** |
| **子表外键成本** | 若被引用，子表须同步冗余全部主键列，结构臃肿 | 子表只需保存单个 `parent_id` 外键，简洁稳定 |
| **存储与查询特点** | 省去无用 `id` 列；InnoDB 按联合主键聚簇存储，按左列查全部关联记录时叶子页物理相邻，局部性好 | 若表上二级索引较多，单列 `BIGINT` 主键更短，避免放大二级索引叶子节点体积 |

##### 2.2.4.3 列顺序遵循最左前缀原则

联合主键底层即聚簇联合索引，列顺序直接影响查询效率（原理见 [5.1 最左前缀匹配原则](#51-最左前缀匹配原则)）：

- 以 `PRIMARY KEY (user_id, role_code)` 为例：`WHERE user_id = 10` 与 `WHERE user_id = 10 AND role_code = 'ADMIN'` 均可直接走主键有序查找；
- 跳过左列仅查 `WHERE role_code = 'ADMIN'` 无法利用联合主键的有序性，通常需全表扫描或单独为 `role_code` 建二级索引。

> [!TIP]
> 定义联合主键时，**优先把最常单独作为查询条件（或按其聚合读取）的列放在最左侧**。

---

#### 2.2.5 多值属性拆表后的空集合歧义：用开关列区分「不限」与「全禁」

多值属性（一门课允许多个专业、多个入学年级）必须拆成白名单子表（见 [2.2.0.1](#2201-三要素)）。但拆完后，子表的 **`0` 行可表示两种相反含义**——「不限所有人」与「禁止所有人」，单看子表无法区分。

解法是在主表加 `0/1` 开关列，把「是否启用白名单」显式落库：

| 主表开关 | 白名单行数 | 业务含义 |
| :--- | :--- | :--- |
| `1` | 不查子表 | 不限全部 |
| `0` | `n > 0` | 仅限名单内 |
| `0` | `0` | 禁止所有人（暂停开放） |

判断时先看开关：`1` 直接放行，`0` 再查白名单是否存在对应行（`flag = 1 OR EXISTS (...)`）。开关与白名单的一致性（开关为 `1` 时白名单应为空）**无法用 `CHECK` 跨表保证**，需在应用层写入时校验或清空；向白名单表插入前先去重，重复行会撞联合主键的 `1062`。

**为什么不能用 `VARCHAR` 逗号拼接多值**：

| 缺陷 | 后果 |
| :--- | :--- |
| 无法建外键 | 不存在的 ID 可直接存成脏数据；父记录被删后留下幽灵 ID，`RESTRICT` 也保护不到 |
| 查询易误匹配 | `LIKE '%1%'` 会把专业 `12`、`21` 一并匹配出来 |
| 索引失效 | 换成 `FIND_IN_SET` 或 `LIKE '%,1,%'` 才查得准，但列上函数与前导通配符都用不上索引（见 [17.3](#173-索引失效的-10-种场景)） |
| 无法约束重复与格式 | 可存成 `"1, 12, 1,,"`，去重、去空格全靠 Java 层手写 |

**另一种反面做法**：依赖「子表空 = 不限」的隐式约定——需要「暂停开放」这种「空但禁止」的语义时就无处表达。

MySQL 没有原生布尔类型，`BOOLEAN` 只是 `TINYINT(1)` 别名，不加约束能塞进 `2`、`99`，因此开关列统一用 `TINYINT NOT NULL` + `CHECK (列 IN (0, 1))`（见 2.1、[2.0.3.9](#2039-用-check-校验字段格式与列间关系)）。

> [!TIP]
> **默认值本身就是一条业务规则。** 判断依据是「刚建好、尚未配置白名单时应处于哪种状态」：敏感资源默认 `0`（先禁止），公开资源默认 `1`（先放开）。

---

### 2.3 核心 SQL 与高效查询

#### 2.3.1 聚合函数（Aggregate Functions）

**核心作用**：对多行数据进行计算，返回单个汇总结果。

| 函数 | 语法示例 | 大白话作用 | **⚠️ 架构师致命陷阱** |
| :--- | :--- | :--- | :--- |
| **`COUNT()`** | `COUNT(*)` / `COUNT(列名)` | 统计**行数**。 | **`COUNT(*)` 和 `COUNT(列名)` 完全不同！** `COUNT(*)` 统计所有行（**含 NULL**）；`COUNT(列名)` 只统计该列**非 NULL** 的行数。面试常考：统计总数用 `COUNT(*)`（走二级索引最优）。 |
| **`SUM()`** | `SUM(列名)` | 计算某列的**总和**。 | 自动**忽略 NULL 值**（若全为 NULL 则返回 NULL）。务必搭配 `IFNULL(SUM(amount), 0)` 处理，防止 Java 接受到 null 导致 NPE。 |
| **`AVG()`** | `AVG(列名)` | 计算某列的**平均值**。 | 自动**忽略 NULL 值**（分母只计非 NULL 行数）。若需要把 NULL 当 0 算平均，可使用 `AVG(COALESCE(列, 0))`；空结果集仍返回 NULL。 |
| **`MAX()`** | `MAX(列名)` | 返回**最大值**。 | 对字符串列也能用（按字典序）。合适索引下可优化为少量索引访问；ORDER BY ... LIMIT 1 与 MAX/MIN 各有语义和优化方式，不能一概认定更快。 |
| **`MIN()`** | `MIN(列名)` | 返回**最小值**。 | 同上。 |
| **`GROUP_CONCAT()`** | `GROUP_CONCAT(列名)` | 将分组内的某列值**拼接成逗号分隔的字符串**。 | **默认最大长度只有 1024 字节！** 生产环境拼接长文本必须预先设置：`SET SESSION group_concat_max_len = 1000000;` |

---

#### 2.3.2 GROUP BY —— 分组聚合

##### 2.3.2.1 命令结构

```sql
-- 按指定键分组，核对每个聚合列的输入范围和空值处理。
SELECT 列名1, 聚合函数(列名2)
FROM 表名
WHERE 条件
GROUP BY 列名1;
```

##### 2.3.2.2 大白话执行逻辑

1. 先按 `WHERE` 条件过滤出符合条件的行。
2. 再按 `GROUP BY` 指定的列对数据进行分组，把相同值的行归到一组。
3. 然后对每组分别执行聚合函数（如 `COUNT`、`SUM`、`AVG`），每组返回一行结果。

##### 2.3.2.3 实战示例

```sql
-- 统计每个用户的订单总数
SELECT user_id, COUNT(*) AS order_count
FROM `t_order`
WHERE status = 1
GROUP BY user_id;
```

##### 2.3.2.4 底层机制与优化

- `GROUP BY` 没有合适索引时，MySQL 可能创建内部临时表；8.0 的 GROUP BY 不保证隐式排序，是否 filesort 需看执行计划和 ORDER BY，不能必然推断。
- 如果 `GROUP BY` 字段命中索引，且顺序与索引一致，可避免临时表。
- **优化策略**：

  建立 `(user_id, status, amount)` 联合索引，让分组和聚合走索引覆盖。

---

#### 2.3.3 HAVING —— 分组后的过滤

##### 2.3.3.1 命令结构

```sql
-- 先分组并计算聚合，再用 HAVING 筛选分组结果。
SELECT 列名1, 聚合函数(列名2)
FROM 表名
WHERE 条件
GROUP BY 列名1
HAVING 聚合函数(列名2) > 值;
```

##### 2.3.3.2 大白话执行逻辑

1. `WHERE`：在分组**前**过滤原始行，不能直接调用同一查询块的聚合函数。
2. `GROUP BY`：按指定列分组。
3. `HAVING`：在分组**后**过滤分组结果（**可以使用聚合函数**）。

> [!TIP]
> **核心区别（面试必考）**：
> 
> - 按行筛选时，可以用 `WHERE` 将列值与标量子查询返回的聚合值比较，示例见 2.3.16.2。
> - `HAVING` 在分组后执行，过滤的是**分组结果**，**可以写**聚合函数（如 `SUM(amount) > 1000`）。

##### 2.3.3.3 实战示例

```sql
-- 统计每个用户的订单总额，只保留总额大于1000的用户
SELECT user_id, SUM(amount) AS total_amount
FROM `t_order`
WHERE status = 1
GROUP BY user_id
HAVING SUM(amount) > 1000;
```

---

#### 2.3.4 完整执行顺序与实战（聚合 + 分组 + 过滤联动）

##### 2.3.4.1 SQL 逻辑执行顺序（单个 `SELECT` 查询块）

```mermaid
%%{init: {
  "theme": "base",
  "htmlLabels": true,
  "themeVariables": {
    "fontFamily": "Microsoft YaHei, PingFang SC, Arial, sans-serif",
    "fontSize": "16px",
    "lineColor": "#52446B"
  },
  "flowchart": {
    "curve": "linear",
    "diagramPadding": 12,
    "rankSpacing": 26,
    "padding": 14
  },
  "themeCSS": "display: block; margin-inline: auto; .outer-path, .node rect.basic { filter: drop-shadow(0 3px 2px #39275B30); } .nodeLabel b { font-size: 18px; }"
}}%%
flowchart TB
    accTitle: SQL 逻辑执行顺序
    accDescr: 单个 SELECT 查询块的逻辑步骤，从确定数据来源到排序和分页。
    source("<div style='width:320px;line-height:1.5'><b>FROM / JOIN / ON</b><br/>确定数据来源，按连接条件匹配</div>"):::sourceCard
    rowFilter("<div style='width:320px;line-height:1.5'><b>WHERE</b><br/>筛选参与后续计算的原始行</div>"):::rowCard
    grouping("<div style='width:320px;line-height:1.5'><b>GROUP BY / 聚合</b><br/>分组并计算 COUNT、SUM、AVG 等</div>"):::groupCard
    groupFilter("<div style='width:320px;line-height:1.5'><b>HAVING</b><br/>筛选聚合后的分组</div>"):::havingCard
    projection("<div style='width:320px;line-height:1.5'><b>窗口计算 / SELECT 表达式</b><br/>计算窗口函数并生成输出列</div>"):::projectionCard
    dedup("<div style='width:320px;line-height:1.5'><b>DISTINCT</b><br/>去掉输出列组合重复的行</div>"):::distinctCard
    ordering("<div style='width:320px;line-height:1.5'><b>ORDER BY</b><br/>按指定字段和方向排序</div>"):::orderCard
    pagination("<div style='width:320px;line-height:1.5'><b>LIMIT</b><br/>按偏移量跳过行，限制返回条数</div>"):::limitCard

    source --> rowFilter --> grouping --> groupFilter --> projection --> dedup --> ordering --> pagination

    classDef sourceCard fill:#D9B7FF,stroke:#7C32BF,color:#271140,stroke-width:2px;
    classDef rowCard fill:#FFADC9,stroke:#BC255F,color:#481029,stroke-width:2px;
    classDef groupCard fill:#FFD673,stroke:#AA5A05,color:#422704,stroke-width:2px;
    classDef havingCard fill:#FFB68A,stroke:#B34616,color:#49200E,stroke-width:2px;
    classDef projectionCard fill:#B9B9FF,stroke:#5351C3,color:#231A55,stroke-width:2px;
    classDef distinctCard fill:#8DE9CC,stroke:#147F65,color:#103D33,stroke-width:2px;
    classDef orderCard fill:#9BDFFF,stroke:#1876A8,color:#12344A,stroke-width:2px;
    classDef limitCard fill:#C0EE7D,stroke:#518322,color:#283E10,stroke-width:2px;
    linkStyle default stroke:#52446B,stroke-width:2px;
```

> [!IMPORTANT]
> **SQL 书写顺序**为 `SELECT → FROM（含 JOIN ... ON）→ WHERE → GROUP BY → HAVING → ORDER BY → LIMIT`。同一查询块里的 `WHERE` 放在所有 `JOIN ... ON` 之后、`GROUP BY` 之前。 [MySQL 8.0 SELECT 语法](https://dev.mysql.com/doc/refman/8.0/en/select.html)

##### 2.3.4.2 完整实战示例

```sql
SELECT 
    user_id,
    COUNT(*) AS order_total,
    SUM(amount) AS total_amount,
    AVG(amount) AS avg_amount,
    GROUP_CONCAT(id ORDER BY create_time DESC) AS order_ids
FROM `t_order`
WHERE status = 1                                  -- ① WHERE：分组前过滤
GROUP BY user_id                                  -- ② GROUP BY：分组
HAVING COUNT(*) > 5 AND SUM(amount) > 1000       -- ③ HAVING：分组后过滤
ORDER BY total_amount DESC                        -- ④ ORDER BY：排序
LIMIT 20;                                         -- ⑤ LIMIT：截断
```

用 `AS` 指定输出列名。MySQL 的 `ORDER BY` 可以引用这个别名，例如 `ORDER BY total_amount DESC`。 [MySQL 8.0 SELECT 列别名](https://dev.mysql.com/doc/refman/8.0/en/select.html)

##### 2.3.4.3 执行顺序拆解

1. `WHERE status = 1`：先过滤出已支付订单。
2. `GROUP BY user_id`：按用户分组。
3. 聚合函数计算：每组分别算 `COUNT`、`SUM`、`AVG`、`GROUP_CONCAT`。
4. `HAVING`：只保留下单超过5次且总金额>1000的分组。
5. `ORDER BY`：按总金额降序排列。
6. `LIMIT 20`：取前20名。

##### 2.3.4.4 🚨 架构师三大通用红线

1. **聚合函数遇到 NULL**：

   `SUM/AVG/MAX/MIN` 都跳过 NULL；`COUNT(列名)` 跳过 NULL；`COUNT(*)` 不跳过。

2. **SELECT 同时含聚合与非聚合列**：

   在 ONLY_FULL_GROUP_BY 下，非聚合列须满足分组、函数依赖或被 WHERE 限定为单值等规则；不能一概判断一定报错。

3. **索引利用**：

   `MAX/MIN` 在有索引的列上极快；`COUNT(*)` 尽量走二级索引；`GROUP BY` 字段尽量放在联合索引中。

---

#### 2.3.5 表关联（JOIN）基础语法与执行机制

##### 2.3.5.1 标准 JOIN 语法格式

```sql
-- 根据关联键拼接数据。先检查 ON 条件，再判断过滤与重复行来源。
SELECT 表A.列名, 表B.列名
FROM 表A
[INNER | LEFT | RIGHT] JOIN 表B
ON 表A.关联列 = 表B.关联列
[WHERE 过滤条件];
```

> [!TIP]
> **大白话执行逻辑**：先选一张表作为驱动表（外层循环），逐行取出，用关联列的值去被驱动表（内层循环）中匹配 `ON` 条件，匹配成功则拼接返回。

**语法上，`WHERE` 永远是在所有 JOIN 完成后写**:

```
ON
→ 决定“右表哪些数据可以参与匹配”

WHERE
→ 决定“最终哪些行留下”
```

##### 2.3.5.2 连接类型

| 连接类型 | 驱动表规则 | 返回结果集 |
|---------|-----------|-----------|
| **INNER JOIN** | 优化器**基于成本**选择驱动表（通常选过滤后行数少、连接列有索引的表） | 仅返回两表**匹配成功**的记录，不匹配的丢弃 |
| **LEFT JOIN** | 逻辑上保留左表行；物理顺序受优化器约束与连接算法影响，空值拒绝条件可能使其转为内连接 | 返回左表**全部**记录 + 右表匹配字段；右表无匹配时补 `NULL` |
| **RIGHT JOIN** | 逻辑上保留右表行，常改写为 LEFT JOIN 阅读；不能仅由语法断定最终物理驱动顺序 | 返回右表**全部**记录 + 左表匹配字段；左表无匹配时补 `NULL` |

##### 2.3.5.3 Nested-Loop Join（NLJ）执行原理

```
for each row in 驱动表:
    for each row in 被驱动表 where 驱动表.关联键 = 被驱动表.索引键:
        输出
```

被驱动表的关联键必须有索引，否则全表扫描。

##### 2.3.5.4 实战示例

```sql
-- 查询订单及用户昵称，LEFT JOIN 左表为驱动表
SELECT o.id, u.nickname
FROM `order` o
LEFT JOIN `user` u ON o.user_id = u.id
WHERE o.status = 'PAID'
ORDER BY o.id DESC;
-- 驱动表：o（左表），被驱动表：u，需在 u.id 有索引（主键索引即可）
```

多表查询先按表结构核对字段归属，再用 `表别名.列名` 指定来源。上例的 `status` 属于订单表，所以筛选写 `o.status`。两张表都有 `id`，排序指定 `o.id` 才能明确按订单 ID 排列。

##### 2.3.5.5 EXPLAIN 关键信息

- **不能只凭 rows 判断驱动表**：

  应查看计划中的访问顺序和连接算法。`Using join buffer` 可能是 Hash Join 或 BKA 等，需结合实际成本判断。
- **连接算法**：

  MySQL 8.0 对连接算法进行过重构，目前仍以 Nested-Loop Join 为主，Hash Join 在特定场景下使用，不必深入展开。

##### 2.3.5.6 🚨 架构师红线

| 维度 | 核心规则 | 违反后果 |
|------|----------|----------|
| **逻辑红线（不丢数据）** | 想保留左表未匹配行时，右表匹配条件通常放 ON；WHERE 中若是右表空值拒绝条件可退化为内连接，但 WHERE right.id IS NULL 等条件有不同语义 | 数据丢失，业务报表算错，事故级 |
| **性能红线（不崩库）** | **被驱动表（LEFT JOIN 即右表）的关联列必须有索引**；INNER JOIN 优化器选出的被驱动表同样必须有 | 全表扫描，大表并发直接打满 CPU，超时崩溃 |
| **业务红线（不误判）** | LEFT/RIGHT JOIN 返回的 `NULL` 需区分是“无匹配”还是“原字段为空”；用 `IS NULL` 过滤前想清楚语义 | 业务逻辑错乱，对账永远对不平 |

> [!NOTE]
> **额外补充一条强制规范（方便你我他）**：
> 代码中**禁止出现 `RIGHT JOIN`**，统一改写为 `LEFT JOIN`，避免优化器内部转换搞乱执行计划，也方便 Code Review 一眼看清驱动方向。

> [!TIP]
> `Using where` 是常见的过滤标记，Using join buffer 也可能是合理连接策略；应结合实际扫描行数、算法及耗时决定是否优化。

---

#### 2.3.6 IN 运算符（成员判断运算符）

`IN` 的核心逻辑很简单：**判断某一列的值，是否存在于一个指定的列表或子查询结果中**。

##### 2.3.6.1 两种标准用法

```sql
-- ① 常量列表（列值是否等于列表中的某一个）
-- 语法：WHERE 列名 IN (值A, 值B, 值C)
SELECT * FROM `t_order` WHERE `status` IN (0, 1, 2);

-- ② 子查询（列值是否等于子查询返回的某个值）
-- 语法：WHERE 列名 IN (子查询语句)
SELECT * FROM `t_user` WHERE `id` IN (SELECT `user_id` FROM `t_order` WHERE `amount` > 1000);
```

> [!TIP]
> **大白话执行逻辑**：拿左边的列值，去右边列表里挨个比对，只要匹配上任意一个，这行数据就入选。


##### 2.3.6.2 🚨 架构师三大红线（面试/生产必考）

- **🔴 陷阱一：`NOT IN` 遇到 `NULL` 会全军覆没（最致命）**
  - 如果子查询返回的结果集中**包含任何一个 `NULL`**，`NOT IN` 的整个查询结果会直接变成**空集（0条数据）**，且**不报错**。
  - **铁律**：

    如果子查询列存在为 `NULL` 的可能，**绝对禁用 `NOT IN`**，必须改用 `NOT EXISTS` 替代。
    - **示例**：

      `SELECT * FROM t1 WHERE id NOT IN (SELECT uid FROM t2);` —— 如果 `t2.uid` 有一行是 `NULL`，主查询返回空。

- **🔴 陷阱二：较长 IN 列表会增加解析和优化成本**
  - `IN (1,2,3,...,10000)` 这种写法会导致 SQL 解析树极其庞大，优化器耗时剧增，但不意味着一定无法利用索引。
  - **铁律**：

    500 个值不是 MySQL 硬限制；列表很长时结合实测考虑**临时表关联**（`JOIN tmp_table`）或分批查询。

- **🔴 陷阱三：大数据量子查询，`IN` 不如 `EXISTS` 快（8.0前明显）**
  - 当**外部主表小**、**内部子查询大**时，`IN` 会先执行子查询（物化），生成临时表再匹配，性能极差。
  - **铁律**：

    子查询数据量大的场景，优先改写为 `EXISTS` 或 `JOIN`（让驱动表主导执行计划）。MySQL 5.6 起已有部分 IN 半连接优化，8.0 又有扩展；但复杂场景下仍建议手动改写。

> [!question] 面试话术：IN 的使用边界
> `IN` 适合**小列表**或**子查询结果集小**的场景；一旦遇到 **`NOT IN` + `NULL`** 直接原地爆炸，遇到**大列表**直接拉胯。架构设计上，优先用 `JOIN` 或 `EXISTS` 替代复杂的 `IN` 子查询。👍

---

#### 2.3.7 BETWEEN 范围判断运算符

`BETWEEN` 的核心逻辑很简单：**判断某一列的值，是否在某个闭区间内（包含两端边界）**。

##### 2.3.7.1 两种标准用法

```sql
-- ① 数值范围（包含边界）
-- 语法：WHERE 列名 BETWEEN 下限值 AND 上限值
-- 等价于：WHERE 列名 >= 下限值 AND 列名 <= 上限值
SELECT * FROM `t_order` WHERE `amount` BETWEEN 100 AND 500;

-- ② 日期范围（包含边界）
-- 语法：WHERE 日期列 BETWEEN '起始日期' AND '结束日期'
-- 等价于：WHERE 日期列 >= '起始日期' AND 日期列 <= '结束日期'
SELECT * FROM `t_order` WHERE `create_time` BETWEEN '2024-01-01' AND '2024-12-31';
```

> [!TIP]
> **大白话执行逻辑**：把列的值和下限、上限做比较，只要值 ≥ 下限 且 ≤ 上限，这行数据就入选。


##### 2.3.7.2 🚨 架构师两大红线（生产必考）

- **🔴 陷阱一：日期范围用 `BETWEEN` 漏掉了结束日期（1月2日）除零点整以外的全部数据**
  - `BETWEEN '2024-01-01' AND '2024-01-02'` 等价于 `>= '2024-01-01 00:00:00' AND <= '2024-01-02 00:00:00'`。
  - 它**不包含** `2024-01-02 23:59:59` 这一秒的数据。如果你的 `create_time` 是 `DATETIME` 类型，`2024-01-02 18:30:00` 这条记录会被漏掉。
  - **铁律**：

    查日期范围，**永远不用 `BETWEEN`**，改用显式的 `>=` 和 `<`：
    ```sql
    -- ✅ 正确写法：包含 1月1日 00:00:00 到 1月2日 23:59:59 的全部数据
    WHERE `create_time` >= '2024-01-01' AND `create_time` < '2024-01-03'
    ```

- **🔴 陷阱二：`BETWEEN` 右侧两个值的顺序写反，结果为空**
  - `BETWEEN` 要求**下限在前，上限在后**。写成 `BETWEEN 500 AND 100` **不会报错**，但永远查不到数据。
  - **铁律**：写 `BETWEEN` 时，心里默念“小值 AND 大值”。


##### 2.3.7.3 索引命中情况（执行计划 `type` 级别）

| 场景 | 索引使用情况 |
| :--- | :--- |
| `WHERE amount BETWEEN 100 AND 500`，`amount` 有索引 | ✅ 走索引，`type=range` |
| `WHERE DATE(create_time) BETWEEN '2024-01-01' AND '2024-01-31'` | ❌ 索引失效（对列用了函数） |

> [!tip]
> **查日期不用 `BETWEEN`，用 `>=` 和 `<` 保平安；查数字可以用，但确保小值在前。**

---

#### 2.3.8 LIKE 运算符

`LIKE` 用于**模糊匹配字符串**，支持 `%`（任意多个字符）和 `_`（单个字符）两个通配符。

```sql
-- 语法：WHERE 列名 LIKE '模式'
-- % 代表任意长度（含0个）的字符串，_ 代表任意单个字符

-- 示例：查询姓"张"的用户
SELECT * FROM `t_user` WHERE `name` LIKE '张%';   -- 匹配"张三"、"张三丰"
SELECT * FROM `t_user` WHERE `name` LIKE '张_';   -- 只匹配"张三"（两个字），不匹配"张三丰"
```

**🚨 唯一且致命红线**：

- `%` 放在开头（如 `LIKE '%张三'`）→ 通常不能用该条件做 B+ 树前缀范围定位；仍可能索引全扫描、使用覆盖索引或利用其他条件的索引。
- **铁律**：

  业务上如果必须查后缀（以某字结尾），请用 ES（Elasticsearch）或反转字段存储（如把 `name` 反转存为 `rev_name`，再查 `rev_name LIKE '三张%'`）。

> [!question] 面试话术：LIKE 与索引
> `LIKE` 只有通配符**不在开头**时才能走索引（如 `name LIKE '张%'`），`%` 打头通常不能用于前缀定位，但最终访问路径仍需由 EXPLAIN 确认。👍

---

#### 2.3.9 REGEXP 运算符

`REGEXP` 用于**基于正则表达式进行复杂的模式匹配**，是 `LIKE` 的超级加强版（支持 `.`、`*`、`[]`、`|` 等多种正则元字符）。

##### 2.3.9.1 REGEXP 正则元字符速查表

| 元字符 | 含义 | 示例 | 匹配结果 |
| :--- | :--- | :--- | :--- |
| `.` | 匹配**任意单个字符**（除换行符外） | `'a.b'` | 匹配 `"aab"`、`"a1b"`、`"a+b"`，不匹配 `"ab"` |
| `*` | 匹配前一个字符 **0 次或多次**（贪婪） | `'^ba*$'` | 匹配 `"b"`、`"ba"`、`"baa"`、`"baaa..."` |
| `+` | 匹配前一个字符 **1 次或多次** | `'^ba+$'` | 匹配 `"ba"`、`"baa"`，不匹配 `"b"` |
| `?` | 匹配前一个字符 **0 次或 1 次** | `'^ba?$'` | 匹配 `"b"`、`"ba"`，不匹配 `"baa"` |
| `[]` | 匹配**括号内任意一个字符**（字符集合） | `'[abc]'` | 匹配 `"a"`、`"b"`、`"c"`，不匹配 `"d"` |
| `[^]` | 匹配**不在括号内的任意一个字符**（取反） | `'[^0-9]'` | 匹配任意非数字字符 |
| `[0-9]` | 匹配 **0~9 的任意一个数字**（范围简写） | `'[0-9]'` | 匹配 `"5"`，不匹配 `"A"` |
| `[a-z]` | 匹配 **a~z 的任意一个小写字母** | `'[a-z]'` | 匹配 `"m"`，不匹配 `"Z"` |
| `\|` | **或**（分支选择） | `'abc\|def'` | 匹配 `"abc"` 或 `"def"` |
| `^` | **锚定开头**（在 `[]` 外表示开头） | `'^[0-9]'` | 匹配以数字开头的字符串 |
| `$` | **锚定结尾** | `'[0-9]$'` | 匹配以数字结尾的字符串 |
| `{n}` | 前一个字符**恰好出现 n 次** | `'[0-9]{4}'` | 匹配任意 4 位连续数字 |
| `{n,m}` | 前一个字符**出现 n 到 m 次** | `'[0-9]{2,5}'` | 匹配 2~5 位连续数字 |
| `()` | **分组**，将多个字符视为一个整体 | `'(abc)+'` | 匹配 `"abc"`、`"abcabc"` |
| `\` | **转义**特殊字符（需双写，因为 MySQL 字符串本身也转义） | `'\.'` | 匹配字面量点号 `.`（需要写 `'\\.'`） |

##### 2.3.9.2 一句话总结 + 核心用法

```sql
-- 语法：WHERE 列名 REGEXP '正则模式'
-- 匹配成功即返回该行，不需要像 LIKE 那样用 % 补全

-- 示例1：查询手机号以 138 或 139 开头的用户
SELECT * FROM `t_user` WHERE `mobile` REGEXP '^13[89][0-9]{8}$';

-- 示例2：查询邮箱是 QQ 邮箱或 163 邮箱的用户
SELECT * FROM `t_user` WHERE `email` REGEXP '@(qq|163)\\.com$';

-- 示例3：查询名字包含数字的用户（比如 "张三123"）
SELECT * FROM `t_user` WHERE `name` REGEXP '[0-9]';
```

##### 2.3.9.3 🚨 架构师三大红线（生产必考）

- **🔴 陷阱一：性能极差，线上禁止高频使用**
  - `REGEXP` 无法利用索引，命中即**全表扫描**。
  - **铁律**：

    只允许在**离线统计、临时排查、数据清洗**场景使用；**核心业务接口严禁使用 `REGEXP`**。

- **🔴 陷阱二：默认不区分大小写**
  - `REGEXP` 在 MySQL 中默认是**大小写不敏感**的（受 `collation` 影响）。
  - MySQL 8.0 可用 REGEXP_LIKE 的 match_type 指定大小写，不应依赖 BINARY 字符串与 ICU 正则的兼容性：
    ```sql
    SELECT * FROM `t_user` WHERE REGEXP_LIKE(`name`, '^Tom', 'c');  -- 只匹配 "Tom"，不匹配 "tom"
    ```

- **🔴 陷阱三：非法正则会报错**
  - `REGEXP '['`（括号未闭合）会报正则解析错误，不是正常的无匹配结果。
  - **铁律**：写复杂正则前，先在测试环境用小数据集验证，或用在线正则工具校验。

##### 2.3.9.4 `REGEXP` vs `LIKE` 选型总结

| 场景 | 推荐方案 | 原因 |
| :--- | :--- | :--- |
| 简单前缀匹配（`张%`） | `LIKE` | 能走索引，速度快 |
| 简单后缀匹配（`%张`） | 禁止直接用，走 ES 或反转字段 | `LIKE` 和 `REGEXP` 都无法走索引 |
| 复杂模式（手机号、邮箱、IP 格式校验） | `REGEXP` | `LIKE` 的 `%` 和 `_` 无法实现 |
| 核心业务接口中做格式校验 | **应用层做（Java/JS 正则）**，不查库 | 把压力从数据库前置到应用层，避免全表扫描 |

> [!question] 面试话术：REGEXP 的取舍
> `REGEXP` 是功能强大的正则匹配工具，但线上环境慎用，因为**无法走索引会导致全表扫描**。仅在离线统计或临时排查时使用，核心业务的格式校验应交给应用层。👍

---

#### 2.3.10 DISTINCT —— 去重查询

##### 2.3.10.1 作用

去除查询结果中**所有选定列组合完全重复**的行，只保留一份。

##### 2.3.10.2 语法

```sql
-- 先用 WHERE 缩小行集，再检查所需列和边界数据。
SELECT DISTINCT 列名1, 列名2, ...
FROM 表名
WHERE 条件;
```

##### 2.3.10.3 简单示例

```sql
-- 查询订单表中有哪些不同的用户ID（去掉重复的user_id）
SELECT DISTINCT user_id FROM t_order;
```

如果 `t_order` 中有 5 条记录但只有 3 个不同的 `user_id`，结果返回 3 行。

---

#### 2.3.11 UNION / UNION ALL

##### 2.3.11.1 作用

将两个或多个 `SELECT` 查询的结果**纵向拼接**成一个结果集。

##### 2.3.11.2 语法

```sql
-- 拼接两组查询结果，列数和对应类型应兼容，注意是否需要去重。
SELECT 列名1, 列名2 FROM 表1
UNION [ALL]
SELECT 列名1, 列名2 FROM 表2;
```

- **`UNION`**：

  默认会**去除重复行**（相当于合并后执行了 `DISTINCT`），代价较高。
- **`UNION ALL`**：

  **保留所有行**（包括重复），不排序不去重，性能远高于 `UNION`。

##### 2.3.11.3 简单示例

```sql
-- 查询所有用户的ID，包括来自订单表的和来自会员表的（重复保留）
SELECT user_id FROM t_order
UNION ALL
SELECT user_id FROM t_member;
```

如果两个表中都有 `user_id=1`，`UNION ALL` 会返回两条，而 `UNION` 只返回一条。

##### 2.3.11.4 🚨 架构师两大红线

| 关键字 | 致命陷阱 |
| :--- | :--- |
| **`DISTINCT`** | **🔴 对大字段（TEXT/BLOB）使用 `DISTINCT` 会生成巨大临时表，直接撑爆内存。** 只允许对离散小字段（如状态、ID）去重。替代方案：用 `GROUP BY` 实现相同效果（执行计划类似，但语义更清晰）。 |
| **`UNION`** | **🔴 `UNION` 会触发排序去重，代价远高于 `UNION ALL`。** 除非业务**必须**合并后去重，否则一律用 `UNION ALL`（保留全部行，不排序）。两者结果集一致时才用 `UNION`，否则直接用 `UNION ALL` 保性能。 |
| **`UNION ALL`** | ✅ **推荐写法**：不排序、不去重，直接拼接结果集，性能是 `UNION` 的数倍。 |

> [!TIP]
> `DISTINCT` 去重依赖全字段比较，字段越多越慢；`UNION` 默认自带 `DISTINCT` 全局去重，开销极大。
>
> **铁律**：能写 `UNION ALL` 绝不写 `UNION`；能用 `GROUP BY` 替代 `DISTINCT` 时优先考虑索引覆盖，避免临时表。👍

---

#### 2.3.12 INTERSECT —— 交集查询

##### 2.3.12.1 作用

返回**两个查询结果中共同存在的行**（即 A 有且 B 有的部分）。

##### 2.3.12.2 语法（MySQL 8.0.31+）

```sql
-- 读取样例数据用于对照，留意投影列与实际返回的值。
SELECT 列名1, 列名2 FROM 表1
INTERSECT [ALL]
SELECT 列名1, 列名2 FROM 表2;
```

- **`INTERSECT`**：**默认去重**，返回两结果集的共同行（每行只保留一份）。
- **`INTERSECT ALL`**：

  **不去重**，返回共同行出现的**最小次数**（MySQL 8.0 支持）。

##### 2.3.12.3 简单示例

```sql
-- 查询既是VIP用户又有过下单记录的用户ID
SELECT user_id FROM t_vip
INTERSECT
SELECT user_id FROM t_order;
```
如果 `t_vip` 中有 `(1,2,3)`，`t_order` 中有 `(2,3,4)`，结果返回 `(2,3)`。

##### 2.3.12.4 MySQL 5.7 及之前版本的替代写法

```sql
-- 方式一：IN 子查询
SELECT DISTINCT user_id FROM t_vip
WHERE user_id IN (SELECT user_id FROM t_order);

-- 方式二：EXISTS（大表性能更好）
SELECT DISTINCT user_id FROM t_vip v
WHERE EXISTS (SELECT 1 FROM t_order o WHERE o.user_id = v.user_id);

-- 方式三：INNER JOIN（推荐）
SELECT DISTINCT v.user_id
FROM t_vip v
INNER JOIN t_order o ON v.user_id = o.user_id;
```

> [!TIP]
> `INNER JOIN` 方式最灵活，可同时带出两表其他字段，也是 8.0 之前最常用的交集实现方式。

##### 2.3.12.5 🚨 架构师红线

| 陷阱 | 说明 |
| :--- | :--- |
| **版本兼容性** | `INTERSECT` 是 **MySQL 8.0.31+** 才引入的语法。生产环境若存在 MySQL 5.7 实例，直接写 `INTERSECT` 会报语法错误。 |
| **替代写法性能** | `IN` 子查询在子查询结果集大时性能差；`EXISTS` 适合外表小、内表大的场景；`INNER JOIN` 是最通用且索引利用率最高的方案。 |

---

#### 2.3.13 EXCEPT —— 差集查询

##### 2.3.13.1 作用

返回**第一个查询结果中存在，但第二个查询结果中不存在的行**（即 A 有而 B 没有的部分）。

##### 2.3.13.2 语法（MySQL 8.0.31+）

```sql
-- 读取样例数据用于对照，留意投影列与实际返回的值。
SELECT 列名1, 列名2 FROM 表1
EXCEPT [ALL]
SELECT 列名1, 列名2 FROM 表2;
```

- **`EXCEPT`**：**默认去重**，返回仅属于第一个结果集的行（每行只保留一份）。
- **`EXCEPT ALL`**：

  **不去重**，返回第一个结果集中去除与第二个结果集共同行后的所有行，并保留重复次数（MySQL 8.0 支持）。

##### 2.3.13.3 简单示例

```sql
-- 查询是VIP用户但从未下过单的用户ID
SELECT user_id FROM t_vip
EXCEPT
SELECT user_id FROM t_order;
```
如果 `t_vip` 中有 `(1,2,3,3)`，`t_order` 中有 `(2,3,4)`，`EXCEPT` 返回 `(1)`，`EXCEPT ALL` 返回 `(1,3)`（假设保留第一个集合中减去共同行的剩余）。

##### 2.3.13.4 MySQL 5.7 及之前版本的替代写法

```sql
-- 方式一：NOT IN 子查询（注意 NULL 问题）
SELECT DISTINCT user_id FROM t_vip
WHERE user_id NOT IN (SELECT user_id FROM t_order WHERE user_id IS NOT NULL);

-- 方式二：NOT EXISTS（推荐，无 NULL 陷阱）
SELECT DISTINCT v.user_id FROM t_vip v
WHERE NOT EXISTS (SELECT 1 FROM t_order o WHERE o.user_id = v.user_id);

-- 方式三：LEFT JOIN + IS NULL（最通用）
SELECT DISTINCT v.user_id
FROM t_vip v
LEFT JOIN t_order o ON v.user_id = o.user_id
WHERE o.user_id IS NULL;
```

> [!TIP]
> `NOT EXISTS` 和 `LEFT JOIN ... IS NULL` 是差集的标准替代写法，前者在 MySQL 5.6+ 优化器下通常性能极佳；`NOT IN` 需确保子查询无 NULL，否则结果可能为空。

##### 2.3.13.5 🚨 架构师红线

| 陷阱 | 说明 |
| :--- | :--- |
| **版本兼容性** | `EXCEPT` 同样是 **MySQL 8.0.31+** 才支持。若存在 5.7 或更早实例，必须使用替代写法。 |
| **NULL 陷阱** | 使用 `NOT IN` 时，若子查询结果包含 `NULL`，整个比较会返回空集（因为 `NULL` 不可比）。**必须**加 `IS NOT NULL` 过滤或改用 `NOT EXISTS` / `LEFT JOIN`。 |
| **性能考量** | `LEFT JOIN ... IS NULL` 在小表场景下优秀，但若关联列无索引可能退化为全表扫描；`NOT EXISTS` 通常能利用索引进行半连接优化，是最稳妥的选择。 |

---

#### 2.3.14 CASE —— 条件分支表达式

##### 2.3.14.1 命令结构（两种写法）

要把分类结果作为一列输出，在 `SELECT` 的列清单中写完整的 `CASE ... END AS 别名`，再写 `FROM`。分支中的每个条件都由 `WHEN` 引出，`THEN` 后写对应结果。列别名的使用范围见 2.3.17.7。 [MySQL 8.0 CASE 表达式](https://dev.mysql.com/doc/refman/8.0/en/flow-control-functions.html)

**写法一：简单 CASE（等值匹配）**

```sql
-- 逐行判断条件并返回相应值，按分支顺序检查边界值。
SELECT 
    column,
    CASE column_name
        WHEN value1 THEN result1
        WHEN value2 THEN result2
        ELSE default_result
    END AS alias
FROM table;
```

**写法二：搜索 CASE（条件判断，最常用）**

```sql
-- 逐行判断条件并返回相应值，按分支顺序检查边界值。
SELECT 
    column,
    CASE 
        WHEN condition1 THEN result1
        WHEN condition2 THEN result2
        ELSE default_result
    END AS alias
FROM table;
```

##### 2.3.14.2 大白话执行逻辑

1. 逐行读取数据。
2. 从上到下依次判断 `WHEN` 条件。
3. **命中第一个满足的条件**后，立即返回对应的 `THEN` 结果，**后面所有条件不再执行**。
4. 若所有 `WHEN` 都不满足，返回 `ELSE` 指定的值；若无 `ELSE`，返回 `NULL`。

用 `>=` 下限分档时，把阈值按从高到低排列。可空列需要单独分类时，先写 `WHEN 列名 IS NULL THEN ...`。`NULL` 和数值做大小比较时结果为 `UNKNOWN`，它会跳过数值分支。 [MySQL 8.0 CASE 表达式](https://dev.mysql.com/doc/refman/8.0/en/flow-control-functions.html) · [MySQL 8.0 NULL 判断](https://dev.mysql.com/doc/refman/8.0/en/working-with-null.html)

> [!TIP]
> **核心区别（面试必考）**：
> 
> - `CASE` 是**表达式**，不是语句，最终只能返回**一个标量值**（不能返回多列或多行）。
> - `IF()` 只能处理**二选一**（类似三元运算符 `a ? b : c`），而 `CASE` 擅长**多分支**逻辑，且是标准 SQL 语法，移植性更好。
> - `CASE` 可以用在 `SELECT`、`WHERE`、`ORDER BY`、`GROUP BY`、`HAVING`、`UPDATE` 等任何允许写表达式的地方。

##### 2.3.14.3 实战示例

```sql
-- 将订单金额分级，统计每级订单数量
SELECT 
    CASE 
        WHEN amount >= 10000 THEN '大额订单'
        WHEN amount >= 5000 THEN '中等订单'
        WHEN amount >= 1000 THEN '小额订单'
        ELSE '微型订单'
    END AS order_level,
    COUNT(*) AS order_count
FROM `t_order`
WHERE status = 1
GROUP BY order_level;
```

金额带小数时，`BETWEEN 1000 AND 4999` 会漏掉 `4999.50`。上例中，5000 及以上的金额已命中前面的分支，`amount >= 1000` 这一档实际覆盖 `amount >= 1000 AND amount < 5000`。

**补充：在 UPDATE 中批量修改状态（不用多次查询）**

```sql
-- 先确认 WHERE 命中范围，再根据影响行数判断更新是否符合预期。
UPDATE `t_order`
SET amount = CASE
    WHEN amount >= 10000 THEN amount * 0.95
    WHEN amount >= 5000 THEN amount * 0.98
    ELSE amount
END
WHERE create_time > '2026-01-01';
```

---

#### 2.3.15 ROLLBACK

误操作，在真实数据库里是非常危险的。
如果修改操作处于**事务**中，可以使用：

```sql
-- 在当前数据库连接运行，核对选中的库、语句执行范围和返回结果。
ROLLBACK;
```

**撤销**事务中尚未提交的修改。

而：

```sql
-- 在当前数据库连接运行，核对选中的库、语句执行范围和返回结果。
COMMIT;
```

**表示**：确认提交修改，让事务中的修改正式生效。

可以先记成：

```text
BEGIN / START TRANSACTION
        ↓
      修改数据
        ↓
   ┌────┴────┐
   ↓         ↓
ROLLBACK   COMMIT
撤销修改    确认修改
```

---

#### 2.3.16 子查询速查表

- **本质**：嵌套在 SQL 内部的查询；实际执行次序可被优化器改写，不一定先执行内层

##### 2.3.16.1 语法

| 位置 | 语法结构（通用模板 + 示例） | 关键要求 / 注意事项 |
| :--- | :--- | :--- |
| **WHERE**（行过滤） | `WHERE 列名 > (子查询)` <br> `WHERE 列名 IN (子查询)` <br> `WHERE EXISTS (子查询)` | 分别用于比较单个值、判断集合成员和判断是否有结果。 |
| **FROM**（派生表）(把子查询当成**一张临时表**) | **模板**：`FROM (子查询) AS 别名` <br> **示例**：`SELECT * FROM (SELECT column FROM table2) AS alias;` | **必须加别名**（`AS alias` 不可省略），否则数据库报错。 |
| **SELECT**（标量子查询） | **模板**：`SELECT 列名, (子查询) AS 别名` <br> **示例**：`SELECT id, (SELECT column FROM table2 WHERE table2.id = table1.id) AS alias FROM table1;` | **标量子查询最多返回 1 行 1 列**，0 行时值为 NULL，通常需关联外层表。 |
| **HAVING**（分组后过滤） | **模板**：`HAVING 聚合函数(列名) 比较运算符 (子查询)` <br> **示例**：`SELECT group_col, agg_func(col) FROM table1 GROUP BY group_col HAVING agg_func(col) > (SELECT agg_func(col) FROM table1);` | 子查询结果可作为分组后比较的阈值。 |

> [!tip]
> 外层能使用的列，**必须**是子查询“提供出来”的列

##### 2.3.16.2 返回什么（按数据）

- **标量**（1值） → 搭配 `=`、`>`。
- **列**（1列多行） → 搭配 `IN`、`ANY`、`ALL`。
- **表**（多列多行） → 放在 `FROM` 后。

- **标量子查询的典型用法**：

  查询金额高于全表平均值的订单时，内层查询用 `AVG(amount)` 算出一个值，外层 `WHERE` 用这个值逐行比较。
- **常见错误**：

  直接写 `WHERE amount > AVG(amount)` 会在当前查询块的 `WHERE` 中调用聚合函数，MySQL 会拒绝这条语句。 [MySQL 8.0 SELECT 语法](https://dev.mysql.com/doc/refman/8.0/en/select.html) · [MySQL 8.0 标量子查询](https://dev.mysql.com/doc/refman/8.0/en/scalar-subqueries.html)

```sql
SELECT id, amount
FROM t_order
WHERE amount > (SELECT AVG(amount) FROM t_order);
```

##### 2.3.16.3 核心性能区分

- **非相关子查询**：不引用外层列，优化器可能缓存、物化或改写，不能仅据此断定性能快。
- **相关子查询**：引用外层列，可能逐行执行，也可能转为半连接等；需看实际计划。

##### 2.3.16.4 致命陷阱

- `NOT IN` + 子查询结果包含 **NULL** = 整个结果集为空！**建议用 `NOT EXISTS` 替代**。

##### 2.3.16.5 子查询 vs JOIN

- **用子查询**：做聚合计算对比（如查高于部门平均工资）。
- **用 JOIN**：需同时查两张表的字段（优化器对 JOIN 优化更好）。
- **复杂嵌套**：

  超过 3 层建议拆成 **CTE**（`WITH ... AS`），可读性最佳。

---

#### 2.3.17 杂项

##### 2.3.17.1 NULL 与 空字符串

检查 `NULL` 用 `IS NULL` 或 `IS NOT NULL`。空字符串是具体的值，可用 `= ''` 匹配。 [MySQL 8.0 的 NULL 判断](https://dev.mysql.com/doc/refman/8.0/en/working-with-null.html)

##### 2.3.17.2 if

- **语法：**

`IF(条件, 条件成立时的结果, 条件不成立时的结果)`

在 `IF()` 中，只有条件为 `TRUE` 才算“成立”；`FALSE` 和 `UNKNOWN` 都会走“不成立”的分支。

- **IF() 和 CASE 怎么选？**

```
一个条件：
IF()

多个条件：
CASE WHEN
```

##### 2.3.17.3 IFNULL

- **语法：**

`IFNULL(值, NULL时使用的值)`

##### 2.3.17.4 COALESCE()

从左到右找，第一个不是 `NULL` 的值。查询时**临时**把 `NULL` 显示成不同的默认值，并**没有修改数据**

- **语法：**

`COALESCE(值1, 值2, 值3, ...)`

- **和 `IFNULL()` 对比**：

```
IFNULL()
→ 两个值之间二选一

COALESCE()
→ 从多个值中找到第一个非 NULL
```

##### 2.3.17.5 三值逻辑

SQL 的条件判断实际上有三个结果：

```
TRUE
FALSE
UNKNOWN
```

##### 2.3.17.6 EXISTS

- **语法：**

```
EXISTS → 判断“有没有”
1 → 有
0 → 没有
```

- **示例：**

```sql
-- 对当前外层行检查子查询是否有结果，重点核对关联条件。
select exists (
select *
from student
where name = '张三'
) as 是否存在;
```

`EXISTS` **只关心有没有符合条件的行，不关心这一行具体是什么数据**。

所以这些写法在 EXISTS 中都可以：

```sql
-- 读取样例数据用于对照，留意投影列与实际返回的值。
SELECT 1

SELECT *

SELECT name
```

> [!tip]
> 实际开发中经常写：`SELECT 1`
> 因为表达得很清楚：我只是在判断“存在不存在”。

`EXISTS` 不关心子查询投影出哪些列，`SELECT *`、`SELECT name` 与 `SELECT 1` 在其中通常得到相同的执行计划，投影列不会真正被读取使用。

> [!important] 存在性判断为什么不写 `COUNT(*) > 0`（面试常问）
>
> - `COUNT(*)` 必须把符合条件的行**全部数完**才能给出总数，哪怕只关心“有没有”也无法提前结束。
> - `EXISTS` 有**短路特性**：找到第 1 条匹配记录就立即返回 `1`（`true`），后面的行不再扫描。
> - 因此“记录是否存在”的判断用 `EXISTS`；写成 `COUNT(*)` 再比较大小，等于先多做一次无用的计数。

- **MyBatis 接收布尔结果**：`SELECT EXISTS(...)` 返回 `0` / `1`，Mapper 写 `resultType="boolean"` 时由 `BooleanTypeHandler` 自动转换（`0` → `false`，非 `0` → `true`）。见 [MyBatis 基础篇 40.1 TypeHandler 基础](../../../../编程语言/JAVA/MyBatis/知识笔记/MyBatis基础篇/MyBatis基础篇.md#401-typehandler-基础)。

- **`IN` 与 `EXISTS` 区别**：

```
IN      → 拿一个值去匹配一组值
EXISTS  → 判断有没有符合条件的行
```

##### 2.3.17.7 别名

```
SELECT xxx AS xxx → 给列/表达式起别名

FROM xxx AS xxx   → 给表/子查询起别名
```

同一个 `SELECT` 列表中的其他表达式不能直接引用刚定义的输出别名。需要复用时，可先用派生表或 CTE 计算并输出该列，再在外层查询引用。 [MySQL 8.0.46 列别名作用域](https://dev.mysql.com/doc/dev/mysql-server/8.0.46/item_8cc.html)

> [!tip]
> **内层可以引用外层；外层不能引用内层**(内层可以看到外层的表别名)

##### 2.3.17.8 不等于：`<>` 与 `!=`

两种写法等价，`<>` 是 SQL 标准写法，`!=` 是 MySQL 兼容写法，选择上建议统一用 `<>`。`<>` 相当于 Java 里的 `!=`。

```sql
SELECT * FROM student WHERE status <> 1;
SELECT * FROM student WHERE status != 1;   -- 结果相同
```

> [!warning] 注意与 `NULL` 的比较：
>
> - `status <> 1` 遇到 `status IS NULL` 的行时结果是 `UNKNOWN`，该行不会出现在结果里
> - 判断"不为某值"又想保留 `NULL` 行时，需要写成 `status <> 1 OR status IS NULL`。 [MySQL 8.0 比较函数与运算符](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html)

当两个状态列均为 `NOT NULL` 时，`CHECK (old_status <> new_status)` 可防止写入新旧状态相同的变更记录。它只能保证两个值不同，允许哪些转换仍需另行定义。

---

### 2.4 SQL 避坑指南与高频问题

**避坑指南**：

1. 不用 `SELECT *`，只取需要的列，利用覆盖索引。  
2. `VARCHAR` 长度不是越大越好，索引长度受存储引擎、行格式、页大小等限制，MySQL 没有名为 max_index_key_length 的通用系统变量。
3. 金额计算用 `DECIMAL`，禁止浮点。  
4. 分布式环境不要依赖自增主键，分库分表优先雪花或号段。  
5. JOIN 前先过滤，尽量用小结果集做驱动表。

**高频问题**：

**Q1：为什么建议自增 ID 而不是 UUID 作为主键？**  
自增 ID 有序，B+ 树叶子页顺序写入，**页分裂少，索引紧凑，Buffer Pool 效率高**；UUID 随机导致**大量页分裂、空间碎片和缓存命中率下降**。

**Q2：GROUP BY 产生临时表怎么排查？**  
`EXPLAIN` 中 `Extra` 出现 `Using temporary`；优化方向：为 `GROUP BY` + `ORDER BY` 字段建立联合索引，或改写为物化视图/汇总表。

**Q3：LEFT JOIN 时右表过滤条件写在哪？**  
如果过滤右表且希望不丢失左表行，条件写在 `ON` 后；如果过滤结果集，写在 `WHERE` 后。写错会导致语义变化。

---

### 2.5 MySQL 8.0 新特性（SQL 相关）

#### 2.5.1 窗口函数

**常用窗口函数**：`ROW_NUMBER()`、`RANK()`、`DENSE_RANK()`、`SUM() OVER()`、`LAG` 以下是对六个常用窗口函数的对比表格：

| 函数 | 用途 | 语法示例 | 说明 / 注意事项 |
|------|------|----------|----------------|
| `ROW_NUMBER()` | 为分区内的每一行分配一个**唯一**的连续整数序号（从1开始） | `ROW_NUMBER() OVER (PARTITION BY dept ORDER BY salary DESC)` | 即使排序键值相同，序号也按行顺序唯一（随机或按物理顺序），不会并列。 |
| `RANK()` | 排序时，相同值获得**相同排名**，但后续排名会**跳过**（如：1,1,3） | `RANK() OVER (PARTITION BY dept ORDER BY salary DESC)` | 适合需要“竞赛排名”的场景，并列后留空位。 |
| `DENSE_RANK()` | 排序时，相同值获得**相同排名**，但后续排名**不跳过**（如：1,1,2） | `DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC)` | 适合需要紧凑排名的场景，并列后不空位。 |
| `SUM() OVER()` | 计算分区内的**累计和**（或移动和），可指定窗口范围 | `SUM(salary) OVER (PARTITION BY dept ORDER BY hire_date ROWS UNBOUNDED PRECEDING)` | 默认从分区第一行到当前行（若带ORDER BY）；可自定义窗口帧（ROWS/RANGE）。 |
| `AVG() OVER()` | 计算分区内的**移动平均**（或分组平均），可指定窗口范围 | `AVG(salary) OVER (PARTITION BY dept ORDER BY hire_date ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)` | 默认同SUM一样是累计平均（从第一行到当前行）；常用于**滑动平均**（如近3日平均）。不加ORDER BY则算**全组总平均**，每行相同。 |
| `LAG()` | 访问当前行**之前**第N行的值（默认偏移1） | `LAG(salary, 1, 0) OVER (PARTITION BY dept ORDER BY hire_date)` | 用于对比上一行数据，第三个参数为默认值（当无前行时返回）。 |
| `LEAD()` | 访问当前行**之后**第N行的值（默认偏移1） | `LEAD(salary, 1, 0) OVER (PARTITION BY dept ORDER BY hire_date)` | 用于对比下一行数据，同样可指定默认值。 |

> [!tip]
> **共性**：所有窗口函数都必须搭配 `OVER()` 子句，其中 `PARTITION BY` 用于分组，`ORDER BY` 用于排序（`SUM` 若用于累计则必须带 `ORDER BY`，`LAG/LEAD` 通常需要 `ORDER BY` 确定顺序）。  
> **区别**：`ROW_NUMBER`、`RANK`、`DENSE_RANK` 是纯排名类；`SUM` 是聚合窗口；`LAG/LEAD` 是偏移访问类。

```sql
-- 按部门分组，按工资降序排名，同时计算部门总工资
SELECT emp_name, dept_id, salary,
       ROW_NUMBER() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rn,
       RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rk,
       SUM(salary) OVER (PARTITION BY dept_id) AS dept_total
FROM employee;
```

窗口函数**不减少行数**，而是在每行上计算聚合值，`PARTITION BY` 分组，`ORDER BY` 排序，常用于**排名、累计、移动平均**。

---

#### 2.5.2 `PARTITION BY` 和 `GROUP BY` 的区别

核心区别就一句话：**`GROUP BY` 压缩行（多行变一行），`PARTITION BY` 保留行（一行都不少）。**

| 对比维度 | **`GROUP BY`** | **`PARTITION BY`** |
| :--- | :--- | :--- |
| **结果集行数** | **变少**（每组只输出一条汇总记录） | **不变**（保留每一条原始明细记录） |
| **搭配函数** | 搭配 `SUM()`、`AVG()`、`MAX()` 等**聚合函数** | 搭配 `RANK()`、`LAG()`、`SUM() OVER()` 等**窗口函数** |
| **能否显示明细** | ❌ 不能，分组后只能看到汇总值，看不到组内每个人的名字 | ✅ 能，每一行旁边都带着汇总值（如“全班总分”附在每个学生后面） |
| **典型场景** | “统计每个班级的总分”（结果只有 3 个班，就 3 行） | “查询每个学生的成绩，并附上他所在班级的总分”（结果还是 50 个学生，50 行） |

**直观对比（数据示例）：**

| 姓名 | 班级 | 分数 |
| :--- | :--- | :--- |
| 张三 | 一班 | 90 |
| 李四 | 一班 | 80 |

- 写 `GROUP BY 班级` → 结果 **1 行**：`一班 | 170`（张三和李四合成一行了）。
- 写 `PARTITION BY 班级` → 结果 **2 行**：张三看得到自己班的 170，李四也看得到自己班的 170，但两人还是独立的两行。

> [!quote] 一句话记死
> **`GROUP BY` 是“榨汁”（水果变果汁，看不到果肉）；`PARTITION BY` 是“贴标签”（每个水果还在，只是贴上“来自某箱”的标签）。** 😊

---

#### 2.5.3 CTE（公用表表达式）

```sql
-- 递归 CTE：生成 1~10 序列
WITH RECURSIVE seq(n) AS (
  SELECT 1
  UNION ALL
  SELECT n+1 FROM seq WHERE n < 10
)
SELECT * FROM seq;
```

**作用**：简化复杂 SQL，递归处理树形结构（如组织架构、评论回复）。

---

#### 2.5.4 原子 DDL 与即时加列

- **原子 DDL**：

  **受支持的 DDL 在字典、引擎和 binlog 间原子完成，支持崩溃一致性**；不代表用户可用 ROLLBACK 撤销已执行的 DDL。
- **即时加列**：

  `ALTER TABLE t ADD COLUMN c INT, ALGORITHM=INSTANT;` **只修改元数据，秒级完成**。

---

#### 2.5.5 Clone 插件

```sql
-- 安装 clone 插件
INSTALL PLUGIN clone SONAME 'mysql_clone.so';
-- 克隆本地实例
CLONE LOCAL DATA DIRECTORY = '/backup/clone';
-- 远程克隆（从库搭建）
CLONE INSTANCE FROM 'user'@'host':3306 IDENTIFIED BY 'password';
```

**定位**：Clone 插件适合快速实例克隆和搭建从库，物理备份方面 xtrabackup 仍是生产环境主流工具，两者定位不同。

---

#### 2.5.6 窗口帧（Window Frame）的物理行范围

如果你**只写 `ORDER BY` 而不写 `ROWS BETWEEN...`**，很多数据库（如 MySQL、PostgreSQL）默认使用的是 **`RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`**（注意是 `RANGE` 不是 `ROWS`）。

**区别极大：**

- **`ROWS`**：严格按行号累加。第3行就是第1+2+3行。
- **`RANGE`**：

  按**排序值**累加。如果排序键有重复值（如两个并列第2名），会把所有相同值的行**一起打包累加**，可能导致结果不是你预期的逐行累加。

> [!success] 最佳实践
> 要写“累计到当前行”，强烈建议**明确写成 `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`**，避免因重复值导致结果异常。😊

---

### 2.6 视图（VIEW）使用要点

普通视图**保存查询定义，不单独保存结果数据**；执行时可能合并到外层查询，也可能使用临时表。复杂或嵌套视图需检查执行计划，没有固定的三表或两层硬限制。

```sql
-- 查看实际生效的建表定义，重点核对引擎、字符集和约束。
CREATE VIEW v_user_safe AS
SELECT id, nickname, LEFT(mobile, 3) AS mobile_prefix
FROM user WHERE status = 1;
SHOW CREATE VIEW v_user_safe;
DROP VIEW v_user_safe;
```

创建时 SELECT * 的列会**固定在视图定义中**，后续基表新增列不会自动加入；删除/修改被引用列可能使视图失效。**显式列名便于控制接口和敏感信息**。

---

## 3. 存储引擎

### 3.1 MyISAM vs InnoDB

| 特性 | MyISAM | InnoDB |
|------|--------|--------|
| 事务支持 | 不支持 | 支持 ACID |
| 锁粒度 | 表锁 | 行锁 + 间隙锁 |
| 外键 | 不支持 | 支持（但互联网常用应用层保证） |
| 崩溃恢复 | 较差（易损坏） | 通过 Redo Log 快速恢复 |
| 索引结构 | B+树，索引文件与数据文件分离 | 聚簇索引，数据即索引 |
| 全文索引 | 支持（较早） | MySQL 5.6+ 支持 |
| 适用场景 | 读多写少、日志表、临时表 | 绝大多数业务表，尤其高并发写 |

---

### 3.2 InnoDB 成为默认引擎的原因

- **事务支持**：符合现代应用高一致性要求。  
- **行级锁**：并发写性能远高于 MyISAM 的表锁。  
- **崩溃恢复**：WAL + Redo Log 保证数据不丢。  
- **MVCC**：读写不阻塞，高并发读性能好。  
- **热备份**：支持在线备份（xtrabackup）。  
- **数据缓存**：Buffer Pool 缓存数据页和索引页，IO 效率高。

---

### 3.3 其他存储引擎简介

- **Memory**：数据存内存，速度快，重启丢失，适合临时表。  
- **CSV**：CSV 文件存储，便于数据交换。  
- **Archive**：压缩存储，适合归档，只支持 INSERT/SELECT。  
- **NDB**：

  MySQL NDB Cluster 的分布式引擎，常用于低延迟、高可用 OLTP，不应简单归为数据仓库引擎。

---

# 第二篇 SQL 与索引体系

## 4. 索引基础

### 4.0 索引的创建与使用

#### 4.0.1 创建索引

多列唯一索引的约束规则和已有表的添加方法见 2.0.3.10「联合唯一约束」。

**命令结构**：

```sql
-- 普通索引（允许重复值）
CREATE INDEX 索引名 ON 表名 (列名1, 列名2, ...);

-- 唯一索引（约束非 NULL 键值唯一；MySQL 通常允许多个 NULL）
CREATE UNIQUE INDEX 索引名 ON 表名 (列名);

-- 主键索引（在建表时指定，或通过 ALTER 添加）
ALTER TABLE 表名 ADD PRIMARY KEY (列名);

-- 使用 ALTER TABLE 添加索引（通用写法，推荐）
ALTER TABLE 表名 ADD INDEX 索引名 (列名1, 列名2, ...);
ALTER TABLE 表名 ADD UNIQUE INDEX 索引名 (列名);
```

**实战示例**：

```sql
-- 为订单表的 user_id 列创建普通索引
CREATE INDEX idx_user_id ON t_order (user_id);

-- 为用户表的手机号创建唯一索引（防重复）
CREATE UNIQUE INDEX uk_mobile ON t_user (mobile);

-- 创建联合索引（查询条件同时带 user_id 和 status 时命中）
CREATE INDEX idx_user_status ON t_order (user_id, status);
```

> [!example] 大白话理解
> 索引就像书的目录。`CREATE INDEX` 就是告诉 MySQL：“以后查 user_id 的时候，先翻这个目录，别一页页从头翻”。


#### 4.0.2 查看索引

```sql
-- 查看某张表上所有的索引
SHOW INDEX FROM t_order;

-- 更直观的查看方式（表格形式展示）
SHOW INDEX FROM t_order\G
```

**关键输出字段解读**：

| 字段 | 含义 | 架构师关注点 |
| :--- | :--- | :--- |
| `Table` | 表名 | — |
| `Non_unique` | 0=唯一索引，1=非唯一索引 | 按业务唯一性约束选择，查询开销取决于具体访问路径 |
| `Key_name` | 索引名称 | 命名是否规范（见下方红线） |
| `Seq_in_index` | 在联合索引中的位置（从1开始） | 用于确认最左前缀顺序 |
| `Column_name` | 索引列名 | — |
| `Cardinality` | 索引中**不重复值的预估数量** | **值越大，索引区分度越好，走索引越有价值**。如果该值远小于表行数，优化器可能放弃该索引 |


#### 4.0.3 删除索引

```sql
-- 语法
DROP INDEX 索引名 ON 表名;

-- 或使用 ALTER TABLE
ALTER TABLE 表名 DROP INDEX 索引名;

-- 删除主键索引（慎用）
ALTER TABLE 表名 DROP PRIMARY KEY;
```

**实战示例**：

```sql
-- 删除冗余索引
DROP INDEX idx_user_status ON t_order;
```


#### 4.0.4 🚨 架构师命名规范与红线

- **命名规范（团队强制）**：
  - **普通索引**：`idx_表名_字段名`（如 `idx_order_user_id`）
  - **唯一索引**：`uk_表名_字段名`（如 `uk_user_mobile`）
  - **联合索引**：

    `idx_表名_字段1_字段2`（如 `idx_order_user_status`）
  > **目的**：运维看 `SHOW INDEX` 一眼就知道索引归属和用途，不用再反查表结构。

- **大表创建索引需评估算法、元数据锁与复制负载**：
  - InnoDB 多种二级索引创建支持原生 Online DDL，但仍有元数据锁与 IO/复制成本；不能仅由行数断定必然长时间锁表。
  - **铁律**：

    生产环境按操作、版本和负载选择原生 Online DDL、pt-online-schema-change 或 gh-ost，工具也不能承诺完全无锁（详见本手册第 25.5 节）。

- **🔴 索引不是越多越好**：
  - 每增加一个索引，`INSERT`/`UPDATE`/`DELETE` 都要多维护一棵 B+ 树，写入性能下降。
  - 定期用 `pt-index-usage` 或 `sys.schema_unused_indexes` 清理从未使用的索引。

---

### 4.1 索引作用与数据结构选择

**索引的作用**：**加速数据检索**，类似于书的目录。

选择 B+ 树而非其他数据结构的原因：

| 数据结构 | 缺点 |
|----------|------|
| Hash | 不支持范围查询、排序、最左前缀匹配；哈希碰撞处理复杂 |
| 红黑树 | 二叉，树高过高，IO 次数多 |
| B 树 | 非叶子节点存储数据，导致每页存储索引条目减少，树高变高 |
| B+ 树 | 数据只存叶子节点，非叶子节点只存键+指针，扇出大，树高低；叶子节点双向链表，适合范围查询 |

**B+ 树优点**：

- 磁盘 IO 次数少  
- 范围查询效率高（叶子节点有序链表）  
- 查询稳定性好（任何查询最终到叶子节点）

---

### 4.2 B+Tree 索引核心原理

#### 4.2.1 为什么不用二叉树？

数据库查询的瓶颈在 **磁盘 I/O**。树的高度 = 查询需要的 I/O 次数。

- **二叉树**：

  数据量大时极易“歪脖子”（退化成链表），树高可达 20+ 层，查一条数据要读 20 次磁盘，太慢。
- **B+Tree**：

  **多路平衡树**，一个节点存上百个键，树高极低（千万级数据仅 **3~4 层**），查一条数据最多读 3~4 次磁盘。

---

#### 4.2.2 B+Tree 长什么样？（以聚簇索引为例）

**非叶子页保存索引键和子页指针，叶子页保存行记录**，并通过页链表按键顺序连接；页面在磁盘上不保证物理连续。

```text
          [分隔键 20 | 分隔键 50]
           /           |          \
    [1, 5, 10] <-> [20, 30] <-> [50, 70, 90]
       叶子页           叶子页          叶子页
```

---

#### 4.2.3 三大核心优势（重点背）

| 优势 | 解释 | 架构师价值 |
| :--- | :--- | :--- |
| **树矮路宽** | 非叶子节点只存键（不存数据），一页（16KB）能放约 **1170** 个键。扇出极大，3 层即可支撑 **2000万+** 行。 | 点查通常只遍历较少层级；范围扫描、溢出页和缓存状态会改变实际 I/O，这是 InnoDB 快的根本原因。 |
| **全值有序** | 叶子节点按主键升序排列，且通过页链表逻辑相连，磁盘上不保证物理连续。 | 不仅等值查询快，**范围查询**（`BETWEEN`、`>`）也极快，只需顺着链表扫。 |
| **数据即索引** | 聚簇索引的叶子节点存的是**完整行**，无需回表（二级索引才需要）。 | 主键点查通常无需二级索引回表；实际耗时仍受缓存、IO 和锁等待影响。 |

> [!abstract] 一句话记忆
> B+Tree 靠「非叶子存指针，叶子存数据」把树压矮。**树矮 = I/O 少 = 查询快**。

---

#### 4.2.4 高度与容量速查（面试够用）

假设行大小为 1KB（一般业务行），16KB 页大小：

| B+Tree 高度 | 叶子节点数 | 可存行数 | 数据量级 |
| :--- | :--- | :--- | :--- |
| **2 层** | ~1170 个 | ~1.8 万行 | 万级 |
| **3 层** | ~136 万个 | **~2200 万行** | 千万级（最常见的生产状态） |
| **4 层** | ~16 亿个 | ~256 亿行 | 海量（极少达到） |

> [!success] 实战结论
> 你遇到的大部分表（几百万~几千万行），B+Tree 高度都是 **3**。意味着任何主键查询，磁盘 I/O 不超过 3 次（根节点常驻内存，实际就 2 次 I/O）。

---

#### 4.2.5 架构师设计铁律（由结构推导得出）

1. **主键禁用 UUID/长字符串**：

   非叶子节点存主键值，主键越长，每页存得越少，树越高，I/O 越多。**用 INT 或 BIGINT 自增/雪花**。
2. **行数据尽量紧凑**：大字段（TEXT/BLOB）拆出去，让叶子节点一页装更多行，降低树高。
3. **自增主键优于随机主键**：

   自增让叶子节点在页尾追加写入，减少页分裂和碎片；随机写入导致页分裂，B+Tree 维护成本剧增。

---

### 4.3 聚簇索引与非聚簇索引

**聚簇索引（Clustered Index）**  
- 表数据按主键顺序存储，主键索引的叶子节点就是**完整行记录**。  
- 一张表**只能有一个**聚簇索引。

**二级索引 / 非聚簇索引**

- 二级索引叶子节点存储**索引列 + 主键值**。  
- 查询时如果索引不包含所需字段，需要**回表**：  
  ```
  二级索引 → 拿到主键 ID → 回表到聚簇索引 → 取完整行
  ```

```sql
-- 创建手机号索引
CREATE INDEX idx_mobile ON user(mobile);
-- 查询所有列，需要回表
SELECT * FROM user WHERE mobile = '13800000000';
```

**避免回表**：使用覆盖索引（Covering Index），让查询列都包含在索引中。

> [!tip]
> 主键索引叶子放整行，二级索引叶子放主键；二级索引找到主键后，再去主键索引拿整行，就是回表

---

### 4.4 联合索引

> [!important]
> NOT > AND > OR

> [!note]
> 多个 AND / OR 都可以；混合使用时，最好加括号

联合索引 `(a, b, c)` 是**一棵**按三列字典序组织的 B+ 树，可利用 a、(a,b)、(a,b,c) 最左前缀，**并不是建立三棵树**或三层分别对应三列。
以下查询能命中索引：

```sql
-- 先用 WHERE 缩小行集，再检查所需列和边界数据。
WHERE a = 1
WHERE a = 1 AND b = 2
WHERE a = 1 AND b = 2 AND c = 3
```

以下不能完全命中：

```sql
WHERE b = 2            -- 缺少 a
WHERE a = 1 AND c = 3  -- 中间断 b
```

**原理**：B+ 树按 (a,b,c) 排序，只有最左前缀有序。

> [!important] 范围查询之后列的三种能力维度（两种命运）
>
> 以联合索引 `idx_class_age_score(class_name, age, score)` 为例。
>
> **查询一（等值 → 等值 → 等值）**
>
> ```sql
> WHERE class_name = '一班' AND age = 19 AND score = 90
> ```
>
> 三列都能参与 B+ 树前缀定位。因为前一个列**等值确定**后，后一个列在局部有序范围内可以直接定位。
>
> **查询二（等值 → 范围 → 等值）**
>
> ```sql
> WHERE class_name = '一班' AND age > 18 AND score = 90
> ```
>
> `age > 18` **打开了一个连续区间**，在这个区间内部 `score` 虽然按 `age` 分组局部有序，但跨 `age` 值并不全局有序——所有 score = 90 的记录分散在不同年龄组，不是一个连续区间。因此 `score`：
>
> | 能力 | `score` 是否参与 |
> |---|---|
> | 缩小 B+Tree 扫描范围（前缀定位） | 否 |
> | 索引条件下推过滤（ICP） | 是 |
> | 构成覆盖索引（避免回表） | 是 |
>
> > [!warning] "不能缩小范围" ≠ "完全没用"
> >
> > 范围列之后的字段**仍然有 ICP 和覆盖索引两种用途**。用 EXPLAIN 看 `Extra` 时，`Using index condition`（ICP）或 `Using index`（覆盖）都会出现，只是不会再缩短 `key_len` 的扫描区间。
>
> **根本原因**：联合索引的后一个字段，**只有在前一个字段的值由等值匹配确定时**才具有局部有序性。范围查询破坏了这个前提，后续列的有序性只在范围内部局部有效，无法用来进一步缩短 B+Tree 的扫描区间。

> [!important]
> WHERE 里面条件的书写顺序，**不影响**索引的字段顺序(SQL 条件写成什么顺序 ≠ 联合索引字段顺序)

**联合索引的创建**：

```
第一步
↓
看最常见的 SQL

第二步
↓
哪些字段经常一起出现？
哪些字段需要单独查询？

第三步
↓
哪些字段是等值？
哪些字段是范围？

第四步
↓
有没有 ORDER BY / GROUP BY？

第五步
↓
再考虑选择性、覆盖索引等因素
```

---

## 5. 索引高级原理

### 5.1 最左前缀匹配原则

（见 4.4，不再重复）

---

### 5.2 覆盖索引

```sql
-- 建立联合索引，查询列都在索引中，无需回表
CREATE INDEX idx_user_status ON `order`(user_id, status, amount);
SELECT user_id, status, amount FROM `order` WHERE user_id = 100;
-- Extra: Using index，无需回表
```

---

### 5.3 索引下推 ICP（Index Condition Pushdown）

MySQL 5.6+ 支持，在存储引擎层对索引中的字段先做过滤，减少回表次数。

```sql
-- 联合索引 (a, b)
SELECT * FROM t WHERE a > 10 AND b = 5;
-- 没有 ICP：按 a>10 返回所有行再回表过滤 b=5
-- 有 ICP：在索引层先判断 b=5，满足的才回表
```

`EXPLAIN` 中 `Extra` 显示 `Using index condition`。

---

### 5.4 回表机制

（见 4.3）

---

### 5.5 前缀索引与索引选择

长字符串可按选择性建立前缀索引：

```sql
-- 索引列顺序应与查询的过滤和排序方式一起验证。
CREATE INDEX idx_title ON article(title(20));
```

**使用要点**

- **能力边界**：

  它可帮助部分等值、前缀和范围过滤，但查询可能仍需核验完整值，**不能依赖它完成整列排序或覆盖整列输出**。
- **选型建议**：

  联合索引按常见查询的**等值、范围、排序、覆盖与数据分布**综合设计，低区分度列或小表也**并非一律不应建索引**。

---

### 5.6 MySQL 8.0 索引新特性

#### 5.6.1 降序索引

```sql
-- 创建降序索引（8.0 支持）
CREATE INDEX idx_a_desc_b ON t (a DESC, b ASC);
```

可用于优化 `ORDER BY a DESC, b ASC` 的查询。

#### 5.6.2 不可见索引

```sql
-- 创建不可见索引，优化器默认不使用
CREATE INDEX idx_name ON user(name) INVISIBLE;
-- 测试时可临时启用
SET SESSION optimizer_switch = 'use_invisible_indexes=on';
```

**作用**：安全地测试删除索引的影响，避免直接 DROP。

#### 5.6.3 函数索引

```sql
-- 对表达式建立索引，例如对日期函数结果建索引
CREATE INDEX idx_day ON orders ((DATE(create_time)));
-- 查询时使用相同表达式才能命中
SELECT * FROM orders WHERE DATE(create_time) = '2024-01-01';
```

---

### 5.7 SQL 高级技巧

#### 5.7.1 索引合并（Index Merge）

MySQL 优化器可能同时使用多个索引，然后对结果取交集或并集。

```sql
-- 假设 name 和 age 都有索引，但无联合索引
SELECT * FROM t WHERE name = 'Tom' OR age = 30;
-- 优化器可能使用 index_merge（union）
```

`EXPLAIN` 中 type 为 `index_merge`，Extra 显示 `Using union(idx_name,idx_age)`。

#### 5.7.2 MRR 与 Batched Key Access

- **MRR（Multi-Range Read）**：

  将二级索引回表的随机 IO 转换为顺序 IO。
- **BKA（Batched Key Access）**：

  结合 MRR 和 join buffer，优化 JOIN 回表。

启用参数：
```sql
-- 设置当前示例需要的变量或会话参数，观察后续语句的行为变化。
SET optimizer_switch = 'mrr=on,mrr_cost_based=off,batched_key_access=on';
```

#### 5.7.3 索引跳跃扫描（Index Skip Scan）

MySQL 8.0 引入，当联合索引 `(a,b)` 查询只涉及 `b` 时，若 **`a` 区分度低**，优化器可**跳过 `a` 扫描**。

```sql
-- 假设 (gender, age) 联合索引，gender 只有 M/F，查询 age=20
-- 优化器可能使用 index skip scan
EXPLAIN SELECT gender, age FROM user WHERE age = 20;
-- type: range, Extra: Using index for skip scan
```

#### 5.7.4 子查询优化

- 半连接优化：`IN` 子查询可能转为 semi-join，提升性能。
- 物化：将子查询结果存入临时表，加速重复访问。
- `EXISTS` vs `IN`：MySQL 8.0 优化器能自动转换，一般无需手动改写。

---

## 6. 索引访问受限与优化器选择

### 6.1 函数操作、运算、隐式转换

| 场景 | 示例 | 对策 |
|------|------|------|
| 1. LIKE 前置百分号 | `LIKE '%abc'` | 反转字段或使用全文索引/ES |
| 2. 隐式类型转换 | `WHERE phone = 13800000000`（phone 为 varchar） | 改 `phone = '13800000000'` |
| 3. 对索引列使用函数 | `WHERE DATE(created_at) = '2024-01-01'` | 改用范围查询 |
| 4. 对索引列做运算 | `WHERE id + 1 = 100` | 改为 `WHERE id = 99` |
| 5. 违反最左前缀 | 联合索引 `(a,b)` 只查 `b` | 调整索引顺序或补全条件 |
| 6. OR 连接非索引列 | `WHERE a = 1 OR b = 2`（b 无索引） | 联合索引或 UNION |
| 7. NOT IN / <> | 可能使用范围或覆盖索引，并非必然失效 | 根据选择性与计划评估 |
| 8. IS NULL / IS NOT NULL | 可以使用索引，不是天然失效条件 | 保留正确 NULL 语义并检查选择性 |
| 9. 字符集不一致 JOIN | 关联列 utf8mb4 vs utf8 | 统一字符集 |
| 10. 成本选择 | 全表扫描可能实际更快，不等于优化器错误 | 对比真实耗时与统计信息后再决定 |

---

### 6.2 LIKE 前置百分号、OR 查询

- `LIKE '%abc'` 通常不能做 B+ 树前缀范围定位，但仍可能使用覆盖索引扫描或其他条件的索引。
- `OR` 跨不同列时需看每个分支及其他 AND 条件是否可索引；可评估分支索引、Index Merge 或保持去重语义的 UNION。单个 (a,b) 索引不保证 a=? OR b=? 高效。

---

### 6.3 数据分布问题与优化器选择

**为什么明明有索引，MySQL 还是走全表扫描？**

1. **统计信息错误**：表数据变化后未及时更新，优化器低估/高估行数。  
2. **回表成本过高**：二级索引过滤性差，需要回表大量行，优化器认为全表扫描更优。  
3. **选择性不足**：索引列区分度低（如 status 只有两个值），过滤后仍很多行。  
4. **成本模型判断全表更优**：

   全表扫描是**顺序 IO**，回表是**随机 IO**，匹配比例较高时可能选择全表扫描，但**不存在通用的 20%~30% 切换阈值**。
5. **参数影响**：

   如 `eq_range_index_dive_limit` 影响范围估算，可能导致选择偏差。

---

### 6.4 索引失效避坑与优化策略

> [!tip] 避坑与优化策略
>
> - 定期使用 `ANALYZE TABLE` 更新统计信息，或对倾斜列创建直方图。  
> - 对索引列不做任何函数/运算，保持“裸列”比较。  
> - 优化器选择错误时，可用 `FORCE INDEX` 临时干预，但需评估。  
> - 通过 `EXPLAIN` 验证索引是否生效，结合实际扫描量与耗时判断，不以 range 作为统一下限。

---

# 第三篇 InnoDB 底层原理

## 7. InnoDB 存储结构

### 7.1 表空间、段、区、页、行

- **页 Page**：

  InnoDB 默认页大小 `16KB`，是**磁盘和内存的最小交互单元**。页类型：数据页、索引页、Undo 页、LOB 页等。  
- **区 Extent**：每个区 `1MB`，包含 64 个连续页，用于**保证顺序 IO**。  
- **段 Segment**：

  逻辑概念，包含叶子节点段、非叶子节点段等，由多个区组成。**索引由两个段组成**：一个管理叶子节点数据，一个管理非叶子节点。  
- **表空间**：**逻辑存储的最高层**，包含多个段。

---

### 7.2 行格式 Compact/Dynamic

| 行格式 | 特点 |
|--------|------|
| `Compact` | 长字段溢出时，页内保存前缀 + 溢出页指针 |
| `Dynamic` | 与 Compact 类似，但完全溢出，页内只存指针 |
| `Compressed` | 支持压缩，CPU 开销较高 |
| `Redundant` | 老格式，已淘汰 |

**MySQL 8.0 默认行格式为 `Dynamic`**，适合包含大字段（TEXT/BLOB）的表。

---

### 7.3 源码阅读路线

**核心源码路径**：

```
storage/innobase/
├── buf/
│   ├── buf0buf.cc        # Buffer Pool 主体，页分配、LRU、flush 协调
│   ├── buf0flu.cc        # 脏页刷盘逻辑
│   └── buf0lru.cc        # LRU 链表操作
├── trx/
│   ├── trx0trx.cc        # 事务对象、ReadView 生成
│   ├── trx0undo.cc       # Undo Log 管理
│   └── trx0purge.cc      # Purge 线程
├── log/
│   ├── log0log.cc        # Redo Log 写入、checkpoint
│   └── log0recv.cc       # 崩溃恢复
├── lock/
│   ├── lock0lock.cc      # 锁管理、死锁检测
│   └── lock0wait.cc      # 锁等待
└── row/
    ├── row0mysql.cc      # 行操作入口
    └── row0sel.cc        # 查询、MVCC 读取
```

> [!info] 源码阅读策略
> 架构师读源码不必逐行，先掌握核心数据结构与调用关系，**重点看 Buffer Pool、Redo、Undo、Lock 四个模块**。

---

### 7.4 InnoDB 页结构（16KB）

一个 InnoDB 数据页内部布局：

```
+---------------------+
| FIL Header (38B)    |  页头，记录页类型、空间ID、LSN
+---------------------+
| Page Header (56B)   |  页内记录数、槽数量、free指针
+---------------------+
| Infimum + Supremum  |  最小记录和最大记录，用于链表
+---------------------+
| User Records        |  实际存储的行记录，通过单向链表组织
+---------------------+
| Free Space          |  空闲空间
+---------------------+
| Page Directory      |  槽数组，每个槽指向一组记录，用于二分查找
+---------------------+
| FIL Trailer (8B)    |  校验和、LSN
+---------------------+
```

**为什么页内能快速二分查找？**：

**Page Directory** 槽将记录分组，每个槽指向组内最后一条记录。查找时**先通过槽二分定位组，再在组内顺序扫描**，从而在页内实现高效查找。

---

### 7.5 一次 SELECT 的源码调用链

```
客户端 SQL
  ↓
SQL Parser（词法/语法分析）
  ↓
LEX 结构
  ↓
JOIN::optimize()
  ↓
make_join_plan()（生成执行计划，选择索引）
  ↓
handler 接口（存储引擎抽象层）
  ↓
ha_innobase::index_read()（InnoDB 读取入口）
  ↓
B+Tree 搜索（btr_cur_search_to_nth_level）
  ↓
Buffer Pool 页访问（buf_page_get）
  ↓
返回行数据
```

架构师理解这条链路后，能快速定位 SQL 慢在哪个环节。

---

### 7.6 Undo 日志两类

- **Insert Undo**：仅在事务回滚时需要，事务提交后可直接删除，不参与 MVCC。
- **Update Undo**：

  用于回滚和 MVCC 版本链，事务提交后**不能立即删除，需等 Purge 线程清理**。

**Purge 的清理条件**：当 delete-mark 记录的 Undo 版本不再被任何 ReadView 需要时，Purge 线程才会物理删除。

---

### 7.7 Redo Log Buffer 与 mini-transaction（mtr）

事务修改数据时，InnoDB 内部通过 **mini-transaction（mtr）** 生成 Redo 记录：

```
事务修改 → mtr → 生成 redo record → 写入 log buffer → 提交时 flush
```

mtr **保证 Redo 记录的原子性写入**，多个 mtr 组成一个事务的 Redo 日志。

---

### 7.8 主从复制深化

- **GTID 自动定位**：

  从库记录已执行的 **GTID 集合**，重新连接时自动协商从哪个 GTID 继续，**无需手动指定 binlog 文件+偏移量**。
- **Relay Log Recovery**：

  从库崩溃后，根据 SQL 线程执行进度和 relay log 信息恢复，避免重复执行。
- **Crash Safe Replication**：

  通过 `relay_log_recovery=ON` 和 `sync_relay_log` 保证从库崩溃恢复后数据一致。
- **并行复制 WRITESET**：

  MySQL 8.0 基于**写集合**判断事务之间是否有冲突，**无冲突的事务可在从库并行回放**，极大提升复制速度。

---

### 7.9 分库分表真实坑

**跨分片唯一约束**：例如手机号唯一，但数据按 user_id 分片后，无法在单个分片内保证全局唯一。解决方案：

- 使用全局唯一服务（Redis setnx / 数据库唯一表）
- 维护一张“手机号 → user_id”映射表，映射表不分片或按手机号分片
- 使用分布式锁

**跨库分页**：订单按 user_id 分 64 库，查询全部订单第 1 页。需要：64 个库分别 `limit 0,20`，应用层合并 1280 条后排序取前 20，复杂度 O(N*M)。更优方案：使用 ES 等搜索引擎维护排序结果。

---

## 8. Buffer Pool

### 8.1 作用与组成

**作用**：缓存表数据和索引页，减少磁盘 IO，是 InnoDB 最重要的内存结构。

**关键参数**：

```sql
-- 查看 Buffer Pool 大小，通常设为物理内存的 50%~80%
SHOW VARIABLES LIKE 'innodb_buffer_pool_size';
```

**内部组成**：数据页、索引页、插入缓冲页、自适应哈希索引、锁信息，以及三种链表：`free list`、`flush list`、`LRU list`。

---

### 8.2 Free List / LRU List / Flush List

- **Free List**：空闲页链表，新页分配时从头部取。  
- **LRU List**：所有已加载页，按访问时间排序，分 young/old 区。  
- **Flush List**：

  脏页链表，按 oldest_modification（LSN）排序，用于刷脏。

---

### 8.3 LRU 冷热分离与 midpoint 插入策略

**背景问题**：大查询（全表扫描）会读入大量页，若直接放入 LRU 头部会淘汰热点数据。

**MySQL 解决**：LRU 链表分 **young 区（热端）** 和 **old 区（冷端）**。新读入的页默认放在 old 区头部（midpoint，约 5/8 处），只有该页在 `innodb_old_blocks_time`（默认 1000ms）之后再次被访问，才会移到 young 区头部。

**关键参数**：

```sql
-- old 区占比，默认 37
SHOW VARIABLES LIKE 'innodb_old_blocks_pct';
-- 晋升 young 区时间阈值，默认 1000ms
SHOW VARIABLES LIKE 'innodb_old_blocks_time';
```

> [!warning] 调优建议
> 如果热点数据频繁被大扫描挤出，可结合实测调整 `innodb_old_blocks_pct`，或增加 `innodb_old_blocks_time`；**盲目增大 old 区会挤压 young 区**。

---

### 8.4 Change Buffer

**作用**：当对**非唯一二级索引**做插入/更新/删除时，如果目标索引页不在 Buffer Pool 中，先写入 Change Buffer，后续通过 merge 写入磁盘。

**为什么主要面向非唯一二级索引？** 正常启用唯一性检查时，唯一索引需访问目标页检查冲突；目标页若已在内存，并不意味着必须读取磁盘。Change Buffer 的可用性还取决于版本和配置。

**参数**：`innodb_change_buffer_max_size` 默认 25% of Buffer Pool。

**面试题：唯一索引和普通索引选哪个？** 查询性能接近；写入性能普通索引更好（可利用 Change Buffer），唯一索引保证约束。核心还是业务约束优先。

---

### 8.5 Adaptive Hash Index（AHI）

InnoDB 监控**热点页的等值查询**，自动在 Buffer Pool 上建立哈希索引，加速 `WHERE id = ?` 类查询。无需人工干预，但**仅对热点数据有效**。

---

### 8.6 脏页刷新与调优

- **脏页**：Buffer Pool 中已被修改但尚未写入磁盘的页。  
- **刷脏策略**：由 Page Cleaner 线程根据脏页比例、LSN 年龄等决定刷盘顺序。

**关键参数**：

```sql
SHOW VARIABLES LIKE 'innodb_max_dirty_pages_pct';     -- 脏页比例阈值，MySQL 8.0 默认 90%，以实际版本为准
SHOW VARIABLES LIKE 'innodb_max_dirty_pages_pct_lwm'; -- 低水位线
SHOW VARIABLES LIKE 'innodb_flush_neighbors';         -- 是否刷相邻脏页
SHOW VARIABLES LIKE 'innodb_adaptive_flushing';       -- 自适应刷脏
SHOW VARIABLES LIKE 'innodb_io_capacity';             -- IO 能力，影响刷脏速度
```

**机制**：脏页达到阈值后，后台线程开始刷盘。刷盘顺序基于 LSN 年龄，优先刷最旧的脏页。自适应刷脏根据 redo log 产生速度动态调整刷脏速率，避免 checkpoint 滞后。

**避坑**：

- 设置过高的 `innodb_max_dirty_pages_pct` 可能导致刷盘不及时，IO 尖刺。  
- 传统 HDD 可开启 `innodb_flush_neighbors`，SSD 建议关闭减少随机 IO。  
- 监控 `Innodb_buffer_pool_pages_dirty` 和 `Innodb_buffer_pool_wait_free`。

**如何避免全表扫描污染 Buffer Pool？**

调整 `innodb_old_blocks_pct` 和 `innodb_old_blocks_time`，让扫描页在 old 区快速淘汰；同时尽量避免高峰期执行大查询。

---

## 9. Redo Log

### 9.1 WAL 机制

**核心思想**：先写日志，后写磁盘。修改数据时先记录 Redo Log，再修改内存页，随后由后台线程刷脏页。崩溃后通过 Redo Log 重做。

---

### 9.2 Redo Log 写入链路与 Checkpoint

- **文件**：

  旧版常见 ib_logfile0/1；MySQL 8.0.30+ 使用 #innodb_redo 下的 #ib_redo*，由 innodb_redo_log_capacity 管理容量，循环复用。
- **记录内容**：物理页的修改，保证持久性。  
- **落盘时机**：由 `innodb_flush_log_at_trx_commit` 控制：
  - `1`：每次事务提交 fsync（最安全）  
  - `0`：通常按周期写日志并刷盘；系统调度及配置会改变周期，不能保证严格只丢 1s
  - `2`：提交时写 OS 缓存，通常按周期刷盘；操作系统或断电故障可能丢失尚未持久化的日志

**写入链路图**：

```
执行修改时产生 Redo 到日志缓冲 → 按策略写文件/刷盘 → 提交时确保所需日志持久化；数据页另行刷脏
```

**Checkpoint**：记录 LSN，表示该点之前的 Redo 日志对应的脏页已全部刷盘，可被覆盖。Redo Log 文件循环使用，写满后触发 checkpoint。若 checkpoint 跟不上日志产生速度，会强制刷脏，导致性能下降。

**监控**：`Innodb_log_waits` 大于 0 说明日志缓冲不足。

---

### 9.3 两阶段提交（2PC）

**为什么需要 2PC？** 保证 Redo Log 与 Binlog 的一致性，避免主从数据不一致。

**流程**：

```
事务开始
执行 SQL → 写 Undo Log → 修改内存页 → 写 Redo Log（prepare 阶段）
写 Binlog
提交事务 → Redo Log 标记 commit
```

**崩溃恢复判断**：

- Redo Log 中 prepare 且 Binlog 已完整写入 → 提交。  
- Redo Log 中 prepare 但 Binlog 未写入 → 回滚。

---

### 9.4 崩溃恢复机制

**恢复流程**

- **普通崩溃恢复**：

  崩溃后，InnoDB 读取 Redo Log，**从 checkpoint 开始按日志恢复页状态**，Redo 可能包含未提交修改，随后用 Undo 回滚未提交事务，保证持久性。
- **prepare 状态的事务**：根据 Binlog 是否存在决定提交或回滚。

---

## 10. Undo Log

> [!note]
> **Undo Log（回滚日志）** 可以简单理解为：
> 保存修改之前的数据版本，用来支持回滚以及 MVCC 的历史版本读取。

### 10.1 回滚与 MVCC

- 记录逻辑修改前的旧值，用于事务回滚和 MVCC。  
- 存储在系统表空间或独立 undo 表空间。  
- 长事务会保留大量 Undo Log，导致版本链过长、空间膨胀。

---

### 10.2 Undo Log 生命周期与 Purge 机制

**Undo 为什么不能立即删除？**：

RC/RR 的一致性读需保留仍被 ReadView 引用的旧版本。**RR 通常在第一次一致性读时创建快照**，并非一律在 BEGIN 时；**RC 每次一致性读创建新视图**。

**示例**：

```
事务 A（trx_id=100）SELECT * FROM user WHERE id=1;  -- 创建 ReadView
事务 B（trx_id=101）UPDATE user SET name='new' WHERE id=1; -- 产生 Undo 版本（旧 name）
事务 A 再次 SELECT 时，需要读取旧版本。
如果 Undo 立即删除，事务 A 将读到不一致数据。
```

**purge thread 与 history list length** 

- **purge thread**：

  后台线程，负责清理不再需要的 Undo 日志和删除标记的记录。  
- **history list**：

  由未清理的 Undo 日志组成的链表，可通过 `SHOW ENGINE INNODB STATUS\G` 查看 `History list length`。  
- `history list length` 越大，说明积压的 Undo 越多，可能导致 undo 表空间膨胀。

**清理条件（概念化说明）**：已提交 update undo 需在不再被任何活跃 ReadView 需要时才可 purge；回滚事务的 undo 在回滚处理中释放。不能只按事务开始先后判断。原理可记为：

- 生成该 update undo 的事务已提交
- 没有活跃 ReadView 仍需要该历史版本

---

### 10.3 长事务与 History List 排查

**排查 SQL**：

```sql
-- 查看当前运行的事务，关注 trx_started 时间
SELECT * FROM information_schema.innodb_trx\G
```

**线上问题：磁盘空间一直增长**  
很多时候并非数据增长，而是长事务导致 Undo 无法 purge。处理：

- 找到长事务，尽快提交或回滚。  
- 应用层避免在事务中进行外部调用（RPC、MQ、文件 IO）。  
- 设置只读 SELECT 的 `max_execution_time`（不限制整个事务或一般 DML），配合事务超时监控 或超时监控。

监控 `History list length`，**超过阈值（如 10000）立即告警并排查长事务**。

---

## 11. Binlog

### 11.1 三种日志格式

- **STATEMENT**：记录 SQL 语句，体积小，但某些函数可能导致主从不一致。  
- **ROW**：记录行级变更，体积大，但精确，推荐使用。  
- **MIXED**：混合模式，默认使用 STATEMENT，必要时切换 ROW。

**生产建议**：ROW 常用于复制和 CDC；FULL 记录更完整，便于审计/回滚工具，但它本身不是一致性的全部保证，需结合刷盘、复制和工具要求。

---

### 11.2 主从复制与数据同步

Binlog 用于主从复制：主库 Binlog Dump 线程发送日志，从库 I/O 线程写入 Relay Log，SQL 线程回放。**`sync_binlog = 1` 保证每次事务写入并刷盘**。

---

### 11.3 Binlog 实战：Canal 同步

**架构**：

> [!NOTE]
> 从指定客户端连接 MySQL，先核对主机、端口、账号和目标库。

```
MySQL Master → Binlog dump → Canal Server（伪装从库）→ 解析 Binlog → Kafka/RocketMQ → 消费者 → ES/Redis/数仓
```

**应用场景**：

- 搜索同步：MySQL → ES  
- 缓存更新：异步刷新 Redis  
- 数据订阅：订单变更触发后续流程  
- 数据湖/数仓：增量同步到 Hive/ClickHouse  
- 跨系统解耦：微服务异步通信

> [!warning] 注意点
>
> - MySQL 必须开启 Binlog，格式为 ROW。  
> - 消费者要幂等，防止重复消费。  
> - 监控 Canal 延迟。

---

# 第四篇 事务、MVCC 与锁机制

## 12. 事务模型

### 12.1 ACID 特性及底层保障

| 特性 | 定义 | 底层保障 |
|------|------|----------|
| **原子性** | 事务全部成功或全部失败 | Undo Log 回滚 |
| **一致性** | 数据库状态从一个一致状态到另一个 | 原子性+隔离性+持久性共同保障 |
| **隔离性** | 并发事务互不干扰 | MVCC + 锁 |
| **持久性** | 提交后数据不会丢失 | Redo Log + Binlog |

> [!note]
> **MVCC = 多版本并发控制**，让多个事务读取数据时，可以看到适合自己事务视角的数据版本，从而减少读和写之间的相互阻塞。

从 Spring 的 `@Transactional` 到 MyBatis 会话再到 MySQL 连接的完整链路见 [MyBatis 事务补充理解 一、事务全流程总览](../../../../编程语言/JAVA/MyBatis/知识笔记/MyBatis基础篇/补充理解/事务补充理解.md#一事务全流程总览)。

---

### 12.2 事务隔离级别与并发异常

| 级别 | 脏读 | 不可重复读 | 幻读 |
|------|------|-----------|------|
| READ UNCOMMITTED | 可能 | 可能 | 可能 |
| READ COMMITTED | 不可能 | 可能 | 可能 |
| REPEATABLE READ（默认） | 不可能 | 不可能 | 可能（InnoDB 通过锁解决当前读幻读） |
| SERIALIZABLE | 不可能 | 不可能 | 不可能 |

```
脏读
↓
读到未提交的数据

不可重复读
↓
同一条数据
前后两次读取结果不同

幻读
↓
同条件查询，其他事务提交了 INSERT（新增匹配行）
导致结果集里凭空多出/少了原本不存在的行
```

> [!tip] 不可重复读 vs 幻读的核心边界
> **不可重复读**针对"同一条记录的值变了"，根因是其他事务提交了 `UPDATE` / `DELETE`；**幻读**针对"结果集行数/集合变了"，根因是其他事务提交了 `INSERT`。两者不是一回事。

> [!question] RR 级别下如何解决幻读？
>
> - **快照读（普通 SELECT）**：
>
>   通过 MVCC 的 ReadView 解决，事务内读取一致。
> - **当前读（`SELECT ... FOR UPDATE` / `UPDATE` / `DELETE` / `INSERT` / `SELECT ... FOR SHARE`）**：
>
>   通过 Next-Key Lock 解决，锁住记录及间隙，阻止插入。

---

### 12.3 隔离级别的选择

- 生产环境默认使用 REPEATABLE READ（MySQL 默认），兼顾一致性和并发。  
- 对幻读要求极高的场景可考虑 SERIALIZABLE，但性能差。  
- 某些业务（如报表）可接受 RC，提高并发。

---

### 12.4 历史标记与字段冻结

**历史标记记录事件是否曾成功发生。** 如果首次成功就永久冻结某个字段，标记置位后，即使后来删除对应明细，字段也继续冻结。

> [!IMPORTANT]
> **用同一个 InnoDB 事务提交明细和标记。** 事件成功时两项一起生效，失败时回滚整个事务。 [MySQL 8.0 事务提交与回滚](https://dev.mysql.com/doc/refman/8.0/en/commit.html)

**冻结和修改通过同一条主记录的行锁协调**

- **触发冻结**：

  先用 `SELECT ... FOR UPDATE` 锁定并读取主记录，再写入明细和标记。
- **修改受保护字段**：

  把「尚未冻结」写进同一条 `UPDATE` 的 `WHERE` 条件，让判断与写入在同一条语句内完成。 [MySQL 8.0 锁定读](https://dev.mysql.com/doc/refman/8.0/en/innodb-locking-reads.html) · [InnoDB 语句加锁规则](https://dev.mysql.com/doc/refman/8.0/en/innodb-locks-set.html)

---

## 13. MVCC

怎么用两个会话观察到版本可见性差异见 [软件测试体系 4.5.2 同步起跑与检查最终状态](../../../../软件工程与计算机基础/软件测试/知识笔记/软件测试体系.md#452-同步起跑与检查最终状态)。

### 13.1 隐藏字段与 Undo 版本链

每行记录有隐藏列：

- `DB_TRX_ID`：最近修改的事务 ID  
- `DB_ROLL_PTR`：指向 Undo Log 的回滚指针  
- `DB_ROW_ID`：既无主键也无可用的全列 NOT NULL 唯一索引时，InnoDB 为聚簇索引生成的隐藏行 ID

**版本链**：不同事务修改同一行会形成 Undo Log 链：

```
行记录 → Undo1 (trx=100) → Undo2 (trx=90) → ...
```

> [!summary] Undo Log 与 Read View 的分工
> **Undo Log 是"历史仓库"**：只负责把每次修改前的旧版本通过 `roll_pointer` 串成版本链存起来，每个节点记录 `row_trx_id`（哪个事务改出的这一版），它本身**不决定**把哪版给用户。
>
> **Read View 是"安检规则"**：记录生成那一刻活跃的事务集合（`m_ids` 等），拿着这套规则顺着 Undo Log 版本链从新往旧逐个比对 `trx_id`，筛出对当前事务可见的那一版。

---

### 13.2 ReadView 结构

> [!note]
> **Read View** 可以先简单理解成：
> 事务进行一致性读时，用来判断“哪些版本的数据对我可见”的一个视图/判断依据。

```
ReadView {
  m_ids: 创建时活跃事务 ID 列表
  min_trx_id: 最小活跃事务 ID
  max_trx_id: 下一个可分配的事务 ID（不是最大活跃）
  creator_trx_id: 创建 ReadView 的事务 ID
}
```

**可见性判断**（先判断本事务自己产生的版本可见，再应用以下边界规则）：

- 行版本 `trx_id < min_trx_id` → 可见  
- `trx_id >= max_trx_id` → 不可见  
- `trx_id` 在 `m_ids` 中 → 不可见（活跃事务未提交）  
- 否则可见

**隔离级别差异**：

- RC：**每次执行普通 `SELECT`（快照读）时**重新生成一份新 ReadView，所以别的事务一提交就能看到新值。
- RR：事务内**第一次执行普通 `SELECT`（快照读）时**才生成 ReadView，之后整个事务复用这一份——**不是在 `BEGIN` / `START TRANSACTION` 时就生成**，这是面试高频坑。

> [!important] 特例：`START TRANSACTION WITH CONSISTENT SNAPSHOT;` 会在开启事务的那一刻立刻生成 ReadView，之后行为和普通 RR 一样复用。

---

### 13.3 一致性读与当前读

- **一致性读（快照读）**：
  普通 `SELECT` 不加行锁（但仍涉及元数据锁），读取**符合当前事务 Read View 的历史一致性版本**——不一定是此刻最新已提交的数据，而是顺着 Undo Log 版本链挑出来的、对本事务可见的那个版本。RC 每次生成新 ReadView，RR 事务内复用第一次的 ReadView。
- **当前读**：
  `SELECT ... FOR UPDATE`（加 X 锁）、`SELECT ... FOR SHARE`（加 S 锁）、`UPDATE`、`DELETE`、`INSERT`，读取**最新已提交版本并加锁**，防止其他事务在当前事务结束前修改/删除/插入匹配行。
- 两者可以混用，但需明确快照视图与当前版本不同，并考虑本事务自身修改的可见性。

---

### 13.4 RC vs RR 的 MVCC 差异

**RC 每次快照读生成新 ReadView**，能看到已提交的修改；**RR 事务内 ReadView 固定**，保证可重复读。但要注意：RR 的 ReadView 是**第一次快照读时才生成**，不是 `BEGIN` 时就有。

> [!example] 收口场景题
> RR 下，事务 A `BEGIN` 后还没执行任何查询，事务 B 把一行从 80 改成 90 并 COMMIT，A 这时才执行第一条 SELECT——A 查到的是 **90**。因为 A 第一次生成 ReadView 时 B 早已提交（B 的 trx_id 不在活跃列表里且小于 max_trx_id），ReadView 会判定 B 的版本对 A 可见。

---

## 14. 锁机制

并发场景下怎么验证锁真的生效、竞争窗口如何设计见 [软件测试体系 4.5.1 竞争窗口与数据库保护](../../../../软件工程与计算机基础/软件测试/知识笔记/软件测试体系.md#451-竞争窗口与数据库保护)。

> [!tip]
> **InnoDB 的锁行为与索引结构、查询条件密切相关**

> [!NOTE] **锁和事务解决的不是同一件事**
> `SELECT ... FOR UPDATE` 的行锁管**并发顺序**：两个人同时改同一条记录时依次处理，避免读到过期状态再做判断。事务管**一次业务变更的原子性**：状态更新与流水插入要么一起生效，要么一起撤销。两者要一起用，缺一个都会留下不一致（有锁无事务→前半成功后半失败；有事务无锁→并发覆盖）。

### 14.1 行锁/表锁/意向锁

**行锁**：

- `S`：共享读锁；`X`：排他写锁。
- 兼容：`S-S` 兼容；`S-X`、`X-X` 冲突。
- 加在索引记录上；无索引可能锁很多行。
- `SELECT ... FOR SHARE` 加 S；`FOR UPDATE`/`UPDATE`/`DELETE` 加 X；普通 `SELECT` 快照读通常不加锁。
- MySQL 8.4 执行 `SELECT ... FOR UPDATE` 需要 `SELECT` 权限，并至少具有 `UPDATE`、`DELETE`、`LOCK TABLES` 三项中的一项。[MySQL 8.4 锁定读](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html)

```
S锁
├── 我可以读
├── 其他事务可以读
└── 其他事务不能随意修改

X锁
├── 我可以读/修改
├── 其他事务不能获得冲突的锁
└── 其他事务修改这条数据通常需要等待
```

**表锁**：

- `LOCK TABLES ... READ/WRITE`：表级 S/X。
- DDL 主要用 MDL：DML 加 MDL 读锁，DDL 加 MDL 写锁，读写冲突。

**意向锁**：

- 表级，自动加：行 S 前加 `IS`，行 X 前加 `IX`。
- 作用：快速判断表锁能否加。
- `IS/IX` 互相兼容；表 `S` 与 `IX` 冲突；表 `X` 与所有冲突。

**补充**：

- 尽量走索引，避免锁范围扩大。
- 控制事务长度，降低死锁。

---

### 14.2 Record Lock / Gap Lock / Next-Key Lock

| 锁 | 作用对象 | 阻止 |
|----|----------|------|
| **Record Lock** | 单条**索引记录** | 锁住该记录 |
| **Gap Lock** | 索引记录之间的**间隙** | 阻止在间隙插入 |
| **Next-Key Lock** | **记录 + 前置间隙**（左开右闭） | 阻止插入和修改 |

RR 的范围锁定读常使用 Next-Key Lock；**完整唯一键等值命中可退化为记录锁**。锁定读通常应位于显式事务中，**锁随事务结束释放**。
**示例**：

```sql
-- 表 t(id INT PRIMARY KEY)，数据：1,5,10；事务 A
START TRANSACTION;
SELECT * FROM t WHERE id = 5 FOR UPDATE;
-- 完整唯一键等值命中已有记录时，仅对 id=5 加记录锁，不锁相邻间隙
COMMIT;
-- 非唯一索引、范围查询或唯一键未命中时，可能加间隙锁/临键锁，范围需结合计划验证
```

**陷阱**：

- Gap Lock 会导致并发插入阻塞，即使插入的记录和锁定记录无关。  
- RR 级别下普通 SELECT 不加锁，但 `FOR UPDATE` / `UPDATE` / `DELETE` 的锁类型取决于唯一性、命中情况与扫描范围，并非总为 Next-Key Lock。
- **未走索引的后果**：

  如果 `UPDATE/DELETE` 的 `WHERE` 条件**未命中任何索引**，InnoDB 会扫描聚簇索引，并对扫描到的每一条记录加 Next-Key Lock，产生大量行锁和间隙锁，**效果上类似表锁，阻塞大量并发**。
- **准确表述**：

  **未走索引的锁操作可能扫描大量记录并产生大量锁，造成类似表锁的阻塞效果**，但并非直接加表锁。

---

### 14.3 死锁排查与解决

**死锁日志**：

```sql
-- 查看死锁日志
SHOW ENGINE INNODB STATUS;
-- 查看 LATEST DETECTED DEADLOCK 部分
```

**系统表**：

```sql
SELECT * FROM information_schema.innodb_trx;
SELECT * FROM performance_schema.data_locks; -- MySQL 8.0
SELECT * FROM performance_schema.data_lock_waits;
-- MySQL 5.7 对应 information_schema.innodb_locks / innodb_lock_waits
```

**案例：交叉更新**：

```sql
-- 事务 A
BEGIN;
UPDATE account SET balance = balance - 100 WHERE id = 1;
UPDATE account SET balance = balance + 100 WHERE id = 2;

-- 事务 B
BEGIN;
UPDATE account SET balance = balance - 200 WHERE id = 2;
UPDATE account SET balance = balance + 200 WHERE id = 1;
```

产生循环等待，InnoDB 检测到后回滚其中一个事务。

**解决策略**：

- 事务中按相同顺序加锁  
- 减小事务粒度，缩短持有锁时间  
- 使用乐观锁替代悲观锁  
- 设置 `innodb_lock_wait_timeout`，避免无限等待  
- 应用层捕获死锁异常并自动重试

---

### 14.4 锁等待诊断体系

**查看当前所有锁**：

```sql
-- 读取样例数据用于对照，留意投影列与实际返回的值。
SELECT * FROM performance_schema.data_locks\G
```

**查看锁等待关系**：

```sql
-- 读取样例数据用于对照，留意投影列与实际返回的值。
SELECT * FROM performance_schema.data_lock_waits\G
```

**完整排查流程**：

```
接口慢 → 慢查询日志 → 发现 SQL 等待 → data_lock_waits 查看 WAITING 事务
→ innodb_trx 找到阻塞源事务 → 定位应用代码 → 优化事务范围/加锁顺序
```

**关键字段**：`ENGINE_TRANSACTION_ID`、`OBJECT_SCHEMA`、`INDEX_NAME`、`LOCK_TYPE`、`LOCK_MODE`、`LOCK_STATUS`。

---

### 14.5 生产案例：锁等待、死锁、长事务

- 监控 `data_lock_waits` 持续增长，告警通知。  
- 长事务通过 `innodb_trx` 的 `trx_started` 判断，超过阈值自动 kill 或通知。  
- 死锁不可避免，应用层必须处理重试逻辑，并记录日志方便分析。

---

### 14.6 锁与事务深度

#### 14.6.1 锁兼容矩阵

|  | IS | IX | S | X |
|--|----|----|---|---|
| IS | ✅ | ✅ | ✅ | ❌ |
| IX | ✅ | ✅ | ❌ | ❌ |
| S  | ✅ | ❌ | ✅ | ❌ |
| X  | ❌ | ❌ | ❌ | ❌ |

**Gap Lock 与 Gap Lock 之间兼容**（都是纯间隙锁），Next-Key Lock = Record + Gap，兼容性取决于组合。

#### 14.6.2 使用 sys.innodb_lock_waits 视图

```sql
-- 查看当前锁等待关系
SELECT * FROM sys.innodb_lock_waits;
```

比直接查 `performance_schema` 更直观，包含阻塞事务、等待事务、SQL 等。

#### 14.6.3 事务隐式提交场景

以下语句会隐式提交当前事务（即使未执行 COMMIT）：
- DDL（CREATE、ALTER、DROP 等）
- `LOCK TABLES` / `UNLOCK TABLES`
- `BEGIN` / `START TRANSACTION`
- LOAD DATA 仅对 NDB 等特定引擎有隐式提交情形，普通 InnoDB 导入不应一概如此理解

#### 14.6.4 Group Commit 原理

Binlog 组提交将多个事务的 Binlog 写入**合并为一次 fsync**，提升写入性能。Redo Log 也有组提交机制。**两个组提交协作保证 2PC 效率**。

---

# 第五篇 SQL 性能优化体系

## 15. MySQL 优化器

### 15.1 Cost Model 成本计算

MySQL 优化器基于成本选择执行计划，成本包括 IO 成本和 CPU 成本。

```sql
-- 查看 JSON 格式执行计划成本
EXPLAIN FORMAT=JSON
SELECT * FROM `order` WHERE user_id = 100 AND status = 'PAID';
```

下面截取一个表访问节点的 `cost_info` 作为示例。

> [!NOTE]
> `cost_info` 是优化器估算成本。结合实际执行计划对照，成本数值不等同于执行毫秒。

```json
{
  "cost_info": {
    "read_cost": "12.35",
    "eval_cost": "3.50",
    "prefix_cost": "15.85",
    "data_read_per_join": "5K"
  }
}
```

**字段含义**

- **`read_cost`**：访问该节点的估算读取成本。
- **`eval_cost`**：评估行的估算成本。
- **`prefix_cost`**：累计到该节点的估算成本。
- **使用注意**：

  优化器按成本模型比较候选执行计划。**单个节点的 `prefix_cost` 只描述计划的一部分**。[MySQL 优化器成本模型](https://dev.mysql.com/doc/refman/8.4/en/cost-model.html)

---

### 15.2 统计信息与直方图

**普通统计信息**：索引的 Cardinality，通过 `SHOW INDEX FROM t;` 查看。

**数据倾斜问题**：列数据分布不均时，仅靠普通统计信息无法精确评估过滤效果。

**Histogram 直方图（MySQL 8.0+）**：

```sql
-- 为 status 列创建直方图，100 个桶
ANALYZE TABLE `order` UPDATE HISTOGRAM ON status WITH 100 BUCKETS;

-- 查看直方图
SELECT * FROM information_schema.column_statistics
WHERE table_name = 'order' AND column_name = 'status';

-- 删除直方图
ANALYZE TABLE `order` DROP HISTOGRAM ON status;
```

**使用建议**：对区分度低、数据倾斜严重的列创建直方图；占用额外存储，不宜对所有列创建；数据频繁变更后需定期更新。

---

### 15.3 执行计划稳定性管理

MySQL 没有 Oracle 那种完整的 SQL Plan Baseline，但可以通过以下方式管理执行计划稳定性：

- **直方图**：优化倾斜列的行数估算。
- **不可见索引**：测试删除索引的影响，避免直接 DROP 导致执行计划退化。
- **优化器 Hint**：

  使用 `FORCE INDEX`、`USE INDEX`、`STRAIGHT_JOIN` 等临时固定计划。
- **持久化统计信息**：

  `innodb_stats_persistent=ON`，避免统计信息频繁变化。
- **`OPTIMIZER_TRACE`**：分析优化器决策，发现不稳定原因。
- **SQL 改写**：有时改写 SQL 比强制计划更稳定。

---

### 15.4 Optimizer Trace 分析

```sql
-- 开启 optimizer trace
SET optimizer_trace = 'enabled=on';
SELECT * FROM `order` WHERE user_id = 100;
SELECT * FROM information_schema.optimizer_trace\G
SET optimizer_trace = 'enabled=off';
```

输出包含 `considered_execution_plans`，展示每个候选路径的成本和行数，解释优化器为何选择某个索引。

---

### 15.5 优化器深度：为什么选全表扫描？

**基础原因**：统计信息错误、回表成本高、选择性不足、成本模型判断。

**深度分析**：

- 优化器通过 `mysql.innodb_index_stats` 中的 Cardinality 估算行数，如果该值因数据变更未更新，会误判。
- 对于二级索引，访问路径成本 = 索引范围扫描成本 + 回表成本（随机 IO）。当匹配行较多时全表扫描可能更优，切换点受行宽、缓存、IO 与统计信息影响，没有固定 20%~30% 阈值。
- 直方图缺失时，对倾斜列过滤率估算偏差大。
- `eq_range_index_dive_limit` 影响范围扫描的采样精度，超出后使用平均值估算。
- 可查看 `OPTIMIZER_TRACE` 确认具体成本对比，必要时用 `FORCE INDEX` 或调整统计信息。

---

## 16. EXPLAIN 深度分析

### 16.1 作用

`EXPLAIN` 用于查看 MySQL 优化器为 SQL 语句生成的 **执行计划**，是分析慢查询、验证索引是否生效的核心工具。

---

### 16.2 基本用法

```sql
-- 用执行计划核对访问类型、候选索引、实际索引和估算扫描行数。
EXPLAIN SELECT * FROM t_order WHERE user_id = 100;
```

- MySQL 8.0.18+ 支持 `EXPLAIN ANALYZE`（实际执行并返回耗时统计）。

---

### 16.3 输出列详解（最重要）

| 列名 | 含义 | 架构师关注点 |
|------|------|-------------|
| **id** | 查询块标识，不能把数值大小直接当作实际执行时间顺序 | 子查询/联合查询的执行顺序 |
| **select_type** | 查询类型：`SIMPLE`（简单查询）、`PRIMARY`（外层）、`SUBQUERY`、`DERIVED`（派生表）、`UNION`、`UNION RESULT` | 识别复杂查询是否可简化 |
| **table** | 当前访问的表（或别名、派生表名） | — |
| **partitions** | 匹配的分区（未分区显示 NULL） | 分区表查询是否裁剪 |
| **type** | **访问方法**（见下文），性能从好到差排序 | 结合实际扫描行数、查询语义和耗时评估，不能设置统一的 type 下限 |
| **possible_keys** | 可能使用的索引列表 | 判断是否有合适的索引候选 |
| **key** | **实际使用的索引** | 验证是否用上了预期索引 |
| **key_len** | 使用的索引字节长度（可推算用了联合索引的哪几列） | 检查最左前缀是否充分发挥 |
| **ref** | 与索引比较的对象（常量、列或函数） | 等值查询时的关联对象 |
| **rows** | **预估扫描行数**（越少越好） | 与 `filtered` 结合判断估算准确度 |
| **filtered** | 表条件过滤后预估保留百分比，不能单独认为越高越好 | 评估过滤效果，100% 表示全满足 |
| **Extra** | **额外信息**（见下文），包含是否覆盖索引、是否排序、是否用临时表等 | 关键优化线索 |

---

### 16.4 `type` 级别（性能从优到差）

| type | 解释 | 是否可接受 |
|------|------|-----------|
| `system` | 表只有一行（系统表或临时表） | ✅ 完美 |
| `const` | 主键或唯一索引等值匹配，**最多返回一行** | ✅ 完美 |
| `eq_ref` | JOIN 时使用主键或唯一索引，每驱动行匹配一行 | ✅ 很好 |
| `ref` | 非唯一索引等值匹配，可能多行(**根据某个值去索引里找**) | ✅ 较好 |
| `range` | 范围扫描（`>`、`<`、`BETWEEN`、`IN` 等）(**根据一个范围去索引里找**) | ✅ 可接受 |
| `index` | 全索引扫描（**扫描整个索引树**）(把这个索引整体扫一遍) | 需结合扫描量评估，覆盖索引的全扫描也可能合理 |
| `ALL` | 全表扫描(**没有合适的索引访问方式，扫整个表**) | 需结合表大小、过滤比例与实际耗时评估 |

> **评估原则**：type 是访问方法，不能单独给计划判优劣；全量统计或小表使用 ALL/index 也可能合理。结合真实行数、响应时间和业务容量判断。

---

### 16.5 `Extra` 常见信息解读

| Extra | 含义 | 优化方向 |
|-------|------|----------|
| `Using index` | **覆盖索引**，不回表，性能极佳 | 保持 |
| `Using where` | 存储引擎返回后，Server 层再过滤（非索引下推） | 尽量通过索引下推减少回表 |
| `Using index condition` | **索引下推（ICP）**，在存储引擎层提前过滤 | 好现象 |
| `Using temporary` | 使用了**临时表**（常由 `GROUP BY`/`DISTINCT` 无索引引起） | 为分组/去重列加索引 |
| `Using filesort` | 需要**额外排序**（未直接利用索引顺序；可在内存完成，并不必然写磁盘） | 为 `ORDER BY` 列加索引，避免排序 |
| `Using join buffer` | 使用 Hash Join/BKA 等连接缓冲策略，含义依版本与算法而异 | 结合实际成本评估，不能仅据此判错 |
| `Using union(...)` | 索引合并（同时用多个索引再合并） | 可能不如联合索引好，考虑优化 |
| `Using index for skip scan` | MySQL 8.0 索引跳跃扫描 | 可接受，但不如正常 `range` |
| `Using MRR` | 多范围读取，回表随机转顺序 | 好现象 |
| `Zero limit` | 查询 `LIMIT 0` | 无需关注 |
| `Impossible WHERE` | WHERE 条件永远为假 | 检查业务逻辑 |

---

### 16.6 结合 `key_len` 推算联合索引使用情况

`key_len` 显示使用的索引字节数，可判断联合索引中实际用到了哪几列。  
例如索引 `(a INT, b VARCHAR(10), c CHAR(2))`，不同字符集下长度不同，通过公式估算：

- 假设三列均为 NOT NULL，字符集 utf8mb4：`a` INT → 4 字节
- `b` 变长 + 字符集（如 utf8mb4 每字符 4 字节，最大 40 + 变长前缀 2 = 42）
- `c` CHAR(2) → 最大按 8 字节估算；可 NULL 列还需计 NULL 标志
实际 `key_len` 若为 **4**，说明只用了 `a`；若为 **46**，说明用了 `a` 和 `b`。

---

### 16.7 实战解读示例

```sql
-- 用执行计划核对访问类型、候选索引、实际索引和估算扫描行数。
EXPLAIN SELECT o.id, u.name 
FROM t_order o 
LEFT JOIN t_user u ON o.user_id = u.id 
WHERE o.status = 1 AND o.create_time > '2026-01-01';
```

**输出分析**：

- `type`：若 `o` 表为 `range`（create_time 有索引），`u` 表为 `eq_ref`（u.id 主键），则计划优秀。
- `Extra`：若 `o` 表出现 `Using index condition`（ICP），且 `u` 表无 `Using join buffer`，说明关联列有索引。
- `rows`：预估扫描行数是否与实际接近，若相差巨大考虑 `ANALYZE TABLE` 更新统计信息。

---

### 16.8 扩展命令

- **`EXPLAIN FORMAT=JSON`**：

  查看更详细的成本信息（`cost_info`）。
- **`EXPLAIN ANALYZE`**（8.0.18+）：实际执行并输出每个步骤的耗时，用于验证估算准确性。
- **`EXPLAIN FOR CONNECTION`**：

  查看某个正在执行的连接的执行计划（需权限）。

---

### 16.9 生产规范

- 上线前对关键 SQL 检查 EXPLAIN，并在合适环境比较实际耗时、扫描行数与结果正确性。
- ALL、index、Using temporary、Using filesort 都不是自动判错标志，小表或大比例统计时可能合理。
- EXPLAIN ANALYZE 会真实执行语句；在线环境使用前先评估负载。
- 统计信息显著偏离实际时，再评估 ANALYZE TABLE、直方图或计划干预。

---

## 17. 慢 SQL 优化流程

应用侧兜底的语句超时设置见 [MyBatis 进阶篇 10.3 MyBatis 语句超时控制](../../../../编程语言/JAVA/MyBatis/知识笔记/MyBatis进阶篇.md#103-mybatis-语句超时控制)。

### 17.1 发现问题 → 定位 SQL → EXPLAIN → 优化 → 验证

**流程**：

```
开启慢查询日志（long_query_time=1, log_queries_not_using_indexes=1）
→ 使用 pt-query-digest 分析
→ 定位高频慢 SQL
→ EXPLAIN / OPTIMIZER_TRACE 分析
→ 优化索引或改写 SQL
→ 回归测试验证
```

---

### 17.2 深分页优化

```sql
-- 慢：OFFSET 1000000 导致扫描大量行后丢弃
SELECT id, title FROM article ORDER BY id LIMIT 1000000, 20;

-- 优化1：记录上次位置，使用游标
SELECT id, title FROM article WHERE id > 1000000 ORDER BY id LIMIT 20;

-- 优化2：延迟关联，先取主键再回表
SELECT a.id, a.title
FROM article a
JOIN (SELECT id FROM article ORDER BY id LIMIT 1000000, 20) tmp ON tmp.id = a.id;
```

---

### 17.3 索引失效的 10 种场景

（见第二篇 6.1 完整表格）

**生产实践**：
- 定期分析慢查询日志，持续优化索引。  
- 上线前 SQL 审核，对照语义、扫描量和实际耗时验证访问路径。
- 使用 `pt-index-usage` 或 `sys.schema_unused_indexes` 发现冗余索引。

---

# 第六篇 MySQL 高并发架构设计

## 18. 热点数据问题

### 18.1 秒杀库存与热点行更新

```sql
-- 热点行更新：10000 个请求同时更新同一行，产生严重锁竞争
UPDATE stock SET count = count - 1 WHERE id = 1;
```

---

### 18.2 拆库存方案

将库存拆分为多个记录：

```
stock_0, stock_1, stock_2 ... stock_9
```

请求随机选择一个分片扣减，降低单行锁竞争。

```sql
-- 扣减某个库存分片，同时判断库存充足
UPDATE stock_0 SET count = count - 1 WHERE id = 1 AND count > 0;
```

**优点**：实现简单，数据库内解决。  
**缺点**：库存碎片，需要定期合并；库存总量判断复杂。

---

### 18.3 Redis 扣减 + 异步落库（含失败补偿）

使用 Redis 原子操作扣减库存（`DECR` / `Lua`），异步同步到数据库。

```
请求 → Redis 扣减 → 成功 → 发送 MQ（库存扣减流水）
                        ↓
                  消费者更新数据库库存
                        ↓ 失败重试
                  多次失败进入死信队列
                        ↓
                  补偿任务：回滚 Redis 库存 或 人工介入
```

**必须处理 Redis 成功但 DB 失败**的场景：

1. Redis 扣减成功后，发送 MQ 消息（库存扣减流水）。
2. 消费者更新数据库库存，若失败重试。
3. 若多次重试仍失败，进入死信队列，触发**补偿任务**：回滚 Redis 库存（加回）或人工介入。
4. 每日对账：对比 Redis 库存与 DB 库存，修复差异。
5. 数据库兜底：订单表唯一约束 + 库存表 `count > 0` 条件更新防超卖。

**优点**：Redis 单线程原子性，性能极高。  
**缺点**：数据一致性复杂，需处理 Redis 与 DB 最终一致，需设计补偿机制。

---

### 18.4 乐观锁方案

```sql
-- 使用 version 字段做乐观锁，更新时判断版本号
UPDATE stock
SET count = count - 1, version = version + 1
WHERE id = 1 AND version = 10 AND count > 0;
```

**优点**：通过版本条件检测冲突；InnoDB 实际 UPDATE 仍会加锁和等待，不能理解为数据库无锁。
**缺点**：冲突高时重试多，不适合超热点场景。

**Java 代码示例**：

```java
// 乐观锁扣减库存，带重试
public boolean deductStock(long productId, int quantity) {
    int retry = 3;
    while (retry-- > 0) {
        Stock stock = stockMapper.selectById(productId);
        if (stock.getCount() < quantity) return false;
        int affected = stockMapper.deductWithVersion(productId, quantity, stock.getVersion());
        if (affected == 1) return true;
    }
    return false;
}
```

**面试回答**：秒杀场景如何保证不超卖？数据库层面可用乐观锁、悲观锁、拆库存；高并发场景建议 Redis 原子扣减 + 数据库最终一致，配合限流和防重，并设计失败补偿和对账机制。

---

## 19. MySQL + Redis

旁路缓存的读写顺序与失效策略见 [Redis 4. Cache-Aside 旁路缓存](../../Redis.md#4-cache-aside-旁路缓存)。

### 19.1 Cache Aside Pattern

**读流程**：

```
查询缓存 → 未命中 → 查询DB → 写缓存
```

**写流程**：

```
更新DB → 删除缓存
```

> [!warning] 为什么不是先删除缓存再更新 DB？
> 并发场景下，线程A删除缓存后，线程B查询旧数据写回缓存，线程A再更新DB，结果**缓存中仍然是旧数据，产生脏缓存**。

---

### 19.2 缓存一致性（先更新 DB 再删除缓存）

先更新 DB 再删除缓存可能短暂不一致，但通过设置缓存过期时间兜底。

---

### 19.3 延迟双删

```java
// 延迟双删，降低缓存不一致窗口
public void updateOrder(Order order) {
    orderMapper.update(order);                    // 1. 更新数据库
    redisTemplate.delete("order:" + order.getId()); // 2. 删除缓存
    CompletableFuture.runAsync(() -> {
        try { Thread.sleep(1000); } catch (InterruptedException e) {}
        redisTemplate.delete("order:" + order.getId()); // 3. 延迟再次删除
    });
}
```

---

### 19.4 高并发架构设计

**万级 QPS 数据库架构**：

```
用户请求 → 负载均衡 → Redis 缓存集群 → 命中直接返回
                                    ↘ 未命中 → MySQL 集群（读写分离）
                                                  ↘ Binlog → MQ → ES/缓存/数仓
```

**关键组件**：缓存层、读写分离、Binlog 订阅、限流降级、数据隔离。

**热点 Key 缓存**：Redis + 本地缓存（Caffeine），防止缓存击穿（互斥锁/提前预热）。

**限流与降级**：接口限流（令牌桶/漏桶），降级非核心功能，熔断快速失败。

不要过度依赖缓存，数据一致性是难点。写后立即读需要路由到主库。

---

## 20. MySQL + MQ

### 20.1 异步化与最终一致性

设计模式：

- **事务消息**：本地事务 + MQ 事务消息，保证 DB 和 MQ 的一致性。  
- **本地消息表**：业务表 + 消息表在同一事务，后台定时扫描发送。  
- **Binlog 订阅**：通过 Canal 解耦。

**示例：本地消息表**：

```sql
-- 本地消息表，与业务表同库
CREATE TABLE order_msg (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  order_id BIGINT,
  msg_body TEXT,
  status TINYINT DEFAULT 0, -- 0 未发送 1 已发送
  created_at DATETIME
);
```

```java
// 创建订单和消息记录在同一事务中
@Transactional
public void createOrder(Order order) {
    orderMapper.insert(order);
    orderMsgMapper.insert(new OrderMsg(order.getId(), order.toJson(), 0));
    // 事务提交后，后台任务扫描 status=0 发送 MQ
}
```

---

### 20.2 Binlog Canal 同步

（见第三篇 11.3）

---

### 20.3 本地消息表与分布式事务

| 方案 | 原理 | 优点 | 缺点 |
|------|------|------|------|
| 2PC/XA | 两阶段提交 | 强一致 | 性能差，单点 |
| TCC | Try-Confirm-Cancel | 灵活，业务控制 | 侵入大，实现复杂 |
| 本地消息表 | 消息 + 本地事务 | 简单，可靠 | 需后台任务 |
| Seata AT | 自动生成回滚 SQL | 无侵入 | 性能有损耗 |

**选型建议**：优先避免跨库事务，通过消息驱动最终一致。核心业务可选用 TCC 或 Seata。

---

### 20.4 项目实战：订单/库存/评论系统

**订单系统**：

- 按 `user_id` 水平拆分 64 片，订单号雪花 ID。  
- 状态机：待支付 → 已支付 → 已发货 → 已完成；待支付可取消，支付后取消需结合退款等业务流程。
- 创建订单和扣库存通过本地消息表保证最终一致。  
- 查询优化：覆盖索引，商家订单可冗余或 ES。

**库存系统**：

- Redis 预扣减 + 异步落库 + 数据库兜底。  
- 防超卖：Lua 原子扣减，数据库 `count > 0` 条件更新。  
- 热点库存拆分多个 key。  
- 失败补偿和对账机制。

**评论系统**：

- 按内容 ID 水平分表，游标分页避免深分页。  
- 热门内容评论缓存或同步 ES。  
- 点赞数冗余原子更新。

---

### 20.5 分布式事务与一致性模式

#### 20.5.1 Saga 模式

Saga 将一个长事务拆分为多个本地事务，每个事务都有对应的补偿操作。如果某个步骤失败，则**按逆序执行补偿**。

适用场景：订单流程（下单、扣库存、支付、发货），隔离性要求不高。

#### 20.5.2 TCC 三大坑

1. **空回滚**：Try 未执行，Cancel 却执行了。需记录 Try 状态，允许空回滚。
2. **幂等**：Try、Confirm、Cancel 均需幂等，防止网络重试导致重复执行。
3. **悬挂**：

   Cancel 先于 Try 到达，导致 Try 后执行无法回滚。需要拒绝迟到的 Try。

#### 20.5.3 Seata AT 原理

AT 模式**自动生成反向 SQL 作为 undo log**，通过全局锁保证隔离。性能比 XA 好，但仍有性能损耗。

#### 20.5.4 XA 事务缺陷

- 同步阻塞，性能差。
- 单点故障，协调者宕机导致事务悬挂。
- 部分数据库不支持。

#### 20.5.5 可靠消息最终一致性完整实现

1. 生产者本地事务：业务操作 + 写入消息表。
2. 后台任务扫描消息表，发送 MQ，更新消息状态。
3. 消费者幂等消费，处理业务，返回 ACK。
4. 消息发送失败自动重试，超过次数进入死信，人工处理。

---

# 第七篇 MySQL 高可用与扩展

## 21. 主从复制

在 MyBatis 侧落地读写分离的路由方式见 [MyBatis 进阶篇 9.3 读写分离实现](../../../../编程语言/JAVA/MyBatis/知识笔记/MyBatis进阶篇.md#93-读写分离实现)。

### 21.1 三个线程与复制流程

| 线程 | 位置 | 职责 |
|------|------|------|
| Binlog Dump 线程 | 主库 | 读取 Binlog 并发送给从库 |
| I/O 线程 | 从库 | 接收 Binlog 写入 Relay Log |
| SQL 线程 | 从库 | 回放 Relay Log 中的事件 |

---

### 21.2 半同步复制与并行复制

**半同步复制**：正常启用时等待至少一个副本确认收到并持久化相应日志，再按等待点配置完成提交响应；ACK 不代表副本已应用事务，副本读取仍可能滞后，超时还可能退回异步模式。

**并行复制**：

- MySQL 5.6：按库级并行  
- MySQL 5.7：基于组提交的 `LOGICAL_CLOCK` 并行  
- MySQL 8.0：基于写集合的 `WRITESET` 并行

```sql
-- 设置并行复制类型和 worker 数量
SET GLOBAL slave_parallel_type = 'LOGICAL_CLOCK';
SET GLOBAL slave_parallel_workers = 4;
```

---

### 21.3 GTID 复制

**GTID（Global Transaction Identifier）是全局事务标识**，简化主从切换和故障恢复。每个事务有一个唯一 GTID，**从库通过 GTID 自动定位复制位置**，避免手动指定 binlog 文件和偏移量。

---

### 21.4 主从延迟原因与排查

**常见原因**：

- 主库大事务批量操作  
- 从库 SQL 线程单线程（未开并行复制）  
- 热点行更新导致从库锁等待  
- 网络带宽不足

> [!tip] 解决措施
>
> - 拆分大事务，小批量提交  
> - 开启并行复制，增加 workers  
> - 延迟敏感业务走主库  
> - 半同步保证日志接收确认，不能代替副本应用提速或自动消除读延迟

监控 `Seconds_Behind_Master`，设置告警阈值。

---

## 22. 高可用方案

### 22.1 MHA

MHA（Master High Availability）由管理节点和数据节点组成，可在主库故障时**自动完成故障切换，通常 10~30 秒内完成**。依赖 GTID 或 binlog 位置，需配合 VIP 或代理。

---

### 22.2 MGR 组复制

MySQL Group Replication 是**原生高可用方案**，基于 **Paxos 协议**的多主/单主模式，可配置一致性等待，自动选主；默认模式不能简单保证任意副本读取立即看到最新提交，但性能有一定开销。

---

### 22.3 ProxySQL / ShardingSphere

- **ProxySQL**：高性能代理，支持读写分离、查询路由、连接池。  
- **ShardingSphere**：

  Apache 顶级项目，支持 JDBC 和 Proxy 模式，可做分库分表和读写分离。  
- **MyCat**：老牌 Proxy 架构，功能全面。  
- **Vitess**：YouTube 开源，云原生大规模场景。

---

### 22.4 读写分离架构与容灾

**读写分离**：写请求走主库，读请求走从库，中间件路由。

**主从延迟解决方案**：
| 方案 | 说明 |
|------|------|
| 半同步复制 | 等待副本日志接收确认，不保证已回放或立即可读 |
| 并行复制 | 从库多线程回放，提升消费速度 |
| 业务容忍 | 延迟敏感查询强制走主库 |
| 缓存 | 读请求走缓存，降低从库压力 |
| 监控 | `Seconds_Behind_Master` 告警 |
| 拆分 | 延迟大的业务单独从库 |

Java 中使用路由注解或动态数据源，对实时性要求高的接口指定主库。

---

### 22.5 分布式中间件与高可用细节

#### 22.5.1 ShardingSphere-JDBC vs Proxy

|  | JDBC | Proxy |
|--|------|-------|
| 架构 | 客户端直连，无代理 | 独立代理层 |
| 性能 | 无额外网络跳转，性能高 | 多一跳，性能略低 |
| 运维 | 需在应用内配置 | 集中配置，运维方便 |
| 适用 | 同构语言，应用规模不大 | 多语言，集中治理 |

#### 22.5.2 MyCat / ProxySQL 高可用

- ProxySQL 通过管理平面配置读写分离，支持故障检测和自动切换。
- MyCat 通常配合 keepalived 实现 VIP 漂移。

#### 22.5.3 MHA 故障切换流程

1. Manager 检测到主库宕机。
2. 从所有从库中选出数据最新的作为新主库。
3. 应用差异日志（relay log）到新主库。
4. 其他从库重新指向新主库。
5. 切换 VIP 或通知应用。

#### 22.5.4 MGR 脑裂处理

MGR 使用 Paxos 协议，当网络分区时，**只有多数派（quorum）能继续写入，少数派自动进入只读状态**，防止脑裂。

#### 22.5.5 Orchestrator

用于拓扑管理和自动故障切换，比 MHA 更灵活，支持多主、级联复制，提供 Web UI 和 API。

---

### 22.6 云原生与新技术趋势

#### 22.6.1 Aurora / PolarDB 存算分离

- 计算层和存储层分离，存储层采用共享分布式存储。
- 主从切换快速（秒级），数据可靠性高（多副本）。
- 兼容 MySQL 协议，无需修改应用。

#### 22.6.2 TiDB / OceanBase 分布式数据库对比

| 特性 | TiDB | OceanBase |
|------|------|-----------|
| 兼容性 | MySQL 协议 | MySQL 协议 |
| 分布式事务 | Percolator 模型 | 原生分布式事务 |
| 适用场景 | HTAP，大规模 OLTP | 金融级高可用 |
| 扩展性 | 自动分片，弹性扩展 | 水平扩展，多租户 |

#### 22.6.3 Serverless MySQL

自动伸缩计算资源，按使用量计费，适合低频、弹性负载。

#### 22.6.4 MySQL HeatWave

Oracle 推出的 MySQL 分析加速引擎，内存列式存储，加速复杂查询。

---

## 23. 分库分表

ShardingSphere-JDBC 与 MyBatis 的协同配置与常见坑见 [MyBatis 深度篇 7.1 ShardingSphere-JDBC 与 MyBatis 的协同](../../../../编程语言/JAVA/MyBatis/知识笔记/MyBatis深度篇.md#71-shardingsphere-jdbc-与-mybatis-的协同)。

### 23.1 垂直拆分 vs 水平拆分

| 维度 | 垂直拆分 | 水平拆分 |
|------|----------|----------|
| 拆分方式 | 按业务域拆库拆表 | 按主键/分片键拆分行 |
| 解决问题 | 单库表过多、资源竞争 | 单表数据量过大 |
| 示例 | 用户库、订单库、商品库 | 订单表 `order_0` ~ `order_9` |

---

### 23.2 分片策略

- **Hash 分片**：`user_id % 32`，分布均匀，扩容难。  
- **Range 分片**：按时间分表，归档方便，热点集中。  
- **一致性哈希**：减少扩容迁移量，需虚拟节点。  
- **自定义路由**：按业务规则（地区、用户类型）分片。

**Sharding Key 选择**：查询频繁、分布均匀、稳定。

---

### 23.3 Sharding Key 选择与全局 ID 设计

- 雪花算法（时间戳 + 机器码 + 序列号）  
- 数据库号段（如美团 Leaf）  
- Redis INCR  
- UUID（不适合作为主键）

---

### 23.4 跨库 JOIN 与分页处理

| 方案 | 实现 |
|------|------|
| 字段冗余 | 避免 JOIN，直接查询单表 |
| 全局表 | 小表全量同步到每个库 |
| 应用层组装 | 分别查询多个库，Java 代码合并 |
| 数据同步 | 通过 Canal / DTS 将数据聚合到 ES、数仓 |

**分页查询**：单分片正常；跨分片需查询多个分片后合并排序，可用中间件支持或维护搜索索引（如 ES）。

---

### 23.5 数据迁移与平滑扩容

**双写切换**：

```
老库/老表 ← 应用双写 → 新库/新表
        ↓ 数据同步（Canal / DTS）
   校验数据一致性 → 切换读流量 → 下线老库
```

**扩容 4库→8库**：双写+历史数据迁移，或一致性哈希减少迁移量，或预分片（如一开始分 128 片）。

---

### 23.6 容量规划

| 指标 | 阈值参考 | 方案 |
|------|----------|------|
| 单表数据量 | > 1000 万行 | 分表 |
| 单库 QPS | > 2000~5000 | 分库 |
| 单库连接数 | > 1000 | 分库 / 读写分离 |
| IO 压力 | 磁盘 IO 利用率 > 70% | 读写分离 / 缓存 |
| 热点数据 | 单行更新 > 1000 TPS | 拆分 / Redis |

提前规划容量，**先做读写分离和缓存缓解，再逐步拆分**。分库分表后**避免跨库事务，尽量本地事务+最终一致**。

---

### 23.7 数据一致性校验

#### 23.7.1 pt-table-checksum

```bash
# 校验主从数据一致性
pt-table-checksum --host=127.0.0.1 --user=root --password=xxx --databases=test
```

生成校验结果，发现不一致时用 `pt-table-sync` 修复。

#### 23.7.2 pt-table-sync

```bash
# 打印修复 SQL（不执行）
pt-table-sync --print --host=127.0.0.1 --user=root --password=xxx D=test,t=user

# 执行修复
pt-table-sync --execute --host=127.0.0.1 --user=root --password=xxx D=test,t=user
```

#### 23.7.3 分库分表数据一致性校验

在双写切换中，可定期对比源库和目标库的摘要值（如 `CRC32` 或 `MD5` 分组聚合），或使用数据同步工具自带校验（如 Canal 的校验功能）。

---

# 第八篇 MySQL 生产运维与故障排查

## 24. 监控与告警体系

从指标到告警规则的落地写法见 [Prometheus 6. 加一条可解释的告警](../../Prometheus+Grafana.md#6-加一条可解释的告警)。

### 24.1 关键指标

- CPU、内存、磁盘 IO  
- 连接数（`Threads_connected`、`Threads_running`）  
- 慢查询数、锁等待数  
- 主从延迟（`Seconds_Behind_Master`）  
- Buffer Pool 命中率：`1 - ΔInnodb_buffer_pool_reads / ΔInnodb_buffer_pool_read_requests`，同一采样窗口且分母大于 0

---

### 24.2 SQL 审核与线上治理

**流程**：

```
慢日志 / 性能监控 → pt-query-digest / 自研采集 → SQL 排名与趋势
→ EXPLAIN 分析 → 优化方案 → 回归测试 → 上线验证
```

**SQL Review 与发布前检查**：

- 使用 Yearning、Archery 集成 CI/CD。  
- 规则：禁止 `SELECT *`、必须有索引、禁止深分页、DDL 需走 Online 流程等。  
- 对关键查询保留 EXPLAIN 并对照实际负载验证，不把 ALL/index 一律视为错误。
- 自动索引检测：`pt-index-usage`、`sys.schema_unused_indexes`。

---

### 24.3 参数调优与内存管理

#### 24.3.1 多实例 Buffer Pool

```ini
# MySQL 8.0 配置示例：减少 Buffer Pool 争用，需结合内存规模
# 在 MySQL 8.0 配置文件的 [mysqld] 中设置并重启：
[mysqld]
innodb_buffer_pool_instances=8
# 不是动态变量，不能 SET GLOBAL；实例数按内存与负载选择，不必等于 CPU 核数
```

要求 `innodb_buffer_pool_size` **>= 1GB** 才能生效。

#### 24.3.2 会话级内存参数

| 参数 | 作用 | 建议值 |
|------|------|--------|
| `sort_buffer_size` | 排序缓冲区 | 256KB~2MB，按需调整 |
| `join_buffer_size` | JOIN 缓冲区 | 256KB~4MB |
| `read_rnd_buffer_size` | 随机读缓冲区 | 256KB~1MB |
| `tmp_table_size` | 内存临时表大小 | 16MB~64MB |
| `max_heap_table_size` | MEMORY 表最大大小 | 与 tmp_table_size 一致 |

#### 24.3.3 IO 相关

- `innodb_io_capacity`：后台刷新脏页的 IOPS 基准，普通 SSD 设 200~2000。
- `innodb_io_capacity_max`：最大 IOPS，通常为 capacity 的 2 倍。
- `innodb_flush_method`：推荐 `O_DIRECT`，避免双缓存。

#### 24.3.4 日志与一致性组合

| 场景 | `innodb_flush_log_at_trx_commit` | `sync_binlog` |
|------|----------------------------------|---------------|
| 金融核心（安全第一） | 1 | 1 |
| 互联网业务（性能优先） | 2 | 1 或 2 |
| 允许少量丢失（日志） | 0 | 0 |

#### 24.3.5 binlog_row_image

- `FULL`：记录所有列，最安全。
- `MINIMAL`：只记录主键和变更列，减少日志量，适合 Canal 同步。

#### 24.3.6 max_connections 与连接池配比

```
每个应用实例的连接池上限 ≲ (数据库 max_connections - 管理及其他应用预留) / 本应用实例数
```

预留约 10% 给管理连接，避免连接耗尽。

---

### 24.4 数据库压测与容量评估

#### 24.4.1 sysbench 使用

```bash
# 准备数据
sysbench oltp_read_write --mysql-host=127.0.0.1 --mysql-user=root --mysql-password=xxx \
 --mysql-db=test --tables=10 --table_size=100000 prepare

# 运行压测
sysbench oltp_read_write --mysql-host=127.0.0.1 --mysql-user=root --mysql-password=xxx \
 --mysql-db=test --tables=10 --table_size=100000 --threads=100 --time=60 run

# 清理
sysbench oltp_read_write --mysql-host=127.0.0.1 --mysql-user=root --mysql-password=xxx \
 --mysql-db=test --tables=10 --table_size=100000 cleanup
```

关注指标：TPS（事务/秒）、QPS（查询/秒）、95% 延迟。

#### 24.4.2 容量估算模型

**两个估算前提**

- **CPU 上限的估算前提**：

  只有把 1ms 明确为每条 SQL 的 CPU 服务时间且 CPU 为唯一瓶颈时，16 核才可用 `16 / 0.001` 粗估上限。**不能直接用平均响应时间推算 QPS 或统一打折**；应通过代表性压测测量 CPU、IO、锁与尾延迟。
- **每事务 IO 的估算前提**：

  每事务实际 IO 受缓存命中、redo/binlog 刷盘、组提交、读写比例和存储配置影响，**应实测每事务 IO 与存储延迟，不能统一按 2 次计算**。

---

### 24.5 团队规范与治理

#### 24.5.1 数据库设计规范

- 表名、字段名统一小写+下划线，如 `user_id`。
- 主键统一 `BIGINT UNSIGNED AUTO_INCREMENT` 或雪花 ID。
- 必备字段：`id`、`create_time`、`update_time`。
- 索引命名：`idx_表名_字段`、`uk_表名_字段`。

#### 24.5.2 SQL 上线流程

1. 开发提交 SQL 工单（含 EXPLAIN 截图）。
2. DBA 或审核工具自动检查（Yearning/Archery）。
3. 审批通过后，定时执行或灰度执行。
4. 执行后监控慢查询、锁等待。

#### 24.5.3 元数据管理

使用工具（如 Flyway、Liquibase）管理表结构变更，版本化脚本，可回溯。

#### 24.5.4 慢查询治理平台

Yearning、Archery 开源平台可集成 SQL 审核、工单、执行、审计，实现全流程管控。

---

## 25. 故障排查方法论

### 25.1 CPU 100% 排查

**排查流程**：

```
监控发现 CPU 100% → SHOW FULL PROCESSLIST 查看活跃连接
→ 找到执行时间长的 SQL → EXPLAIN 分析
→ 定位全表扫描 / 索引失效 / 大事务
```

> [!warning] 常见原因
> SQL 未走索引全表扫描；大量并发复杂 SQL；大事务导致锁等待、Buffer Pool 污染。

> [!success] 解决
> 紧急限流、KILL 慢查询；长期优化 SQL、添加索引、拆分大事务。

---

### 25.2 磁盘增长排查

**排查流程**：

```
磁盘使用率告警 → df -h → 查看数据目录 → 检查 undo 表空间 / binlog / 大表
```

**常见原因**：

- 数据增长：大表无归档  
- Undo 膨胀：长事务导致 undo 无法 purge  
- Binlog 堆积：从库延迟或未及时清理  
- 临时表空间膨胀

**解决**：

- 归档历史数据  
- 找出长事务并回滚，监控 `History list length`  
- 设置 `binlog_expire_logs_seconds`  
- 限制临时表空间

---

### 25.3 主从延迟排查

（见 21.4）

---

### 25.4 数据库连接耗尽

**排查流程**：

```
应用报错无法获取连接 → 查看数据库连接数 → SHOW STATUS LIKE 'Threads_connected'
→ 查看慢 SQL / 锁等待 → 查看连接池配置
```

**常见原因**：

- 慢 SQL 导致连接占用时间过长  
- 锁等待导致连接堆积  
- 连接池配置过小  
- 数据库 `max_connections` 过小

**解决**：

- 优化慢 SQL  
- 合理配置连接池（不超过 `max_connections` 的 80%）  
- 设置只读 SELECT 的 `max_execution_time`（不限制整个事务或一般 DML），配合事务超时监控

---

### 25.5 大表 DDL 与 Online DDL

**风险**：传统 `ALTER TABLE` 会锁表；大表（千万级）可能耗时数小时。

**Online DDL**（支持并发 DML 的操作仍需元数据锁，开始/结束阶段可能等待或阻塞）：

```sql
-- 请求支持并发读写的索引创建；不支持时会报错，仍需评估 MDL、IO 与复制延迟
ALTER TABLE `order` ADD INDEX idx_user_id (user_id), ALGORITHM=INPLACE, LOCK=NONE;
```

**生产最佳实践**：按条件选择原生 Online DDL、pt-online-schema-change 或 gh-ost；工具也有元数据锁、切表和复制负载限制，不能承诺零阻塞。

---

## 26. 备份恢复体系

备份文件与容器卷一起编排的做法见 [CI/CD 十二、Docker Compose 部署与回滚](../../../DevOps/CI-CD.md#十二docker-compose-部署与回滚)。

### 26.1 备份类型与工具

| 类型 | 工具 | 特点 | 适用 |
|------|------|------|------|
| 逻辑全量 | `mysqldump` | 导出 SQL 文本，可读，速度慢 | 小库、跨版本迁移 |
| 物理全量 | `xtrabackup` / `mysqlbackup` | 物理文件拷贝，速度快，在线 | 大库生产备份 |
| 增量 | Binlog / xtrabackup | 只备份变更 | 减少备份时间和空间 |
| 快照 | 云盘快照 / LVM 快照 | 快速，依赖存储 | 云环境快速恢复 |

---

### 26.2 PITR 时间点恢复

**恢复流程**：

```
恢复最近全量备份 → 应用增量备份 → 回放 Binlog 直到故障前时间点
```

**Binlog 回放**：

```bash
# 回放指定时间段的 binlog
mysqlbinlog --start-datetime="2025-01-01 00:00:00" \
            --stop-datetime="2025-01-02 12:00:00" \
            mysql-bin.000010 | mysql -u root -p
```

---

### 26.3 备份策略与恢复演练

- 全量备份频率：每天或每周一次。  
- 增量备份：实时 Binlog 归档。  
- 备份保留：全量保留 2 周，Binlog 保留 7 天以上。  
- 定期恢复演练，确保备份可用。

---

### 26.4 备份与恢复强化

#### 26.4.1 Clone 插件备份

```sql
-- 克隆到本地目录
CLONE LOCAL DATA DIRECTORY = '/backup/clone_20240101';
```

#### 26.4.2 备份加密

xtrabackup 支持 `--encrypt=AES256 --encrypt-key-file`，保护备份文件安全。

#### 26.4.3 PITR 自动化脚本

编写 shell 脚本：
1. 每周全量备份（xtrabackup）
2. 每日增量备份（xtrabackup --incremental）
3. 实时备份 binlog
4. 恢复时自动组合全量+增量+binlog

#### 26.4.4 误删除恢复工具

- **binlog2sql**：解析 binlog 生成回滚 SQL。
- **MyFlash**：美团开源的 binlog 回滚工具，速度快。

```bash
# 使用 binlog2sql 生成回滚语句
python binlog2sql.py -h127.0.0.1 -uroot -pxxx -dtest -tuser --start-file='mysql-bin.000010' --start-position=123 --stop-position=456 --flashback
```

---

## 27. 安全与运维

最小权限、凭据泄露这类风险怎么回归验证见 [软件测试体系 5.4 安全回归与业务权限](../../../../软件工程与计算机基础/软件测试/知识笔记/软件测试体系.md#54-安全回归与业务权限)。

### 27.1 权限管理

**MySQL 实例中的账号由 `'用户名'@'来源主机'` 标识。** 认证信息属于该账号，访问哪些库和表由授权决定。下面以本地连接和已有的 `school` 库为例，为应用账号授予该库的 CRUD 权限。 [MySQL 账号命名](https://dev.mysql.com/doc/refman/8.0/en/account-names.html) · [MySQL 账号与授权](https://dev.mysql.com/doc/refman/8.0/en/creating-accounts.html)

```sql
-- 创建应用专用账号，只授予必要权限
CREATE USER 'app_user'@'localhost' IDENTIFIED BY '替换为实际密码';
GRANT SELECT, INSERT, UPDATE, DELETE ON school.* TO 'app_user'@'localhost';
```

**权限管理的五个要点**

- **建库与业务读写分离**：

  `CREATE USER` 建立登录身份和认证方式，`GRANT` 授予它执行业务操作的权限。建库、建表和结构迁移由管理账号执行，应用使用权限受限的账号读写业务数据。这样，应用误操作的影响范围受账号授权约束。 [MySQL `CREATE USER`](https://dev.mysql.com/doc/refman/8.0/en/create-user.html)

- **库级授权中的下划线**：

  当 `@@GLOBAL.partial_revokes` 为 `OFF`（`0`）时，库级 `GRANT` 中未转义的 `_` 和 `%` 可作通配符。要精确授权给 `app_dev`，将 `ON` 目标写成 `` `app\_dev`.* ``。该变量为 `ON`（`1`）时，未转义的库名按字面匹配。JDBC URL 和 `USE` 仍使用实际库名 `app_dev`。 [MySQL `GRANT`](https://dev.mysql.com/doc/refman/8.0/en/grant.html) · [MySQL `partial_revokes`](https://dev.mysql.com/doc/refman/8.0/en/partial-revokes.html)

- **核对当前身份与授权**：

  直接在会话中执行 `SELECT USER(), CURRENT_USER(), DATABASE();`，依次查看客户端提供的用户名和连接来源、服务器匹配到的账号、当前选中的库。用 `SHOW GRANTS;` 核对当前账号的授权。对于密码认证，授权表保存的是验证信息。忘记密码时可由有权限的管理员用 `ALTER USER` 重置。 [MySQL 信息函数](https://dev.mysql.com/doc/refman/8.0/en/information-functions.html) · [MySQL 授权表](https://dev.mysql.com/doc/refman/8.0/en/grant-tables.html) · [ALTER USER](https://dev.mysql.com/doc/refman/8.0/en/alter-user.html)

- **核对现有账号的授权**：

  有权读取系统授权表的管理员可用 `SELECT User, Host FROM mysql.user;` 列出账号，再将两列原样填入 `SHOW GRANTS FOR`。例如 `dev` 对应的 `Host` 是 `%`，就执行 `SHOW GRANTS FOR 'dev'@'%';`。这里的 `%` 是来源主机通配符。核对目标库时，查看输出中的权限和 `ON` 适用范围，有角色授权时也核对角色的权限。 [MySQL 账号命名](https://dev.mysql.com/doc/refman/8.0/en/account-names.html) · [MySQL `SHOW GRANTS`](https://dev.mysql.com/doc/refman/8.0/en/show-grants.html)

- **`GRANT USAGE` 的含义**：

  `SHOW GRANTS` 中的 `GRANT USAGE ON *.*` 表示该条记录未授予全局权限。账号的库级或表级操作权限看对应的其他授权记录。 [MySQL `USAGE`](https://dev.mysql.com/doc/refman/8.0/en/privileges-provided.html#priv_usage)

**三条红线**

- 应用账号不要有 DDL 权限。  
- 生产环境禁止使用 root 直连。  
- 定期审计账号权限。

---

### 27.2 数据脱敏与加密

- 敏感字段加密存储，查询时脱敏显示。  
- 使用 `AES_ENCRYPT` / 应用层加密。  
- 加密字段无法直接范围查询，需额外索引或哈希。  
- 启用 SSL/TLS 加密传输。

```sql
-- 脱敏示例：手机号中间四位用星号替代
SELECT CONCAT(LEFT(mobile,3), '****', RIGHT(mobile,4)) FROM user;
```

---

### 27.3 SQL 审计

- 使用 MySQL Enterprise Audit 或 ProxySQL 记录 SQL。  
- 记录所有 DDL/DCL 和敏感 DML。  
- 定期分析审计日志，发现异常访问。

---

# 第九篇 架构师面试体系

## 28. 原理问题

### 28.1 索引原理

**Q1：为什么用 B+ 树而不选 Hash、B 树、红黑树？**：

- Hash 不支持范围、排序、最左前缀。  
- B 树非叶子存储数据，扇出小，树高。  
- 红黑树二叉，树高过高。  
- B+ 树数据只存叶子，扇出大，树高低，范围查询高效。

**Q2：聚簇索引和二级索引存储有什么区别？**：

**聚簇索引叶子节点存完整行，二级索引叶子节点存主键值**。通过二级索引查询非索引列需要**回表**。

**Q3：为什么优化器选全表扫描？**：

**基础原因**：统计信息错误、回表成本高、选择性不足、成本模型。  
**深度分析**：

- 优化器通过 `mysql.innodb_index_stats` 中的 Cardinality 估算行数，如果该值因数据变更未更新，会误判。
- 对于二级索引，访问路径成本 = 索引范围扫描成本 + 回表成本（随机 IO）。当匹配行较多时全表扫描可能更优，切换点受行宽、缓存、IO 与统计信息影响，没有固定 20%~30% 阈值。
- 直方图缺失时，对倾斜列过滤率估算偏差大。
- `eq_range_index_dive_limit` 影响范围扫描的采样精度，超出后使用平均值估算。
- 可查看 `OPTIMIZER_TRACE` 确认具体成本对比，必要时用 `FORCE INDEX` 或调整统计信息。

---

### 28.2 事务与 MVCC

**Q4：RR 级别下幻读如何解决？**：

MVCC 解决快照读，Next-Key Lock 解决当前读。

**Q5：MVCC 能彻底解决幻读吗？**：

不能，当前读需锁。

**Q6：长事务有什么危害？**：

Undo 膨胀、锁持有、主从延迟。

---

### 28.3 日志系统

**Q7：Redo Log 和 Binlog 区别？**  
**引擎层物理日志 vs Server 层逻辑日志；循环写 vs 追加写；崩溃恢复 vs 主从复制**。

**Q8：为什么需要两阶段提交？**  
保证 Redo 和 Binlog 一致，避免主从数据不一致。

**Q9：Purge 线程的作用？**  
清理 Undo 和删除标记记录，释放空间。

---

### 28.4 锁机制

**Q10：死锁如何排查和避免？**  
`SHOW ENGINE INNODB STATUS`，**统一加锁顺序，缩短事务**。

**Q11：锁兼容矩阵是怎样的？**  
|  | IS | IX | S | X |
|--|----|----|---|---|
| IS | ✅ | ✅ | ✅ | ❌ |
| IX | ✅ | ✅ | ❌ | ❌ |
| S  | ✅ | ❌ | ✅ | ❌ |
| X  | ❌ | ❌ | ❌ | ❌ |

Gap Lock 与 Gap Lock 之间兼容，Next-Key Lock = Record + Gap，兼容性取决于组合。

---

## 29. SQL 优化问题

### 29.1 索引失效场景

**Q12：什么情况下索引失效？**  
前导通配符、列上的函数或运算、隐式转换、联合索引前缀不匹配等可能影响索引使用，需结合具体查询判断；**`OR`、`NOT IN`、`IS NULL` 不是天然的索引失效条件**，优化器也可能因成本选择全表扫描。**用 `EXPLAIN` 核对实际执行计划，不要仅凭 SQL 关键字判断**。

---

### 29.2 慢 SQL 定位与优化

**Q13：如何定位慢 SQL？**  
慢日志、pt-query-digest、EXPLAIN、OPTIMIZER_TRACE。

**Q14：如何优化深分页？**  
游标分页、延迟关联。

---

### 29.3 优化器选择错误分析

**Q15：如何判断优化器选择错误？**  
对比 `EXPLAIN` 中预估行数与实际行数，若**差异大说明统计信息不准**；可通过 `FORCE INDEX` 测试实际性能，必要时使用 `OPTIMIZER_TRACE` 查看优化过程。

---

## 30. 架构设计问题

### 30.1 千万级订单表设计

- 按 `user_id` 水平拆分 64 片，订单号雪花 ID。  
- 状态机，事件驱动。  
- 创建订单和扣库存通过本地消息表保证最终一致。  
- 查询走分片键，覆盖索引。

---

### 30.2 秒杀库存设计

- Redis 预扣减 + 异步落库 + 数据库兜底。  
- Lua 原子扣减，`count > 0` 条件更新。  
- 热点库存拆分。  
- 失败补偿和对账机制。

> [!example] 全链路深度回答
>
> 1. **前端**：按钮防重复点击，验证码，限流。
> 2. **网关**：令牌桶限流，阻止大部分无效请求。
> 3. **Redis 预扣减**：
>
>    将库存预热到 Redis，使用 Lua 脚本原子判断并扣减，返回结果。
> 4. **异步下单**：扣减成功后，发送 MQ 创建订单，异步更新数据库库存。
> 5. **数据库兜底**：
>
>    订单表**唯一约束（用户+商品）防止重复下单**，库存表 **`count > 0` 条件更新防止超卖**。
> 6. **失败补偿**：
>
>    Redis 成功但 DB 失败时，通过 **MQ 重试、死信队列、补偿任务回滚 Redis 库存**。
> 7. **对账**：定时对账 Redis 和数据库库存，修复差异。
> 8. **热点隔离**：库存分片或热点 key 单独缓存。

---

### 30.3 缓存一致性方案

**Cache Aside，先更新 DB 再删缓存**，延迟双删或 Binlog 订阅。

---

### 30.4 分布式事务选型

根据业务一致性要求：**强一致选 XA，最终一致选本地消息表或 TCC**。**尽量通过架构设计避免分布式事务**。

**补充**：

- Saga 模式适用于长事务补偿。
- TCC 需处理空回滚、幂等、悬挂。
- Seata AT 自动生成回滚 SQL，但性能有损耗。

---

### 30.5 真实项目设计题

**订单系统**：按 `user_id` 分片，雪花 ID，本地消息表保证最终一致。  
**库存系统**：Redis 预扣减 + 异步落库，防超卖，失败补偿。  
**评论系统**：按内容 ID 分表，游标分页，冷热分离。

---

核对依据：[InnoDB 锁](https://dev.mysql.com/doc/refman/8.0/en/innodb-locking.html)、[Online DDL 的版本限制](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html)、[聚合函数](https://dev.mysql.com/doc/refman/8.0/en/aggregate-functions.html)、[正则表达式](https://dev.mysql.com/doc/refman/8.0/en/regexp.html)。
