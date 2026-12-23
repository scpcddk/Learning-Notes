---
markmap:
  initialExpandLevel: 2
---

# Nginx 工程实战手册（云原生 / AIOps 方向）

---

## 1. 全局骨架：一个请求如何被接管

**看懂 30%**：只要明白一个 `server` 块监听一个端口，一个 `location` 匹配一条路径。

```nginx
# 指定 Nginx 工作进程的数量，通常设置为服务器 CPU 核心数，
# 以充分利用多核 CPU 的并发处理能力。
worker_processes  1;

# events 块用于配置 Nginx 处理连接的方式
events {
    # 每个工作进程可以同时处理的最大连接数。
    # 该数值应根据系统资源（如文件描述符限制）和预期负载调整。
    worker_connections  1024;
}

# http 块是 Nginx 处理 HTTP 请求的核心配置
http {
    # 定义一个虚拟主机（server）配置
    server {
        # 监听 80 端口（默认的 HTTP 端口）
        listen       80;
        # 指定该虚拟主机响应的域名，当请求的 Host 头匹配 example.com 时生效
        server_name  example.com;

        # 匹配根路径 / 的请求
        location / {
            # 指定静态文件的根目录，Nginx 会在此目录下查找请求的文件
            root   /usr/share/nginx/html;
            # 当请求的是目录时，默认返回 index.html 文件（首页返回）
            index  index.html;
        }

        # 匹配以 /api/ 开头的请求，用于反向代理到后端服务
        location /api/ {
            # 将匹配到的请求转发给名为 backend 的上游服务器（需在 upstream 中定义）
            # 注意：这里仅作示例，实际需配置 upstream 块或直接写完整地址，如 http://127.0.0.1:8080
            proxy_pass http://backend;
        }
    }
}
```

![alt text](<Image/屏幕截图 2026-08-18 192520.png>)
![alt text](<Image/屏幕截图 2026-08-18 192715.png>)

---

## 2. location 匹配规则（绝对的配置核心）

**看懂 50%**：记住这张优先级表就能解决 90% 的转发问题。

| 优先级 | 符号 | 示例 | 行为 |
|--------|------|------|------|
| 最高 | `=` | `= /api/health` | **精确匹配**，立即停止搜索 |
| 高 | `^~` | `^~ /images/` | **前缀匹配**，匹配后不再检查正则 |
| 中 | `~` `~*` | `~ \.php$` | **正则匹配**（`~` 区分大小写，`~*` 不区分） |
| 低 | 无符号 | `/` | 普通前缀匹配，**最长匹配**优先 |

**匹配顺序（同一层 location）**：精确匹配 `=` 命中即结束；否则先找最长前缀。仅当这个最长前缀带 `^~` 时跳过正则；否则按配置顺序尝试正则，首个命中者生效，无正则命中则使用最长前缀。嵌套 location 还需结合所在层级分析。

---

## 3. 反向代理核心配置（proxy_pass 与请求头传递）

反向代理就是 Nginx **替客户端把请求转发给后端服务器**，再**把后端响应返回给客户端**。这是 Nginx 最核心的用途。

**对比**：

| 核心维度 | 正向代理 | 反向代理 |
| :--- | :--- | :--- |
| **代理主体** | 代表**客户端**发起请求 | 代表**服务端**接收请求 |
| **隐藏对象** | 隐藏真实客户端IP，保护隐私 | 隐藏真实服务器IP，增强安全 |
| **典型应用** | VPN翻墙、突破地域限制 | Nginx / Apache、负载均衡、CDN |
| **核心价值** | 解决客户端访问受限问题 | 提升服务高可用与并发能力 |

> [!TIP]
> 正向代理是“替用户办事”，反向代理是“替服务器办事”，二者在网络传输中起到了完全不同的**桥梁作用**

![alt text](<Image/屏幕截图 2026-08-19 112411.png>)

### 3.1 proxy_pass 的尾巴区别（极易踩坑）

**看懂 30%**：加不加 `/` 影响路径拼接。

```nginx
location /api/ {
    # 有 /  : /api/user → http://backend/user
    proxy_pass http://backend/;

    # 无 / 的替代写法：/api/user → http://backend/api/user
    # proxy_pass http://backend;  # 与上面二选一，不能同时配置
}
```

> [!TIP]
> 按后端实际路由决定是否保留前缀；带 URI 的 proxy_pass 会替换匹配的前缀，不能一律加 `/`。

### 3.2 必须传递的请求头（后端获取真实信息的关键）

默认情况下，Nginx 转发请求时不会自动带上客户端的真实 IP、原始协议等信息，后端 Spring Boot 拿到的可能是 `127.0.0.1`。必须手动设置：

