# JavaWeb 极简前置笔记（为 SpringMVC 铺路）

> [!IMPORTANT]
> 浏览器/App发HTTP请求，先到Tomcat（Web容器），Tomcat把请求交给Servlet处理，而SpringMVC本质上就是一个封装好的“超级Servlet”，帮你自动做路由和数据绑定，让你不用手写繁琐的Servlet代码

---

## 1. HTTP 协议（接口开发只看这些）

### 1.1 请求 / 响应结构

#### 1.1.1 HTTP 请求报文（POST 方法，提交 JSON）

- **请求**：由**请求行**（方法 + URL）、**请求头**（额外信息，如数据格式）、**请求体**（传的数据）组成

```http
POST /api/user HTTP/1.1                              ← 请求行：方法 + URL
Host: example.com                                    ← 请求头：目标主机
Content-Type: application/json                       ← 请求头：数据格式（JSON）
Content-Length: 35                                   ← 请求头：请求体长度（字节）
User-Agent: Mozilla/5.0 (compatible; MyClient/1.0)   ← 请求头：客户端信息

{                                                    ← 空行（必须），下面是请求体
  "name": "张三",                                    ← JSON 数据，符合笔记 1.4
  "age": 20
}
```

#### 1.1.2 HTTP 响应报文（创建成功，状态码 200）

- **响应**：由**状态行**（状态码）、**响应头**、**响应体**（返回的数据）组成

```http
HTTP/1.1 200 OK                                     ← 状态行：版本 + 状态码 + 短语
Date: Mon, 08 Jun 2026 07:30:00 GMT                 ← 响应头：日期
Content-Type: application/json                      ← 响应头：返回的数据格式
Content-Length: 52                                  ← 响应头：响应体长度
Server: Apache-Coyote/1.1                           ← 响应头：服务器信息

{                                                    ← 空行，下面是响应体
  "code": 200,
  "message": "用户创建成功",
  "userId": 12345
}
```

> [!TIP]
> 接口开发中，我们主要关心请求方式、路径、携带的 JSON 数据，以及返回的状态码和 JSON

---

### 1.2 常用方法

- **GET**：从服务器**拿**数据，参数拼在 URL 后面
- **POST**：**提交**新数据，参数放在请求体里（通常用 JSON）

> 后续 SpringMVC 里用 `@GetMapping` / `@PostMapping` 就是基于它们

---

### 1.3 ==**最常用状态码**==

