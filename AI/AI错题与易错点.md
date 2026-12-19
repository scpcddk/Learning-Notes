# AI错题与易错点

> 只记录容易混淆、曾经理解错误、以后需要重点避免的知识点。
> 不重复记录完整知识讲解。

---

## 1. LLM ≠ 数据库

❌ 错误理解：

> LLM 主要通过查询内部数据库来回答问题。

✅ 正确理解：

> LLM 通过训练调整大量模型参数，学习数据中的规律；推理时利用这些参数进行计算和生成。

**易错点：**

模型中的知识不是简单地以“一条条文本记录”的形式存储。

---

## 2. Token ≠ 字符 / 单词

❌ 错误理解：

> 一个 Token 就是一个汉字，或者一个完整单词。

✅ 正确理解：

> Token 是模型处理文本的基本单位，具体如何切分由 Tokenizer 决定。

**易错点：**

```text
一个汉字 ≠ 必然一个 Token
一个单词 ≠ 必然一个 Token
```

**例**：`playing` 在某种分词规则下可能拆成 `play` 和 `ing`，具体结果由所用 Tokenizer 决定。

---

## 3. Token ID 没有语义

❌ 错误理解：

> Token ID 越接近，Token 的语义越接近。

✅ 正确理解：

> Token ID 只是 Vocabulary 中 Token 的编号，本身没有语义。

例如：

```text
苹果 → 100
香蕉 → 101
汽车 → 102
```

不能因为 ID 接近，就认为苹果和香蕉的语义比苹果和汽车更接近。

---

## 4. Token ID ≠ K

❌ 错误理解：

> Attention 中的 K 就是 Token 的编号。

✅ 正确理解：

* Token ID：Vocabulary 中 Token 的编号
* K：Attention 中用于与 Q 匹配的向量

两者完全不是同一个东西。

---

## 5. Embedding ≠ 上下文关系

❌ 错误理解：

> Embedding 可以直接判断一句话中 Token 之间的关系。

✅ 正确理解：

> 这里的 Embedding 指输入端的 Token Embedding 查表：它提供初始向量；Attention 基于当前层表示计算信息交互。经过模型计算的上下文化表示、文本 Embedding 则可以包含上下文信息，不能一概当成静态词向量。

简单记：

```text
Embedding → “你用什么向量表示？”
Attention → “你应该关注谁？”
```

---

## 6. Attention 权重高 ≠ V 离输出更近

❌ 错误理解：

> 最终输出更接近 V1，是因为输出与 V1 的距离更近。

✅ 正确理解：

> 在单个 Attention 头的加权求和中，输出是 `z = Σ αᵢVᵢ`。权重 `αᵢ` 是乘在 `Vᵢ` 上的系数，不能仅凭权重大小判断输出离哪个 V 更近，也不能直接比较各项向量的大小。

核心：

```text
加权项 = Weight × V
→ 结果同时取决于权重和 Value 向量
```

例如 `α₁=0.9`、`α₂=0.1`，但 `V₁=[1,0]`、`V₂=[100,0]` 时，两项分别为 `[0.9,0]` 和 `[10,0]`。权重更大的项并不一定有更大的范数。后续投影、残差等还会继续改变表示，不能把注意力权重当成最终回答的完整解释。

---

## 7. Residual 保存的不是“最初输入”

❌ 错误理解：

> Transformer 中的 Residual 永远保存最开始的 Embedding。

✅ 正确理解：

> 每个子层都有自己的当前输入 X，Residual 保存的是当前子层的输入。

例如：

```text
X₀
 ↓
Attention
 ↓
X₀ + Attention(X₀)
 ↓
X₁
 ↓
FFN
 ↓
X₁ + FFN(X₁)
 ↓
X₂
```

**易错点：**

> Residual 的“原输入”是当前子层的输入，不是整个 Transformer 最开始的输入。

---

## 8. LayerNorm ≠ “把数字变小”

❌ 错误理解：

> LayerNorm 的作用就是把数字缩小。

✅ 正确理解：

> LayerNorm 对每个 Token 的表示向量，在特征维度上进行归一化，使数值分布更加稳定。

它不是简单地“除以一个固定数字”。

---

## 9. LayerNorm ≠ 看到数据就随便使用

