# -*- coding: utf-8 -*-
"""Tinh chinh (fine-tune) mo hinh ngon ngu tieng Viet cho bai toan quan diem.

Dung dung cach chia Train/Validation/Test cua du an. Epoch tot nhat duoc chon bang
Macro F1 tren Validation; Test chi tinh mot lan o cuoi.

Moi truong rieng (GPU AMD qua DirectML):
    .venv_dml/Scripts/python -X utf8 src/huan_luyen_3_mo_hinh_ngon_ngu.py visobert --device dml
Do toc do: them --bench 20
"""
import argparse
import json
import math
import os
import random
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('HF_HOME', os.path.join(ROOT, '.venv_dml', 'hf'))
os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from transformers import AutoModelForSequenceClassification, AutoTokenizer

# ten -> (kho Hugging Face, cot dau vao). PhoBERT can van ban da tach tu.
MODELS = {'visobert': ('uitnlp/visobert', 'content'),
          'bamibert': ('Qualcomm-AI-Research/BamiBERT', 'content'),
          'phobert': ('vinai/phobert-base-v2', 'segmented')}
BUCKETS = (16, 32, 48, 64, 96, 128)


class AdamW:
    """AdamW viet bang phep tinh co ban, tranh phep lerp ma DirectML day ve CPU.

    Bang tu vung rat lon (PhoBERT: 64.001 dong) duoc cap nhat tren CPU de vua 4 GB VRAM.
    """
    BIG = 30_000_000

    def __init__(self, model, lr, wd=0.01, betas=(0.9, 0.999), eps=1e-8):
        self.lr, self.b, self.eps, self.t = lr, betas, eps, 0
        self.items = []
        for p in model.parameters():
            if p.requires_grad:
                w = p.detach().cpu().clone() if p.numel() > self.BIG else p  # ban dung de cap nhat
                self.items.append((p, w, torch.zeros_like(w), torch.zeros_like(w), 0.0 if p.ndim < 2 else wd))

    @torch.no_grad()
    def step(self, scale):
        self.t += 1
        b1, b2 = self.b
        lr, c1, c2 = self.lr * scale, 1 - b1 ** self.t, 1 - b2 ** self.t
        todo = []
        for p, w, m, v, wd in self.items:
            if p.grad is not None:
                todo.append((p, w, m, v, wd, p.grad if w is p else p.grad.cpu()))
                p.grad = None
        norm = torch.stack([g.pow(2).sum().cpu() for *_, g in todo]).sum().sqrt()
        clip = min(1.0, 1.0 / (norm.item() + 1e-6))
        for p, w, m, v, wd, g in todo:
            g.mul_(clip)
            m.mul_(b1).add_(g, alpha=1 - b1)
            v.mul_(b2).add_(g * g, alpha=1 - b2)
            if wd:
                w.mul_(1 - lr * wd)
            w.sub_((m / c1) / ((v / c2).sqrt() + self.eps) * lr)
            if w is not p:
                p.copy_(w)
        return norm.item()


def load_split(name, column):
    df = pd.read_csv(os.path.join(ROOT, 'data', f'{name}.csv'))
    if column == 'segmented':
        path = os.path.join(ROOT, '.venv_dml', f'segmented_{name}.csv')
        seg = pd.read_csv(path)
        assert (seg['review_id'].astype(str) == df['review_id'].astype(str)).all()
        texts = seg['segmented']
    else:
        texts = df['content']
    return df, texts.astype(str).tolist(), df['label'].to_numpy()


def encode(tok, texts):
    return [tok(t, truncation=True, max_length=BUCKETS[-1])['input_ids'] for t in texts]


def collate(ids, pad):
    n = next(b for b in BUCKETS if b >= max(map(len, ids)))
    x = torch.full((len(ids), n), pad, dtype=torch.long)
    for i, s in enumerate(ids):
        x[i, :len(s)] = torch.tensor(s)
    return x, (x != pad).long()


def batches(ids, size, rng):
    """Xao tron, roi gom cau co do dai gan nhau trong tung khoi de it phan dem."""
    order = list(range(len(ids)))
    rng.shuffle(order)
    out = []
    for k in range(0, len(order), size * 50):
        chunk = sorted(order[k:k + size * 50], key=lambda i: len(ids[i]))
        out += [chunk[j:j + size] for j in range(0, len(chunk), size)]
    rng.shuffle(out)
    return out


@torch.no_grad()
def predict(model, ids, pad, dev, size=32):
    model.eval()
    order = sorted(range(len(ids)), key=lambda i: len(ids[i]))
    out = np.zeros((len(ids), 2), dtype=np.float32)
    for k in range(0, len(order), size):
        idx = order[k:k + size]
        x, mask = collate([ids[i] for i in idx], pad)
        out[idx] = model(input_ids=x.to(dev), attention_mask=mask.to(dev)).logits.float().cpu().numpy()
    return out


