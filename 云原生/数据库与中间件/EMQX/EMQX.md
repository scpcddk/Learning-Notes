# EMQX 使用笔记（换热站项目 · Docker 部署）

---

## 1. 环境与快速安装

### 1.1 场景说明

每个换热站有 PLC / RTU 设备，通过 MQTT 协议上报温度、压力、流量等数据到中心服务器。使用 EMQX 作为消息中间件，接收数据并桥接到后端数据库和告警系统。

### 1.2 Docker 安装 EMQX

服务器已安装 Docker，直接拉取镜像运行。**生产环境建议锁定小版本号（如 `emqx/emqx:5.7.2`），避免 `latest` 自动升级引入兼容性问题。**

```bash
# 拉取指定版本（推荐）
docker pull emqx/emqx:5.7.2

# 启动单节点（测试用）
docker run -d --name emqx \
  -p 1883:1883 \
  -p 8083:8083 \
  -p 8084:8084 \
  -p 8883:8883 \
  -p 18083:18083 \
  emqx/emqx:5.7.2
```

端口说明：
- `1883`：MQTT TCP 端口
- `8883`：MQTT SSL 端口
- `8083`：WebSocket 端口
- `8084`：WebSocket SSL 端口
- `18083`：Dashboard 管理控制台

> [!WARNING]
> **默认凭据必须立即修改**
> 启动后访问 `http://服务器IP:18083`，默认账号 `admin` / 密码 `public`。Dashboard 与管理 API 都暴露在该端口，未改密码前不要对公网开放。

---

## 2. 核心概念理解

[参考课件](<MQTT 协议详解（EMQX）讲义.pptx>)

**感性认识：传输层与应用层的关系**

MQTT 是**应用层**协议，依赖 TCP（**传输层**）提供可靠的双向字节流。TCP 在连接有效时提供有序可靠的字节流，但不能保证断连后消息或业务处理一定成功，MQTT 在此基础上定义“主题”“服务质量”“遗嘱”等语义。可以把 TCP 看作“电话线路”，MQTT 就是通话时的“语言规则”——线路通了，双方才能按规则对话。

- **MQTT 客户端**：每个换热站控制器是一个客户端，有唯一 Client ID
- **主题（Topic）**：如 `station/1/temperature`，用 `/` 分层，可用通配符订阅：
  - **单层** `+` 必须独占一层，恰好匹配一层。
  - **多层** `#` 必须独占最后一层，匹配零层或多层。匹配示例见 §2.1.2。
  - 客户端连接成功后，Broker 仍按订阅过滤器匹配发布主题。`device/#` 只匹配 `device` 分支，要接收 `sensor/temp`，可以订阅 `sensor/temp` 或 `sensor/#`。
- **会话（Session）**：客户端断开后，若设置了 `Clean Session = false`，EMQX 会保留未接收的 QoS 1/2 消息，重连后推送。
- **保留消息（Retained Message）**：主题最后一条消息会被存储，新订阅者立即获得当前值，适合获取设备最新状态。
- **遗嘱消息（Will Message）**：客户端异常断开时，EMQX 自动发布一条消息，可用来检测设备离线。

**主题过滤器匹配速查**（后端订阅 `sensor/+/temperature` 时）：

| 发布主题 | 能否收到 | 原因 |
| -------- | -------- | ---- |
| `sensor/room1/temperature` | ✓ | `+` 占住了 `room1` 这一层 |
| `sensor/room3/temperature` | ✓ | 任意一个房间名都能被 `+` 匹配 |
| `sensor/room1/humidity` | ✗ | 最后一层与 `temperature` 不符 |
| `sensor/temperature` | ✗ | 少一层，`+` 不能匹配零个层级 |

常见写法：全部传感器数据用 `sensor/#`；所有房间的温度用 `sensor/+/temperature`；某个房间的所有参数用 `sensor/room1/#`。

> [!IMPORTANT]
> **连接成功只是前提**
> 能否收到消息取决于三件事：订阅过滤器与发布主题逐层匹配；ACL 放行该主题；需要离线补发时，会话与订阅仍然保留。三个条件缺一个，连接日志依旧显示正常。

### 2.1 主题设计深化（换热站最佳实践）

建议将主题分为四个维度，清晰划分职责：

| 类型     | 主题格式                     | 说明                     |
| -------- | ---------------------------- | ------------------------ |
| 数据上报 | `data/{station_id}/{param}`  | 如 `data/1/temperature`  |
| 设备状态 | `status/{station_id}`        | 遗嘱消息自动更新         |
| 控制指令 | `cmd/{station_id}/setpoint`  | 后端下发阀门开度等       |
| 指令应答 | `cmd/{station_id}/setpoint/ack` | 设备回执，保证指令送达 |

> [!TIP]
> **主题与负载一起定规矩**
> 数据上报和指令建议用 **QoS 1**（至少一次），状态消息可用 QoS 0 降低开销；Payload 统一使用 JSON，规则引擎才能直接按字段提取。

#### 2.1.1 用隔离报文核对主题与字段

原笔记已经给出了换热站主题分层和规则引擎的方向。

> [!NOTE]
> **主题要能自解释**
> 联调时先对齐设备侧实际发布的 Topic、QoS、保留标志、消息格式，以及后端订阅和权限。一个主题应能判断属于哪个站点与用途；采集消息最好携带能追查和去重的事件编号、设备标识、采集时间、数据单位与格式版本。新增字段先让下游能读旧格式，再安排设备升级。不要把显示名称、整段图片或账户凭据塞进 Topic。

下面是**隔离测试**的报文结构，用来说明如何把业务编号带过 MQTT、规则和数据库。主题可用 `heat/lab/42/telemetry`，实际字段与主题按原设备协议选择。

```json
{
  "schema_version": 1,
  "event_id": "lab-42-0001",
  "device_id": "lab-42",
  "sampled_at": "2026-01-01T08:00:00+08:00",
  "temperature_c": 66.5
}
```


#### 2.1.2 逐层核对主题与订阅过滤器

发布端使用具体的主题名，订阅端使用主题过滤器。按 `/` 拆开后从左到右逐层比较，普通层区分大小写。以 `station/01/temp/in` 和 `station/02/temp/out` 为例，两个主题都有四层。

| 订阅过滤器 | 能否匹配这两个主题 | 匹配范围 |
| :--- | :--- | :--- |
| `station/+/temp` | 都不能 | 到第三层就结束，无法匹配末尾的方向 |
| `station/+/temp/+` | 都能 | 第四层必须存在，也会匹配 `station/01/temp/avg` |
| `station/+/temp/#` | 都能 | 还会匹配 `station/01/temp` 本身和更深的 `station/01/temp/in/raw` |