❌ 错误理解：

> 只要有数据，LayerNorm 就应该使用，不管是在输入还是输出。

✅ 正确理解：

> LayerNorm 是 Transformer 架构中按照特定结构放置的计算模块。

在我们当前学习的 Pre-Norm 结构中：

```text
X
↓
LayerNorm
↓
Attention
↓
Residual
↓
X₁
↓
LayerNorm
↓
FFN
↓
Residual
```

**易错点：**

在这里的 Pre-Norm 结构中，LayerNorm 放在 Attention/FFN 子层之前；Post-Norm 则在残差相加之后归一化。具体位置由架构决定，而不是“只要有数据就进行归一化”。

---

## 10. 模型知识 ≠ 某个参数直接对应某条知识

❌ 错误理解：

> “苹果是一种水果”被直接存储在某一个参数里。

✅ 正确理解：

> 模型通过大量参数之间复杂的数值关系，共同表达从训练数据中学习到的知识和规律。

**易错点：**

不要把模型参数理解成：

```text
参数 1 → 苹果
参数 2 → 水果
参数 3 → 苹果是一种水果
```

实际情况是大量参数共同参与计算。

---

## 11. Scaled Attention 与 LayerNorm 的稳定机制不同

两者都与**数值稳定**有关，但不是同一种操作。

### Scaled Dot-Product Attention

```text
QKᵀ
 ↓
除以 √dₖ
 ↓
Softmax
```

作用：

> 控制 Attention Score 的尺度，避免进入 Softmax 的数值过大。

### LayerNorm

对每个 Token 的表示向量，在特征维度上进行归一化。

作用：

> 使表示的数值分布更加稳定。

**易错点：**

> 两者都与“稳定数值”有关，但处理对象、计算方式和作用位置不同。

---

## 12. Position ≠ Context

❌ **错误理解：**

> Position 提供上下文信息，辅助 Attention。

✅ **正确理解：**

> **Position 提供 Token 的位置信息，让模型知道 Token 的顺序。**

三者要区分：

```text
Position
→ 你在第几个位置？

Context
→ 当前有哪些信息可以作为上下文？

Attention
→ 根据这些信息，应该关注谁、关注多少？
```

例如：

> 我喜欢苹果

Position 帮助模型区分：

```text
我     → 位置1
喜欢   → 位置2
苹果   → 位置3
```

然后 Attention 才能结合这些信息进行关系计算。

---


## 错题13：HTTP / POST / `httpx.post()` 层级混淆

**易错理解：** 把 HTTP、POST、`httpx.post()` 当成同一层面的概念。

| 名称 | 是什么 | 所属层次 |
|---|---|---|
| HTTP | 应用层通信协议，规定通信规则 | 协议 |
| POST | HTTP 定义的一种请求方法 | 协议中的概念 |
| `httpx.post()` | Python HTTPX 库中发起 POST 请求的方法 | 程序实现 / 工具层 |

```python
httpx.post(url, headers=headers, json=data)
```

这段 Python 代码通过 HTTPX 发起 HTTP 请求，使用的请求方法是 POST。

---

## 错题14：API 调试与 API Key 环境变量问题

**错误表现：** 访问 `result["choices"][0]["message"]["content"]` 时出现 `KeyError: 'choices'`，实际响应却是：

```text
api key: None is invalid
```

**原因：** 当前 Python 进程执行 `os.environ.get("DEEPSEEK_API_KEY")` 得到 `None`，请求认证失败，返回的错误对象自然没有正常响应中的 `choices` 字段。

此前只在某个 PowerShell 会话中设置：

```powershell
$env:DEEPSEEK_API_KEY="你的API Key"
```

这种设置作用于当前会话及其后启动的子进程，换终端或使用其他运行配置时，不应假定仍能读到。

**排查顺序：**

1. 查看 `response.status_code` 和实际响应，先区分错误响应与正常结果。
2. 若提示认证错误，在实际运行的 Python 进程中检查变量是否读取成功：

   ```python
   api_key = os.environ.get("DEEPSEEK_API_KEY")
   print("已读取 API Key:", bool(api_key))  # 检查存在性，不打印密钥本身
   ```