def scores(y, pred):
    return {'Accuracy': accuracy_score(y, pred), 'Precision': precision_score(y, pred, average='macro'),
            'Recall': recall_score(y, pred, average='macro'), 'Macro F1': f1_score(y, pred, average='macro')}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model', choices=MODELS)
    ap.add_argument('--device', choices=('dml', 'cpu'), default='dml')
    ap.add_argument('--epochs', type=int, default=3)
    ap.add_argument('--lr', type=float, default=2e-5)
    ap.add_argument('--batch', type=int, default=16)
    ap.add_argument('--tokens', type=int, default=512, help='so token toi da moi lan dua len GPU')
    ap.add_argument('--longest', action='store_true', help='voi --bench: dung cac batch dai nhat de thu VRAM')
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--bench', type=int, default=0, help='chi chay N buoc de do toc do')
    a = ap.parse_args()

    random.seed(a.seed); np.random.seed(a.seed); torch.manual_seed(a.seed)
    if a.device == 'dml':
        import torch_directml
        dev = torch_directml.device(0)
        print('GPU:', torch_directml.device_name(0))
    else:
        dev = torch.device('cpu')
        torch.set_num_threads(6)
    repo, column = MODELS[a.model]
    # PhoBERT phai chap nhan dieu khoan tren Hugging Face roi tai tay vao thu muc nay
    local = os.path.join(ROOT, '.venv_dml', a.model)
    if os.path.isfile(os.path.join(local, 'config.json')):
        repo = local
    tok = AutoTokenizer.from_pretrained(repo)
    pad = tok.pad_token_id
    tr_df, tr_x, tr_y = load_split('train', column)
    va_df, va_x, va_y = load_split('val', column)
    tr_ids, va_ids = encode(tok, tr_x), encode(tok, va_x)
    lens = np.array([len(i) for i in tr_ids])
    print('token: trung vi', np.median(lens), '| p95', np.percentile(lens, 95), '| bi cat', (lens >= BUCKETS[-1]).mean().round(4),
          '| unk', round(np.mean([t == tok.unk_token_id for i in tr_ids for t in i]), 5))

    model = AutoModelForSequenceClassification.from_pretrained(repo, num_labels=2, attn_implementation='eager').to(dev)
    class_w = len(tr_y) / (2 * np.bincount(tr_y))
    opt, rng = AdamW(model, a.lr), random.Random(a.seed)
    steps = math.ceil(len(tr_ids) / a.batch) * a.epochs
    warm, step = max(1, steps // 10), 0
    best, best_state, history = -1, None, []
    start = time.time()
    for ep in range(1, a.epochs + 1):
        model.train()
        todo, total, t0 = batches(tr_ids, a.batch, rng), 0.0, time.time()
        if a.longest:
            todo.sort(key=lambda b: -max(len(tr_ids[i]) for i in b))
        for k, idx in enumerate(todo, 1):
            n = next(b for b in BUCKETS if b >= max(len(tr_ids[i]) for i in idx))
            micro = max(1, min(len(idx), a.tokens // n))  # chia nho de vua VRAM, gradient van cua ca batch
            denom = float(class_w[tr_y[idx]].sum())
            for j in range(0, len(idx), micro):
                part = idx[j:j + micro]
                x, mask = collate([tr_ids[i] for i in part], pad)
                logits = model(input_ids=x.to(dev), attention_mask=mask.to(dev)).logits
                # cross-entropy co trong so lop, viet truc tiep de chay tron ven tren GPU
                target = torch.nn.functional.one_hot(torch.tensor(tr_y[part]), 2).float() * \
                    torch.tensor(class_w[tr_y[part]], dtype=torch.float32)[:, None]
                loss = -(torch.log_softmax(logits, -1) * target.to(dev)).sum() / denom
                loss.backward()
                total += loss.item()
            step += 1
            scale = step / warm if step <= warm else max(0.0, (steps - step) / (steps - warm))
            norm = opt.step(scale)
            if not math.isfinite(norm):
                raise RuntimeError(f'Gradient khong huu han o buoc {step}')
            if a.bench and k == 5:
                t0 = time.time()
            if a.bench and k == a.bench + 5:
                s = (time.time() - t0) / a.bench
                print(f'{a.device}: {s:.2f} s/buoc, uoc tinh {s * len(todo) / 60:.1f} phut/epoch, loss {total / k:.3f}')
                return
            if k % 100 == 0:
                print(f'ep{ep} {k}/{len(todo)} loss {total / k:.4f} {(time.time() - t0) / k:.2f}s/buoc', flush=True)
        f1 = f1_score(va_y, predict(model, va_ids, pad, dev).argmax(1), average='macro')
        history.append({'epoch': ep, 'loss': total / len(todo), 'val_f1': f1})
        print(f'== epoch {ep}: loss {total / len(todo):.4f} | Val Macro F1 {f1:.4f} | {(time.time() - start) / 60:.1f} phut', flush=True)
        if f1 > best:
            best, best_state = f1, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    model.load_state_dict(best_state)
    te_df, te_x, te_y = load_split('test', column)
    tag = a.model if a.seed == 42 else f'{a.model}_seed{a.seed}'
    out = os.path.join(ROOT, 'reports', 'transformers')
    os.makedirs(out, exist_ok=True)
    va_logits, te_logits = predict(model, va_ids, pad, dev), predict(model, encode(tok, te_x), pad, dev)
    pred = te_logits.argmax(1)
    res = {'model': MODELS[a.model][0], 'device': a.device, 'seed': a.seed, 'lr': a.lr, 'batch': a.batch, 'epochs': a.epochs,
           'minutes': round((time.time() - start) / 60, 1), 'history': history, 'val': scores(va_y, va_logits.argmax(1)),
           'test': scores(te_y, pred), 'confusion_matrix': confusion_matrix(te_y, pred).tolist()}
    for name, df, lg in (('val', va_df, va_logits), ('test', te_df, te_logits)):
        pd.DataFrame({'review_id': df['review_id'], 'label': df['label'], 'logit_neg': lg[:, 0], 'logit_pos': lg[:, 1]}) \
            .to_csv(os.path.join(out, f'{tag}_{name}_logits.csv'), index=False)
    with open(os.path.join(out, f'{tag}.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    save = os.path.join(ROOT, '.venv_dml', 'models', tag)
    model.to('cpu').save_pretrained(save)
    tok.save_pretrained(save)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == '__main__':
    main()
