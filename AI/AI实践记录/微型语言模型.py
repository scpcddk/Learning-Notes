# 字符级因果语言模型，包含编码、训练和生成。
import torch
from torch import nn
from torch.nn import functional as F

from 因果Transformer块 import Block


class TinyLM(nn.Module):
    def __init__(self, vocab_size, max_length=64, width=32):
        super().__init__()
        self.max_length = max_length
        self.tokens = nn.Embedding(vocab_size, width, padding_idx=0)
        self.positions = nn.Embedding(max_length, width)
        self.block = Block(d_model=width, hidden=width * 4)
        self.norm = nn.LayerNorm(width)
        # LM Head 将每个位置的隐藏表示投影成整个词表的 Logits。
        self.head = nn.Linear(width, vocab_size)

    def forward(self, ids, valid):
        length = ids.shape[1]
        if not 1 <= length <= self.max_length:
            raise ValueError("输入长度超出模型位置范围")
        pos = torch.arange(length, device=ids.device)
        # 位置表示沿批量维广播，叠加后仍是 [B,L,D]。
        x = self.tokens(ids) + self.positions(pos)[None, :, :]
        return self.head(self.norm(self.block(x, valid)))


def main():
    torch.manual_seed(42)
    texts = ["ai uses data.", "ai predicts tokens.", "a model learns patterns."]
    # 前三个编号固定给补位、起始和结束标记，普通字符从编号 3 开始。
    vocab = ["<PAD>", "<BOS>", "<EOS>"] + sorted(set("".join(texts)))
    stoi = {token: i for i, token in enumerate(vocab)}
    sequences = [[1] + [stoi[c] for c in text] + [2] for text in texts]
    ids = torch.zeros(len(sequences), max(map(len, sequences)), dtype=torch.long)
    for row, seq in enumerate(sequences):
        ids[row, :len(seq)] = torch.tensor(seq)
    valid = ids.ne(0)  # 右侧 Padding；不是依据 EOS 的身份屏蔽标签。
    model = TinyLM(len(vocab))
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003)
    # 目标向前对齐一位；Padding 标签设为 -100，真实 EOS 仍参与学习。
    labels = ids[:, 1:].clone().masked_fill(~valid[:, 1:], -100)
    model.train()
    for step in range(60):
        logits = model(ids, valid)
        # 去掉末位置的预测，将剩余位置的预测与下一 Token 的标签对齐。
        loss = F.cross_entropy(logits[:, :-1, :].reshape(-1, len(vocab)),
                               labels.reshape(-1), ignore_index=-100)
        if not torch.isfinite(loss):
            raise RuntimeError("Loss 非有限值，停止训练")
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        # 更新参数前限制梯度范数，避免一次更新幅度过大。
        nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step % 20 == 0:
            print("step/loss", step, round(loss.item(), 4))

    # 保存时需一起保存词表、架构配置和权重；这里只有生成演示，不落盘。
    model.eval()
    generated = torch.tensor([[1, stoi["a"], stoi["i"]]])
    with torch.inference_mode():
        for _ in range(40):
            if generated.shape[1] >= model.max_length:
                break
            scores = model(generated, torch.ones_like(generated, dtype=torch.bool))[:, -1, :]
            scores[:, :2] = -torch.inf  # 不生成 PAD/BOS；允许 EOS。
            # 只从最后一个位置选出下一 Token，再把它接回输入继续生成。
            next_id = scores.argmax(dim=-1, keepdim=True)
            generated = torch.cat([generated, next_id], dim=1)
            if next_id.item() == 2:
                break
    print("".join(vocab[i] for i in generated[0].tolist() if i >= 3))


if __name__ == "__main__":
    main()