3. 若没有读取到，在启动该进程的终端或运行配置中设置变量，再重试。
4. 若变量存在，继续检查密钥是否正确，以及错误信息指向的权限、额度或请求参数。
5. 只有正常响应仍无法取值时，再核对字段路径。

---

## 错题15：请求与响应格式混淆

**错误理解：** 请求头设置 `Content-Type: application/json`，服务器就一定返回 JSON。

**正确区分：**

- 请求头 `Content-Type` 说明发送的请求体格式，不保证响应格式。
- 响应格式应结合响应头 `Content-Type` 与实际响应体判断。
- `response.json()` 尝试把响应体解析成 Python 对象；它不负责判断 API 是否调用成功。

```python
response = httpx.post(url, headers=headers, json=data)

print(response.status_code)
print(response.headers.get("content-type"))
print(response.text)  # 先查看实际内容，再决定如何解析
result = response.json()  # 响应不是合法 JSON 时会抛出解析异常
```

例如，普通文本 `OK` 不是合法 JSON，解析会失败；带双引号的 `"OK"` 则是合法 JSON 字符串。认证等错误响应的排查见错题 14。

---

## 错题16：SSE 流式响应与 JSON 解析混淆

**错误理解：** `iter_lines()` 返回的每一行都能直接传给 `json.loads()`。

例如，下面一行是 SSE 的 `data` 字段，整行并不是 JSON：

```text
data: {"choices":[{"delta":{"content":"你好"}}]}
```

`iter_lines()` 只读取行，不会去掉 `data:` 前缀或解析 JSON。对于每个 `data:` 行承载一份完整 JSON、用 `[DONE]` 结束的 LLM 接口，可按以下方式处理：

```python
import json

for line in response.iter_lines():
    if not line or not line.startswith("data:"):
        continue

    content = line.removeprefix("data:").strip()
    if content == "[DONE]":  # 结束标记不是 JSON，必须先判断
        break

    data = json.loads(content)
    text = data["choices"][0]["delta"].get("content")
    if text:
        print(text, end="", flush=True)
```

**不要混淆这些层次：**

| 概念 | 含义 |
|---|---|
| `line` | `iter_lines()` 读取的一行文本 |
| SSE Event | 按 SSE 规则组织的事件，通常由空行结束 |
| `data:` | SSE 中承载事件数据的字段 |
| JSON 文本 | `data:` 后可能携带的数据格式 |
| Streaming Chunk | LLM API 的一个流式数据单元 |
| `delta.content` | 当前数据单元中的新增文本 |

网络数据块、SSE Event 与 LLM Streaming Chunk 不一定一一对应；一行也不保证构成完整事件。上例按接口约定处理单行数据，不是通用的多行 SSE 事件解析器。`delta` 缺少文本字段的情况见错题 17。

---

## 错题17：`delta` 字典不一定只有 `content` 键

**错误理解：** `delta` 字典只有 `content` 这一个键。

**正确理解：** `delta` 表示本次新增的字段或内容，也可能包含角色或没有文本：

```jsonl
{"choices": [{"delta": {"role": "assistant"}}]}
{"choices": [{"delta": {"content": "你"}}]}
{"choices": [{"delta": {"content": "好"}}]}
{"choices": [{"delta": {}}]}
```

上面每行代表一个独立的数据单元，并非一份完整 JSON 文档。

```python
text = data["choices"][0]["delta"].get("content")
```

`.get("content")` 只读取指定键；缺键时返回 `None`，不代表 `delta` 只有这个键。它也不会保护前面 `choices[0]` 等访问，相关默认值与异常类型见错题 19。

---

## 错题18：浅拷贝与列表结构修改混淆

**错误理解：** `messages.copy()` 与原列表共享内部字典，所以执行 `messages.pop()` 也会删除副本中的消息。

**正确理解：** 浅拷贝创建新列表，但不复制内部字典；**列表结构独立，内部可变对象共享**。

```python
messages = [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "你好！"}
]
old_messages = messages.copy()

messages.pop()
print(len(messages))      # 1
print(len(old_messages))  # 2：删除原列表元素，不会删除副本中的引用

messages[0]["content"] = "修改后的内容"
print(old_messages[0]["content"])  # 修改后的内容：第一个字典仍然共享
```

