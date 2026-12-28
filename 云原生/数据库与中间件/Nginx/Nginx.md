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

> 浏览器同源策略、`OPTIONS` 预检请求与各 CORS 响应头的作用详见 [计算机网络实战与进阶手册 16.2 浏览器同源策略与 CORS 机制](../../../软件工程与计算机基础/计算机网络/基础知识/计算机网络实战与进阶手册.md#162-浏览器同源策略与-cors-机制)。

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
# 在 http 块中定义日志格式。
log_format json_combined escape=json '{'
    '"timestamp":"$time_iso8601",'
    '"request_id":"$request_id",'
    '"client_ip":"$remote_addr",'
    '"request":"$request",'
    '"status":$status,'
    '"body_bytes_sent":$body_bytes_sent,'
    '"request_time":$request_time,'
    '"upstream_connect_time":"$upstream_connect_time",'
    '"upstream_header_time":"$upstream_header_time",'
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

##### 13.5.1.1 上游连接被重置，客户端为什么还能收到 502？

在基于 TCP 的 HTTP 反向代理中，Nginx 分别与客户端、上游服务建立连接。**上游连接被重置时，客户端与 Nginx 之间的连接仍可能正常通信。**

示例：Nginx 已转发请求，尚未收到完整的上游响应头，且没有其他上游可重试。

![正常响应与上游连接重置后 Nginx 返回 502 的时序对比](Image/rst-502.svg)

上游发来的 [`RST`（重置）](https://www.rfc-editor.org/rfc/rfc9293.html#section-3.5.3) 终止了这条上游 TCP 连接。Nginx 无法取得有效响应，于是通过仍可用的客户端连接返回 HTTP `502`。后端崩溃只是可能原因之一，单凭 `RST` 无法确定进程状态。

> [!NOTE]
> **收到 `RST` 不一定会返回 `502`。** 若 Nginx [重试其他上游](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_next_upstream) 成功，客户端仍可收到正常响应。若已向客户端发送最终响应头，后续传输中断时就无法改发 `502`，客户端可能看到 `200` 但响应体不完整。

##### 13.5.1.2 按日志关键词核对上游

1. **查看 Nginx 错误日志**（第一步）  
   `tail -20 /var/log/nginx/error.log`  
   **关键词**：`connect() failed (111: Connection refused)` 或 `upstream prematurely closed connection`

2. **识别典型错误特征**  
   - **连接被拒**（`Connection refused`）说明目标拒绝了连接。后端可能还没开始监听、端口写错，或网络策略主动拒绝了连接。
   - **无此文件或目录**（`No such file or directory`）要看操作对象。连接上游 Unix 套接字时找不到套接字文件可导致 `502`。读取本地静态文件时，文件缺失通常返回 `404`，访问被拒通常返回 `403`（见 §13.7）。
   - **读取响应头时断连**。`Connection reset by peer` 表示连接被重置，`upstream prematurely closed connection` 表示上游过早关闭连接，后者不能单独证明收到了 `RST`。两种情况都要对照同一时刻的后端异常和重启记录。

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

> [!WARNING]
> **Nginx 隐藏暗坑：静态 `proxy_pass` 会缓存 DNS 解析结果**
> 即使把写死的 IP 换成了容器名或网络别名，写成 `proxy_pass http://api:8080;` 时，Nginx 默认仍只在启动或 `reload` 阶段解析一次 DNS 并长期缓存在内存里。后端容器重建拿到新 IP 后，只要 Nginx 没重载，请求依然会发往旧 IP 并触发 `502`。
>
> 在 Docker 自定义网络中要强制按周期重新解析，需显式指定 Docker 内置 DNS `127.0.0.11`，并把上游地址先赋给变量再传给 `proxy_pass`：
>
> ```nginx
> location /api/ {
>     resolver 127.0.0.11 valid=30s ipv6=off;
>     set $backend api:8080;
>     proxy_pass http://$backend;
> }
> ```
>
> 注意：`proxy_pass` 使用变量且不带 URI 时会原样转发原始请求路径；若需要改写前缀（例如把 `/iot-api/` 重写为 `/api/`），不能依赖静态写法的末尾 `/` 自动替换，需先用 `rewrite ^/iot-api/(.*)$ /api/$1 break;` 再 `proxy_pass http://$backend;`。实战案例见 [换热站 502 事后复盘](../../运维与服务部署/换热站项目/部署与运维手册/云平台部署与运维踩坑手册.md#事后复盘5-个月后重看硬编码-ip-的根因与标准解法)。

##### 13.5.2.5 验请求，对比直连与代理结果

若代理容器内有 `curl`，先直连后端，再从宿主机复测入口。示例假设入口发布在本机 `8088` 端口。

```bash
docker exec gateway curl -i http://api:8080/api/items
curl -i http://127.0.0.1:8088/api/items
```

若直连成功但代理仍失败，优先比较两次请求实际使用的地址、端口、路径和请求头。复测保留原请求方法，`curl -I` 发送的是 `HEAD`，可能与原来的 `GET` 走不同处理逻辑。

若地址、端口和监听均正确但连接仍失败，核对防火墙规则和 SELinux 拒绝日志。若日志指向响应头，区分格式错误和首部过大。前者需修复上游响应，后者再评估 `proxy_buffer_size`（见 §13.3）。

#### 13.5.3 区分启动时找不到上游与请求时连接被拒

如果代理容器本身没有出现在 `docker ps` 中，先从宿主机检查退出状态和启动日志。示例适用于 Bash 和 PowerShell。

```bash
docker ps -a --filter "name=gateway"
docker logs --tail 50 gateway
```

[`--filter`](https://docs.docker.com/reference/cli/docker/container/ls/#filtering---filter) 使用 `键=值`，`name` 可匹配名称的一部分，需核对 `NAMES` 列。`Exited (1)` 只说明主进程以状态码 1 退出。对照创建时间和日志判断是否启动失败。若末尾 50 行没有覆盖启动过程，去掉 `--tail` 查看完整可用日志。

假设后端容器 `api` 监听 `8080`，宿主机发布 `18080:8080`，代理误写为 `proxy_pass http://api:18080;`。这一个地址可能先后暴露两个问题。

| 阶段 | 典型现象 | 判断与修正 |
| :--- | :--- | :--- |
| 初次加载固定主机名 | `[emerg] host not found in upstream "api:18080"` | 尚未解析出地址，端口是否正确还无从验证。核对名称，并让双方加入同一自定义 bridge 网络 |
| 名称解析成功后收到请求 | 代理为 `Up`，日志出现 `connect() failed (111: Connection refused)` | 已定位到目标 IP，但目标端口拒绝连接。若后端仅监听 `8080`，改为 `proxy_pass http://api:8080;` |

> [!IMPORTANT]
> **初次启动失败的 Nginx 无法处理请求，也就无法向客户端返回 502。** 若已有实例重载失败，旧配置可能仍在服务。先确认哪一层代理返回了响应。

按 [Docker §6.2.3](../../Docker/Docker.md#623-验证容器名解析) 检查名称解析。代理运行后，用 `docker exec gateway nginx -t` 检查配置文件。测试通过后仍需按 §13.5.2.5 复测原请求，确认后端实际收到并处理了请求。

### 13.6 故障排查：504 Gateway Timeout

#### 13.6.1 从错误日志区分建连、发送与读取超时

`504 Gateway Timeout` 表示网关未能及时取得上游响应。先看 `upstream timed out` 后面的阶段，再决定查哪个参数。

| 错误日志中的阶段 | 这次尝试进行到哪一步 | 相关参数（默认均为 `60s`） |
| :--- | :--- | :--- |
| `while connecting to upstream` | 尚未建立上游连接，优先查网络路径、丢包和上游接入能力 | [`proxy_connect_timeout`](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_connect_timeout) |
| `while sending request to upstream` | 向上游写入请求时停滞，检查上游是否及时读取请求体。限制的是相邻两次写入之间的等待时间 | [`proxy_send_timeout`](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_send_timeout) |
| `while reading response header from upstream` | 上游连接已建立，等待完整响应头时超时。优先查应用排队和处理耗时 | `proxy_read_timeout` |

> [!IMPORTANT]
> **约 60 秒返回 504 只能提示可能触发了默认阈值。** [`proxy_read_timeout`](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_read_timeout) 默认是 `60s`，限制等待上游数据的空闲时间。若上游持续分段返回数据且每次间隔都小于阈值，整个响应可以超过 60 秒。

#### 13.6.2 普通查询正常，批处理接口却超时

示例：普通查询很快返回，批处理请求约 60 秒后返回 `504`，错误日志如下。

```text
upstream timed out while reading response header from upstream
```

这条日志说明本次连接已经建立，仍不能确定请求是否进入业务方法。普通查询成功也不能排除批处理走了不同的 `location`、上游实例或数据库访问路径。

##### 13.6.2.1 按同一次请求对齐日志和配置

示例适用于 Bash / PowerShell，假设两个容器的日志写入标准输出或标准错误。若写入文件，查看对应时段的日志文件。

```bash
docker logs --since 10m gateway
docker logs --since 10m api
docker exec gateway nginx -T
```

- **代理侧**。用时间、方法、路径和上游地址定位请求。按 §8、§9 配置并记录请求 ID 后，可用它关联访问日志与应用日志。结合 §13.8 的计时字段判断时间花在哪一段。
- **配置侧**。核对命中的 `server`、`location` 与上层 `http` 配置。排查是否沿用默认值、继承了较短的限制，或预期的长超时配置没有命中。确认最近一次重载成功，见 §13.5.2.3。
- **应用侧**。比较请求到达、开始处理、数据库调用和任务结束的时间。继续查看网关超时之后的记录，确认任务最终完成、失败还是仍在等待。

##### 13.6.2.2 直连后端与经过代理的耗时对比

> [!WARNING]
> **网关超时不能证明后端已取消或事务已回滚。** 对可能产生写入的 `POST`，先按任务 ID 或业务流水号核对执行结果。不要为了计时重复提交真实业务请求。

以下 Windows PowerShell 示例假设后端已发布到本机 `18080`，Nginx 入口为 `8088`。两条路径访问同一实例的只读预览接口，使用相同数据和请求参数。实际排查时还要对齐转发后的路径、请求体和身份，排除缓存命中或鉴权失败导致的快速返回。

```powershell
$format = 'status=%{http_code} first=%{time_starttransfer}s total=%{time_total}s\n'
curl.exe -sS -o NUL -w $format -X POST http://127.0.0.1:18080/api/batch/preview
curl.exe -sS -o NUL -w $format -X POST http://127.0.0.1:8088/api/batch/preview
```

[`curl -w`](https://curl.se/docs/manpage.html#-w) 中，`first` 为客户端收到首字节的耗时，`total` 为整次传输耗时。代理返回 `504` 时，`first` 测到的是网关错误响应的首字节。若预览接口跳过了原请求的写入或加锁步骤，仍需用原请求的日志判断这些步骤是否阻塞。

| 对照结果（示例） | 判断依据 |
| :--- | :--- |
| 直连约 90 秒才收到首字节并返回 `200`，代理约 60 秒返回 `504` | 绕过代理仍然等待很久。对照同等数据量下的历史耗时、锁等待和任务完成记录，区分性能退化与正常长任务 |
| 直连很快返回预期结果，代理却超时 | 先核对实际命中的上游地址、转发路径和请求头，再查该路由的超时配置 |
| 直连很快收到响应头，但传完整个响应超过 60 秒 | 总耗时无法解释响应头超时，检查原请求是否走了相同处理路径，以及后续读取是否长时间停顿 |

##### 13.6.2.3 根据证据修复并复测

| 观察到的证据 | 修复方向 | 验证重点 |
| :--- | :--- | :--- |
| 请求进入业务方法前排队很久，或等待数据库连接 | 检查线程池队列、连接池等待和长事务，限制并发或分批处理 | 相同负载下排队时间和积压是否下降 |
| 某段 SQL 或下游调用占用大部分时间 | 对照慢查询、执行计划、锁等待和下游调用记录，针对瓶颈优化索引、缩短事务或限制下游等待 | 对比该阶段耗时及接口 p99，确认业务结果正确 |
| 正常规模的任务稳定完成，但返回首个响应头前的等待超过网关阈值 | 若业务允许同步等待，仅调整该接口的读取超时，并核对客户端及外层代理的等待上限 | 按正常并发复测，检查成功率、耗时和连接占用 |

若允许更长的同步等待，在**该接口专用的 `location`** 中调整读取超时。若原来多个接口共用 `location /api/`，应单独匹配目标路径，并保留原有的代理、鉴权和请求头配置。

```nginx
proxy_read_timeout 120s;
```

`120s` 仅为示例。先执行 `docker exec gateway nginx -t`，检查通过后再执行 `docker exec gateway nginx -s reload`（见 §14）。确认重载成功，按相同条件复测，核对响应内容、任务结果与耗时。

##### 13.6.2.4 长任务异步提交与状态轮询

当批处理耗时长、波动大时，可以把**受理请求**和**执行任务**分开。即使后台处理需要 90 秒，Nginx 也只需等待提交接口返回受理结果。若受理过程本身阻塞，提交请求仍可能超时。

![异步任务的提交、队列处理与状态轮询](Image/async-task-flow-zh.svg)

1. **受理任务（图中 1～3）**。提交接口校验参数，生成唯一的 `taskId`，记录待执行状态 `QUEUED`。确认任务已交给队列或线程池后，返回 [`202 Accepted`](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.3) 和查询地址。这次 HTTP 请求到此结束。
2. **后台执行（图中 4～5）**。工作线程或消息消费者取到任务后，将状态改为 `RUNNING`。任务可能在响应返回前就开始，也可能排队等待。结果保存成功后标记为 `SUCCESS`，执行失败则记录 `FAILED` 和失败原因。
3. **轮询状态（图中 6～7）**。客户端拿到查询地址后即可定期发送 `GET` 请求。排队或运行时继续等待，成功后读取结果，失败时停止轮询并提示原因。仅凭结果文件不存在，无法区分这几种状态。

例如，`POST /api/batches` 的受理响应可以用 [`Location` 指明查询地址](https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply)，用 `Retry-After` 建议客户端在 3 秒后再查。

```http
HTTP/1.1 202 Accepted
Location: /api/tasks/42
Retry-After: 3
Content-Type: application/json

{"taskId":"42","status":"QUEUED"}
```

> [!WARNING]
> **重复提交应复用原任务。** 用户连点或客户端超时重试时，每次生成新的 `taskId` 无法识别同一批业务。可按业务批次设置幂等键，用数据库唯一约束保证并发请求中只有一个能创建任务并触发入队。其余相同请求返回原任务的查询地址，避免两个请求同时查到“没有任务”后各执行一次。

验收时分别检查提交响应时间和后台最终结果。对同一批次并发提交，预期返回相同的 `taskId`，且业务结果只产生一次。

#### 13.6.3 拒连、超时与解析失败速查

| 错误 | 连接状态 | 核心问题 | 先查什么 |
|------|----------|----------|----------|
| `502` + `connect() failed (111: Connection refused)` | 未建立 | 连不上 | 地址、端口、服务、监听地址、网络 |
| `504` + `upstream timed out while reading response header` | 已建立 | 连上了但等不到响应 | 后端耗时：SQL、锁等待、下游调用、资源与线程池，再核对超时值 |
| `host not found in upstream "backend"` | 未建立 | 找不到目标地址 | 服务名拼写、是否在同一网络、DNS 解析 |

固定主机名的加载错误见 §13.5.3。若 `proxy_pass` 使用变量并通过 `resolver` 在请求时解析域名，解析失败也可能返回 `502`。配置了 [`upstream` 动态解析](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#resolve) 时，还需结合 DNS 更新记录判断。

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

使用 §8 的 JSON 日志格式时，可在装有 `jq` 的 Linux 环境中按请求总耗时取前 10 条。用请求 ID 关联应用日志，按上游地址区分多次尝试。

```bash
jq -r '[.request_time, .status, .request_id, .upstream_addr,
        .upstream_connect_time, .upstream_header_time, .upstream_response_time]
       | @tsv' /var/log/nginx/access.log | sort -nr | head -n 10
```

| 字段（单位为秒） | 判读 |
| :--- | :--- |
| [`$request_time`](https://nginx.org/en/docs/http/ngx_http_log_module.html#log_format) | 从读到客户端请求的首批字节到请求结束写日志，包含接收请求和发送响应的时间 |
| `$upstream_connect_time` | 建立上游连接所用时间，HTTPS 上游还包括 TLS 握手 |
| `$upstream_header_time` | 从本次上游尝试开始到收到完整响应头的耗时。未收到完整响应头时可能为 `-` |
| `$upstream_response_time` | 本次上游尝试持续的时间，包含连接、等待及读取响应，也可能记录到超时为止 |

[上游计时变量](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#variables) 的起点有重叠，**不要把三项相加**。若发生重试，按 `$upstream_addr` 对齐各次尝试。连接很快、响应头耗时为 `-`、上游耗时约 60 秒时，结合错误日志确认是否为响应头读取超时。仅凭上游耗时无法确定数据库执行了多久。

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
