---
markmap:
  initialExpandLevel: 2
---

# SpringMVC 底层学习笔记（现代 Java 技术栈）

> **Java 后端主链路 6/18**
>
> 上一站：[Spring Core(IOC+AOP)](../Spring%20Core/Spring%20Core%28IOC+AOP%29.md)　·　下一站：[Spring Boot](../Spring%20Boot/Spring%20Boot.md)

> **定位**：面向后端接口开发，贯穿原生 SpringMVC 底层原理，无缝衔接 SpringBoot
> **环境**：示例以 Spring 5.3.x、`javax.servlet` API 为主。Spring 6 需 Java 17+、Jakarta Servlet 5.0+（如 Tomcat 10+），并将相关导入改为 `jakarta.servlet`；两套 Servlet 命名空间不可混用。使用纯 Java Config，外置 Tomcat（或 Jetty）
> **摒弃**：web.xml、JSP、XML 配置方式，视图解析器仅概念提及，不实操

[SpringMVC网课](https://www.bilibili.com/video/BV1Lh4y1M7kx/?spm_id_from=333.1387.favlist.content.click&vd_source=e0c0ad2a316e90d4078b1131e8182407)

---

## 1. 核心概念与 Servlet 关系

容器如何创建与管理这些 Bean 见 [Spring Core 一.1 核心思想](../Spring%20Core/Spring%20Core(IOC+AOP).md#1-核心思想)。

### 1.1 SpringMVC 是什么

- SpringMVC 是 Spring 框架的 Web 模块，基于 **MVC 设计模式**，核心是一套围绕 **前端控制器（Front Controller）** 设计的组件体系。它深度整合 Servlet API，但通过抽象让开发者几乎不用直接操作 `HttpServletRequest/Response`（除非你需要）

---

### 1.2 与 Servlet 的血缘关系

- SpringMVC 的入口是 **`DispatcherServlet`**，它本质就是一个`Servlet`（继承自 `HttpServlet`）
- 在原生`Servlet`开发中，每个请求需要对应一个`Servlet`或在`doGet/doPost`中手写分发逻辑。SpringMVC 将这种分发能力升级为**可插拔的组件链**：请求到达`DispatcherServlet`后，由专门的组件负责找到处理器、执行处理器、处理视图/响应
- **一句话**：SpringMVC = 更好用的 Servlet 前端控制器 + 丰富的策略组件

---

## 2. 五大核心组件 & 完整请求执行流程（逐层拆解）

### 2.1 **五大核心组件**

| 组件 | 接口 / 类 | 作用 |
| ------ | ----------- | ------ |
| **DispatcherServlet** | `DispatcherServlet` | 前端**总控**，协调其他组件，本身不干活 |
| **HandlerMapping** | `HandlerMapping` | 根据请求（URL、方法等）**找到**对应的 Handler（处理器） |
| **HandlerAdapter** | `HandlerAdapter` | **适配并执行** Handler，屏蔽不同类型的处理器差异 |
| **Handler（处理器）** | `Object`（通常是我们写的 **`@Controller`方法封装**） | 真正**执行业务逻辑**的地方 |
| **HandlerExceptionResolver** | `HandlerExceptionResolver` | **处理**执行过程中抛出的**异常**（视图与 REST 响应的异常统一处理） |

---

![alt text](Image/706F14D83E0F2E8CDFF4553D891DE3D5-1.png)

> 关于视图解析器 `ViewResolver`：前后端分离中我们直接返回 JSON 数据，完全不需要它。只有在返回 JSP/模板页面时才用到，本文仅做概念提及

---

![alt text](Image/screen_2026-06-09_164120.png)
> 此图为传统SpringMVc流程图

---

### 2.2 ==**请求执行流程**==

以一次 `POST /api/users` 且携带 JSON 请求体为例：

1. **请求进入 `DispatcherServlet`**  
   `service()` → `doDispatch()` 方法是整个流程的骨架
2. **根据请求获取 Handler**  
   遍历 `handlerMappings` 集合（默认有 `RequestMappingHandlerMapping` 等），调用 `getHandler(request)` 返回 **HandlerExecutionChain**（包含具体的 Handler 及匹配的拦截器链）
3. **获取适配该 Handler 的 `HandlerAdapter`**  
   遍历 `handlerAdapters`，调用 `supports(handler)` 判断。我们的 `@Controller` 方法会被封装为 `HandlerMethod`，由 `RequestMappingHandlerAdapter` 支持
4. **执行拦截器的 `preHandle`**（正序）  
   如果有拦截器，按注册顺序执行 `preHandle`。返回 `false` 则直接终止请求
5. **Adapter 实际调用 Handler**  
   `handlerAdapter.handle(request, response, handler)` 内部：
   - **解析参数**：借助参数解析器（`HandlerMethodArgumentResolver`），如 `@RequestBody` 由 `RequestResponseBodyMethodProcessor` 借助 `HttpMessageConverter` 把 JSON 转为对象
   - **调用目标方法**：反射执行 `controller.method(...)`
   - **处理返回值**：返回值处理器（`HandlerMethodReturnValueHandler`），如 `@ResponseBody` 由 `RequestResponseBodyMethodProcessor` 借助 `HttpMessageConverter` 将对象序列化为 JSON 写入`response`
6. **执行拦截器的 `postHandle`**（逆序）  
   Adapter 调用完成后，按注册的逆序执行 `postHandle`（此时还未提交响应）
7. **处理异常（如果有）**  
   若 Handler 或拦截器抛出异常，会被 `HandlerExceptionResolver` 捕获处理（如 `@ExceptionHandler` 的机制最终也是通过 `ExceptionHandlerExceptionResolver` 完成）
8. **执行拦截器的 `afterCompletion`**（逆序）  
   在视图渲染完成后或异常处理后执行（确保资源清理）。如果 `preHandle` 成功，对应的 `afterCompletion` 总会执行
9. **返回响应**  
   序列化的 JSON 已写入 response 的输出流，浏览器收到数据

> **关键点**：前后端分离中，第5步的返回值处理直接通过 `HttpMessageConverter` 写入 JSON，**不会经过** `ViewResolver`，也没有“视图渲染”环节

---

## 3. ==**纯注解方式搭建原生 SpringMVC 环境（外置 Tomcat）**==

### 3.1 依赖（Maven，Spring 5.3.x）

```xml
<properties>
    <spring.version>5.3.30</spring.version>
    <servlet.api.version>4.0.1</servlet.api.version>
    <jackson.version>2.15.3</jackson.version>
</properties>

<dependencies>
    <!-- Spring Web MVC -->
    <dependency>
        <groupId>org.springframework</groupId>
        <artifactId>spring-webmvc</artifactId>
        <version>${spring.version}</version>
    </dependency>
    <!-- Servlet API（provided，由外置 Tomcat 提供） -->
    <dependency>
        <groupId>javax.servlet</groupId>
        <artifactId>javax.servlet-api</artifactId>
        <version>${servlet.api.version}</version>
        <scope>provided</scope>
    </dependency>
    <!-- Jackson（JSON 支持） -->
    <dependency>
        <groupId>com.fasterxml.jackson.core</groupId>
        <artifactId>jackson-databind</artifactId>
        <version>${jackson.version}</version>
    </dependency>
</dependencies>
```

- **Spring 6+ / Jakarta EE 注意**：  
Servlet API 改为 `jakarta.servlet:jakarta.servlet-api:6.0.0`，Spring MVC 6 已迁移至 **Jakarta** 命名空间，代码中 `javax.servlet.*` 变为 `jakarta.servlet.*`

---

### 3.2 **消除 web.xml：使用`ServletContainerInitializer`的实现**

- Spring 提供了`AbstractAnnotationConfigDispatcherServletInitializer`，它会自动被 Servlet 3.0+ 容器（如 Tomcat 8+）发现并初始化

```java
package com.example.config;

import org.springframework.web.filter.CharacterEncodingFilter;
import org.springframework.web.servlet.support.AbstractAnnotationConfigDispatcherServletInitializer;
import javax.servlet.Filter;

/**
 * Web应用启动初始化器（替代web.xml）
 * 在Servlet 3.0+容器（如Tomcat 7+）启动时自动被SPI机制发现并执行
 * 负责配置DispatcherServlet、Spring容器以及编码过滤器
 */
public class MyWebAppInitializer extends AbstractAnnotationConfigDispatcherServletInitializer {

    /**
     * 指定Spring根容器（Root ApplicationContext）的配置类
     * 根容器通常包含：数据源、事务管理器、Service层、DAO层等非Web组件
     * 该容器是所有DispatcherServlet子容器的父容器，其Bean对子容器可见
     * @return 配置类的Class对象数组（可指定多个）
     */
    @Override
    protected Class<?>[] getRootConfigClasses() {
        return new Class[]{RootConfig.class};
    }

    /**
     * 指定当前DispatcherServlet的Web容器（Servlet ApplicationContext）的配置类
     * Web容器通常包含：@Controller、视图解析器、拦截器、消息转换器等Web相关组件
     * @return 配置类的Class对象数组（可指定多个）
     */
    @Override
    protected Class<?>[] getServletConfigClasses() {
        return new Class[]{WebConfig.class};
    }

    /**
     * 指定DispatcherServlet要拦截的URL映射模式
     * "/" 表示该Servlet成为应用的默认Servlet，处理所有未被其他精确映射匹配的请求
     * 这意味着所有请求（如 /user/list, /home）都会进入Spring MVC的处理流程
     * @return URL模式数组
     */
    @Override
    protected String[] getServletMappings() {
        return new String[]{"/"};
    }

    /**
     * 为DispatcherServlet注册额外的过滤器（相当于web.xml中的<filter>配置）
     * 这里配置了字符编码过滤器，用于解决请求/响应中文乱码问题
     * @return Filter数组，会按照声明顺序添加到过滤器链
     */
    @Override
    protected Filter[] getServletFilters() {
        // 创建Spring内置的编码过滤器
        CharacterEncodingFilter filter = new CharacterEncodingFilter();
        // 设置请求和响应的字符集为UTF-8
        filter.setEncoding("UTF-8");
        // 强制使用指定的编码（覆盖请求头中可能的错误编码声明，同时也会设置响应编码）
        filter.setForceEncoding(true);
        return new Filter[]{filter};
    }
}
```

---

### 3.3 **根容器配置（RootConfig）**

```java
package com.example.config;

import org.springframework.context.annotation.ComponentScan;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.FilterType;
import org.springframework.stereotype.Controller;

/**
 * Spring 根容器（Root ApplicationContext）配置类
 * 该类用于配置与 Web 层无关的组件，如 Service、Repository、数据源、事务管理等
 * 它会被 MyWebAppInitializer.getRootConfigClasses() 加载，作为 DispatcherServlet 的父容器
 */
@Configuration  // 标明这是一个 Spring 配置类，等价于 XML 配置文件
@ComponentScan(
        basePackages = "com.example", // 指定扫描的基础包路径（包含子包）
        excludeFilters = @ComponentScan.Filter(
                type = FilterType.ANNOTATION,   // 按注解类型进行过滤
                value = Controller.class        // 排除所有标记了 @Controller 的类（避免 Web 组件进入根容器）
        )
)
public class RootConfig {
    // 此处可以配置：
    // - 数据源（DataSource）
    // - JdbcTemplate、MyBatis SqlSessionFactory
    // - 事务管理器（PlatformTransactionManager）
    // - 以及任何非 Web 的 Service、Repository Bean
    // 也可以使用 @Bean 显式声明，或依赖 @ComponentScan 自动发现（只要不是 @Controller）
}
```

> [!TIP]
> 排除 `@Controller` 是为了**职责分离**——根容器管后端服务（Service/Repository），Web容器管前端控制（Controller）。这样避免重复扫描、防止父容器反向依赖子容器，确保架构清晰、事务代理正常

---

### 3.4 **Web 层配置（WebConfig，替代 springmvc-servlet.xml）**

```java
package com.example.config;

import com.example.interceptor.LoginInterceptor;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.ComponentScan;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.multipart.MultipartResolver;
import org.springframework.web.multipart.support.StandardServletMultipartResolver;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/**
 * Spring MVC Web 层配置类（子容器配置）
 * 该类由 MyWebAppInitializer.getServletConfigClasses() 加载
 * 负责配置 DispatcherServlet 相关的组件：Controller 扫描、拦截器、文件上传解析器等
 * 根容器（RootConfig）作为其父容器，因此 WebConfig 中可以 @Autowired 父容器的 Service/Repository
 */
@Configuration          // 标明这是一个 Spring 配置类
@EnableWebMvc           // 激活 Spring MVC 默认配置，等效于 XML 中的 <mvc:annotation-driven/>
@ComponentScan("com.example.controller")  // 仅扫描 Controller 包（排除 Service/Repository，它们应由根容器管理）
public class WebConfig implements WebMvcConfigurer {

    /**
     * 配置拦截器（Spring MVC 拦截器，作用于 DispatcherServlet 映射的请求路径）
     * 不同于 Filter（Servlet 层面），拦截器可以访问 Handler 及 Spring 上下文中的 Bean
     * @param registry 拦截器注册器，用于添加自定义拦截器及路径规则
     */
    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        // 创建 LoginInterceptor 实例（注意：此处直接 new，若拦截器需要依赖其他 Bean，应通过 @Bean 注入）
        registry.addInterceptor(new LoginInterceptor())
                // 设置需要拦截的路径模式（Ant 风格）
                .addPathPatterns("/api/**")
                // 设置不需要拦截的路径（优先级高于 addPathPatterns）
                .excludePathPatterns("/api/login", "/api/ai/**")
                // 设置拦截器执行顺序（数值越小越优先）
                .order(1);
    }

    /**
     * 配置文件上传解析器（MultipartResolver）
     * 方法名必须为 "multipartResolver"，Spring 会按名称查找
     * StandardServletMultipartResolver 基于 Servlet 3.0+ 标准，需要配合 DispatcherServlet 的 multipart-config 使用
     * @return 文件上传解析器实例
     */
    @Bean
    public MultipartResolver multipartResolver() {
        // StandardServletMultipartResolver 不解析文件内容，而是延迟到 Servlet 容器处理
        // 需在 MyWebAppInitializer.customizeRegistration() 中配置临时目录、大小限制等
        return new StandardServletMultipartResolver();
    }

    // 其他 WebMvcConfigurer 方法（如消息转换器、静态资源处理、视图解析器等）可在此按需重写
}
```

- **原理解释**：`@EnableWebMvc`会导入`DelegatingWebMvcConfiguration`，它将所有`WebMvcConfigurer`的实现汇总，完成默认的 HandlerMapping、HandlerAdapter、参数解析器等注册。这就是纯注解背后的魔法

---

## 4. 控制器与请求映射

注解装配的完整清单见 [Spring Core 一.4 常用注解汇总](../Spring%20Core/Spring%20Core(IOC+AOP).md#4-常用注解汇总方式一专用)。

### 4.1 编写 REST 控制器

```java
package com.example.controller;

import org.springframework.web.bind.annotation.*;

@RestController                 // @Controller + @ResponseBody
@RequestMapping("/api/users")
public class UserController {

    // GET /api/users/123
    @GetMapping("/{id}")
    public String getUser(@PathVariable Long id) {
        return "user:" + id;
    }

    // POST /api/users
    @PostMapping
    public String createUser(@RequestBody User user) {
        // 处理新增
        return "created: " + user.getName();
    }
}
```

- **`@RestController`本质**：类级别和方法级别都隐含`@ResponseBody`，所有返回值直接序列化写入响应体，不走视图解析

---

### 4.2 ==@RequestMapping==

- **`@RequestMapping`**:表示为此类中所有请求映射添加一个路径前缀，支持**通配符**
  - `?`:表示任意一个字符
  - `*`:表示0~n个字符
  - `**`:表示当前目录或基于当前目录的多级目录
  - 路径匹配**优先级**：`?` > `*` > `**`

#### (1) **`@RequestMapping` 常用属性**

| 属性 | 作用 | 示例 |
| ------ | ------ | ------ |
| `value` / `path` | 指定**请求路径** | `@RequestMapping("/user")` |
| `method` | 限制**请求方法** | `method = RequestMethod.POST` |
| `params` | 要求**请求**必须包含某些**参数** | `params = "type=1"` |
| `headers` | 要求**请求头**包含**指定值** | `headers = "X-Requested-With=XMLHttpRequest"` |
| `consumes` | 限定**请求**的 **Content-Type**(内容类型) | `consumes = "application/json"` |
| `produces` | 限定**响应**的 **Content-Type** | `produces = "application/json"` |

#### (2) **组合注解（等价写法）**

| **组合注解** | **等价于** | **作用** |
| ---------- | -------- | --- |
| `@GetMapping` | `@RequestMapping(method = RequestMethod.GET)` | 处理 HTTP GET 请求，通常用于**查询或获取**资源 |
| `@PostMapping` | `@RequestMapping(method = RequestMethod.POST)` | 处理 HTTP POST 请求，通常用于**创建**资源 |
| `@PutMapping` | `@RequestMapping(method = RequestMethod.PUT)` | 处理 HTTP PUT 请求，通常用于**更新或替换整个**资源 |
| `@DeleteMapping` | `@RequestMapping(method = RequestMethod.DELETE)` | 处理 HTTP DELETE 请求，用于**删除**资源 |
| `@PatchMapping` | `@RequestMapping(method = RequestMethod.PATCH)` | 处理 HTTP PATCH 请求，通常用于**部分修改**资源 |

---

### 4.3 请求映射规则补充

- **URL 匹配**：`@RequestMapping("/users")` 自动继承到类上方法
- **请求方法限定**：`@GetMapping`、`@PostMapping`、`@PutMapping`、`@DeleteMapping`、`@PatchMapping`
- **进阶匹配**：还可限定 `params`、`headers`、`consumes`（Content-Type）、`produces`（Accept）等，例如：

```java
@PostMapping(value = "/search", produces = "application/jsoncharset=UTF-8")
```

---

## 5. **全套参数绑定**

Spring Boot 里常用的参数注解速查见 [Spring Boot 3.1 请求映射与参数获取](../Spring%20Boot/Spring%20Boot.md#31-请求映射与参数获取)。

### 5.1 **`@RequestParam`（查询参数 / 表单参数）**

```java
@GetMapping("/hello")
public String hello(@RequestParam("name") String name,
                    @RequestParam(defaultValue = "1") int page) {
    return "Hello " + name + ", page=" + page;
}
// 请求：/hello?name=Jack&page=2   （参数名对应）
// 如果去掉 @RequestParam，对于简单类型依然可自动绑定，但无法设置必填、默认值
```

- `@RequestParam` 用来从 HTTP 请求的查询字符串（? 后面的部分）中**取出某个参数的值**，并**赋给 Controller 方法中的对应参数**
- **常用参数**：

  |属性|作用|示例|
  |-|-|-|
  |`value`（或`name`）|指定URL中的**参数名**（当参数名与方法参数名不同时使用）|`@RequestParam("user_id") Long id`|
  |`required`|**是否必须传递**该参数（默认为`true`）|`@RequestParam(required = false) String keyword`|
  |`defaultValue`|参数缺失或值为空时使用的**默认值**|`@RequestParam(defaultValue = "1") int page`|

---

### 5.2 Servlet中的类

- 如果需要使用`Servlet`原本的一些类，**直接添加**`HttpServletRequest`为形式参数即可，SpringMVC 会自动传递该请求原本的`HttpServletRequest`对象，同理，我们也可以添加`HttpServletResponse`作为形式参数，甚至可以直接将`HttpSession`也作为参数传递

```java
@RequestMapping(value = "/index")
public ModelAndView index(HttpServletRequest request){
    System.out.println("接受到请求参数: " + request.getParameterMap().keySet());
    return new ModelAndView("index");
}
```

---

### 5.3 实体类绑定与 `@ModelAttribute`

`@ModelAttribute` 有两种用法：加在**方法参数**上做数据绑定，加在**方法**上向 Model 预填充数据。与 `@RequestParam`、`@RequestBody` 的选择见 5.6 对比区分。

#### (1) 用在方法参数上

```java
@GetMapping("/search")
public String search(UserQuery query) {
    return "query: " + query;
}
// UserQuery 有属性 name, age。请求 /search?name=Tom&age=20 会自动填充
```

```java
@GetMapping
public List<User> list(@Valid @ModelAttribute UserQuery query) {
    return userService.list(query);
}
// GET /users?name=张&status=1&page=2&size=10
```

- 对象参数不写注解即**隐式 `@ModelAttribute`**，按名称从查询参数、表单字段绑定到属性；显式写出的作用主要是表明"这是参数对象"，并方便叠加 `@Valid`。
- 参数缺失时 Spring 调用**无参构造器**创建空对象（不是 `null`），属性应优先用包装类型 `Integer`，用 `int` 拿到 0 时无法与"未传"区分。
- 支持级联属性绑定（`address.city` → `getAddress().setCity()`）和类型转换（`Converter` / `ConversionService`）；绑定后对象自动放入 Model，key 默认取类型名首字母小写。
- `@Valid` 在绑定完成后触发校验，失败默认返回 `400 Bad Request`；`BindingResult` 必须**紧跟**被校验对象，中间不能插入其他参数。

#### (2) 用在方法上

标注在 Controller 方法上时，它会在**该 Controller 每个请求处理方法之前**执行，返回对象自动放入 Model 供视图使用，典型用途是准备下拉框等公共数据。

```java
@ModelAttribute("countries")
public List<String> countries() {
    return List.of("China", "USA", "Japan");
}
```

- key 规则：`@ModelAttribute("countries")` 用指定名称；不写名称时取返回类型首字母小写（`User` → `user`）。
- 返回 `void` 时需要通过 `Model` 参数手动放入；返回 `Map`、`Model` 会合并进 Model。
- 每个请求都会执行，不要在其中做耗时查询；多个方法返回同名属性会互相覆盖。

#### (3) 底层处理

`ModelAttributeMethodProcessor` 依次完成：反射创建目标对象（或复用 Model 中已有同名对象）→ `WebDataBinder` 把请求参数绑定到属性 → `ConversionService` 做类型转换 → 存在 `@Valid` 时调用 `Validator` → 绑定结果放入 Model。

---

### 5.4 **`@PathVariable`（路径变量）**

`@PathVariable` 用于将 **URL 模板**中的**占位符参数绑定**到控制器方法的形参上

```java
@GetMapping("/{id}/detail")
public String detail(@PathVariable("id") Long userId) {
    return "detail of " + userId;
}
```

- **省略参数名**：路径变量名与方法参数名一致时，可省略 value(通常会报错,不推荐)
- **正则匹配**：`"/{id:\\d+}"` 限定数字
- **类型不匹配** → 400 错误
- **忘写注解** → 会被当成请求参数（?id=xxx）而非路径变量

- **多变量**:

```java
@GetMapping("/{userId}/orders/{orderId}") //占位符
public String getOrder(@PathVariable Long userId, @PathVariable Long orderId) {
    return userId + " - " + orderId;
}
```

- **占位符**：URL 中以 `{ }` 包裹的变量名，用于表示该位置的值是**动态**的，会被映射到方法参数,占位符名称需与 `@PathVariable` 参数名一致（或通过 value 指定）

---

### 5.5 **`@RequestBody`（JSON/XML 请求体）**

Spring MVC 先匹配 Controller 方法，再**反序列化请求体、校验 DTO**，通过后执行方法体。两个注解的书写顺序可以互换。

```java
@PostMapping
public Result save(@RequestBody @Valid User user) {
    userService.save(user);
    return Result.success();
}
```

- **`@RequestBody` 读取请求体**，由 `HttpMessageConverter` 将内容转换为参数对象。发送 JSON 时使用 `Content-Type: application/json`，Spring Boot 通常通过 Jackson 将 JSON 反序列化为 DTO。 [请求体](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-methods/requestbody.html) · [Spring Boot JSON 支持](https://docs.spring.io/spring-boot/reference/features/json.html)
- DTO 的实例化由 Jackson 决定，例如可用 `@JsonCreator` 标记的有参构造器接收 JSON 字段。[Jackson 构造器绑定](https://github.com/FasterXML/jackson-databind#annotations-using-custom-constructor)
- 普通 DTO 参数省略 `@RequestBody` 时，若无其他参数解析器处理，Spring MVC 会按隐式 `@ModelAttribute` 从查询参数、表单字段等来源绑定。此时字段值取决于绑定结果和对象默认值。 [模型属性](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-methods/modelattrib-method-args.html)
- **`@Valid` 触发字段校验**，在 DTO 反序列化后应用 `@NotBlank`、`@Pattern` 等约束。普通请求体参数仅声明字段约束时，**Spring MVC 不会自动触发这一步**。**`@Validated` 也可触发校验，并支持显式选择校验组**。 [Spring MVC 校验](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-validation.html)
- `POST`、`PUT`、`PATCH` 常用请求体。GET 请求体没有普遍定义的语义，客户端、代理和服务器支持也不一致，应使用查询参数；不能据此断言 Tomcat 必然忽略或 Spring 绝对无法读取 GET 请求体。
- **`PATCH` 局部更新的字段约定**：DTO 字段为 `null` 表示「本次不改这一项」，Service 要保留库中原值；传了非 `null` 但只有空白的字符串属于非法输入，应拦成 `400`，不能因为「不是 `null`」就直接写库。写库时传的是合并后的实体字段，而不是可能为 `null` 的 `request` 字段，否则没传的列会被覆盖成空。

> [!NOTE]
> **两类失败默认都在进入方法体前返回 `400 Bad Request`。**
>
> - JSON 反序列化失败抛出 `HttpMessageNotReadableException`。
> - DTO 字段校验失败抛出 `MethodArgumentNotValidException`。在 DTO 参数后紧跟 `BindingResult`，可在方法内处理字段校验错误。
>
> [请求体校验](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-methods/requestbody.html) · [默认异常状态码](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/web/servlet/mvc/support/DefaultHandlerExceptionResolver.html)

---

### 5.6 ==**对比区分**==

#### (1) ==**对比表格**==

| 对比维度 | @PathVariable（路径变量） | @RequestParam（请求参数） | @ModelAttribute（查询参数对象） | @RequestBody（请求体） |
| :--- | :--- | :--- | :--- | :--- |
| **数据位置** | **URL 路径中**（`/users/{id}`） | URL **问号后面**（`?page=1`）<br>或 Form 表单域 | URL **问号后面**或表单域，按键值批量绑定到对象属性 | HTTP **请求体（Body）** 中 |
| **请求方式** | GET / POST / PUT / DELETE 通用 | 通用，**尤其 GET** | **GET**（筛选/分页）、**POST 表单** | **POST / PUT / PATCH** |
| **真实URL示例** | `GET /users/1001` | `GET /users?id=1001` | `GET /users?name=张&status=1&page=2&size=10` | `POST /users` <br>(Body: `{"name":"John"}`) |
| **后端接收方式** | 单个变量（`@PathVariable Long id`） | 单个变量或 Map（多参数时不用注解易报 `Parameter 'x' not found`） | **实体对象**（`@ModelAttribute UserQuery query`，或省略注解） | **完整的实体对象（POJO）**、Map |
| **必填性** | **路径自带必填**（URL匹配不上直接404） | 默认必填（可设 `required=false`） | 对象**总会被创建**，字段是否必填由 `@Valid` + 约束注解决定 | 默认必填（可设 `required=false`，但Body为空则对象为null） |
| **是否放入 Model** | 否 | 否 | 是（供视图使用，REST 下无实际影响） | 否 |
| **典型应用场景** | **RESTful 资源定位**：<br>查/删/改某个特定 ID 的数据 | **查询过滤 + 分页**：<br>少量参数、列表筛选 | **多条件筛选、表单提交**：<br>参数较多，装成一个查询对象 | **新增/修改数据**：<br>提交复杂 JSON 表单 |

---

#### (2)**实战代码**

```java
@RestController
@RequestMapping("/users")
public class UserController {

    // 1. @PathVariable：查询 ID=1001 的特定用户
    // 请求：GET /users/1001
    @GetMapping("/{id}")
    public String getById(@PathVariable Long id) {
        return "查询用户ID: " + id;
    }

    // 2. @RequestParam：查询所有用户，带分页和状态筛选
    // 请求：GET /users?page=2&size=10&status=active
    @GetMapping
    public String listUsers(@RequestParam int page, 
                            @RequestParam int size, 
                            @RequestParam String status) {
        return "分页查询, page=" + page + ", status=" + status;
    }

    // 3. @RequestBody：新增一个用户（JSON放Body里）
    // 请求：POST /users  Body: {"name":"John", "age":25}
    @PostMapping
    public String createUser(@RequestBody User user) {
        return "新增用户: " + user.getName();
    }

    // 4. @ModelAttribute：多条件筛选，参数装进查询对象
    // 请求：GET /users/search?name=张&status=1&page=2&size=10
    @GetMapping("/search")
    public String searchUsers(@Valid @ModelAttribute UserQuery query) {
        return "筛选条件: " + query;
    }
}
```

---

#### (3)**一句口诀**

> [!TIP]
> **“路径变量定位资源（`@PathVariable`），单个查询参数用 `@RequestParam`，多个查询参数装对象用 `@ModelAttribute`，请求体传复杂数据（`@RequestBody`）”**

**前端发请求时，你只看 URL 就懂了：**

- 看到 `/users/123` → 后端用 `@PathVariable`
- 看到 `/users?age=18` → 后端用 `@RequestParam`
- 看到 `?name=..&status=..&page=..&size=..` 一堆条件 → 后端用对象接，即 `@ModelAttribute`（或省略注解的对象参数）
- 看到 Body 里有大段 JSON → 后端用 `@RequestBody`

如果后端写错了注解，前端传得再对也收不到。遇到参数为空时，先检查前端传的**位置**和后端写的**注解**是否匹配就对了！

---

### 5.7 请求头 / Cookie

> Cookie（HTTP Cookie） 是服务器发送到用户浏览器并保存在本地的一小块数据，浏览器后续请求时会自动携带它

```java
@GetMapping("/header")
public String readHeader(@RequestHeader("User-Agent") String ua,
                         @CookieValue(value = "JSESSIONID", required = false) String sid) {
    return "UA: " + ua + ", SessionId: " + sid;
}
```

- `@RequestHeader`和`@CookieValue`的用法与`@RequestParam`类似，支持`required`、`defaultValue`等属性

---

### 5.8 Session 操作

> Session（会话） 是服务器端用来保存同一个用户多次请求之间的状态数据的一种机制

- **HttpSession**（可读可写,手动转换）

```java
@GetMapping("/profile")
public String profile(HttpSession session) {
    session.setAttribute("userId", 1001);          // 存
    Long id = (Long) session.getAttribute("userId"); // 取（需强转）
    return "id:" + id;
}
```

- **@SessionAttribute**（只读，自动转换）

```java
@GetMapping("/getUser")
public String getUser(@SessionAttribute("userId") Long userId) {
    return "id:" + userId;
}
```

- @SessionAttribute 支持`required`和`defaultValue`属性，用法与`@RequestParam` 类似

---

## 6. 响应处理

### 6.1 `@ResponseBody`与`@RestController`

- **`@ResponseBody`** 将方法返回值经 `HttpMessageConverter` 写入 HTTP 响应体。具体格式由内容协商和可用的转换器决定，普通对象或 `Map` 可由 Jackson 序列化为 JSON。[Spring 响应体文档](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-methods/responsebody.html)
- **`@RestController`** 组合了 `@Controller` 和 `@ResponseBody`，使该类的请求处理方法默认写入响应体。

---

### 6.2 `ResponseEntity`

**`ResponseEntity<T>`** 可同时指定 HTTP 状态码、响应头和响应体，`T` 是响应体的 Java 类型。[Spring `ResponseEntity` 文档](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-methods/responseentity.html)

`ResponseEntity<Map<String, Object>>` 的 `T` 是整个 `Map<String, Object>`。响应字段名是字符串，各字段的值可以有不同的 Java 类型。

类上的 `@RequestMapping` 指定公共路径，方法上的无路径 `@PostMapping` 直接匹配 **`POST /accounts`**。示例假设编号 `code` 必填，仅验证请求绑定和校验链路，`message` 和 `code` 均为字符串，响应体用 `Map<String, String>` 表达。[Spring 请求映射文档](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-requestmapping.html)

```java
@RestController
@RequestMapping("/accounts")
public class AccountController {

    @PostMapping
    public ResponseEntity<Map<String, String>> createAccount(
            @Valid @RequestBody CreateAccountRequest request) {
        return ResponseEntity.ok(Map.of(
                "message", "参数校验通过",
                "code", request.getCode()
        ));
    }
}
```

`Map.of(...)` 从 Java 9 起可用于创建**不可修改的 `Map`**，键和值都必须非空。[Java `Map` API](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Map.html#unmodifiable)

> [!IMPORTANT]
> **资源创建成功后才返回 `201 Created`。** 仅验证参数时可返回 `200 OK`。接入 Service 并成功创建账号后，可用 `ResponseEntity.status(HttpStatus.CREATED).body(...)` 返回账号 ID。有新资源 URI 时，`ResponseEntity.created(uri).body(...)` 会同时设置 `201` 和 `Location` 响应头。[HTTP 201](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.2) · [Spring `ResponseEntity` API](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/http/ResponseEntity.html#created(java.net.URI))

---

### 6.3 转发与重定向（非 JSON 场景）

虽然前后端分离极少使用，但在某些混合场景仍可出现。必须用在标注 `@Controller`（无 `@ResponseBody`）的方法上：

```java
@Controller
public class LegacyController {

    @GetMapping("/forward-demo")
    public String forwardDemo() {
        // 转发到另一个处理器 /target
        // 服务器内部跳转，一次请求。浏览器 地址栏不变 ，请求数据（如参数、属性）可以传递给下一个资源
        return "forward:/target";
    }

    @GetMapping("/redirect-demo")
    public String redirectDemo() {
        // 重定向
        // 服务器返回 302 状态码 + 新地址，浏览器自动发起第二次请求。地址栏变成新 URL，原请求数据不会自动保留
        return "redirect:/other-page";
    }
}
```

如果在 `@RestController` 或带有 `@ResponseBody` 的方法中返回 `"forward:..."`，它会被直接当成字符串写入响应体，不会转发

---

## 7. ==**拦截器**==

注册方式与执行顺序的工程写法见 [Spring Boot 6.1 拦截器（HandlerInterceptor）](../Spring%20Boot/Spring%20Boot.md#61-拦截器handlerinterceptor)。

![alt text](<Image/屏幕截图 2026-06-10 155619-1.png>)

---

### 7.1 **实现 `HandlerInterceptor`**

```java
package com.example.interceptor;

import org.springframework.web.servlet.HandlerInterceptor;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;

/**
 * 登录拦截器
 * 在请求到达 Controller 之前校验用户身份（通过 Header 中的 Authorization 令牌）
 */
public class LoginInterceptor implements HandlerInterceptor {

    /**
     * 前置处理：在 Controller 方法执行前拦截
     * @param request  当前 HTTP 请求
     * @param response 当前 HTTP 响应
     * @param handler  处理请求的目标对象（通常是 HandlerMethod）
     * @return true 放行，继续执行；false 拦截，不再执行后续流程
     * @throws Exception 异常
     */
    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response,
                             Object handler) throws Exception {
        // 1. 从请求头中获取 Authorization 令牌
        String token = request.getHeader("Authorization");

        // 2. 令牌为空或不符合 Bearer 规范，视为未登录
        if (token == null || !token.startsWith("Bearer ")) {
            // 设置响应内容类型为 JSON，编码 UTF-8
            response.setContentType("application/json;charset=UTF-8");
            // 直接返回 401 错误信息，提示未登录
            response.getWriter().write("{\"code\":401,\"msg\":\"未登录\"}");
            return false;   // 拦截，不再继续执行后续拦截器及 Controller
        }

        // ✅ 重点：校验 token 成功可将用户信息放入 request attribute，方便后续获取
        // 例如解析 token 得到用户对象后：
        // request.setAttribute("currentUser", user);
        // 在 Controller 中可通过 @RequestAttribute("currentUser") 或 request.getAttribute 获取

        return true;       // 放行，继续执行后续流程
    }
}
```

- `preHandle`返回 **`true`** → 放行，继续执行后续拦截器及目标方法
- 返回 **`false`** → 拦截请求，**不会执行**目标方法和后续拦截器的`preHandle`，但 **已执行过的拦截器的`afterCompletion`仍会触发**（用于资源清理）
- 可在`preHandle`中向`request`存入用户信息，在控制器中通过`@RequestAttribute`或直接`request.getAttribute`获取

---

### 7.2 **配置拦截器（Java Config）**

```java
@Configuration
public class WebConfig implements WebMvcConfigurer {
    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(new LoginInterceptor())
                .addPathPatterns("/api/**")          // 拦截路径
                .excludePathPatterns("/api/login", "/api/register") // 排除路径
                .order(1);                           // ✅ 重点：控制多个拦截器的执行顺序
    }
}
```

- **`addPathPatterns`**：指定需要拦截的路径（支持通配符 `**`）
- **`excludePathPatterns`**：排除不需要拦截的路径，通常放行登录、注册等公开接口
- **`.order(n)`**：**数值越小越先执行**，决定多个拦截器的执行顺序。不指定时按注册顺序，但建议显式指定以明确控制
- 多个拦截器的`preHandle`按order从小到大正序执行，`postHandle`和`afterCompletion`按**逆序**执行

---

### 7.3 **执行顺序**

#### (1) 单个拦截器

```Java
preHandle → 目标方法 → postHandle → afterCompletion
```

- 如果`preHandle`返回`false`，则直接跳到`afterCompletion`（仅限已执行过`preHandle`的拦截器）

#### (2) **多个拦截器**

假设顺序为 Interceptor1、Interceptor2

```Java
preHandle-1 → preHandle-2 → 目标方法 → postHandle-2 → postHandle-1 → afterCompletion-2 → afterCompletion-1
```

- **呈栈式正序进、逆序出**
- **重点**：只要任意一个`preHandle`返回`false`，后续的处理器和拦截器将不会执行，但**之前已成功执行`preHandle`的拦截器的`afterCompletion`仍然会执行**（确保资源释放，如清除`ThreadLocal`）

---

### 7.4 💎 核心要点总结

1. **与过滤器的区别**  
   拦截器属于 Spring MVC，可拿到`Handler`（目标方法），能细粒度控制；过滤器属于 Servlet 容器，更底层
2. **`afterCompletion`的可靠性**  
   无论是否发生异常，只要对应拦截器的`preHandle`执行过，`afterCompletion`就**一定会被调用**，因此非常适合释放资源（如清空`ThreadLocal`防止内存泄漏）
3. **在`postHandle`中修改响应**  
   若需对返回结果做统一包装，可在`postHandle`中处理，注意此时视图尚未渲染
4. **Token 校验后的身份传递**  
   常用做法：拦截器解析 token 后将用户信息存入`request.setAttribute`，或存入`ThreadLocal`（需在`afterCompletion`中清除）

---

## 8. 全局异常处理

统一响应结构、校验异常与业务异常的映射写法见 [Spring Boot 5.3 全局异常处理与参数校验](../Spring%20Boot/Spring%20Boot.md#53-全局异常处理与参数校验)。

### 8.1 `@ControllerAdvice` + `@ExceptionHandler`

```java
package com.example.advice;

import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import java.util.HashMap;
import java.util.Map;

/**
 * 全局异常处理器
 * @RestControllerAdvice = @ControllerAdvice + @ResponseBody
 * 拦截所有 Controller 抛出的异常，并以 JSON 格式统一返回
 */
@RestControllerAdvice
public class GlobalExceptionHandler {

    /**
     * 处理 IllegalArgumentException（参数校验等业务异常）
     * @param e 异常对象
     * @return 统一错误响应
     */
    @ExceptionHandler(IllegalArgumentException.class)
    public Map<String, Object> handleIllegalArgument(IllegalArgumentException e) {
        Map<String, Object> result = new HashMap<>();
        result.put("code", 400);          // 客户端错误状态码
        result.put("msg", e.getMessage()); // 返回异常信息
        return result;
    }

    /**
     * 兜底处理所有未被具体匹配的异常
     * @param e 异常对象
     * @return 统一错误响应
     */
    @ExceptionHandler(Exception.class)
    public Map<String, Object> handleException(Exception e) {
        Map<String, Object> result = new HashMap<>();
        result.put("code", 500);          // 服务器内部错误状态码
        result.put("msg", "系统异常：" + e.getMessage());
        // 实际项目中应使用日志框架记录异常堆栈，避免信息丢失
        // 例如：log.error("系统异常", e);
        return result;
    }

    // 建议：定义统一的响应体类（如 Result<T>），包含 code、msg、data 等字段，
    // 避免直接返回散装的 Map，提升可维护性和规范性。
}
```

**异常分诊流程**

```text
前端请求 → Controller → Service 抛异常（BusinessException / 参数校验失败）
                         │ 异常一路向上冒出 Controller
                         ▼
              @RestControllerAdvice 分诊台接住
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
@ExceptionHandler   @ExceptionHandler   @ExceptionHandler
(BusinessException) (参数校验失败)       (Exception 兜底)
→ 按 ErrorCode 返回  → 400 + 字段错误    → log.error 记录堆栈
  对应状态码与错误码                        → 对外固定文案
```

**四条匹配规则**

1. **`@RestControllerAdvice` = `@ControllerAdvice` + `@ResponseBody`**：贴在类上，监听所有 Controller 抛出的异常，并把处理方法的返回值自动序列化成 JSON 写回前端。统一返回体建议用 `Result`，而不是散装 `Map`。
2. **`@ExceptionHandler(X.class)`**：贴在方法上，抛出 `X` 或其**子类**异常时进入该方法；多个处理器都能匹配时选**最具体**的那个，`BusinessException` 优先命中自己的方法，不会落到 `Exception` 兜底。
3. **参数校验失败抛 `MethodArgumentNotValidException`**：`@Valid` 校验 `@RequestBody` / `@ModelAttribute` 参数不通过时抛出（它是 `BindException` 的子类）。用 `ex.getBindingResult().getFieldErrors()` 取出每个出错字段名（如 `size`）与文案（如"每页数量不能超过100"），拼成 errors 列表返回；该异常本身就是 `BindingResult`，直接调 `getFieldErrors()` 等价。
4. **兜底方法绝不回传 `ex.getMessage()`**：原因与正确写法见下方说明。

> [!WARNING] 兜底方法不要回传 `e.getMessage()`
> 上面的兜底写法把 `e.getMessage()` 直接返给了前端，只适合本地演示。意料之外的异常（SQL 语法错、连接失败、空指针）消息里常带表名、字段名甚至连接串信息，等于对外泄露内部结构。
> 生产写法：`log.error("未预期异常", e)` 在后台记录完整堆栈，对外只返回固定文案（如“服务器内部错误”）和统一错误码。

**常见异常到状态码的映射**

| 异常 | 触发场景 | 建议响应 |
| --- | --- | --- |
| `MethodArgumentNotValidException` / `BindException` | `@Valid` 校验 `@RequestBody`、`@ModelAttribute` 失败 | 400 + 字段错误列表 |
| `MethodArgumentTypeMismatchException` | 路径或查询参数类型不符，如 `/students/abc` | 400 |
| `HttpMessageNotReadableException` | 请求体不是合法 JSON、字段类型对不上 | 400 |
| `NoResourceFoundException` | 路径或静态资源不存在（Spring 6.1+ 会抛它） | 404；不单独处理会落到 `Exception` 兜底变成 500 |
| `ResponseStatusException` | 迁移期旧代码直接抛 HTTP 状态（如 `new ResponseStatusException(NOT_FOUND)`） | 按状态码映射到对应错误码，保证响应结构统一 |
| `Exception` | 其余未预期异常 | 500 + 后台日志，不回传原始 message |

一个方法可以同时声明多个异常：`@ExceptionHandler({MethodArgumentNotValidException.class, BindException.class})`，方法形参写父类型 `BindException` 即可接住子类异常（与规则 2 的“父类型接子类”同一条机制）。

> [!tip] 不必背这些类名，按**四类场景**记即可：
> 
> ① 自己抛的业务错误（`BusinessException`）→ 按 `ErrorCode` 返 400/404/409；
> ② `@Valid` 校验失败 → 400 + 字段明细；
> ③ 请求本身格式坏了（参数类型不符、JSON 不合法）→ 400；> ④ 其余未预期 → 日志记录堆栈，对外 500 + 通用文案。写代码时靠 IDE 补全找具体类名即可。

---

### 8.2 **异常处理原理简述**

`@ControllerAdvice` 注解的类会被 `ExceptionHandlerExceptionResolver` 扫描并内置，发生异常时按异常类型的继承关系匹配**最具体**的 `@ExceptionHandler` 方法（如 `BusinessException` 优先命中它自己的处理方法，不会落到 `Exception` 兜底）；反过来，没有更具体的处理器时，父类型（如 `@ExceptionHandler(Exception.class)`）会接住它的所有子类异常，这就是兜底方法能生效的前提。匹配到方法后，通过参数解析器注入异常对象，通过返回值处理器将结果输出

---

### 8.3 **与`try-catch`对比**

> [!TIP]
> **Spring 全局异常处理 = 系统自动帮你把所有 Controller 包裹进了一个统一的 `try-catch` 里。**

| 对比维度 | **手动 try-catch**（硬编码） | **全局异常处理**（`@RestControllerAdvice`） |
| :--- | :--- | :--- |
| **代码量** | 每个接口重复写，极其冗余 | 只写一次，全项目共用 |
| **业务代码** | 被 `catch` 块严重污染，可读性差 | **零污染**，业务层只管 `throw`，干净清爽 |
| **返回格式** | 难以统一，A 接口返 `code`，B 接口返 `msg` | **强制统一**，所有异常返回相同 JSON 结构 |
| **维护成本** | 改一个错误码，要翻遍所有 Controller | 只需改全局处理类中的一个方法 |
| **核心原则** | 违背“单一职责” | 完美践行“AOP（面向切面编程）”思想 |

**为什么业务异常通常继承 `RuntimeException` 而不是 `Exception`**

1. **不污染方法签名**：非受检异常不需要在每层 `throws` 声明，`Service` 里直接 `throw new BusinessException(...)` 也能编译通过；受检异常则要求调用链上有人 `catch` 或逐层 `throws`。
2. **默认就能回滚**：`@Transactional` 默认只对 `RuntimeException` 和 `Error` 回滚，业务异常直接继承 `RuntimeException` 即可生效；受检异常还要额外配 `rollbackFor`。
3. **统一转换更省事**：异常没人捕获时会一路冒泡到 `DispatcherServlet`，再由 `@ExceptionHandler` / `@RestControllerAdvice` 转成统一错误响应。

> [!NOTE]
> 第 3 点的“交给全局处理器”是 **Spring 的异常解析机制（`ExceptionHandlerExceptionResolver`）**完成的，不是 Java 语言把异常自动转交给 `@RestControllerAdvice`；语言层面只负责沿调用栈向上抛出。


> [!NOTE]
> **Service 层和 Controller 层永远不写 `try-catch` 处理业务返回结果，异常全部往上抛，交给全局异常处理器统一“擦屁股”。**

（只有极特殊情况，如事务回滚中捕获异常防止事务失效，才需手动处理。）

---

## 9. SpringMVC 与 SpringBoot 的关联与区别

Boot 侧的核心机制（自动配置、Starter、启动流程）见 [Spring Boot 一、Spring Boot 核心机制](../Spring%20Boot/Spring%20Boot.md#一spring-boot-核心机制)。

### 9.1 SpringBoot 自动配置了什么

当我们引入`spring-boot-starter-web`：

- **内嵌 Tomcat**：不再需要外置 Servlet 容器
- **`DispatcherServlet` 自动注册**：映射路径默认为 `/`，相当于 `AbstractAnnotationConfigDispatcherServletInitializer` 的自动化
- **自动配置** `WebMvcConfigurer` 各项 Bean：如 `RequestMappingHandlerMapping`、`RequestMappingHandlerAdapter`、`HttpMessageConverters`（Jackson 自动配置）
- **静态资源**：默认 `/static`、`/public` 等路径映射，无需手动 `addResourceHandlers`
- **全局异常处理**：`ErrorMvcAutoConfiguration` 提供基础错误页面/JSON
- **自动扫描**：`@SpringBootApplication` 已包含 `@ComponentScan`，开发者只需写 `@RestController`

---

### 9.2 本质区别

| 维度 | 原生 SpringMVC | SpringBoot |
| ------ | --------------- | ------------ |
| 容器 | 需外置 Tomcat 等，打包 war | 内嵌容器，jar 直接运行 |
| 配置 | 需手写 Initializer + Config 类 | 自动配置，约定大于配置 |
| 依赖 | 手动管理 Spring、Jackson 版本 | 通过 starter 一站式管理 |
| 视图 | 可集成的模板引擎丰富 | 更偏向前后端分离，也支持模板 |

**学透原生 SpringMVC 的价值**：排查问题时能看透 SpringBoot 的自动配置层面，知道内部到底注册了什么`HandlerMapping`、消息转换器何时生效，从而精准解决“为什么参数没绑上”“为什么返回 406”等疑难杂症

---

## 10. **开发高频问题 & 解决方案速查**

### 10.1 参数接收失败（常见 400 Bad Request）

- **现象**：`Required request parameter 'xxx' is not present`
- **原因**：`@RequestParam` 标注但未传参，且未设 `required=false` 或 `defaultValue`
- **解决**：合理设置必填属性或改用 `@RequestParam(defaultValue = "...")`

---

### 10.2 JSON 解析异常（415 / 400）

- **现象**：`Content type 'application/x-www-form-urlencoded' not supported` 或 JSON 反序列化失败
- **原因**：
  - 客户端未设置 `Content-Type: application/json`
  - 缺少 Jackson 依赖，`HttpMessageConverter` 未注册
  - JSON 字段与 Java 属性不匹配（驼峰/下划线）。可加 `@JsonProperty` 或配置 `ObjectMapper` 下划线转驼峰
- **解决**：确保请求头正确、依赖存在，配置如下：
  
```java
@Override
public void configureMessageConverters(List<HttpMessageConverter<?>> converters) {
    MappingJackson2HttpMessageConverter converter = newMappingJackson2HttpMessageConverter();
    ObjectMapper mapper = new ObjectMapper();
    mapper.setPropertyNamingStrategy(PropertyNamingStrategy.SNAKE_CASE);
    converter.setObjectMapper(mapper);
    converters.add(converter);
}
```

---

### 10.3 跨域问题（CORS）

- **现象**：浏览器提示 `No 'Access-Control-Allow-Origin' header`
- **方案1（局部）**：`@CrossOrigin(origins = "http://localhost:3000")` 加在 Controller 或方法
- **方案2（全局）**：在 `WebConfig` 中覆盖：
  
```java
@Override
public void addCorsMappings(CorsRegistry registry) {
    registry.addMapping("/**")
            .allowedOrigins("http://localhost:3000")
            .allowedMethods("*")
            .allowCredentials(true);
}
```

---

### 10.4 中文乱码

- **请求乱码**：Tomcat 默认 URI 编码为 ISO-8859-1，需配置 `server.xml` 中 `URIEncoding="UTF-8"`。SpringBoot 中 `server.tomcat.uri-encoding=UTF-8` 已默认
- **响应乱码**：确保 `@RequestMapping` 的 `produces = "application/json;charset=UTF-8"` 或全局配置 `StringHttpMessageConverter` 默认 UTF-8
- **全局过滤器方案**：注册 `CharacterEncodingFilter`：
  
```java
@Override
protected Filter[] getServletFilters() {
    CharacterEncodingFilter encodingFilter = new CharacterEncodingFilter();
    encodingFilter.setEncoding("UTF-8");
    encodingFilter.setForceEncoding(true);
    return new Filter[] { encodingFilter };
}
```

---

### 10.5 静态资源 404

在纯注解配置中，`@EnableWebMvc`会完全接管资源映射，默认不暴露`*.html`等

- **解决**：覆盖`addResourceHandlers`：

  ```java
  @Override
  public void addResourceHandlers(ResourceHandlerRegistry registry) {
      registry.addResourceHandler("/static/**")
              .addResourceLocations("/static/");
  }
  ```

- 在 SpringBoot 中，静态资源默认位于 `src/main/resources/static`，无需手动配置

---

### 10.6 请求 404，明明写了 Controller

- **检查**：`@Controller` 或 `@RestController` 是否被扫描到。确认 `@ComponentScan` 包含所在包
- **检查**：`getServletMappings()` 是否匹配（例如映射为 `/*` 和 `/` 的区别）
- **检查**：方法上是否标注了 `@RequestMapping` 且路径正确

---

## 11. 作用域（Scope）快速参考

> SpringMVC 中 `@Controller` / `@RestController` 默认 **单例**，所有请求共享同一个实例 → **警惕成员变量并发修改**

### 11.1 **Spring 支持的作用域**

| 作用域 | 说明 | 典型场景 | 线程安全 |
| :---: | :--- | :--- | :---: |
| `singleton` | 每个 Bean 定义在容器内共享一个实例，默认作用域。可变成员状态需正确处理并发访问 | Service、Controller | 不自动保证 |
| `prototype` | 每次向容器获取都新建实例，Spring 不负责其完整销毁生命周期；直接注入单例时通常只获取一次 | 有状态的临时对象 | 不自动保证，取决于实例是否共享 |
| `request` | 每个 HTTP 请求中共享一个实例，请求结束时清理；注入单例时可使用作用域代理或按需获取 | 请求级上下文 | 不自动保证，同一请求内异步共享仍需注意 |
| `session` | 每个用户会话中共享一个实例，会话结束时清理；同一会话可有多个并发请求 | 登录信息、购物车 | 不自动保证，需处理同一会话的并发访问 |
| `application` | **ServletContext**内唯一，应用启动到关闭。需要自行处理并发读写 | 全局计数器、配置 | ❌ |

---

### 11.2 声明方式

```java
@Controller
@Scope("request")          // 每个请求一个实例
public class MyController { ... }

@Component
@Scope(value = "session", proxyMode = ScopedProxyMode.TARGET_CLASS)
public class UserContext { ... }   // 注入到单例时需加代理
```

---

### 11.3 访问请求/会话数据（常用写法）

| 需求 | 推荐方式 |
| ------ | ---------- |
| 读请求参数/体 | `@RequestParam`、`@RequestBody`、`@PathVariable` |
| 读写请求属性 | `HttpServletRequest` 直接注入 |
| 读写 Session | 注入 `HttpSession` 或 `@SessionAttribute`（只读） |
| 读写 Cookie | `@CookieValue` |
| **请求作用域 Bean** | 声明 `@RequestScope` Bean 后 `@Autowired` |

```java
@GetMapping("/demo")
public String demo(HttpSession session, HttpServletRequest req) {
    session.setAttribute("uid", 123);          // 存session
    Integer uid = (Integer) session.getAttribute("uid"); // 存入的 123 自动装箱为 Integer，不能强转成 String
    req.setAttribute("temp", "abc");            // 请求域
    return "ok";
}
```

---

### 11.4 单例 Controller 安全原则

- **不要**定义可变的成员变量（count、List等）
- **不要**在 Controller 中手动创建线程
- 需要状态 → 放入 `request`/`session` 作用域 Bean 或方法局部变量
- 注入 `prototype` / `request` Bean 到单例 Controller 时，可使用作用域代理，或注入 `ObjectProvider<T>` 按需获取；直接注入通常只在单例创建时解析一次

```java
// 正确：代理模式
@Scope(value = "request", proxyMode = ScopedProxyMode.TARGET_CLASS)
@Component
public class RequestData { ... }

@RestController
public class SafeController {
    @Autowired private RequestData data;   // 注入稳定的代理，由代理定位当前请求对应的目标实例
}
```

---

## 12. 文件上传与下载

### 12.1 文件上传

#### (1) 配置 `MultipartResolver`

SpringMVC 通过 `MultipartResolver` 解析 `multipart/form-data` 请求
在 **Servlet 3.1+** 环境下，推荐使用 **`StandardServletMultipartResolver`**（无需额外依赖）

```java
@Configuration
@EnableWebMvc
public class WebConfig implements WebMvcConfigurer {

    // 1. 注册 MultipartResolver（Bean 名称固定为 multipartResolver）
    @Bean
    public MultipartResolver multipartResolver() {
        return new StandardServletMultipartResolver();
    }

    // 2. 在 AbstractAnnotationConfigDispatcherServletInitializer 中配置上传参数
    //    见下面的自定义初始化器部分
}
```

在 `MyWebAppInitializer` 中重写 `customizeRegistration` 设置上传限制：

```java
public class MyWebAppInitializer extends AbstractAnnotationConfigDispatcherServletInitializer {
    // ... 其他重写方法

    @Override
    protected void customizeRegistration(ServletRegistration.Dynamic registration) {
        // 设置上传临时目录、最大文件大小等
        registration.setMultipartConfig(new MultipartConfigElement(
            "/tmp",                // 临时目录
            10 * 1024 * 1024,      // 最大单个文件 10MB
            50 * 1024 * 1024,      // 整个请求最大 50MB
            1024 * 1024            // 文件写入磁盘的阈值 1MB
        ));
    }
}
```

#### (2) 控制器接收文件

```java
@RestController
@RequestMapping("/api/files")
public class FileController {

    /**
     * 单文件上传
     * @param file 上传的文件，参数名需与表单字段一致
     * @return 文件基本信息
     */
    @PostMapping("/upload")
    public Map<String, Object> upload(@RequestParam("file") MultipartFile file) {
        Map<String, Object> result = new HashMap<>();
        if (!file.isEmpty()) {
            String originalName = file.getOriginalFilename();
            long size = file.getSize();
            // 业务处理：转存至服务器目录 / 对象存储等
            // file.transferTo(new File("/upload/" + originalName));
            result.put("name", originalName);
            result.put("size", size);
            result.put("status", "success");
        } else {
            result.put("status", "fail");
        }
        return result;
    }

    /**
     * 多文件上传
     * @param files 可接收多个同名字段文件
     */
    @PostMapping("/multi-upload")
    public String multiUpload(@RequestParam("files") MultipartFile[] files) {
        for (MultipartFile f : files) {
            // 处理每个文件...
        }
        return "uploaded " + files.length + " files";
    }
}
```

- **注意**：`multipart/form-data` 上传常用 `@RequestParam` 或 `@RequestPart` 绑定 `MultipartFile`，JSON 元数据可用 `@RequestPart`。`@RequestBody` 通过消息转换器读取整个请求体，除 JSON 外也支持文本、字节数组等；原始二进制上传可用 `@RequestBody byte[]`，无需 multipart 解析。

---

### 12.2 文件下载

使用 `ResponseEntity<Resource>` 返回文件流，支持各类文件类型与下载文件名

```java
@GetMapping("/download/{fileName}")
public ResponseEntity<org.springframework.core.io.Resource> download(
        @PathVariable String fileName) throws IOException {

    // 1. 从服务器文件系统加载（生产环境可改为对象存储的 InputStreamResource）
    Path path = Paths.get("/upload/" + fileName);
    org.springframework.core.io.Resource resource = new UrlResource(path.toUri());

    if (!resource.exists()) {
        return ResponseEntity.notFound().build();
    }

    // 2. 设置 Content-Disposition 触发浏览器下载
    String encodedName = URLEncoder.encode(fileName, "UTF-8")
            .replaceAll("\\+", "%20");
    return ResponseEntity.ok()
            .contentType(MediaType.APPLICATION_OCTET_STREAM)
            .header(HttpHeaders.CONTENT_DISPOSITION,
                    "attachment; filename*=UTF-8''" + encodedName)
            .body(resource);
}
```

- **原理**：`Resource` 接口配合 `HttpMessageConverter`（通常 `ResourceHttpMessageConverter`）可直接将文件写入响应输出流
- **文件名编码**：使用 `filename*=UTF-8''` 方式兼容中文名，避免乱码

---

## 13. XML 配置篇（看懂够用）

> 当前主流是纯注解 + Spring Boot，但维护老项目、阅读文档、排查底层问题时仍需看懂 XML。本章只讲 **必须掌握的片段**，不深究

### 13.1 `web.xml`（核心 3 块）

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE web-app PUBLIC "-//Sun Microsystems, Inc.//DTD Web Application 2.3//EN"
 "http://java.sun.com/dtd/web-app_2_3.dtd">
<web-app>

  <display-name>Archetype Created Web Application</display-name>

  <!-- ===== 1. 编码过滤器（解决 POST 中文乱码） ===== -->
  <filter>
    <filter-name>encodingFilter</filter-name>
    <filter-class>org.springframework.web.filter.CharacterEncodingFilter</filter-class>
    
    <!-- 指定编码格式 -->
    <init-param>
      <param-name>encoding</param-name>      <!-- 作用：设置请求和响应的字符集名称 -->
      <param-value>UTF-8</param-value>       <!-- 值：UTF-8（最常用，支持中文） -->
    </init-param>
    
    <!-- 是否强制使用该编码 -->
    <init-param>
      <param-name>forceEncoding</param-name> <!-- 作用：是否强制将请求/响应编码设为上面指定的值 -->
      <param-value>true</param-value>        <!-- true：强制使用UTF-8，解决乱码（推荐）；false：仅在请求未指定编码时使用UTF-8 -->
    </init-param>
  </filter>
  
  <filter-mapping>
    <filter-name>encodingFilter</filter-name>
    <url-pattern>/*</url-pattern>            <!-- 拦截所有请求（含JSP） -->
  </filter-mapping>

  <!-- ===== 2. DispatcherServlet（SpringMVC 总控） ===== -->
  <servlet>
    <servlet-name>springmvc</servlet-name>
    <servlet-class>org.springframework.web.servlet.DispatcherServlet</servlet-class>
    
    <init-param>
      <param-name>contextConfigLocation</param-name>
      <param-value>/WEB-INF/spring-servlet.xml</param-value> <!-- Spring MVC 配置文件位置 -->
    </init-param>
    
    <load-on-startup>1</load-on-startup>     <!-- 容器启动时初始化，避免首次请求慢 -->
  </servlet>

  <!-- ===== 3. Servlet 映射 ===== -->
  <servlet-mapping>
    <servlet-name>springmvc</servlet-name>
    <url-pattern>/</url-pattern>             <!-- 拦截除 JSP 外的所有请求 -->
  </servlet-mapping>

</web-app>
```

**要点**：

- `encodingFilter` + `forceEncoding=true`是乱码解决标准配置
- `filter-mapping` 用 `/*`，`servlet-mapping` 用 `/`
- `contextConfigLocation` 可指向 `classpath:spring-servlet.xml`（文件放 `resources` 下）或 `/WEB-INF/xxx.xml`（放 `WEB-INF` 下）

---

### 13.2 `spring-servlet.xml`（Spring MVC 配置文件）

```xml
<?xml version="1.0" encoding="UTF-8"?>
<beans xmlns="http://www.springframework.org/schema/beans"
       xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
       xmlns:context="http://www.springframework.org/schema/context"
       xmlns:mvc="http://www.springframework.org/schema/mvc"
       xsi:schemaLocation="
           http://www.springframework.org/schema/beans
           http://www.springframework.org/schema/beans/spring-beans.xsd
           http://www.springframework.org/schema/context
           http://www.springframework.org/schema/context/spring-context.xsd
           http://www.springframework.org/schema/mvc
           http://www.springframework.org/schema/mvc/spring-mvc.xsd">

    <!-- 组件扫描（让 Spring 找到 @Controller） -->
    <context:component-scan base-package="com.example.controller"/>

    <!-- 注解驱动（支持 @RequestMapping、@ResponseBody、JSON 转换等） -->
    <mvc:annotation-driven/>

</beans>
```

==**要点**==：

- `base-package` **写错 → 404**
- **删除**`<mvc:annotation-driven/>` → `@ResponseBody`返回对象会 **406** 或不能转 JSON
- `xmlns`那些命名空间直接复制，不要手改

---

### 13.3 ==**与注解版的映射关系**==

| XML 配置 | 注解 / Java Config 替代 |
| ---------- | ------------------------ |
| `web.xml` | `AbstractAnnotationConfigDispatcherServletInitializer` |
| `<filter>` + `CharacterEncodingFilter` | `getServletFilters()` 方法返回 `CharacterEncodingFilter` |
| `<context:component-scan>` | `@ComponentScan` |
| `<mvc:annotation-driven/>` | `@EnableWebMvc` |
| `<bean>` 定义视图解析器、拦截器等 | `WebMvcConfigurer` 接口方法（`addInterceptors`、`configureViewResolvers`） |

---

### 13.4 你需要会什么？（达标标准）

- **能看懂**：知道`web.xml`中三块配置的作用，能定位乱码、404 问题
- **能修改**：改包名、改文件路径、加一个 filter
- **不要求**：手写复杂的 `<bean>` 配置、记命名空间细节、写 DTD

> 一句话：XML 是过去式，但它是理解 Spring Boot 自动配置的“底片”。能读懂，排错时不慌即可

---

## 附录：完整项目结构示例

```java
src/main/java
 └ com.example
    ├ config
    │   ├ MyWebAppInitializer.java
    │   ├ RootConfig.java
    │   └ WebConfig.java
    ├ controller
    │   └ UserController.java
    ├ interceptor
    │   └ LoginInterceptor.java
    └ advice
        └ GlobalExceptionHandler.java
```

编译后部署至 Tomcat 即可运行，所有请求从 `/` 进入 `DispatcherServlet`，按照本文讲解的流程执行

---