**与当前项目的联系：** 在 `ask_ai()` 中先用 `old_messages = messages.copy()` 备份，请求失败后执行 `messages = old_messages`，可以恢复此前被追加、删除或裁剪的列表结构。

当前代码不修改已有消息字典，因此浅拷贝足够；如果后续要修改已有字典且保留修改前的完整状态，再考虑 `copy.deepcopy()`。

---

## 错题19：`dict.get()` 默认值与异常类型判断

1\. 错误理解

- 认为 `chunk.get("choices", [{}])[0].get("delta", {})` 在 `choices` 为空列表时会得到 `{}`。
- 认为 `choices = [None]` 时会触发 `IndexError`。

2\. 正确理解

`dict.get(key, default)` 只有在键不存在时才返回默认值，不会因为键对应的值为空而使用默认值。

```python
{}.get("choices", [{}])                       # [{}]
{"choices": []}.get("choices", [{}])          # []
{"choices": [None]}.get("choices", [{}])[0]    # None
```

- 空列表访问 `[0]`：触发 `IndexError`。
- `None.get("delta", {})`：触发 `AttributeError`。

3\. 项目中的联系

AI API 项目通过 `json.loads(content)` 解析流式响应，再从 `choices → delta → content` 提取文本。

历史上直接链式取值时，`choices = [None]` 会触发未被捕获的 `AttributeError`。当前 [错误处理.py](AI实践记录/错误处理.py) 已在访问前逐层检查 `chunk`、`choices`、`choices[0]` 与 `delta`；这些字段类型不对时会主动抛出 `ValueError`，由现有异常分支恢复历史。改进重点是先校验结构，不能只靠给 `.get()` 配默认值或不断增加异常捕获。

4\. 核心记忆

> 键不存在才用默认值；空列表取 `[0]` 是 `IndexError`；`None` 调用 `.get()` 是 `AttributeError`。

---

## 错题20：嵌套 JSON 逐层校验与 `dict.get()` 默认值混淆

**1. 错误理解**

- 认为 `delta` 字典中的 `content` 为 `None` 时，调用 `delta.get("content", "")` 会触发 `AttributeError`。
- 认为空字典调用 `.get("content", "")` 时，由于键不存在，会触发 `KeyError`。
- 分析嵌套 JSON 时，容易混淆外层字典与内部字段的类型，判断错误发生的位置。

**2. 正确理解**

`dict.get(key, default)` 只有在键不存在时才返回默认值；键存在但值为 `None` 时，仍然返回 `None`。

```python
{}.get("content", "")                    # ""
{"content": None}.get("content", "")     # None
{}["content"]                            # KeyError
```

**嵌套 JSON 必须逐层判断：**

```python
chunk = {
    "choices": [
        {
            "delta": {
                "content": None
            }
        }
    ]
}

choices = chunk.get("choices")
delta = choices[0].get("delta")
text = delta.get("content", "")
```

此时：

```python
isinstance(choices, list)       # True
isinstance(choices[0], dict)    # True
isinstance(delta, dict)         # True
isinstance(text, str)           # False
```

因此：

```python
if not isinstance(text, str):
    raise ValueError("content 不是字符串")
```

这里主动抛出 `ValueError`，而不是 `AttributeError`。

**3. 与当前 AI API 项目的联系**

流式响应的数据提取路径：

```text
chunk
  ↓
choices
  ↓
choices[0]
  ↓
delta
  ↓
content
```

每一层都需要独立校验，不能因为外层是合法字典，就认为内部字段也一定合法。

分析异常时，应按照代码实际执行顺序：

1. 确定当前变量的实际值。
2. 判断当前操作是否能够正常执行。
3. 检查是否触发主动编写的 `raise`。
4. 如果已经抛出异常，后续语句不再正常执行，而是进入匹配的异常处理流程。

**4. 核心记忆**

> `get()` 缺键才使用默认值；键存在但值为 `None` 时返回 `None`。
>
> 外层结构合法 ≠ 内部字段合法；逐层校验、逐行判断异常发生位置。
>
> `raise` 是抛出异常，`except` 才是捕获异常。

---

## 错题21：Schema 的作用与执行时机

**错误理解：** Schema 属于事前判断，能在 `json.loads()` 之前拦截错误，且只能判断数据类型。

