# 训练、保存并重新加载 LoRA 适配器；模型需已缓存或可下载。
import gc
import json
from pathlib import Path
from uuid import uuid4

import torch
from peft import LoraConfig, PeftModel, TaskType, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

# 复用第 92.1 节的底座加载与生成流程。
from 本地模型推理 import MODEL_ID, generate_answer, load_local_model


def main():
    torch.manual_seed(42)
    base, tokenizer = load_local_model(MODEL_ID)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    base.config.pad_token_id = tokenizer.pad_token_id
    # 关闭训练阶段用不到的生成缓存，重新加载做推理时再打开。
    base.config.use_cache = False
    # 只向指定投影层添加低秩适配参数；层名必须与底座架构匹配。
    config = LoraConfig(task_type=TaskType.CAUSAL_LM, r=4, lora_alpha=8,
                        target_modules=["q_proj", "v_proj"], lora_dropout=0.05)
    model = get_peft_model(base, config)
    model.print_trainable_parameters()
    trainable = {name: p for name, p in model.named_parameters() if p.requires_grad}
    if not trainable or any("lora_" not in name for name in trainable):
        raise RuntimeError("请核对可训练参数与目标模块")
    # 克隆训练前的参数数值，训练结束后据此检查适配参数是否真的更新。
    before = {name: p.detach().clone() for name, p in trainable.items()}
    pairs = [
        ("What is an API?", "An API is an interface used by programs."),
        ("What is a token?", "A token is a unit processed by a language model."),
        ("What is retrieval?", "Retrieval finds relevant information in stored data."),
    ]
    rendered = [tokenizer.apply_chat_template(
        [{"role": "user", "content": q}, {"role": "assistant", "content": a}],
        tokenize=False, add_generation_prompt=False
    ) for q, a in pairs]
    # 模板已经写入所需特殊标记，分词时关闭自动添加以免重复。
    batch = tokenizer(rendered, add_special_tokens=False, padding=True,
                      truncation=False, return_tensors="pt")
    if batch["input_ids"].shape[1] > 128:
        raise ValueError("练习数据超长；先检查模板和分词，不静默截掉答案")
    labels = batch["input_ids"].clone()
    # 按有效位置屏蔽 Padding；本例其余位置都计算 Loss，包含用户问题。
    labels[batch["attention_mask"] == 0] = -100
    optimizer = torch.optim.AdamW(trainable.values(), lr=0.0005)
    model.train()
    for step in range(3):
        optimizer.zero_grad(set_to_none=True)
        # AutoModelForCausalLM 内部完成 shift；这里不再移动 labels。
        loss = model(**batch, labels=labels).loss
        if not torch.isfinite(loss):
            raise RuntimeError("Loss 非有限值")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(trainable.values(), 1.0)
        optimizer.step()
        print("step/loss", step, loss.item())
    if not any(not torch.equal(before[name], p.detach()) for name, p in trainable.items()):
        raise RuntimeError("适配参数没有变化，检查梯度与优化器")
    output_dir = Path("runs") / ("lora_" + uuid4().hex[:10])
    output_dir.mkdir(parents=True)
    # PEFT 此处保存适配器；推理仍要加载匹配的底座权重。
    model.save_pretrained(output_dir, safe_serialization=True)
    tokenizer.save_pretrained(output_dir)
    (output_dir / "practice.json").write_text(json.dumps({
        "base_model": MODEL_ID, "resolved_revision": getattr(base.config, "_commit_hash", None),
        "objective": "full conversation causal LM; not assistant-only",
        "steps": 3, "max_training_tokens": 128
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    # 从新的底座实例加载，避免给已有 PEFT 模型重复套适配器。
    del optimizer, trainable, before, model, base
    gc.collect()
    tokenizer = AutoTokenizer.from_pretrained(output_dir, trust_remote_code=False)
    revision = json.loads((output_dir / "practice.json").read_text(encoding="utf-8"))["resolved_revision"]
    fresh = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, revision=revision, trust_remote_code=False, use_safetensors=True
    )
    restored = PeftModel.from_pretrained(fresh, output_dir)
    restored.eval()
    restored.config.use_cache = True
    print(generate_answer(restored, tokenizer, "What is an API?", max_new_tokens=40))
    print("适配器目录：", output_dir)


if __name__ == "__main__":
    main()