```nginx
location /api/ {
    proxy_pass http://backend/;

    # 保留原始 Host 头，后端才能知道用户访问的是哪个域名
    proxy_set_header Host $host;

    # 传递客户端真实 IP（后端通过 X-Real-IP 获取）
    proxy_set_header X-Real-IP $remote_addr;

    # 传递代理链路上的所有 IP（标准写法，后端通过 X-Forwarded-For 获取）
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

    # 传递原始协议（http 或 https），后端用于判断是否走 HTTPS
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

<details><summary>补充理解</summary>

### 补充理解

这段配置是 **Nginx 反向代理时的“信息传递”设置**，目的是让后端的 Spring Boot 服务能知道“真正的客户端是谁、用的什么协议、访问的哪个域名”，而不是只知道“请求是从 Nginx 转发过来的”。

---

#### 为什么需要这些配置？

默认情况下，客户端请求流程是这样的：

```
客户端(浏览器)  →  Nginx(反向代理)  →  后端 Spring Boot(8080)
```

如果 Nginx 不做任何设置，后端 Spring Boot 收到请求时，看到的信息是：

- **来源 IP**：`127.0.0.1` 或 Nginx 所在机器的 IP（因为请求是 Nginx 发起的）
- **Host 头**：可能变成了 `backend` 或 `127.0.0.1:8080`（取决于 Nginx 配置）
- **协议**：后端以为客户端用的是 HTTP，而实际上客户端可能用的是 HTTPS

**结果就是**：后端无法知道真正的客户端是谁、用的什么协议，日志里全是内网 IP，无法做用户分析、安全审计、限流等。

---

#### 逐行解释这段配置的作用

```nginx
location /api/ {
    proxy_pass http://backend/;

    # 1. 保留原始 Host 头
    proxy_set_header Host $host;

    # 2. 传递客户端真实 IP
    proxy_set_header X-Real-IP $remote_addr;

    # 3. 传递代理链路上的所有 IP
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

    # 4. 传递原始协议
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

| 配置行 | 作用 | 后端如何获取 |
|--------|------|--------------|
| `proxy_set_header Host $host;` | 把客户端请求的原始 `Host` 头（如 `www.example.com`）传给后端，而不是 Nginx 自己定义的 `backend` | Spring Boot 通过 `request.getServerName()` 或 `@RequestHeader("Host")` 获取 |
| `proxy_set_header X-Real-IP $remote_addr;` | 把真实客户端 IP 放在 `X-Real-IP` 头里传给后端 | Spring Boot 通过 `request.getHeader("X-Real-IP")` 获取 |
| `proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;` | 把客户端 IP 追加到 `X-Forwarded-For` 头中，如果请求已经经过其他代理，会保留完整链路 | Spring Boot 通过解析 `X-Forwarded-For` 获取（需配置） |
| `proxy_set_header X-Forwarded-Proto $scheme;` | 把客户端使用的协议（http 或 https）放在 `X-Forwarded-Proto` 头里 | Spring Boot 判断请求是否走 HTTPS（如生成绝对 URL） |

---

#### 不配置会有什么问题？

假设你的项目上线后，后端 Spring Boot 的访问日志里记录到的 IP 全是 `127.0.0.1`：

- 无法统计用户地域分布
- 无法对恶意 IP 进行封禁
- 无法实现基于 IP 的限流
- 如果后端生成回调地址或 OAuth 重定向地址，可能用 `http` 而不是 `https`，导致安全警告

所以，**在 Nginx 做反向代理时，这几行是标准配置，直接复制即可**。

---

#### 后端 Spring Boot 如何配合

光有 Nginx 配置还不够，Spring Boot 需要**信任这些头**，并从中解析出真实信息。常见做法：

##### 方法一：开启 Forwarded Headers 支持（推荐）

在 `application.yml` 中添加：

```yaml
# 按层级合并到对应配置位置，保持缩进并核对引用的服务、端口或文件。
server:
  forward-headers-strategy: native
```

容器可根据受信任代理配置解析这些头。只信任已知代理，并限制后端直接暴露；不能直接信任客户端可伪造的 X-Forwarded-For。若 Nginx 前还有代理，$remote_addr 是上一跳，需按可信链配置 real_ip/转发头处理。

##### 方法二：手动获取

也可以在代码中手动读取：

```java
// 前提：容器已按已知代理配置 RemoteIpValve 等处理，且后端禁止绕过代理直接访问
String clientIp = request.getRemoteAddr();
// 不直接信任任意客户端提供的 X-Forwarded-For 字符串作为审计或权限依据。
```

---

#### 总结

这段配置就是 **让后端“看见”真实世界的桥**。没有它，后端就像被蒙住了眼睛，只能看到 Nginx 这一层。加上它，后端就能知道客户端是谁、用的什么协议、访问的哪个域名，从而做出正确的业务判断和日志记录。
</details>


> [!TIP]
> 在 Spring Boot 中，如果想要正确获取客户端 IP，通常需要配置 `server.forward-headers-strategy=NATIVE` 或使用 `X-Forwarded-For` 解析。

### 3.3 超时与缓冲控制（防止后端拖垮 Nginx）

```nginx
location /api/ {
    proxy_pass http://backend/;

    # 连接后端超时时间（默认 60s，建议调小）
    proxy_connect_timeout 2s;

    # 两次读取上游数据之间的空闲超时（默认 60s），不是请求总耗时
    proxy_read_timeout 10s;

    # 两次向上游写数据之间的空闲超时，不是上传总耗时
    proxy_send_timeout 10s;
}
```

> [!TIP]
> 这些超时参数在微服务场景下非常重要，如果后端某个服务挂起，Nginx 能快速失败并返回错误，而不是无限等待。

### 3.4 反向代理与 HTTP 重定向

**反向代理由 Nginx 发起上游请求。** `proxy_pass` 指定上游地址。Nginx 转发请求，再把上游响应送回浏览器。客户端使用的是站点入口的 URL，上游可以是只有 Nginx 能访问的内网服务。 [Nginx `proxy_pass`](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass)

**重定向由客户端发起下一次请求。** Nginx 可用 `return 302` 直接返回状态码和 `Location` 响应头。客户端跟随跳转时，向 `Location` 指向的地址发出新请求。该地址可以是同一站点上的路径、同一域名的 HTTPS 入口或另一个站点。浏览器跟随顶层页面跳转时，地址栏会显示跳转后的 URL。第 12.2 节的 HTTP 跳转 HTTPS 就是这一机制的应用。 [Nginx `return`](https://nginx.org/en/docs/http/ngx_http_rewrite_module.html#return) · [HTTP 重定向](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.4)

```mermaid
%%{init: {
  "theme": "base",
  "htmlLabels": true,
  "themeVariables": {
    "darkMode": false,
    "fontFamily": "Microsoft YaHei, PingFang SC, Arial, sans-serif",
    "fontSize": "16px",
    "background": "#ffffff",
    "primaryTextColor": "#382820",
    "lineColor": "#755d50",
    "edgeLabelBackground": "#fff8f2"
  },
  "flowchart": {
    "curve": "bumpX",
    "diagramPadding": 16,
    "nodeSpacing": 28,
    "rankSpacing": 72,
    "padding": 16,
    "subGraphTitleMargin": {"top": 4, "bottom": 12}
  },
  "themeCSS": "background-color:#ffffff; .node .outer-path, .node rect { filter:drop-shadow(0 2px 2px #00000018); } [data-id=redirectGuide], [data-id=alignGuide] { opacity:0; }"
}}%%
flowchart TB
    subgraph ProxyFlow["<b>反向代理</b>"]
        direction LR
        ProxyBrowser("<div style='width:148px;text-align:center;line-height:1.6'><b style='font-size:18px'>浏览器</b><br/>使用站点入口 URL</div>")
        ProxyNginx("<div style='width:148px;text-align:center;line-height:1.6'><b style='font-size:18px'>Nginx</b><br/>发出上游请求</div>")
        Backend("<div style='width:148px;text-align:center;line-height:1.6'><b style='font-size:18px'>后端服务</b><br/>处理转发的请求</div>")
        ProxyBrowser --> ProxyNginx --> Backend
    end

    subgraph RedirectFlow["<b>重定向</b>"]
        direction LR
        RedirectBrowser("<div style='width:148px;text-align:center;line-height:1.6'><b style='font-size:18px'>浏览器</b><br/>跟随跳转</div>")
        RedirectNginx("<div style='width:148px;text-align:center;line-height:1.6'><b style='font-size:18px'>Nginx</b><br/>返回 302 和 Location</div>")
        Target("<div style='width:148px;text-align:center;line-height:1.6'><b style='font-size:18px'>新地址</b><br/>由 Location 指定</div>")
        %% 两条透明连线用来让三个节点同高、等距。
        RedirectBrowser redirectGuide@---|浏览器重新发起请求| Target
        RedirectBrowser --> RedirectNginx
        RedirectNginx -->|302| RedirectBrowser
        RedirectNginx alignGuide@---|302| Target
        RedirectBrowser follow@-->|浏览器重新发起请求| Target
    end

    ProxyFlow ~~~ RedirectFlow
    follow@{ curve: stepAfter }
    linkStyle 2,5 stroke:transparent,color:transparent
    linkStyle 6 stroke:#4d867c,stroke-width:2px,color:#35685e

    classDef cream fill:#fff4e9,stroke:#d5a58b,color:#382820,stroke-width:1px;
    classDef peach fill:#ffe2cc,stroke:#bd7f5d,color:#382820,stroke-width:1px;
    classDef olive fill:#e7eac6,stroke:#838b50,color:#382820,stroke-width:1px;
    classDef rose fill:#f5ddea,stroke:#af7897,color:#382820,stroke-width:1px;
    class ProxyBrowser,RedirectBrowser cream;
    class ProxyNginx,RedirectNginx peach;
    class Backend olive;
    class Target rose;
    style ProxyFlow fill:#fffdf9,stroke:#e6d5c8,color:#382820
    style RedirectFlow fill:#fffdf9,stroke:#e6d5c8,color:#382820
```

---

## 4. 常用内置变量（日志与观测必用）

**理解即可**，需要时查表。这些是 AIOps 日志分析的基础。

| 变量 | 含义 |
|------|------|
| `$remote_addr` | 客户端 IP |
| `$time_local` | 本地时间 |
| `$request` | 原始请求行 (`GET /api HTTP/1.1`) |
| `$status` | 响应状态码 |
| `$body_bytes_sent` | 响应体大小 |
| `$request_time` | 请求处理总时间（秒） |
| `$upstream_response_time` | 上游服务器响应时间（秒） |
| `$upstream_addr` | 上游服务器地址 |

---

## 5. 静态文件与缓存（前端部署必备）

```nginx
# 1. 根路径 / 的请求处理规则
location / {
    # 指定静态文件的根目录，最终路径为 /app/dist + 请求的 URI
    # 例如请求 /css/style.css 则查找 /app/dist/css/style.css
    root   /app/dist;

    # 当请求的 URI 以 / 结尾（即目录）时，默认返回 index.html
    index  index.html;

    # try_files 按顺序尝试(先查找文件，再尝试目录，最后回退到 index.html，确保 SPA 路由正常工作)：
    #   $uri          —— 尝试直接匹配文件（如 /about.html）
    #   $uri/         —— 尝试作为目录处理（如 /about/ 则查找 /app/dist/about/index.html）
    #   /index.html   —— 如果以上都不存在，则返回根目录的 index.html
    # 这解决了 Vue/React 等 SPA 应用使用 history 模式时，刷新非根路径（如 /user/123）导致 404 的问题，
    # 因为所有路径都会 fallback 到 index.html，由前端路由接管。
    try_files $uri $uri/ /index.html;
}

# 2. 静态资源（图片、CSS、JS）的缓存策略
# 使用 ~* 表示不区分大小写的正则匹配，匹配常见的静态文件扩展名
location ~* \.(jpg|jpeg|png|gif|ico|css|js)$ {
    # 设置浏览器缓存过期时间为 30 天（客户端可缓存）
    expires 30d;

    # 添加响应头 Cache-Control: public，允许任何中间代理（如 CDN）缓存该资源，
    # 同时与 expires 配合，告知浏览器缓存的有效期。
    add_header Cache-Control "public";
}
```

> [!TIP]
> `root` vs `alias`：`root` 会把 location 路径拼到后面；`alias` 是别名替换。日常用 `root` 就够了。

![alt text](<Image/屏幕截图 2026-08-18 193249.png>)

---
 
## 6. 跨域与常见头处理（直接复制）

```nginx
# 根据 location 选择代理路径，核对 proxy_pass 的 URI、上游地址和转发头。
location /api/ {
    add_header Access-Control-Allow-Origin *;
    add_header Access-Control-Allow-Methods 'GET, POST, OPTIONS';
    add_header Access-Control-Allow-Headers 'Content-Type, Authorization';
    if ($request_method = OPTIONS) {
        return 204;
    }
    proxy_pass http://backend/;
}
```

---

## 7. 负载均衡与高级容灾

**基础（看懂 30%）**：用 `upstream` 定义一组后端。
**进阶（看懂 70%）**：配置权重、失败重试、备份节点和重试策略。

![alt text](<Image/屏幕截图 2026-08-19 163209.png>)

```nginx
# 定义上游服务器组（后端服务集群）
upstream backend {
    # 主节点 1：权重 3（每 4 次请求中，约 3 次转发到此节点）
    # max_fails=2 表示在 fail_timeout（30秒）内，若该节点失败次数达到 2 次，则将其标记为“不可用”
    # fail_timeout=30s 既是失败计数窗口，也是节点被摘除后的恢复探测周期（30秒后重新尝试连接）
    server 10.0.0.1:8080 weight=3 max_fails=2 fail_timeout=30s;

    # 主节点 2：权重 1（普通节点，无额外失败阈值，使用默认值：max_fails=1，fail_timeout=10s）
    server 10.0.0.2:8080 weight=1;

    # 热备节点：仅在所有非 backup 节点（即 10.0.0.1 和 10.0.0.2）均被标记为不可用时，才会接收请求
    # 平时不参与负载均衡，也无需设置 max_fails（因为只有被启用后才会开始统计）
    server 10.0.0.3:8080 backup;
}

server {
    # 匹配 /api/ 路径的请求
    location /api/ {
        # 将请求代理到 upstream 组 "backend"
        # 注意：末尾带 "/" 表示将匹配路径部分替换（如 /api/user -> /user）
        proxy_pass http://backend/;

        # 与后端建立连接的超时时间（2 秒），超时则视为失败
        proxy_connect_timeout 2s;

        # 从后端读取响应的超时时间（10 秒），超时则视为失败
        proxy_read_timeout 10s;

        # 定义在何种情况下，Nginx 会将请求尝试转发给下一个后端节点（重试）
        # error             ：建立连接、发送请求或读取响应头时发生网络错误
        # timeout           ：连接超时、读取超时等
        # http_502/503/504  ：后端返回这些状态码时触发重试（5xx 类错误）
        proxy_next_upstream error timeout http_502 http_503 http_504;

        # 重试的最大次数（包括第一次尝试），这里设置为 2，即最多尝试 2 个节点
        # 若所有节点均失败，则返回最后一次尝试的错误响应给客户端
        proxy_next_upstream_tries 2;

        # 继续切换节点的时间窗口（10 秒），不等于整个请求的硬超时
        proxy_next_upstream_timeout 10s;
    }
}
```

### 7.1 关键行为总结

| 参数/机制 | 作用 |
|--------|------|
| `weight` | 加权轮询，权重越高被选中的概率越大 |
| `max_fails` + `fail_timeout` | 故障摘除机制：在 `fail_timeout` 秒内，若某节点失败次数达到 `max_fails`，则该节点被临时标记为“不可用”，后续请求不再转发给它，直到 `fail_timeout` 结束后重新探测。 |
| `backup` | 备用节点，平时不参与调度；仅当所有非 `backup` 节点均不可用时才启用。 |
| `proxy_next_upstream` | 允许在遇到指定错误时自动重试下一个节点，提高可用性。 |
| `proxy_next_upstream_tries` | 限制重试次数（含首次），避免无限重试。 |
| `proxy_next_upstream_timeout` | 限制还能发起下一次重试的时间窗口，不会强制中止正在进行的上游尝试。 |

### 7.2 注意事项

1. **超时与重试的关系**  
   - 当 `proxy_connect_timeout` 或 `proxy_read_timeout` 触发时，会被 `proxy_next_upstream` 捕获并触发重试。
   - `proxy_next_upstream_timeout` 限制是否继续尝试下一个节点；单次连接/读写超时仍各自生效，总耗时可能超过此值。

2. **故障恢复机制**  
   - 节点被摘除后，Nginx 会在 `fail_timeout` 结束后，尝试将请求转发给它（相当于探测），若探测成功则恢复权重，否则再次开始计数。

3. **`backup` 节点的行为**  
   - `backup` 节点本身也会受到 `max_fails` 和 `fail_timeout` 影响，但只有在它被激活（即主节点全挂）后，这些参数才生效。

4. **使用建议**  
   - 若业务对稳定性要求高，可适当调大 `proxy_next_upstream_tries` 和 `proxy_next_upstream_timeout`。
   - 若后端服务经常出现非致命错误（如偶发 502），可加入 `http_500` 到重试条件中，但需注意幂等性（GET/HEAD 重试安全，POST 等非幂等请求需谨慎）。
   - `fail_timeout` 不宜过短，否则可能因网络抖动频繁摘除节点；也不宜过长，会导致故障恢复慢。

---

## 8. JSON 格式日志（直通 AIOps）

**看懂 70%**：自定义日志字段，供 ELK 或 AIOps 算法消费。

```nginx
# 在 upstream 中定义后端集合，后续由代理指令引用其名称。
log_format json_combined escape=json '{'
    '"timestamp":"$time_iso8601",'
    '"request_id":"$request_id",'
    '"client_ip":"$remote_addr",'
    '"request":"$request",'
    '"status":$status,'
    '"body_bytes_sent":$body_bytes_sent,'
    '"request_time":$request_time,'
    '"upstream_response_time":"$upstream_response_time",'
    '"upstream_addr":"$upstream_addr"'
'}';

access_log /var/log/nginx/access.log json_combined;
```

`access.log`记录：

用户访问了什么，以及 Nginx 怎么处理了这个请求

`error.log`记录：

Nginx 自己遇到的错误

---

## 9. 注入全链路追踪 ID（为 AIOps 铺路）

**理解即可**：让每条请求在 Nginx 和后端日志中带上同一个 ID，方便故障串联。

```nginx
location /api/ {
    proxy_set_header X-Request-Id $request_id;   # Nginx 1.11.0+ 内置变量
    proxy_pass http://backend/;
}
```

后端（Spring Boot）从请求头取出 `X-Request-Id` 并打印到日志，即可完成全链路串联。

---

## 10. 开启基本监控指标（直通 Prometheus）

**看懂 50%**：`stub_status` 能暴露连接数、请求数。

```nginx
location /nginx_status {
    stub_status on;
    access_log off;
    allow 127.0.0.1;          # 只允许本机或 exporter 访问
    deny all;
}
```

页面输出示例：

```
Active connections: 3
server accepts handled requests
 100 100 200
Reading: 0 Writing: 1 Waiting: 2
```

Prometheus 会通过 exporter 将这些数字转成时序数据。

---

## 11. 一键接入 Prometheus Exporter（云原生必备）

**会用即可**：Docker 启动 exporter 抓取 `stub_status`。

```bash
# 用指定镜像创建容器，核对启动参数、宿主端口和挂载位置。
docker run -d \
  --name nginx-exporter \
  --network host \
  nginx/nginx-prometheus-exporter:latest \
  -nginx.scrape-uri=http://127.0.0.1:80/nginx_status
```

之后在 Prometheus 配置 target 为 `你的IP:9113`，Grafana 即可画出 QPS、并发等面板。

---

## 12. HTTPS 与安全加固（生产必备）

**看懂 50%**：知道 HTTPS 在 Nginx 上就是加一个 443 端口的 server 块，配上证书路径，再把 HTTP 跳转到 HTTPS
**看懂 70%**：能配置 TLS 版本、安全响应头，并理解与 Spring Boot 配合时的协议传递

![alt text](<Image/屏幕截图 2026-08-19 175053.png>)

### 12.1 基础 HTTPS 配置

```nginx
server {
    listen 443 ssl;
    server_name example.com;

    # 证书文件路径（公钥证书）
    ssl_certificate     /etc/nginx/certs/fullchain.pem;
    # 私钥文件路径
    ssl_certificate_key /etc/nginx/certs/privkey.pem;

    # 只启用 TLS 1.2 和 1.3（禁用过时的 SSLv3、TLS 1.0、1.1）
    ssl_protocols TLSv1.2 TLSv1.3;

    # 选用安全的加密套件（可参考 Mozilla SSL Configuration Generator）

    # 指定服务器允许使用的 TLS 加密套件列表。
    # 加密套件决定了客户端与服务器之间如何加密通信，直接关系到连接的安全性。
    ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';

    # 让服务器优先使用自己定义的加密套件顺序，而不是客户端的偏好顺序。
    # 好处：防止客户端故意选择较弱的加密套件（降级攻击），确保始终使用我们指定的安全套件。
    ssl_prefer_server_ciphers on;

    # 其他 location 配置...
    location / {
        root /app/dist;
        index index.html;
        try_files $uri $uri/ /index.html;
    }
}
```

> [!NOTE]
> **证书获取方式**：
> 
> - **自签名**：`openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout privkey.pem -out fullchain.pem`
> - **Let's Encrypt**：使用 `certbot` 自动申请和续期。

### 12.2 HTTP 自动跳转 HTTPS

再配一个 80 端口的 server，将所有 HTTP 请求 301 重定向到 HTTPS。

```nginx
server {
    listen 80;
    server_name example.com;

    # 保留原始路径和查询参数，重定向到 https
    return 301 https://$host$request_uri;
}
```

> 这样用户访问 `http://example.com/api/user` 会自动跳到 `https://example.com/api/user`。

### 12.3 安全响应头（防常见 Web 攻击）

```nginx
server {
    listen 443 ssl;
    server_name example.com;

    # 防止点击劫持：禁止页面被嵌入 iframe
    add_header X-Frame-Options "SAMEORIGIN" always;

    # 防止 MIME 类型嗅探
    add_header X-Content-Type-Options "nosniff" always;

    # 旧式 XSS 过滤已废弃，以 CSP 等机制为主
    add_header X-XSS-Protection "0" always;

    # 内容安全策略（CSP），按需调整
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';" always;

    # 强制浏览器在指定时间内使用 HTTPS（HSTS，只加在 HTTPS server 块）
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # 其余 location...
}
```

> [!NOTE]
> `always` 参数确保即使返回错误页（如 404、500）也会带上这些头。

### 12.4 其他安全加固措施

```nginx
# 1. 隐藏 Nginx 版本号（放在 http 块，全局生效）
server_tokens off;

# 2. 限制请求方法（放在 server 或 location 块）
if ($request_method !~ ^(GET|POST)$) {
    return 405;
}

# 3. 防盗链（放在静态资源 location 中）
location ~* \.(jpg|jpeg|png|gif|css|js)$ {
    valid_referers none blocked example.com *.example.com;
    if ($invalid_referer) {
        return 403;
    }
}

# 4. 限流防 CC 攻击（放在 http 块定义，location 中引用）
http {
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;

    server {
        location /api/ {
            limit_req zone=api_limit burst=20 nodelay;
            proxy_pass http://backend/;
        }
    }
}
```

> [!NOTE]
>
> - `server_tokens off;` 建议放在 `http` 块，全局隐藏版本号
> - 限制请求方法通常放在 `server` 或具体 `location` 中，注意避免误伤正常请求
> - 防盗链的 `valid_referers` 需根据你的实际域名调整白名单
> - 限流使用 `limit_req_zone` 定义内存区域，`limit_req` 应用规则，`burst` 允许突发流量，`nodelay` 表示 burst 容量内的突发请求立即处理，超过 burst 才拒绝

### 12.5 与 Spring Boot 配合的注意事项

当 Nginx 终止 HTTPS 后，内部转发给 Spring Boot 的通常又是 HTTP。所以需要正确传递协议信息，让后端知道原始请求是 HTTPS。

```nginx
location /api/ {
    proxy_pass http://backend/;

    # 关键：传递原始协议（https），后端才知道用户用的是 HTTPS
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header Host $host;
}
```

Spring Boot 侧配置信任这些头：

```yaml
# 按层级合并到对应配置位置，保持缩进并核对引用的服务、端口或文件。
server:
  forward-headers-strategy: native
```

这样后端在生成绝对 URL、处理重定向、安全校验时，会认为是 HTTPS。

### 12.6 常用安全排查点

- 证书过期：`openssl x509 -enddate -noout -in fullchain.pem`
- 测试 TLS 安全性：使用在线工具（如 SSL Labs）或 `nmap --script ssl-enum-ciphers`
- 别忘了给 80 端口做跳转，否则用户手动输入 `http://` 就无法升级到 HTTPS。

---

## 13. 性能调优与故障排查

**看懂 30%**：知道 Nginx 有哪些常见性能配置项，以及遇到 502/504/403/404 时能定位到后端、超时或路径权限问题。  
**看懂 70%**：能根据业务场景调整连接复用、压缩、缓冲区，并通过日志和监控快速定位慢请求、后端故障及静态资源问题。

### 13.1 基础性能优化配置（直接复制）

```nginx
# 放在 http 块，全局生效

# 1. 开启高效文件传输模式
sendfile on;
# 在 sendfile 开启时，将 HTTP 响应头与文件数据合并发送，减少网络包
tcp_nopush on;
# 对于 keep-alive 连接，关闭 Nagle 算法，及时发送小数据包（降低延迟）
tcp_nodelay on;

# 2. 客户端长连接超时时间（秒）
keepalive_timeout 65;

# 3. Gzip 压缩响应体，降低带宽消耗（传输量减少 60%~80%）
gzip on;
# 仅压缩大于 1KB 的响应，避免微小文件压缩反而耗 CPU
gzip_min_length 1k;
# 压缩级别（1-9），6 是性能与压缩率的平衡点（性价比最优）
gzip_comp_level 6;
# 指定需要压缩的 MIME 类型
gzip_types text/plain text/css application/json application/javascript image/svg+xml;
# 在响应头中添加 Vary: Accept-Encoding，告知缓存服务器根据编码区分缓存
gzip_vary on;

# worker_rlimit_nofile 65535; 必须放在 nginx.conf 最外层 main 上下文，不能放在 http 内
```

> [!TIP]
> **效果参考**：200KB 的静态资源经 Gzip 压缩后可降至约 40KB（体积 -80%），同等带宽下用户下载速度提升 5 倍以上。`gzip_comp_level 6` 是 CPU 与压缩率的最佳平衡点。

### 13.2 上游连接复用（降低后端延迟）

未启用上游连接复用的配置下，Nginx 转发请求通常需要新建 TCP 连接，高并发时开销大。配置 `upstream keepalive` 复用连接：

```nginx
upstream backend {
    server 10.0.0.1:8080;
    server 10.0.0.2:8080;

    # 保持与后端的空闲长连接数量（每个 worker 进程）
    keepalive 32;
}

server {
    location /api/ {
        proxy_pass http://backend/;

        proxy_http_version 1.1;
        proxy_set_header Connection "";
    }
}
```

> [!TIP]
> 能显著降低 Spring Boot 后端的 TIME_WAIT 连接数，提高吞吐量。

### 13.3 缓冲区大小调整（防止大响应报错）

响应头超过首部缓冲区可能导致 502；大响应体通常可缓冲到临时文件或流式发送，不会仅因总大小超过内存缓冲区就必然截断：

```nginx
location /api/ {
    proxy_pass http://backend/;

    proxy_buffer_size 16k;
    proxy_buffers 8 32k;
    proxy_busy_buffers_size 64k;
    proxy_max_temp_file_size 0;  # 禁止响应缓冲写临时文件，但不等于关闭内存缓冲；流式响应可按需 proxy_buffering off
}
```

> [!TIP]
> 若后端返回超大 JSON（如导出报表），可适当调大 `proxy_buffers` 或设 `proxy_max_temp_file_size 0` 避免磁盘 I/O 瓶颈。

### 13.4 浏览器缓存 — 30 天秒开

对静态资源设置强缓存，减少重复请求，大幅提升加载速度：

```nginx
# 先匹配请求路径，再执行对应处理。核对匹配修饰符和资源路径。
location ~* \.(jpg|png|css|js)$ {
    expires 30d;
    add_header Cache-Control "public, max-age=2592000";
}
```

> [!TIP]
> **流程**：首次访问走网络下载并缓存；之后 30 天内直接从本地读取，实现“秒开”，大幅减轻服务器压力。

### 13.5 故障排查：502 Bad Gateway

**502 Bad Gateway** 表示网关或代理在处理请求时未能从上游获得有效响应。Nginx 正常运行时，上游端口没有进程监听也可能使它返回 `502`。根据该请求的错误日志，再判断该查代理配置、网络还是上游服务。 [HTTP 502 语义](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.3)

> [!TIP]
> **几十毫秒内返回 `502`，优先查拒连、连接重置或上游提前关闭。** 耗时只能帮助排序。上游也可能直接返回 HTTP `502`，再由 Nginx 转发。对照同一次请求的错误日志、上游地址和后端日志，判断失败发生在哪一段。

#### 13.5.1 从错误日志判断失败阶段

1. **查看 Nginx 错误日志**（第一步）  
   `tail -20 /var/log/nginx/error.log`  
   **关键词**：`connect() failed (111: Connection refused)` 或 `upstream prematurely closed connection`

2. **识别典型错误特征**  
   - **连接被拒**（`Connection refused`）说明目标拒绝了连接。后端可能还没开始监听、端口写错，或网络策略主动拒绝了连接。
   - **无此文件或目录**（`No such file or directory`）要看操作对象。连接上游 Unix 套接字时找不到套接字文件可导致 `502`。读取本地静态文件时，文件缺失通常返回 `404`，访问被拒通常返回 `403`（见 §13.7）。
   - **主动断开连接**。若 `Connection reset by peer` 或 `upstream prematurely closed connection` 出现在读取上游响应头阶段，说明已连上但未收到完整响应头。对照同一时刻的后端异常和重启记录，不能仅凭断连认定进程崩溃。

   同一条日志出现 `111: Connection refused` 和 `while connecting to upstream` 时，错误发生在建立上游连接的阶段。用该条日志的 `upstream` 字段找到实际连接目标，再按顺序核对。 [Linux `connect(2)`](https://man7.org/linux/man-pages/man2/connect.2.html#ERRORS)

   | 顺序 | 检查对象 | 怎么核对 |
   | --- | --- | --- |
   | 1 | 地址 | 对照命中的 `location`、`proxy_pass` 和所引用的 `upstream`，确认请求实际发往哪个主机。配置使用服务名时，核对它从 Nginx 所在网络解析到的是否为预期地址。 |
   | 2 | 端口 | 确认 `proxy_pass` 中的端口与后端实际监听端口一致。例如后端在 `8080` 而配置写成 `8081`，服务再正常也连不上。 |
   | 3 | 服务 | 确认后端进程已启动、正在监听，且没有在启动后退出或反复重启。 |
   | 4 | 监听地址 | 确认监听地址能从 Nginx 访问。只绑定 `127.0.0.1` 时，同机进程可以连，容器之外或同网络中的其他容器都连不上。 |
   | 5 | 网络连通性 | 从 Nginx 所在网络复测日志中的上游地址和端口。容器部署时，核对容器网络是否互通，以及实际访问路径是否经过端口映射。 |

3. **直接探测后端服务**  
   `curl http://后端IP:端口/health` 模拟 Nginx 请求，验证端口是否存活

   容器部署时，从 Nginx 容器或同一网络中的诊断终端访问。收到 `401` 或 `404` 也说明这次已经连到了 HTTP 服务，接下来分别核对鉴权或接口路径。确认直连结果后，再经 Nginx 复测原请求。

> [!WARNING]
> **服务启动成功不等于能被 Nginx 访问**
> 后端已启动、端口已 `LISTEN`，仍可能返回 `502`：`proxy_pass` 的端口与后端监听端口不一致、后端只绑定了 `127.0.0.1`，或两者网络不通。不能用「后端起来了」排除上游因素，先读该请求的错误日志，再按地址、端口、服务、监听、网络的顺序核对。

容器场景下，回环地址属于容器自己的网络命名空间，`127.0.0.1:8080` 只在容器内部可达，同一自定义网络中的其他容器同样不能用它访问。需要被其他容器或宿主机访问的进程应监听 `0.0.0.0`：Spring Boot 不设置 `server.address` 时默认监听全部地址，只有显式配成 `127.0.0.1` 才会收窄。

#### 13.5.2 Docker 重建后端后快速返回 502

> [!TIP]
> **看日志 → 查容器 → 核配置 → 查网络 → 验请求**

示例（Bash）假设代理容器 `gateway` 通过自定义网络直连后端容器 `api`，并原样转发请求路径。若日志未写到标准输出或标准错误，请查看实际日志文件。

##### 13.5.2.1 看日志，定位失败阶段

```bash
docker logs --tail 50 gateway
```

按请求时间和路径找到对应记录，记下 `upstream` 中的目标 IP 和端口。`Connection refused` 优先查监听端口，读取响应头时出现 `Connection reset by peer` 优先对照后端异常日志。若看到 `host not found in upstream`，先确认是否为启动或重载时的解析错误（见 §13.6）。

##### 13.5.2.2 查容器，确认后端是否就绪

```bash
docker ps -a --filter name=api
docker logs --tail 100 api
```

若状态为 `Exited` 或 `Restarting`，先从后端日志找启动失败的原因。若为 `Up`，对照启动时间和监听端口，确认请求到达时应用是否已开始接收连接。

##### 13.5.2.3 核配置，确认代理目标

```bash
docker exec gateway nginx -T
```

找到请求命中的 `location`，检查 `proxy_pass` 及其引用的 `upstream`。若后端发布端口为 `18080:8080`，同网络直连应使用 `api:8080`。

> [!NOTE]
> [`nginx -T`](https://nginx.org/en/docs/switches.html) 检查并打印当前配置文件。若修改后未成功重载，运行中的进程仍可能使用旧配置，需对照第一步日志中的实际目标。

##### 13.5.2.4 查网络，核对重建后的 IP

```bash
docker inspect -f '{{.Name}} {{json .NetworkSettings.Networks}}' gateway api
```

先找两个容器共有的自定义网络，再将该网络中 `api` 的 `IPAddress` 与第一步日志中的目标 IP 比较。[容器重建后服务名可保持不变，IP 可能变化](https://docs.docker.com/compose/how-tos/networking/)。若请求仍发往旧 IP，检查配置是否写死地址，或 Nginx 是否只在加载配置时解析过服务名。

##### 13.5.2.5 验请求，对比直连与代理结果

若代理容器内有 `curl`，先直连后端，再从宿主机复测入口。示例假设入口发布在本机 `8088` 端口。

```bash
docker exec gateway curl -i http://api:8080/api/items
curl -i http://127.0.0.1:8088/api/items
```

若直连成功但代理仍失败，优先比较两次请求实际使用的地址、端口、路径和请求头。复测保留原请求方法，`curl -I` 发送的是 `HEAD`，可能与原来的 `GET` 走不同处理逻辑。

若地址、端口和监听均正确但连接仍失败，核对防火墙规则和 SELinux 拒绝日志。若日志指向响应头，区分格式错误和首部过大。前者需修复上游响应，后者再评估 `proxy_buffer_size`（见 §13.3）。

### 13.6 故障排查：504 Gateway Timeout

**含义**：网关等待上游超时，可能发生在连接阶段，也可能发生在读取上游响应阶段；`proxy_read_timeout` 约束两次读取之间的空闲时间。

**定位与优化**：

- **日志线索**：`error.log` 中的 `upstream timed out` 表示等待上游超时，后续短语指明发生在哪一步。`while connecting to upstream` 指建立连接时超时；`while reading response header from upstream` 指等待上游响应头时超时，此时到上游的 TCP 连接已经建立、请求也已发出，超时发生在后端处理阶段，排查应从后端耗时入手。按失败请求的时间和路径核对上游日志及处理耗时。
- **诊断后端瓶颈**：按后端处理链路逐项排查——业务代码执行过慢（慢循环、序列化、同步阻塞等待）、数据库慢 SQL 与锁等待、下游 HTTP 调用超时、CPU/内存不足与容器限制、线程池已满导致的排队；Nginx 侧再核对 `proxy_read_timeout` 是否与业务正常耗时匹配（见下方提示）
- **应急方案**：临时调大超时  
  
  ```nginx
  # 根据 location 选择代理路径，核对 proxy_pass 的 URI、上游地址和转发头。
  location /api/slow/ {
      proxy_pass http://backend/;
      proxy_read_timeout 120s;
  }
  ```

- **长期根治**：优化业务逻辑与数据库索引，或增加缓存/限流

> [!CAUTION]
> **不要用调大超时掩盖 504**
> 先用错误日志判断超时发生在连接阶段还是读取阶段，再定位后端耗时。把 `proxy_read_timeout` 从 60s 调到 120s，只是让请求更晚失败：慢查询依旧慢，连接和后端线程被占用更久，并发上来后更容易堆积。超时值应按业务正常耗时上限设定，并与监控中的 p99 对照。

**上游失败的三种典型形态**：

| 错误 | 连接状态 | 核心问题 | 先查什么 |
|------|----------|----------|----------|
| `502` + `connect() failed (111: Connection refused)` | 未建立 | 连不上 | 地址、端口、服务、监听地址、网络 |
| `504` + `upstream timed out while reading response header` | 已建立 | 连上了但等不到响应 | 后端耗时：SQL、锁等待、下游调用、资源与线程池，再核对超时值 |
| `host not found in upstream "backend"` | 未建立 | 找不到目标地址 | 服务名拼写、是否在同一网络、DNS 解析 |

前两种在请求期返回状态码，第三种通常在配置加载或启动阶段就报错：`proxy_pass`、`upstream` 中的固定主机名在启动时就要解析，解析失败时 `nginx -t` 直接失败；只有 `resolver` 配合变量写法才推迟到请求期，此时才表现为 `502`。判断时先看错误发生在哪一步：拒绝是连不上，读取响应头超时是已连上、后端还没给响应，主机名解析失败是根本没定位到目标。

两个状态码都只是结果。连接被拒、连接超时、等待响应超时、提前断开可能交叉出现，具体方向以当次错误日志中的短语为准。

### 13.7 故障排查：403 和 404

#### 13.7.1 403 Forbidden（权限拒绝）

- **文件自身权限不足** → `chmod 644 filename`
- **上级目录权限不足**（缺少执行权限） → `chmod 755 dirname`
- **SELinux 安全策略拦截** → 临时测试 `setenforce 0`（生产需配置策略）

#### 13.7.2 404 Not Found（资源不存在）

- **`root` / `alias` 路径配置错误** → 检查指令指向的根目录
- **目标文件物理不存在** → `ls -la /path/to/file` 确认
- **`location` 匹配规则冲突** → 检查正则优先级与顺序

### 13.8 通过日志定位慢请求

利用 JSON 日志中的 `$request_time` 和 `$upstream_response_time`：

```bash
# 读取或筛选本地文件，按实际路径与输出核对关键字段。
cat /var/log/nginx/access.log | jq -r '[.request_time, .request, .upstream_response_time] | @tsv' | sort -nr | head -10
```

- `$request_time`：Nginx 总耗时（含客户端网络）
- `$upstream_response_time`：后端处理耗时

若前者高而后者低，问题在客户端网络或响应体过大；若后者高，问题在后端。

### 13.9 高并发连接数打满的处理 

#### 13.9.1 Worker 调优三件套（核心配置）

```nginx
worker_processes auto;          # 按可用 CPU 数自动配置，不特指物理核
worker_cpu_affinity auto;       # main 上下文，可按实测决定是否启用
events {
    worker_connections 10240;   # 必须放在 events 内，值按资源与负载规划
}
```

**理论并发公式**：
`worker_processes × worker_connections / 2`  
（这是 HTTP 反向代理的一种粗略估算：一次活动请求通常占用客户端与上游两个连接；不是每个 TCP 连接都占两个描述符。静态服务、连接复用、HTTP/2 等需另行估算）

> **示例**：4 核 × 10240 / 2 = 20,480 并发连接。

#### 13.9.2 当 `Active connections` 接近上限时：

**短期缓解**：

- 调大 `worker_connections`（同步调大 `worker_rlimit_nofile` 和系统 `ulimit -n`）
- 增加 `worker_processes`（建议等于 CPU 核数，过多反而上下文切换）

**长期方案**：

- 水平扩容后端，引入负载均衡
- 使用 CDN 分担静态资源
- 对热点接口启用 `proxy_cache` 或限流（第 12.4 节）

### 13.10 性能调优自查清单

| 检查项 | 推荐值 | 影响 |
|--------|--------|------|
| `worker_processes` | CPU 核数（或 `auto`） | 并发处理能力 |
| `worker_connections` | 10240（视硬件） | 单 worker 最大连接 |
| `worker_cpu_affinity` | `auto` | 减少上下文切换 |
| `keepalive_timeout` | 60~75 | 连接复用与资源占用平衡 |
| `sendfile` | `on` | 静态文件传输效率 |
| `gzip` | `on`, level 6 | 带宽消耗（减少 60%~80%） |
| `upstream keepalive` | 32 | 后端连接复用 |
| `proxy_read_timeout` | 10~30s（按接口调整） | 避免 504 |
| `expires` / `Cache-Control` | 30d（静态资源） | 客户端缓存，秒开 |
| `limit_req` | 按接口 QPS | 防突发流量 |

---

## 14. 平滑重启与零中断变更（运维红线）

**看懂即可，必须记住操作**。

- `nginx -t`：检查配置语法。
- `nginx -s reload`：热加载配置，不中断连接。  
  过程：Master 启动新 worker，旧 worker 处理完已有请求后优雅退出。

> [!WARNING]
> 严禁直接 `kill` 或 `nginx -s stop` 导致流量瞬间切断。

---

## 15. 坚决不碰的红线（笔记边界）

| 不学内容 | 原因 |
|----------|------|
| 源码分析（C 语言模块） | 你是 Java 云原生方向，不是 Nginx 开发 |
| OpenResty / Lua 脚本 | 除非专职 API 网关，否则 K8s Ingress 更合适 |
| 死记硬背指令语法 | AI 和文档随时能查 |
| Nginx Plus 商业功能 | 开源版足以满足学习阶段 |

---

## 📌 使用效果与学习策略
- **看懂 30%~50%**：掌握 `server/location` 骨架、`proxy_pass`、常用变量和基本负载均衡，已能看懂 GitHub 上 90% 的业务 Nginx 配置。
- **看懂 70%~80%**：消化掉 location 优先级、`proxy_pass` 尾斜线规则、JSON 日志定义、健康检查参数及 Prometheus 接入后，你就能独立为微服务项目手写生产可用的 Nginx 配置。

**阶段建议**：
- **当前**：收藏本手册。你已在项目实战中完成反向代理、静态托管和跨域解决，阶段一圆满收官。（2026-08）
- **大二上**：学习 Prometheus 和微服务时，花 1–2 小时配置第 8–11 节，直接将 Nginx 接入可观测性体系。
- **大二下 / 面试前**：重点回顾第 2 节（匹配规则）、第 14 节（平滑重启）和第 7 节（容灾策略），足以应对大厂云原生岗位的 Nginx 理论题。

---

[参考网课](https://www.bilibili.com/video/BV1GKgQ64EL6/?spm_id_from=333.337.search-card.all.click&vd_source=e0c0ad2a316e90d4078b1131e8182407)（必看3，6，7节，选看4，5，8节）

---