**正确理解：** Schema 只定义规则，不执行规则，执行规则的是具体工具：

| 阶段 | 执行者 | 作用 |
|---|---|---|
| 模型生成阶段 | 支持 Schema 约束的 API | 限制生成数据的结构 |
| 模型生成之后 | jsonschema 等校验工具 | 检查实际数据是否符合规则 |

与 Java 类比：`@Min(0) @Max(100)` 注解描述规则，仍需 Bean Validation 执行；JSON Schema 同理。

**能力边界：** 类型、数值范围、字符串长度、数组元素数、必填字段、枚举都能校验；课程 ID 是否真实存在、记录是否符合用户实际、分析结果是否准确，都不能。

**核心记忆**

> Schema 是规则定义而非执行工具；结构正确 ≠ 业务正确 ≠ 事实准确。

---

## 错题22：Prompt、JSON Mode 与 Schema 约束输出

**错误理解：** 混淆 JSON Mode、Schema 约束输出与程序端 Schema 校验。

**正确区分：**

| 能力 | Prompt 约束 | JSON Mode | Schema 约束输出 |
|---|---|---|---|
| 引导模型完成任务 | 支持 | 依靠 Prompt | 依靠 Prompt |
| 约束 JSON 语法 | 不保证 | 支持 | 支持 |
| 约束字段名称 / 类型 / 必填 | 不保证 | 不保证 | 支持 |
| 约束数值范围 | 不保证 | 不保证 | 取决于 API |
| 保证事实准确 | 不能 | 不能 | 不能 |

JSON Mode 只保证合法 JSON，不知道业务结构：`{"score":"85"}`、`{"score":150}`、`{"result":85}` 都能通过，但都不满足业务要求。

与 Pydantic 的关系：`model_json_schema()` 把规则交给 API，`model_validate_json()` 在程序端验收；单纯定义 Pydantic Model 不会自动约束模型输出，Schema 需通过 Prompt 或 API 参数主动传递。

**核心记忆**

> Prompt 负责引导，JSON Mode 负责格式，Schema 约束输出负责结构，校验工具负责程序端验收。

---

## 错题23：JSON Schema 的约束层级

**错误理解：** 把 `required` 写进 `properties`，把 `minItems`、`uniqueItems` 写进 `items`。

**正确理解：** 约束哪个对象，就在哪个对象对应的层级定义规则。

| 关键字 | 作用对象 | 作用 |
|---|---|---|
| `properties` / `required` / `additionalProperties` | Object | 字段、必填、额外字段 |
| `items` / `minItems` / `maxItems` / `uniqueItems` | Array | 元素规则、数量、唯一 |
| `minLength` / `maxLength` | String | 长度 |
| `minimum` / `maximum` | Number | 范围 |
| `enum` | 当前数据 | 取值集合 |

层级从外到内：外层 Object → Array → items Object → 具体字段，各层各管各的。

```json
"items": { "type": "string", "minItems": 1, "uniqueItems": true }
```

`items` 约束的是字符串元素，`minItems` 与 `uniqueItems` 应写在数组层：

```json
"minItems": 1, "uniqueItems": true, "items": { "type": "string" }
```

外层约束不会自动传递：外层 `additionalProperties: false` 只管外层对象，内层对象要单独设置。

Pydantic 对应：外层与元素各定义一个 Model，列表长度用 `Field(min_length=1, max_length=10)`，两个 Model 各自 `extra="forbid"`。

**核心记忆**

> 约束哪个对象，就在哪个对象对应的层级写规则。

---

## 错题24：uniqueItems 与单个字段唯一性

**错误理解：** 把 `uniqueItems` 放进 `properties` 就能实现指定字段唯一。

**正确理解：** `uniqueItems: true` 比较完整元素，与单个字段无关：

```text
[{"name":"finally","priority":"高"}, {"name":"finally","priority":"低"}]  → 通过，元素不完全相同
[{"name":"finally","priority":"高"}, {"name":"finally","priority":"高"}]  → 拒绝，元素完全相同
```

类比 MySQL：`uniqueItems` 类似 `UNIQUE (name, priority)` 联合唯一，不是 `UNIQUE (name)`，两者实现机制不同。

指定字段唯一需要业务校验：