> [!important] HTTP 状态码的首位表示类别。
> - **`1xx` 表示临时响应**
> - **`2xx` 表示成功**
> - **`3xx` 用于重定向及缓存验证**
> - **`4xx` 表示客户端错误**
> - **`5xx` 表示服务端错误**
> [RFC 9110 §15](https://www.rfc-editor.org/rfc/rfc9110.html#section-15)

Spring 的 `org.springframework.http.HttpStatus` 用**枚举常量表示 HTTP 状态**。`HttpStatus.CONFLICT` 对应 `409 Conflict`，调用 `.value()` 得到数字 `409`。`ResponseEntity` 可**直接设置响应状态**，`ResponseStatusException` 可把状态交给 Spring MVC 的异常处理流程。响应体中的业务 `code` 由接口契约另行定义。[Spring HttpStatus API](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/http/HttpStatus.html) · [Spring ResponseStatusExceptionResolver API](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/web/servlet/mvc/annotation/ResponseStatusExceptionResolver.html)

#### 1.3.1 ==**2xx 成功**==

| 状态码 | `HttpStatus` 常量 | 含义 |
| --- | --- | --- |
| `200` | `OK` | **请求成功**，服务端可按接口约定返回资源或处理结果 |
| `201` | `CREATED` | 资源已创建，可用 `Location` 指明新资源地址 |
| `202` | `ACCEPTED` | 请求已受理，处理尚未完成 |
| `204` | `NO_CONTENT` | 成功且无响应体，响应头仍可携带资源元数据 |

#### 1.3.2 ==**3xx 重定向与缓存**==

| 状态码 | `HttpStatus` 常量 | 含义 |
| --- | --- | --- |
| `301` / `302` | `MOVED_PERMANENTLY` / `FOUND` | 永久 / 临时重定向，客户端跟随 `Location` 时可将 `POST` 改为 `GET` |
| `304` | `NOT_MODIFIED` | 缓存可复用，条件请求确认资源的表示未变化 |
| `307` / `308` | `TEMPORARY_REDIRECT` / `PERMANENT_REDIRECT` | 临时 / 永久重定向，客户端自动跟随 `Location` 时保留原请求方法 |

#### 1.3.3 ==**4xx 客户端错误**==

| 状态码 | `HttpStatus` 常量 | 含义 |
| --- | --- | --- |
| `400` | `BAD_REQUEST` | **请求参数有误**，请求报文、参数格式或字段校验有误 |
| `401` | `UNAUTHORIZED` | **未通过身份认证**，请求缺少有效的身份认证凭据 |
| `403` | `FORBIDDEN` | **拒绝访问**，服务端理解请求但拒绝执行，常见于**权限不足** |
| `404` | `NOT_FOUND` | **未找到资源**，目标资源不存在，或服务端选择隐藏其存在 |
| `405` | `METHOD_NOT_ALLOWED` | 方法不允许，目标资源不支持当前请求方法，`Allow` 头列出支持的方法 |
| `406` | `NOT_ACCEPTABLE` | 响应格式不匹配，服务端无法按 `Accept` 等请求头提供客户端可接受的响应 |
| `409` | `CONFLICT` | 资源状态冲突，请求与目标资源的当前状态冲突，适用于已确认的业务唯一键冲突 |
| `415` | `UNSUPPORTED_MEDIA_TYPE` | 请求格式不支持，服务端不支持请求体的格式或内容编码 |
| `429` | `TOO_MANY_REQUESTS` | **请求过多**，请求频率触发限流，响应带有 `Retry-After` 时可按该值等待后重试 |

`406` 关注客户端能接收的响应格式，`415` 关注服务端能处理的请求格式。`429` 表示请求方触发频率限制，`503` 表示服务当前无法处理请求。[RFC 9110 §15](https://www.rfc-editor.org/rfc/rfc9110.html#section-15) · [RFC 6585 §4](https://www.rfc-editor.org/rfc/rfc6585.html#section-4)

#### 1.3.4 ==**5xx 服务端错误**==

| 状态码 | `HttpStatus` 常量 | 含义与排查方向 |
| --- | --- | --- |
| `500` | `INTERNAL_SERVER_ERROR` | **服务器内部错误**，服务端遇到意外情况而无法完成请求，先查应用日志和依赖状态 |
| `502` | `BAD_GATEWAY` | **错误网关**，网关从上游收到无效响应，查上游进程、端口和网关配置 |
| `503` | `SERVICE_UNAVAILABLE` | 服务暂不可用，查维护状态、容量、资源耗尽和依赖故障 |
| `504` | `GATEWAY_TIMEOUT` | 网关超时，网关未及时收到上游响应，查上游处理耗时、网络和超时配置 |

---

### 1.4 JSON 数据格式

前后端分离约定用`application/json`传数据，形式如：

```json
{
  "name": "张三",
  "age": 20
}
```

> Java 对象转 JSON，后来 SpringMVC 会自动帮我们完成（`@RestController` 功劳）

[JSON详细笔记](../../../../../前端基础/JavaScript/JSON.md)

---

## 2. Servlet（SpringMVC 的底层核心）

### 2.1 核心概念

- **Servlet**：跑在`Tomcat`里的`Java`程序，专门用来**接收和处理**`Web`请求
- **HttpServlet**：专门处理`HTTP`请求的`Servlet`
  - `service()`方法：**请求入口**，`Tomcat`调用它来分发请求。它会根据`HTTP`方法（GET/POST 等）自动调用对应的`doXxx()`方法
    - `doGet()`：处理`GET`请求，从服务器**获取数据**时用
    - `doPost()`：处理`POST`请求，**提交新增数据**时用
    - `doPut() / doDelete()`：对应`RESTful`的**修改/删除**，原理一样，自己按需覆盖
- **HttpServletRequest**：代表**请求**，可以获取前端传来的参数、请求头等
- **HttpServletResponse**：代表**响应**，向浏览器写回数据（比如 JSON）

---

### 2.2 最简原生 Servlet（GET，返回 JSON）

以下使用 **jakarta.servlet**（SpringBoot3 配套），可直接运行：

```java
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.io.PrintWriter;

@WebServlet("/hello")
public class HelloServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        // 告诉浏览器返回的数据是 JSON，编码用 UTF-8
        resp.setContentType("application/json;charset=UTF-8");

        // 手动拼一个 JSON 字符串
        String json = "{\"message\": \"你好，SpringMVC 的底层就是我\"}";

        PrintWriter out = resp.getWriter();
        out.write(json);
        out.flush();
    }
}
```

> 你会发现：每开发一个新接口都得新建一个类，还要手动拼 JSON、设置响应头，很麻烦

---

### 2.3 Maven 依赖（pom.xml）

```xml
<dependencies>
    <!-- Jakarta Servlet API，SpringBoot3 底层用的就是这个 -->
    <dependency>
        <groupId>jakarta.servlet</groupId>
        <artifactId>jakarta.servlet-api</artifactId>
        <version>6.0.0</version>
        <!-- provided：运行环境（Tomcat）已自带这个包，我们打包时不用带 -->
        <scope>provided</scope>
    </dependency>
</dependencies>
```

- `scope`是`provided`:最终程序要放到 Tomcat 容器里运行，Tomcat 自己已经包含了 Servlet 的 jar 包，你写的代码只需要在编译期能用就行，运行时用容器自带的，避免冲突
- 如果直接使用 SpringBoot 的`spring-boot-starter-web`，这个依赖会被**自动传递引入**，无需手动加

---

## 3. Tomcat 容器

**一句话**：Tomcat 是一个**独立运行的Web容器**，负责接受网络请求、找到对应的 Servlet、返回响应，帮你屏蔽底层网络通信细节
> SpringBoot 内置了 Tomcat，所以启动时直接就能对外提供 HTTP 服务

---

## 4. Servlet vs SpringMVC（关键对比）

| 维度 | 原生 Servlet | SpringMVC |
| ------ | ------------ | ----------- |
| **一个接口一个类** | 必须新建类，继承`HttpServlet` | 只需在方法上加注解（`@GetMapping`），多个接口可写在同一类中 |
| **获取参数** | 手动调用`req.getParameter()`，类型转换自己写 | 直接写在方法参数里，自动接收并转换（支持 JSON 转对象） |
| **返回 JSON** | 手动拼接字符串，设置响应头 | 直接 return 对象，`@RestController`自动转 JSON |
| **URL 映射** | 用注解`@WebServlet`，路径写死 | 用`@RequestMapping`系列注解，支持动态路径（`/user/{id}`） |
| **代码量** | 大量模板式、重复代码 | 极简声明式，关注核心业务 |

> [!NOTE]
> **为什么学了 Servlet 再学 SpringMVC 更容易理解？**  
> 因为 SpringMVC 的核心`DispatcherServlet`本身就是继承自`HttpServlet`，它只不过在 Servlet 基础上封装了**路由分发、参数绑定、JSON 转换**等常见操作
> 了解 Servlet 的请求/响应对象后，你会瞬间明白 SpringMVC 帮我们省掉了多少脏活累活

---

## 5. RESTful

> **RESTful** 是一种基于 REST（Representational State Transfer，表述性状态转移）架构风格的设计规范，主要用于构建可扩展、松耦合的网络服务（尤其是 Web API）

### 5.1 核心原则

| 原则 | 说明 |
| ------ | ------ |
| **无状态（Stateless）** | 每个请求必须包含**所有必要信息**，服务器不保存客户端上下文 |
| **统一接口（Uniform Interface）** | 使用**标准的 HTTP 方法和格式**进行资源操作 |
| **资源导向（Resource-Based）** | **一切皆为资源**，通过 URI 唯一标识 |
| **可缓存（Cacheable）** | 响应应**明确标示**是否可被缓存 |
| **分层系统（Layered System）** | 客户端无需知道是否直接连接到服务器或中间层 |

---

### 5.2 资源与 URI 设计

资源使用**名词表示**，避免动词：

```java
GET  /users              # 获取用户列表
GET  /users/{id}         # 获取特定用户
POST /users              # 创建用户
PUT  /users/{id}         # 全量更新用户
PATCH /users/{id}        # 部分更新用户
DELETE /users/{id}       # 删除用户
```

---

### 5.3 HTTP 方法对应 CRUD

| 方法 | 幂等性 | 用途 |
| ------ | -------- | ------ |
| `GET` | ✓ | 读取资源 |
| `POST` | ✗ | 创建资源 |
| `PUT` | ✓ | 全量替换资源 |
| `PATCH` | ✗ | 部分修改资源 |
| `DELETE` | ✓ | 删除资源 |

> **幂等性**：多次执行相同请求，结果与一次执行相同

---

### 5.4 常见最佳实践

- **版本控制**：`/v1/users`或`Accept: application/vnd.api.v1+json`
- **使用复数名词**：`/orders`而非`/order`
- **过滤/排序/分页**：`?status=paid&sort=-createdAt&page=2&limit=20`
- **HATEOAS**（可选）：响应中包含相关资源链接，提升可发现性
- **错误统一格式**：

  ```json
  {
    "error": "InvalidRequest",
    "message": "Email is required",
    "code": 400
  }
  ```

---
