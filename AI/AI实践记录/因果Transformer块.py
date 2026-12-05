# Pre-Norm 因果 Transformer Block，供微型语言模型练习复用。
import torch
from torch import nn


class Block(nn.Module):
    def __init__(self, d_model=64, nhead=4, hidden=256):
        super().__init__()
        if d_model % nhead:
            raise ValueError("此实现要求 d_model 可被 nhead 整除")
        self.norm1 = nn.LayerNorm(d_model)
        self.attn = nn.MultiheadAttention(d_model, nhead, batch_first=True)
        self.norm2 = nn.LayerNorm(d_model)
        self.ffn = nn.Sequential(nn.Linear(d_model, hidden), nn.GELU(), nn.Linear(hidden, d_model))

    def forward(self, x, valid=None):
        length = x.size(1)
        # MultiheadAttention：True 表示禁止看该位置。
        blocked = torch.triu(torch.ones(length, length, device=x.device, dtype=torch.bool), diagonal=1)
        # Pre-Norm：先做归一化再进入注意力，原始 x 留给残差相加。
        z = self.norm1(x)
        # valid=[B,L]；True 表示有效输入，转成 key_padding_mask 时取反。
        padding = None if valid is None else ~valid
        attention, _ = self.attn(z, z, z, attn_mask=blocked,
                                 key_padding_mask=padding, need_weights=False)
        x = x + attention
        # FFN 分支保留相同输出维度，才能与残差逐元素相加。
        x = x + self.ffn(self.norm2(x))
        return x


if __name__ == "__main__":
    torch.manual_seed(42)
    block = Block()
    block.eval()
    with torch.no_grad():
        result = block(torch.randn(2, 10, 64))
    print(result.shape)  # torch.Size([2, 10, 64])