```python
names = [item.name for item in record.weak_points]
if len(names) != len(set(names)):
    raise ValueError("知识点名称重复")

# 需要忽略大小写与首尾空格时先标准化
names = [item.name.strip().casefold() for item in record.weak_points]
```

**核心记忆**

> `uniqueItems` 管完整元素唯一；指定字段唯一靠业务校验，挪动 `uniqueItems` 的位置实现不了。

---

## 错题25：结构化输出失败后的处理策略

**错误理解：** 模型连续三次返回不合格数据，就应该修复程序。

**正确理解：** 模型输出错误不一定意味着程序有错——`Field(ge=0, le=100)` 拒绝 120，说明校验机制在正常工作；不能为了让错误数据通过而放宽业务约束。

| 异常情况 | 可能原因 | 处理方式 |
|---|---|---|
| JSON 解析失败 | 模型返回非法 JSON | 有限次数重新生成 |
| 类型 / 范围 / 必填错误 | 模型未遵守输出要求 | 反馈错误并重新生成 |
| Schema 定义错误 | 开发者编写的规则有问题 | 修复 Schema |
| 输出截断 | 长度限制或传输异常 | 排查具体原因 |
| 连续失败达到上限 | 重试预算用尽 | 停止请求并提示失败 |

两种重试分开：**请求重试**解决通信与服务可用性，**生成重试**解决输出质量。

反馈比盲目重发有效：用 `e.errors()` 取 `loc` / `msg`，整理成 Prompt 告诉模型错在哪，要求按原始输入重新生成。

**核心记忆**

> 模型输出错误、网络错误、程序定义错误分别处理；达到重试上限先停止调用，确认是程序 / Schema / Prompt 缺陷才修改实现。

---

## 错题26：如何正确测试模型输出异常

**错误表现：** 向 `input()` 输入非法 JSON `{"score":85`，期望触发 `JSONDecodeError`，程序却正常返回了默认结果。

**原因：** 程序有两个输入位置——`question` 是用户输入，被解析的是 `content = result["choices"][0]["message"]["content"]`；模型会把非法输入重新生成为合法 JSON，错误数据根本没到达被测代码。

| 对比 | 错误方式 | 正确方式 |
|---|---|---|
| 控制变量 | `question`（用户输入） | `content`（模型输出） |
| 经过大模型处理 | 是 | 否 |
| 消耗 API 额度 | 是 | 否 |
| 稳定触发预期异常 | 不能 | 能 |

**改善设计：** 拆分职责——`ask_ai()` 只管调 API 返回 `content`，`parse_content()` 只管解析校验；测试时直接喂构造数据：

```python
parse_content('{"score":85')                                     # JSONDecodeError
parse_content('{"topic":"Python","score":120,"mastered":true}')  # ValidationError
```

Pydantic 后只换实现：`return StudyRecord.model_validate_json(content)`。可测场景：`json_invalid`、`less_than_equal`、`missing`、`int_type`、`extra_forbidden`，都通过 `e.errors()` 读取。

这就是单元测试与集成测试的分工：单元测试隔离外部依赖、可精确模拟异常、结果可复现；真实 API 集成测试验证整条链路。与 Java 用 Mockito 模拟外部接口返回 `score=120` 再断言 Service 拒绝，是同一思想。

**核心记忆**

> 想测试哪个模块，就直接控制该模块的输入，避免无关外部依赖干扰测试。

---

## 错题27：finally 的执行机制

**错误理解：** 发生异常后 `finally` 不会执行，或只有程序正常结束才执行。

**正确理解：** 在正常控制流与异常传播过程中，`try` 无论正常结束还是抛异常，`finally` 都会执行。

| 场景 | 是否执行 finally | 之后 |
|---|---|---|
| try 正常结束 | 是 | 继续运行 |
| 异常被 except 捕获 | 是 | 继续运行 |
| 异常未被捕获 | 是 | 先执行 finally，异常继续向外传播 |
| try / except 中 return | 是 | 先执行 finally，再完成返回 |

```python
try:
    raise KeyError("score")
except ValueError:
    print("捕获异常")
finally:
    print("处理结束")  # 依然执行，然后 KeyError 向外传播
```

