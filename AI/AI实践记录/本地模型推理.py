# 加载本地预训练模型和 Tokenizer，供 LoRA 微调练习复用。
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = "HuggingFaceTB/SmolLM2-135M-Instruct"


def load_local_model(model_id=MODEL_ID, revision=None):
    # Tokenizer 与模型共用仓库及 revision，保持词表和输入约定一致。
    tokenizer = AutoTokenizer.from_pretrained(
        model_id, revision=revision, trust_remote_code=False
    )
    model = AutoModelForCausalLM.from_pretrained(
        model_id, revision=revision, trust_remote_code=False, use_safetensors=True
    ).to("cpu")
    return model, tokenizer


def generate_answer(model, tokenizer, question, max_new_tokens=48):
    model.eval()
    inputs = tokenizer.apply_chat_template(
        [{"role": "user", "content": question}],
        tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="pt"
    ).to(model.device)
    pad_id = tokenizer.pad_token_id
    if pad_id is None:
        pad_id = tokenizer.eos_token_id
    # 推理无需为反向传播记录梯度，模型行为由上面的 eval() 切换。
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=max_new_tokens,
                                do_sample=False, pad_token_id=pad_id)
    # 生成结果含输入前缀；只截取新增部分，避免把问题也当成回答打印。
    new_ids = output[0, inputs["input_ids"].shape[1]:]
    return tokenizer.decode(new_ids, skip_special_tokens=True)


if __name__ == "__main__":
    model, tokenizer = load_local_model()
    print(generate_answer(model, tokenizer, "Explain an API in one sentence."))