若只允许末层为 `in` 或 `out`，分别订阅 `station/+/temp/in` 和 `station/+/temp/out`。单个 `+` 无法限定可选值。[EMQX 通配符订阅](https://docs.emqx.com/en/emqx/latest/get-started/messaging/mqtt-wildcard-subscription.html)

#### 2.1.3 发布端提示成功，订阅端没有收到消息

> [!IMPORTANT]
> 发布端与 Broker、Broker 与订阅端分别进行 QoS 交互（见 §2.3.6）。即使发布端收到成功的 `PUBACK`，也不能据此确认订阅端已收到或处理消息。

先确认订阅已经生效，再用一条带唯一编号的新消息核对以下三处。这样可以排除普通非保留消息在订阅建立前就已发出的情况。

1. **发布端**。核对两端实际连接的地址和端口是否指向同一集群。TCP 和 WebSocket 可以使用不同端口。记录完整主题和 QoS，尤其注意 QoS 0 没有发布确认，客户端提示发送成功仍需在 Broker 侧核实。
2. **EMQX**。在 [Dashboard 客户端列表](https://docs.emqx.com/en/emqx/latest/guides/dashboard/connections.html) 按业务 Client ID 查在线状态，打开订阅页核对过滤器。若缺少订阅，查 `SUBACK` 返回码和订阅授权。再按主题或 Client ID 查看[日志追踪](https://docs.emqx.com/en/emqx/latest/guides/observability/tracer.html)，确认 Broker 收到发布、ACL 允许发布、消息已向目标客户端发送这三个环节分别走到了哪一步。
3. **订阅端**。若多个实例交替掉线，核对是否复用了同一 Client ID。新连接会接管旧连接，双方自动重连时可能反复互踢。检查断开原因、重连结果和恢复后的订阅（见 §2.3.8）。若客户端已收到原始消息，再查回调异常、反序列化和业务过滤条件。

**用 MQTTX 做对照**。使用独立 Client ID，在同一集群以具有相应权限的账号普通订阅同一过滤器，确认订阅成功后再发布测试消息。

| 对照结果 | 下一步 |
| :--- | :--- |
| MQTTX 和业务端都收不到 | 先核对测试订阅是否成功，再查 Broker 是否收到并允许发布、主题是否匹配 |
| 只有 MQTTX 收到 | 证明该消息能投递到测试客户端。继续核对业务端的权限、会话及 Broker 对该 Client ID 的发送记录，不能仅凭这一点认定回调有错 |

### 2.2 遗嘱消息与保留消息的组合应用

- **遗嘱消息**：每个 PLC 连接时在 CONNECT 报文中设置：
  
  ```
  Will Topic: status/{station_id}
  Will Payload: {"status": "offline", "timestamp": ...}
  Will QoS: 1
  Will Retain: true
  ```

  设备异常断开时，该消息自动发布并保留，所有订阅方立刻感知离线。

- **保留消息**：每次数据上报时，可以将关键参数（如温度、压力）发布为保留消息：
  
  ```
  Topic: data/1/temperature, Payload: 23.5, Retain: true
  ```

  新上线的 SCADA/HMI 订阅 `data/+/temperature` 后立即获得所有站点的最新温度值，无需等待下次上报周期。

> [!EXAMPLE]
> **组合起来就是“状态即保留消息”**
> 设备在线时把离线通知设为 `Will Retain: true`，异常断开后遗嘱以保留消息形式落在 `status/{station_id}`，新订阅方立刻读到 `offline`；设备恢复后重新发布 `online` 覆盖同一条保留消息，订阅方无需轮询设备。

### 2.3 MQTT协议报文格式与交互流程详解

#### 2.3.1 报文总览与分组

MQTT v5.0（EMQX 5.x 同时支持 v3.1.1）定义的控制报文可分为以下几组：

- **连接与断开**：CONNECT, CONNACK, DISCONNECT
- **心跳保活**：PINGREQ, PINGRESP
- **增强认证（仅 v5.0）**：AUTH
- **主题订阅/取消**：SUBSCRIBE, SUBACK, UNSUBSCRIBE, UNSUBACK
- **消息发布**：PUBLISH, PUBACK, PUBREC, PUBREL, PUBCOMP

所有报文由 **固定报头**（必选）、**可变报头**（可选）和 **有效载荷**（可选）构成。固定报头第一个字节包含报文类型和标志位，随后是“剩余长度”（Remaining Length）。

发布相关报文的英文全称，按单词记比背缩写更牢：

| 报文 | 英文全称 | 中文含义 |
| --- | --- | --- |
| PUBLISH | Publish | 发布消息 |
| PUBACK | Publish Acknowledgment | 发布确认 |
| PUBREC | Publish Received | 发布消息已接收 |
| PUBREL | Publish Release | 发布释放 |
| PUBCOMP | Publish Complete | 发布流程完成 |

| 缩写 | 单词 | 含义 |
| --- | --- | --- |
| PUB | Publish | 发布 |
| ACK | Acknowledgment | 确认 |
| REC | Received | 已接收 |
| REL | Release | 释放 |
| COMP | Complete | 完成 |

#### 2.3.2 剩余长度（Remaining Length）的编码与解码

**概念**：剩余长度表示当前报文从“可变报头+有效载荷”的总字节数，不包括固定报头本身。该值采用变长编码（最多 4 字节），每字节最高位（bit 7）表示是否还有后续字节，低 7 位为数据。

**编码规则**：

- 将数值反复除以 128，每次取余数作为当前字节的低 7 位，若商仍大于 0 则当前字节最高位置 1，否则置 0。
- **示例**：数值 321 的编码过程：
  - 先取 321 & 0x7F = 65 (0x41)，321 >> 7 = 2，因为 2 > 0，所以第一个字节最高位置 1 → 0xC1；再取 2 & 0x7F = 2，无需继续 → 0x02。最终编码为 `C1 02`。

**解码规则**：

- 从第一个字节开始，读取低 7 位，检查最高位：若为 1，则继续读取下一个字节，将低 7 位左移相应位数（第一个字节移 0，第二个移 7，第三个移 14，第四个移 21）再累加；若最高位为 0，则结束。

> [!INFO]
> **抓包时怎么认**
> 剩余长度只描述“可变报头 + 有效载荷”的字节数，不含固定报头第一个字节；上面 321 的示例在报文里就是 `C1 02`，单字节能表示的最大值是 127。超过 268,435,455 字节（256 MiB − 1）属于协议错误。

#### 2.3.3 连接与断连报文（CONNECT / CONNACK / DISCONNECT）

- **CONNECT**：客户端发起的第一个报文，包含协议名、版本、ClientID、Clean Start（v5）或 Clean Session（v3.1.1）、心跳间隔（Keep Alive）、遗嘱（Will）字段、用户名/密码等。EMQX 收到后触发认证流程。
- **CONNACK**：服务端响应连接请求，返回连接确认标志（Session Present）和原因码（0x00 表示成功）。Session Present 指示当前是否存在之前保存的会话。
- **DISCONNECT**：客户端或服务端主动断开连接前的通知报文，v5.0 可携带原因码。

#### 2.3.4 心跳报文（PINGREQ / PINGRESP）

- **PINGREQ**：客户端在 Keep Alive 周期内无其他报文时发送，用于检测网络存活。
- **PINGRESP**：服务端收到 PINGREQ 后返回响应。Keep Alive 非零时，若服务端在 1.5 倍 Keep Alive 内未收到任何 MQTT 控制报文，应断开连接；不要求周期内必须有 PINGREQ。客户端未在合理时间内收到 PINGRESP 时应断开。

#### 2.3.5 订阅/取消订阅报文（SUBSCRIBE / SUBACK / UNSUBSCRIBE / UNSUBACK）

- **SUBSCRIBE**：客户端发送（固定报头标志必须为 `0010`，按 QoS 1 交互；订阅请求的最大消息 QoS 可为 0/1/2），携带一个或多个主题过滤器及其请求的最大 QoS。服务端根据 ACL 规则授权。
- **SUBACK**：服务端返回每个订阅请求的授予 QoS（可能被降级），以及原因码。
- **UNSUBSCRIBE**：取消订阅指定主题，UNSUBACK 为确认。

#### 2.3.6 发布报文（PUBLISH）与服务质量等级

**数据传输方向**：发布端向服务端发送 PUBLISH，服务端也向匹配的订阅客户端发送 PUBLISH；两段 QoS 交互彼此独立（跨节点转发由 EMQX 内部路由处理）。

**为什么需要 QoS**：消息在网络中可能正常到达，也可能丢失或重复，而不同业务对这些结果的容忍度不同——温度每秒上报一次，偶尔丢一条影响有限；火灾报警丢失可能造成严重后果；扣款类消息重复处理会造成重复扣款。QoS 就是在可靠性与通信开销之间做权衡，因此没必要所有消息都取最高等级。提高等级的具体代价是：协议交互次数增加、传输时延增加，客户端与 Broker 还要各自维护更多消息状态（Packet ID、未确认队列等）。

**QoS 等级**：

- **QoS 0（最多一次）**：只发一次，不重试，不确认，适合高频传感器数据（少量丢失可容忍）。不保证送达，MQTT 层没有重传，丢失后只能等下一次上报覆盖；不可丢失的告警类消息不适用。
- **QoS 1（至少一次）**：接收方响应 PUBACK，可能产生重复消息，需业务侧去重。典型重复链路：Broker 已收到消息，但 PUBACK 没有回到发送方，断线重连并恢复会话时发送方重发，订阅端就会收到两份。MQTT 5.0 的未确认消息在恢复会话重连时重发，不能简单描述为连接内按超时重发。
- **QoS 2（恰好一次）**：四次握手（PUBLISH → PUBREC → PUBREL → PUBCOMP），保证一次协议交付中的重复消除，开销最大；不能保证端到端业务副作用恰好执行一次，关键指令仍需幂等、回执与重试机制。重传时接收方按 Packet Identifier 与保存的传输状态识别重复，只重新确认、不再交付，所以 QoS 2 并非不重传，而是能在协议层消除重传带来的重复：**发送次数与交付次数是两个概念**，同一次发布可能发送两次、交付一次。

| 特性 | QoS 0 | QoS 1 | QoS 2 |
| --- | --- | --- | --- |
| MQTT 确认 | 无 | PUBACK | PUBREC / PUBREL / PUBCOMP |
| MQTT 重传 | 无 | 有 | 有 |
| 传递语义 | 最多一次 | 至少一次 | 恰好一次（协议层） |
| 正常传输报文数 | 1 | 2 | 4 |
| 重传是否导致重复交付 | 不涉及 | 可能 | 不会 |
| 通信开销 | 最低 | 中 | 最高 |
| 状态维护开销 | 最低 | 中 | 最高 |

**各等级报文详解**：

- **等级0 PUBLISH**：无 Packet ID，不要求确认；离线 QoS 0 消息可按服务端实现选择丢弃或排队。
- **等级1 PUBLISH + PUBACK**：发送方保存 Packet ID 并等待 PUBACK，恢复会话时重发未确认消息；服务端收到后存储并转发给订阅者，返回 PUBACK。
- **等级2 PUBLISH / PUBREC / PUBREL / PUBCOMP**：

  1. 发布者发送 PUBLISH（QoS=2, Packet ID = N）。
  2. 服务端回复 PUBREC（N），表示已接收。
  3. 发布者收到 PUBREC 后回复 PUBREL（N），表示可以分发。
  4. 服务端回复 PUBCOMP（N），这一段 QoS 2 交互结束；不代表订阅端已完成业务处理。

**从协议确认追到业务落库**

| 判断 | 能说明什么 | 还要检查什么 |
|---|---|---|
| 设备端收到 QoS 1 PUBACK | 发布已经被这一跳的对端确认 | 消费端是否收到，业务处理是否落库 |
| 后端收到两条相同 event_id | 可能有重传、重连、设备侧重复发布或规则重复投递 | 唯一键、处理日志与实际影响行数 |
| 新订阅端立即收到旧状态 | 可能是保留消息 | 发布时刻、retain 标志和事件编号 |
| 离线回来没有收到旧采集 | 可能是会话或订阅状态不同 | MQTT 版本、会话过期、QoS、订阅和队列配置 |
| 页面出现站点数据但时间旧 | 数据可能来自缓存或旧事件 | 采集时间、入库时间和查询窗口 |

> [!CAUTION]
> **QoS 不是业务幂等**
> QoS 是协议传递语义，业务落库要自己做幂等。常用做法是每条消息携带唯一的业务消息 ID（如 `event_id`），入库前按该 ID 判断是否已处理。尤其是 QoS 1，短时断连恢复后可能有重复。重复也不只来自重传：设备业务程序把同一条报警主动连发两次，对 MQTT 而言是两次独立发布，QoS 2 只会让它们各自恰好交付一次，后端照样收到两条。所以去重键必须是业务事件标识，不能依赖 Packet ID 或会话状态。订阅允许的 QoS 和发布时的 QoS 共同决定投递等级，实际取两者中较低的一级；例如发布端用 QoS 2、订阅端请求 QoS 1，投递按 QoS 1 进行。保留消息用于表达当前可见状态，持久会话用于维护连接中断后的订阅及相关消息，二者用途不同。报警历史和趋势分析仍应保存到业务存储。设备使用独立 Client ID，避免误把两个客户端配置成同一标识而反复被踢下线。

**发布 QoS 与订阅 QoS 的组合**：传感器到 EMQX、EMQX 到 Java 后端是两段独立链路，各自确认。投递时取发布 QoS 与订阅获准 QoS 中较小的一级。

| 发布 QoS ↓ / 订阅 QoS → | 0 | 1 | 2 |
| --- | --- | --- | --- |
| 0 | 0 | 0 | 0 |
| 1 | 0 | 1 | 1 |
| 2 | 0 | 1 | 2 |

由此可得三条判断：发布端用 QoS 2 不代表订阅端能享受 QoS 2 的可靠性；订阅端用 QoS 2 也弥补不了发布阶段 QoS 0 已经丢掉的报文；要两端都达到恰好一次，发布和订阅都要设 QoS 2。

**业务侧消息去重**：协议层只能减少重复，最终仍要在消费端按业务消息 ID（`event_id`）去重，常见三种做法：

| 做法 | 适用 | 要点 |
|---|---|---|
| 业务表唯一索引 | 报警、工单等最终落库的数据 | `event_id` 建唯一键，插入冲突即视为重复，天然幂等 |
| 去重记录表 | 一次消息触发多种副作用 | 同一事务内先插去重记录，再执行业务；记录过期清理 |
| Redis `SET NX` 短期窗口 | 高频采集数据、只需防短时重放 | 键为 `event_id`，设置合理 TTL，过期后重复不再拦截 |

去重的判定键必须是业务事件本身的标识，不能用 `Client ID + 时间戳` 这类会随重连变化的组合；同时记录处理状态（处理中/成功/失败），失败重试不能与重复消息混为一谈。


#### 2.3.7 保留消息功能详解

当 PUBLISH 报文设置 Retain = true 时，服务端会为该主题**保留最后一条消息**（每个主题仅保留最新一条）。新订阅者订阅该主题时，服务端**立即推送**保留消息（可设置保留消息是否过期）。EMQX 支持通过 Dashboard 或 API 清除保留消息。

#### 2.3.8 会话的清理与保留

> [!INFO]
> **先区分两个容易混淆的概念**
> - **Connection（连接）**：客户端与 EMQX 当前的 TCP 网络连接，断开即消失。
> - **Session（会话）**：EMQX 以 ClientID 为键保存的 MQTT 通信状态，可独立于连接存在，内容包括**订阅列表、尚未确认的 QoS 1/2 消息、离线期间为该订阅者缓存的待交付消息、遗嘱延迟参数**等。
>
> 核心一句话：**连接断开 ≠ 会话消失**——只要会话未过期，重连同一 ClientID 就能恢复全部状态。

**临时会话 vs 持久会话**（核心区别是"断开后还留不留"）：

| 模式 | 断开后行为 | 适用场景 |
|------|-----------|---------|
| **临时会话** | 连接断开即清理所有状态 | 纯发布者（传感器只上报不关心离线）、浏览器 WebSocket 页面、测试 |
| **持久会话** | 保留订阅和离线期间的 QoS 1/2 消息，重连同一 ClientID 即可恢复 | Java 后端订阅者、需要断线重连后不丢数据的 IoT 网关 |

**MQTT 3.1.1** 用 `Clean Session` 一个参数控制两种模式：

- `true` = 临时会话，断开即清
- `false` = 持久会话，重连时只有**相同 ClientID** 才能恢复原会话，订阅关系由会话一并带回，无需重新订阅

**MQTT 5.0** 拆成两个独立参数，各自生效：

- `Clean Start` — 连接时是否清掉旧会话（取代 v3.1.1 的 Clean Session）
- `Session Expiry Interval` — 断开后会话保留多久（秒），缺省 `0` = **连接断开立即丢弃**
- 典型持久会话配置：`Clean Start = false` + `Session Expiry Interval = 3600`（断开后保留 1 小时）

> [!CAUTION]
> **持久会话不等于永久保存，也不等于数据已落盘**。它只是比临时会话多保留一段时间；如果 ClientID 变了、会话过期了、或者 Broker 重启内存没持久化到磁盘（取决于 EMQX 版本和配置），离线消息仍然会丢。**重要数据不能只靠会话，必须在业务侧持久化**。

**Java Paho 客户端示例**（v3.1.1 风格，v5.0 同理）：

```java
MqttConnectOptions options = new MqttConnectOptions();
options.setCleanSession(false);            // 持久会话（v3.1.1）
options.setSessionExpiryInterval(3600);     // 断开后保留 1 小时（v5.0 API 写法）
```

**会话保留与 ClientID 的关系**：服务端以 ClientID 为键存储会话数据。

- 相同 ClientID 重连：若 Clean Session = false（v3.1.1）或未被 Clean Start 丢弃（v5.0），则恢复会话
- 不同 ClientID 重连：EMQX 创建新的空会话，原来的订阅和离线消息都不会被恢复

> [!WARNING]
> **生产环境中每个设备必须使用固定且唯一的 ClientID**。随机 UUID、用 MAC 地址拼接后又乱序、用时间戳，都会让重连变成"新客户端首次接入"。

**恢复判断矩阵**（MQTT 5.0，原配置 ClientID=`java-backend-01`、Clean Start=false、Session Expiry Interval=600）：

| 重连条件 | 能否恢复 | 原因 |
|----------|---------|------|
| 断开 5 分钟 + 相同 ClientID + Clean Start=false | ✓ | 会话未满 600 秒，未被清理 |
| 断开 15 分钟 + 相同 ClientID + Clean Start=false | ✗ | 已超过 600 秒，会话过期 |
| 断开 5 分钟 + 不同 ClientID | ✗ | EMQX 以 ClientID 为键，直接新建空会话 |
| 断开 5 分钟 + 相同 ClientID + Clean Start=true | ✗ | Clean Start 在连接时主动清掉旧会话，忽略 Expiry Interval |

> [!QUESTION]
> **重连后为什么收不到离线期间的消息？（会话层面排查）**
> 先确认会话本身还活着，按这个顺序核对：
> 1. ClientID 是否与断开前一致——EMQX 以 ClientID 为键，变了就是新会话
> 2. 会话是否保留——MQTT 3.1.1 需 `Clean Session = false`；MQTT 5.0 需 `Session Expiry Interval > 0`，缺省 0 表示连接断开即丢弃
> 3. Clean Start 有没有主动清掉旧会话——v5.0 的 Clean Start=true 会忽略 Expiry Interval
>
> 会话存活 ≠ 消息就能补发。进入队列的条件、过期机制和丢消息排查见下一节 [2.3.9 离线消息队列](#239-离线消息队列-buffered-messages)。

#### 2.3.9 离线消息队列（Buffered Messages）

会话里的"离线待交付消息"在 EMQX 内部就是每个 ClientID 的一个**内存队列**。这个队列有严格的进队条件和容量限制，不是"发过来什么都存"。

**进队条件**（同时满足才会进队列）：

1. 订阅者有**持久会话**（Clean Session=false / Session Expiry Interval>0）
2. 最终**投递 QoS 是 1 或 2**（不是"发布 QoS"。发布 QoS 和订阅获准 QoS 取较小值，投递 QoS 为 0 的消息 EMQX **默认不保证保存**，具体取决于 Broker 配置——部分版本/配置下 QoS 0 也能进队列，但不能依赖。**典型坑**：设备用 QoS 1 发布，但后端订阅时只请求了 QoS 0，实际分发等级就是 QoS 0，离线消息不会排队）
3. **主题匹配**订阅过滤器（`sensor/#` 不会存 `camera/jpg` 的消息）
4. **ACL 放行**该主题
5. 消息自身未过期（MQTT 5.0 的 `Message Expiry Interval` 独立于会话，见下文）

**不会进队列的情况**：

- QoS 0 的传感器高频上报——默认直接丢弃，除非业务侧把采集数据也提到 QoS 1
- 临时会话（浏览器 WebSocket 页面）发布期间没人订阅，消息不存
- 队列已满，新来的消息把最老的挤掉（EMQX 有 inflight window 和队列长度上限，生产需在 Broker 配置中显式设置）
- 会话过期后发来的消息——没有会话就没有地方存

**补发机制**：

- 订阅者重连并恢复会话（相同 ClientID + Clean Start=false）后，EMQX 在 CONNACK 之后**立即**按 FIFO 顺序把队列里的消息补发
- 补发和当前在线发布的消息是**两路独立流量**，EMQX 内部按 Packet ID 区分，业务侧仍需 `event_id` 去重
- 订阅者重连时如果同时带了新的 SUBSCRIBE（比如新增了一个主题），补发先完成再处理新订阅

**消息有效期 vs 会话有效期**（MQTT 5.0 独有，v3.1.1 没有）：

离线消息不是无限保存的，至少有两层独立的过期控制：

| 参数 | 管理对象 | 谁设置 | 设置位置 |
|------|---------|--------|----------|
| `Session Expiry Interval` | 整个会话（订阅列表 + 所有离线消息 + 未确认状态） | **订阅者**（CONNECT 报文中） | 订阅者告诉 Broker"我的会话断开后保留多久" |
| `Message Expiry Interval` | **单条消息** | **发布者**（PUBLISH 报文中） | 发布者告诉 Broker"这条消息从发布时刻起最多活多久" |

两者独立生效：会话有效 ≠ 里面每条消息都有效。例子：会话 600 秒 + 某条报警消息 180 秒，订阅者断开 5 分钟后重连——能恢复会话、不需要重新订阅，但**那条报警已经过期被丢弃了**，不会补发。

> [!QUESTION]
> **为什么 MQTT 不只用会话有效期，还要单独设消息有效期？**
> 因为不同消息有不同的时效性，"会话活多久"和"某条消息值不值得留"是两个完全独立的业务决策：
>
> | 消息类型 | 消息过期后的影响 | 建议 Message Expiry |
> |----------|----------------|---------------------|
> | 实时温度、位置 | 旧数据已失去参考价值 | 几十秒到几分钟 |
> | 设备启动/停止指令 | 延迟执行可能造成安全问题 | 几秒 |
> | 设备报警 | 即使延迟收到，仍有追溯价值 | 几十分钟到几小时 |
>
> 让**发布者**按消息的业务价值决定有效期，比让**订阅者**（或 Broker）一刀切更合理。会话有效期（Session Expiry Interval）由订阅者设置，决定"通信状态保留多久"；消息有效期（Message Expiry Interval）由发布者设置，决定"单条消息保留多久"，两者相互独立。

> [!TIP]
> **离线消息故障排查完整顺序（速查表）**
> 重连后发现离线期间的消息全部没收到，按以下顺序逐项核对，不要跳步：
>
> | 顺序 | 检查层面 | 具体内容 |
> |------|---------|---------|
> | ① | **会话** | ClientID 是否一致 → Clean Start 是否主动清旧会话 → Session Expiry Interval 是否过期 |
> | ② | **订阅** | Topic 过滤器是否匹配（`sensor/#` 不会收 `camera/jpg`）→ 订阅关系是否还在（会话活着就应该在） |
> | ③ | **QoS** | 发布 QoS 和订阅获准 QoS 取较小值，实际投递 QoS 是否 ≥ 1 |
> | ④ | **消息有效期** | Message Expiry Interval 是否到期（MQTT 5.0 发布者单独设置） |
> | ⑤ | **队列与 Broker** | 队列是否溢出（`max_message_queue`，溢出时丢最老）→ Broker 是否重启后未持久化（内存队列清空） |

**离线消息丢失的四个常见原因**（排查时按顺序核对）：

| 原因 | 检查方式 |
|------|---------|
| 会话过期（Session Expiry 到了） | 查重连时的 CONNACK 标志和 Broker 日志里的会话创建时间 |
| 单条消息过期（Message Expiry 到了） | 查原始 PUBLISH 报文中的消息有效期 |
| 队列溢出 | Broker 日志 / Dashboard 中离线队列长度是否接近上限 |
| Broker 重启后内存会话丢失 | 查是否配置了会话持久化；未持久化时重启即清空内存队列 |

**和保留消息、遗嘱的区别**：

| 功能 | 存什么 | 何时清 | 谁来看 |
|------|--------|--------|--------|
| 离线消息队列 | 离线期间积压的**每一条** QoS 1/2 消息 | 补发完 / 会话过期 | 原来的订阅者（只有一个） |
| 保留消息 | 主题的**最后一条** PUBLISH（Retain=true） | 被同主题新消息覆盖 / 显式清除 | 任意新订阅者 |
| 遗嘱消息 | 客户端 CONNECT 时预设的离线通知 | 触发一次后即清除 | 订阅遗嘱主题的所有客户端 |

> [!TIP]
> **EMQX 项目中的真实参数与丢消息防御**
>
> 每个 ClientID 的离线队列上限可在 Broker 侧配置（EMQX 5.x 推荐通过 Dashboard 或 `emqx.conf` 的 `max_inflight_messages`、`max_message_queue` 参数显式设置）。队列溢出策略是**丢弃最老消息**，不会阻塞发布端。
>
> 如果业务不能容忍丢消息，应该同时：
> 1. 发布端用 QoS 1/2
> 2. 订阅端持久会话
> 3. 业务侧持久化审计（比如规则引擎转存到 MySQL/MinIO）

#### 2.3.10 遗嘱功能详解

> [!WARNING]
> **正常下线不会发遗嘱**
> 遗嘱在 CONNECT 报文中指定（Will Topic, Will Payload, Will QoS, Will Retain）。服务端检测到**客户端异常断开**（如 TCP 连接异常、心跳超时）时，按协议和配置发布遗嘱；MQTT 5.0 的 Will Delay Interval 可延迟发布。正常 DISCONNECT 通常不发布遗嘱，但 v5 原因码 `0x04` 明确请求发布遗嘱。因此用遗嘱做离线告警时，要区分“设备掉线”和“设备正常关机”。该功能常与保留消息配合，实现设备状态自动更新（参见 2.2 节）。

> **注**：理解上述报文交互后，可使用 Wireshark 抓包或 MQTTX 的“调试”模式观察报文细节，辅助排障。

---

## 3. 认证与授权（快速配置）

> [!DANGER]
> **认证与授权是两件事**
> 认证回答“这个客户端是谁”，授权（ACL）回答“它能向哪些主题发布、能订阅哪些主题”。只配认证不配 ACL，任意合法账号仍可订阅全部业务主题；默认密码、匿名访问和公网明文 `1883` 都不应出现在生产环境。

### 3.1 简单测试：用 Dashboard 添加用户名密码

在 Dashboard → 访问控制 → 认证 → 创建内置数据库认证，添加用户 `station1` 密码 `mypassword`。客户端连接时填写即可。

### 3.2 生产推荐：使用 HTTP 回调认证

如果已有用户系统，配置 HTTP 认证：

```bash
# Dashboard → 访问控制 → 认证 → 创建 HTTP 认证
```

填写认证 URL：

```
http://your-backend:8080/mqtt/auth
```

EMQX 在客户端连接时 POST 请求该接口，按 EMQX 5.x 的 HTTP 认证响应协议判定：例如 HTTP 200 配合 JSON `{"result":"allow","is_superuser":false}` 放行，`{"result":"deny"}` 拒绝。不能沿用 4.x 只看 200/403 的规则。

授权（ACL）同理，可限制哪些客户端能发布/订阅哪些主题。

### 3.3 安全增强

- **强制 TLS 加密**：为 `8883` 端口配置证书，关闭公网 `1883` 明文端口或仅限内网使用。先通过卷挂载证书，再用环境变量指定容器内路径：
  
  ```bash
  # 在对应终端执行，先替换示例路径或参数，再核对当前目录和退出状态。
  -e EMQX_LISTENERS__SSL__DEFAULT__SSL_OPTIONS__KEYFILE=/etc/certs/key.pem
  -e EMQX_LISTENERS__SSL__DEFAULT__SSL_OPTIONS__CERTFILE=/etc/certs/cert.pem
  ```

- **客户端证书认证**：在 PLC/RTU 无法输入密码时，可启用 X.509 证书认证，EMQX 支持基于客户端证书的主题白名单。
- **Dashboard 保护**：修改默认管理员密码后，在前端 Nginx 添加 IP 白名单或 Basic Auth 二次认证。

#### 3.3.1 分别验证连接、登录和主题授权

先确认客户端所在网络。设备可用原生 MQTT，浏览器需要 MQTT over WebSocket。网页使用 HTTPS 时，应在可达入口验证 WSS 和证书。若代理改变了路径，浏览器打开的 URL、反代命中的 location 和 Broker 监听路径要逐一对应。HTTP 101 之后还要等 MQTT CONNACK，握手成功不等于账号登录成功。能登录也不能说明能发所有 Topic。

测试账号只授权隔离主题。操作顺序如下：

1. 使用唯一 Client ID 连接，观察 Broker 日志和控制台中实际命中的 Listener。
2. 用独立消费端订阅已授权主题，记录 SUBACK。再对专用的未授权测试主题验证拒绝。
3. 发布一个带唯一编号且不设 retain 的报文。记录发布端确认、订阅端收到的 payload 及时间。
4. 关闭并重连消费端，对照相同 Client ID 与新 Client ID 的会话表现。仅在隔离范围改变会话参数。
5. 经浏览器入口再做一次，对照 TCP 路径和 WebSocket 路径。两个结果不同就分开查代理、TLS、路径和 MQTT 层。

只需要保存脱敏后的标识、连接时间、失败层和样本编号。不使用真实设备的 Client ID 做测试。命令行和截图中避免留下密码。容器部署时可先查看 Broker 端口和持久化配置目录，确认看到的是当前节点。

```bash
# 使用实际容器名。仅查看映射和近期日志，定位连接落到哪个实例。
: "${EMQX_CONTAINER:?请设置 EMQX 容器名}"
docker port "$EMQX_CONTAINER"
docker inspect --format '{{range .Mounts}}{{println .Source "->" .Destination}}{{end}}' "$EMQX_CONTAINER"
docker logs --since 10m "$EMQX_CONTAINER"
```


---

## 4. 规则引擎与数据集成

这是**核心部分**：把设备数据自动写入时序数据库或消息队列。

### 4.1 规则引擎基本流程

> [!SUMMARY]
> **规则 = 输入 → SQL → 动作 → 目的端**
> 1. 创建**规则**，用 SQL 语句从消息流中提取数据
> 2. 添加**动作**，将处理后的数据发送到目标（数据库、Kafka、HTTP 服务等）
> 四段中任一段配置错误，外部表现都是“没有数据”，排查时逐段确认（见 4.2 节）。

### 4.2 示例：提取所有换热站温度并发送到 InfluxDB

假设设备上报 JSON 格式：`{"temperature": 55.2, "pressure": 1.2, "flow": 30}`

**SQL 示例**（假定 payload 是合法 JSON；解码失败会导致规则执行失败，需在设备端校验并监控失败日志）：

```sql
-- 读取样例数据用于对照，留意投影列与实际返回的值。
SELECT
  json_decode(payload) as data,
  topic,
  clientid
FROM
  "data/#"
```

动作选择“数据转发到 InfluxDB”，填写连接信息，数据写入指令：

```
temperature,station=${clientid} value=${data.temperature},pressure=${data.pressure}
```

#### 4.2.1 先验证规则 SQL，再检查动作

规则的输入、SQL 匹配与字段提取、动作执行、目的端写入是四个环节。规则测试页面先用隔离主题和第 2.1 节的测试 JSON。动作接 HTTP 或时序库之前，确认提取的类型、空值和单位符合接收方约定。下面展示规则 SQL 的字段提取方式，测试时按实际 EMQX 版本核对编辑器中的可用字段。

```sql
-- 只匹配实验主题，避免业务采集也触发测试动作。
SELECT
  clientid AS client_id,
  topic,
  payload.event_id AS event_id,
  payload.sampled_at AS sampled_at,
  payload.temperature_c AS temperature_c
FROM "heat/lab/+/telemetry"
```

先保存一条正例与一条错误结构。若主题没命中，查发布主题、大小写与通配符。命中但字段为空，查原始 JSON 是否含对应键，温度是数值还是字符串。规则结果正确而目的端无数据时，查动作配置、连接状态、权限、超时和目的端日志。先用测试动作验证，避免一开始让原始设备的数据流进演练库。

如果 MQTT 使用隔离网络，EMQX 到动作目标的可达性也要从 Broker 所在网络确认。应用收到重复或乱序数据时，以采集时间与事件编号判断，保留到达时间用于测链路延迟。消息从设备到 Broker、规则到目的端和业务存储各有缓冲，单看 Broker 接入速率无法判断末端是否跟上。


### 4.3 桥接到 HTTP 服务

动作选“发送数据到 Web 服务”，填写后端 API 地址，将数据 POST 过去进行业务处理。可携带实时告警逻辑。

### 4.4 持久化存储与 MinIO 集成（冷数据归档）

在规则引擎中添加**条件动作**：当检测到告警或定时批量转存时，将原始消息保存为 JSON 文件并上传到对象存储。

- 创建 MinIO 的 Bucket `heat-station-archive`
- 在 EMQX 规则动作中调用后端 Webhook，由后端使用 MinIO SDK 签名上传（普通 Webhook 不会自动生成 S3 签名），或使用当前版本支持的 S3 数据集成，把消息保存为 `archive/2025/03/station1_161200.json`
- 后端也可定期从 InfluxDB 导出历史数据转存 MinIO，利用对象存储低成本存放冷数据。

**效果**：热数据在 InfluxDB 供实时查询，冷数据在 MinIO 里可供审计和模型训练，降低时序数据库存储压力。

> [!TIP]
> **冷热分层不止一条路径**
> 规则动作适合“事件发生即转存”；历史数据批量导出交给后端定时任务更可控。InfluxDB 只保留查询窗口内的热数据，MinIO 按 `archive/年/月/` 前缀存放原始报文与导出文件，审计和模型训练都从这里取。

---

## 5. 高可用与集群运维（Docker Compose）

> [!CAUTION]
> **单机两节点只是演示环境**
> 两个容器跑在同一台宿主机上，能验证集群发现和消息路由，但无法提供宿主机故障容错。生产需多主机部署，并按实际故障模型验证节点数与负载均衡；节点名要与 `EMQX_NODE__NAME` 保持一致，否则 static 发现找不到对方。

### 5.1 目录结构

```
emqx-cluster/
├── docker-compose.yml
└── emqx1/
    └── data/  (挂载的数据目录)
    └── log/   (日志持久化)
```

`docker-compose.yml` 示例（增加资源限制与健康检查）：

```yaml
# ports 左侧是宿主入口，右侧是容器端口。数据卷独立于容器重建。
version: '3.7'
services:
  emqx1:
    image: emqx/emqx:5.7.2
    container_name: emqx1
    environment:
      - EMQX_NODE__NAME=emqx@emqx1
      - EMQX_CLUSTER__DISCOVERY_STRATEGY=static
      - EMQX_CLUSTER__STATIC__SEEDS=[emqx@emqx1,emqx@emqx2]
    ports:
      - 1883:1883
      - 18083:18083
    volumes:
      - ./emqx1/data:/opt/emqx/data
      - ./emqx1/log:/opt/emqx/log
    networks:
      - emqx-net
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
    healthcheck:
      test: ["CMD", "emqx", "ping"]
      interval: 30s
      timeout: 5s
      retries: 3

  emqx2:
    image: emqx/emqx:5.7.2
    container_name: emqx2
    environment:
      - EMQX_NODE__NAME=emqx@emqx2
      - EMQX_CLUSTER__DISCOVERY_STRATEGY=static
      - EMQX_CLUSTER__STATIC__SEEDS=[emqx@emqx1,emqx@emqx2]
    ports:
      - 1884:1883
      - 18084:18083
    volumes:
      - ./emqx2/data:/opt/emqx/data
      - ./emqx2/log:/opt/emqx/log
    networks:
      - emqx-net
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G

networks:
  emqx-net:
    driver: bridge
```

执行 `docker-compose up -d`，访问任一 Dashboard 节点，左侧“集群”可查看节点状态。

### 5.2 负载均衡

设备连接地址不宜直接写节点 IP，可在前面挂 Nginx/HAProxy 或使用云服务商负载均衡，配置 TCP 转发到 `1883` 端口。若使用 Nginx 流模块：

```nginx
# 根据 location 选择代理路径，核对 proxy_pass 的 URI、上游地址和转发头。
stream {
    upstream mqtt_backend {
        server emqx1:1883;
        server emqx2:1883;
    }
    server {
        listen 1883;
        proxy_pass mqtt_backend;
    }
}
```

### 5.3 运维备忘

- 备份 `data/` 目录和 `etc/` 配置
- 升级时逐个节点替换：先更新镜像标签，再用 `docker compose up -d --no-deps emqx1` 重建单节点；需验证升级路径、剩余容量和客户端重连，不能保证现有 TCP 连接不中断
- 监控 Dashboard 或 API 获得连接数、消息速率
- 日志持久化到宿主并配合 `logrotate` 切割，防止磁盘写满

#### 5.3.1 重启与升级后的验证顺序

部署和升级前保留正在运行的镜像版本、持久化目录、Listener、认证方式、授权范围和规则列表。配置恢复后先用隔离账号测登录、允许主题和拒绝主题，再验证规则动作和一条业务样本。Broker 的配置、消息状态、下游数据库与对象存储不能互相替代备份。集群节点或版本变动时按对应版本的备份恢复路径操作，先在测试节点验证兼容性。


---

## 6. 性能调优与监控

### 6.1 系统层面

- 增加文件描述符限制：`ulimit -n 1048576`
- 调整内核参数 `tcp_tw_reuse`、`tcp_fin_timeout` 等
- 对于 Docker，可在宿主机调整，容器继承部分设置

### 6.2 EMQX 配置调整

通过 Dashboard 或 `etc/emqx.conf` 修改（挂载配置卷）：

- 最大连接数：`listeners.tcp.default.max_connections`（5.x 格式）
- 节点间通信缓冲区：`rpc.tcp_buffer_size`
- 开启共享订阅以实现消息派发负载均衡

### 6.3 内置监控

Dashboard → 监控 提供节点状态、收发字节、消息速率、连接数、规则引擎执行情况。可设置告警（Webhook 通知）。

### 6.4 集成 Prometheus

EMQX 5.7 可由 Prometheus 拉取 `/api/v5/prometheus/stats`，按实例配置提供认证；不需要用不适用的 `EMQX_PROMETHEUS__ENABLE` 开关开启拉取端点。若使用 Pushgateway，则单独配置该版本的推送参数。

用 Prometheus + Grafana 可视化监控，模板 ID 可在 Grafana 官网找。

### 6.5 关键告警指标（推荐）

- **活跃连接数**：接近 licence 限制或系统上限前预警
- **消息流入/流出速率**：突降可能表示大面积设备离线
- **规则引擎执行失败率**：若突然升高，可能是后端数据库宕机或消息格式变更
- **集群节点状态**：监控心跳，及时发现脑裂或单点故障
- **系统 CPU/内存/磁盘**：尤其注意 `data` 目录所在磁盘用量

#### 6.5.1 用连接、积压和目的端指标排障

| 现象 | 先比较 | 动作 |
|---|---|---|
| 连接数周期性上升下降 | Client ID、断开原因、心跳与客户端日志 | 区分冲突登录、网络抖动、心跳超时和客户端重启 |
| 收到很多，处理成功变少 | 规则匹配、动作失败、缓冲与目标写入速率 | 控制测试流量，定位慢依赖和重试，避免排队无限增长 |
| 管理面正常，设备掉线 | 设备连接所在 Listener、对外端口与实际协议 | 从设备网络复测，不能用 Dashboard 登录代替 |
| 重启后策略看似丢失 | 数据卷路径、配置来源、节点名与加载日志 | 核对备份与实际挂载，在演练节点先验证恢复 |
| 日志说已发布但没有业务行 | 事件编号、动作回执、后端入库结果 | 把发布、转发与落库分别确认，查重复或失败记录 |


---

## 7. 实践流程速查

1. 安装 Docker，启动单节点 EMQX 测试连接。
2. 使用 MQTTX 客户端模拟换热站，发测试消息（主题 `data/1/temperature`）。
3. 在 Dashboard 配置认证（先试用内置数据库，再切 HTTP）。
4. 创建规则，桥接到 InfluxDB 或 Kafka，验证数据链路。
5. 设计主题结构，配置保留消息和遗嘱消息，测试设备离线告警。
6. 编写 Docker Compose，部署两节点集群，验证消息在节点间路由。
7. 前端接负载均衡，修改设备连接地址。
8. 开启 Prometheus 监控，导入 Grafana 模板，设置告警规则。
9. （可选）接入 MinIO 冷存储，将关键原始报文或历史数据归档。
10. 安全加固：启用 TLS、关闭明文端口、配置客户端证书。

> [!SUCCESS]
> **这十步有依赖顺序**
> 先能连上（1–2），再确定身份与权限（3），然后才接主题和规则（4–5）；集群与前置负载均衡（6–7）放在单节点跑通之后，监控与安全加固（8–10）最后做。跳步会在排障时分不清是连接、权限还是链路的问题。

### 7.1 交接时记录完整链路

交接时写清设备入口、浏览器入口、Topic 约定、测试样本、三处时间（采集、Broker、入库）和出现异常时应该查哪一层。以前的部署记录用来解释为何选择 MQTT/WS 和特定路径，实际复用以当前网络与配置为准。 [EMQX MQTT 概念](https://docs.emqx.com/en/emqx/latest/get-started/messaging/mqtt-concepts.html) · [WebSocket 接入](https://docs.emqx.com/en/emqx/latest/develop/connect-emqx/mqtt-over-websocket.html) · [EMQX 消息积压](https://docs.emqx.com/en/emqx/latest/develop/design/inflight-window-and-message-queue.html)

#### 7.1.1 验收时一次只变更一个参数

验证断线重连、保留消息、认证或会话时，保持设备 ID、报文结构和另一端订阅不变，只改一个条件。每轮保存成功与失败的事件编号、Broker 事件和目的端结果，避免把多种改变合并解释成单一原因。


---

## 8. 系统数据流总览

```
PLC/RTU 设备
    │
    │ MQTT over TLS
    ▼
EMQX 集群 (负载均衡)
    │
    ├── 认证/授权 (HTTP回调或内置库)
    ├── 规则引擎 ──────┬──→ InfluxDB (热数据) ──→ Grafana 仪表板
    │                  ├──→ Webhook 告警 (钉钉/邮件)
    │                  └──→ MinIO 归档 (冷数据, 原始报文)
    │
    └── Prometheus 监控 ←── 运维人员
```

---

[参考网课](https://www.bilibili.com/video/BV1VDdoYhEYh/?spm_id_from=333.1391.0.0&p=4&vd_source=e0c0ad2a316e90d4078b1131e8182407)

[MQTT-3.1.1参考文档](MQTT-3.1.1标准协议文档.pdf)

---