**finally 适合收尾，不适合成功逻辑：** 关闭文件 / 连接、释放资源、记录结束日志适合；打印请求成功、保存模型输出不适合——执行 `finally` 不代表 `try` 成功。进程强杀、断电、`os._exit()` 等极端情况下 `finally` 可能没有机会执行。

**核心记忆**

> finally 负责收尾操作；执行 finally 不代表程序执行成功。

---

## 错题28：重试次数的统计范围

**原疑问：** HTTP 已返回 200，流式输出中途异常后重新调用，重试次数是否重新计算？

**正确理解：** 重试次数按同一轮逻辑业务请求累计，不能每次 HTTP 请求清零。

| 层面 | 成功条件 |
|---|---|
| HTTP 请求成功 | 收到成功状态码 |
| 响应传输成功 | 完整接收模型响应 |
| 业务处理成功 | 完成解析、校验与业务处理 |

HTTP 200 后传输中断、或 200 后校验失败，都属于业务失败，不能凭 200 判定整轮成功。

**最大重试次数 ≠ 最大请求次数**：`最大请求次数 = 1 + 最大重试次数`，上限 2 时最多发起 3 次请求。

计数器必须放在循环外：

```python
retry_count = 0  # 放在 while 外；放循环内每次异常只能加到 1，可能无限重试
while True:
    try:
        return request_and_validate(question)
    except RetryableError:
        if retry_count >= MAX_RETRIES:
            raise
        retry_count += 1
```

多层重试会叠乘：SDK 自动重试 2 次 × 业务重试 2 次，最坏 3 × 3 = 9 次底层请求，需关注总调用次数、总耗时与费用预算。

**核心记忆**

> HTTP 成功 ≠ 业务成功；同一轮业务请求的重试持续累计，收到 200 不清零。

---

## 错题29：Optional 与必填字段的关系

**性质：** 非正式错题，复习价值高——类型注解与默认值是两个独立维度。

| 概念 | 含义 |
|---|---|
| 是否必填 | 创建实例时能否省略该字段 |
| 是否允许空值 | 能否明确传入 `None` |

| 定义 | 必填 | 允许 None | 默认值 |
|---|---|---|---|
| `topic: str` | 是 | 否 | 无 |
| `level: str = "未知"` | 否 | 否 | `"未知"` |
| `remark: str \| None` | 是 | 是 | 无 |
| `advice: str \| None = None` | 否 | 是 | `None` |

Field 特例：`Field(ge=0, le=100)` 有等号但无默认值，仍必填；`Field(default_factory=list)` 每次实例化生成独立的空列表，避免可变默认值共享。

生成的 Schema 中，`remark` 与 `advice` 都允许 `null`（`anyOf`），但只有无默认值的 `remark` 进入 `required`。

**核心记忆**

> 类型注解决定允许什么值，默认值决定字段能否省略。

---

## 错题30：Pydantic 方法的调用对象、命名与参数

**性质：** 实战中重复出现——规则写对了，栽在调用形式。

**错误理解：** 把 `model_validate_json()`、`model_dump()` 当普通函数直接调用；以为该传给 `model_validate_json()` 的是整个 API 响应。

| 写法 | 问题 | 正确写法 |
|---|---|---|
| `model_validate_json(content)` | 丢了类名，文件顶部也没有单独导入这个名字，直接 `NameError` | `task = Task.model_validate_json(content)` |
| `Task.model_validate_json(content)` 不赋值 | 校验虽然执行了，实例没有变量可引用，后续取字段接不上 | 用变量接住返回值 |
| `print(task.dump)` | 名字缺 `model_` 前缀，且没有括号，打印的是 `<bound method ...>` | `print(task.model_dump())` |
| `Task.model_validate_json(result)` | `result` 是外层 API 响应字典，传参对象错 | 传内层文本 `content` |

分工：还没造出实例、或要导出规则，找**类**（`Task.model_validate_json()`、`Task.model_json_schema()`）；已经有实例、要取数据或转换格式，找**实例**（`task.topic`、`task.model_dump()`）。

方法统一带 `model_` 前缀，是为了避免与用户自定义字段名撞车；属性读取不带括号，方法调用必须带。

**核心记忆**

> 造实例、导规则找类，取数据、转格式找实例；名字带 `model_`，调用带 `()`，校验只吃 `content`。


---
