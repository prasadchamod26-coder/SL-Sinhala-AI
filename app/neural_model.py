"""Optional character-level GRU language-model training."""
import json, math, random
from pathlib import Path
from app.language_model import read_texts
from app.tokenizer import SinhalaTokenizer

def train_neural_model(data_dir,output_dir,epochs=3,batch_size=16,sequence_length=64,embedding_dim=48,hidden_size=64,learning_rate=0.003,seed=42,tokenizer_type="unicode_grapheme"):
    try:
        import torch
        from torch import nn
    except ImportError as exc:
        raise RuntimeError("Install requirements-ml.txt to use neural training.") from exc
    if min(epochs,batch_size,sequence_length,embedding_dim,hidden_size)<1 or learning_rate<=0:
        raise ValueError("training parameters must be positive")
    random.seed(seed); torch.manual_seed(seed)
    device=torch.device("cuda" if torch.cuda.is_available() else "cpu")
    data_dir,output_dir=Path(data_dir),Path(output_dir)
    train=read_texts(data_dir/"train.jsonl"); validation=read_texts(data_dir/"validation.jsonl"); test=read_texts(data_dir/"test.jsonl")
    tokenizer=SinhalaTokenizer.train(train,tokenizer_type=tokenizer_type); pad=tokenizer.pad_id
    def examples(texts):
        rows=[]
        for text in texts:
            ids=tokenizer.encode(text)
            for start in range(0,len(ids)-1,sequence_length):
                x=ids[start:start+sequence_length]; y=ids[start+1:start+sequence_length+1]
                if x and y: rows.append((x,y))
        if not rows: raise ValueError("split contains no next-token examples")
        return rows
    train_rows,val_rows,test_rows=examples(train),examples(validation),examples(test)
    def batches(rows,order=None):
        ix=list(range(len(rows))) if order is None else order
        for start in range(0,len(ix),batch_size):
            group=[rows[i] for i in ix[start:start+batch_size]]; width=max(len(x) for x,y in group)
            xs=[x+[pad]*(width-len(x)) for x,y in group]; ys=[y+[pad]*(width-len(y)) for x,y in group]
            yield torch.tensor(xs,dtype=torch.long),torch.tensor(ys,dtype=torch.long)
    class GRU(nn.Module):
        def __init__(self):
            super().__init__(); self.emb=nn.Embedding(len(tokenizer.tokens),embedding_dim,padding_idx=pad)
            self.gru=nn.GRU(embedding_dim,hidden_size,batch_first=True); self.head=nn.Linear(hidden_size,len(tokenizer.tokens))
        def forward(self,x):
            h,_=self.gru(self.emb(x)); return self.head(h)
    model=GRU().to(device); optimizer=torch.optim.AdamW(model.parameters(),lr=learning_rate)
    loss_fn=nn.CrossEntropyLoss(ignore_index=pad)
    def evaluate(rows, texts):
        model.eval(); total=0.; count=0; summed=nn.CrossEntropyLoss(ignore_index=pad,reduction="sum")
        unknown_tokens=sum(tokenizer.count_unknown_tokens(text) for text in texts)
        input_tokens=sum(len(tokenizer.encode(text,add_special_tokens=False)) for text in texts)
        with torch.no_grad():
            for x,y in batches(rows):
                y=y.to(device); logits=model(x.to(device))
                total+=float(summed(logits.reshape(-1,logits.size(-1)),y.reshape(-1)).item()); count+=int((y!=pad).sum().item())
        if not count: raise ValueError("evaluation split contains no tokens")
        avg=total/count
        return {"tokens":count,"negative_log_likelihood":total,"average_nll":avg,
                "perplexity":math.exp(min(avg,700)),"unknown_tokens":unknown_tokens,
                "unknown_token_rate":unknown_tokens/max(input_tokens,1)}
    history=[]
    for epoch in range(epochs):
        model.train(); order=list(range(len(train_rows))); random.Random(seed+epoch).shuffle(order); total=0.; count=0
        for x,y in batches(train_rows,order):
            x,y=x.to(device),y.to(device); optimizer.zero_grad(set_to_none=True)
            logits=model(x); loss=loss_fn(logits.reshape(-1,logits.size(-1)),y.reshape(-1))
            loss.backward(); nn.utils.clip_grad_norm_(model.parameters(),1.0); optimizer.step()
            n=int((y!=pad).sum().item()); total+=float(loss.item())*n; count+=n
        history.append({"epoch":epoch+1,"training_average_nll":total/max(count,1),"validation":evaluate(val_rows,validation)})
    test_metrics=evaluate(test_rows,test); output_dir.mkdir(parents=True,exist_ok=True); tokenizer.save(output_dir/"vocab.json")
    config={"format_version":1,"model_type":"character_gru","vocabulary_size":len(tokenizer.tokens),"embedding_dim":embedding_dim,"hidden_size":hidden_size,"sequence_length":sequence_length,"pad_id":pad,"tokenizer_type":tokenizer.tokenizer_type,"device_used":str(device)}
    torch.save({"config":config,"state_dict":model.cpu().state_dict()},output_dir/"neural_model.pt")
    metrics={"model_type":"character_gru","training_records":len(train),"validation_records":len(validation),"test_records":len(test),"training_examples":len(train_rows),"vocabulary_size":len(tokenizer.tokens),"tokenizer_type":tokenizer.tokenizer_type,"epochs":epochs,"batch_size":batch_size,"learning_rate":learning_rate,"seed":seed,"history":history,"test":test_metrics,"warning":"Small GRU research baseline; not a production conversational LLM."}
    (output_dir/"neural_metrics.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return metrics

def generate_text(model_dir, prompt, max_new_tokens=80, temperature=0.8, top_k=20, seed=42):
    """Load a saved GRU checkpoint and generate a continuation locally."""
    try:
        import torch
        from torch import nn
    except ImportError as exc:
        raise RuntimeError("Install requirements-ml.txt to use neural generation.") from exc
    if max_new_tokens < 1 or top_k < 1 or temperature < 0:
        raise ValueError("max_new_tokens/top_k must be positive and temperature non-negative")
    model_dir = Path(model_dir)
    tokenizer = SinhalaTokenizer.load(model_dir / "vocab.json")
    checkpoint = torch.load(model_dir / "neural_model.pt", map_location="cpu", weights_only=True)
    config = checkpoint["config"]
    if config.get("model_type") != "character_gru" or config.get("vocabulary_size") != len(tokenizer.tokens):
        raise ValueError("checkpoint and tokenizer are incompatible")
    class GRU(nn.Module):
        def __init__(self):
            super().__init__()
            self.emb = nn.Embedding(len(tokenizer.tokens), config["embedding_dim"], padding_idx=tokenizer.pad_id)
            self.gru = nn.GRU(config["embedding_dim"], config["hidden_size"], batch_first=True)
            self.head = nn.Linear(config["hidden_size"], len(tokenizer.tokens))
        def forward(self, ids):
            hidden, _ = self.gru(self.emb(ids))
            return self.head(hidden)
    model = GRU()
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    ids = [tokenizer.bos_id] + tokenizer.encode(prompt, add_special_tokens=False)
    generated = []
    generator = torch.Generator(device="cpu").manual_seed(seed)
    with torch.no_grad():
        for _ in range(max_new_tokens):
            context = ids[-config["sequence_length"]:]
            logits = model(torch.tensor([context], dtype=torch.long))[0, -1].clone()
            logits[tokenizer.pad_id] = -torch.inf
            logits[tokenizer.bos_id] = -torch.inf
            if temperature == 0:
                next_id = int(torch.argmax(logits).item())
            else:
                logits = logits / temperature
                k = min(top_k, logits.numel())
                values, indices = torch.topk(logits, k)
                probs = torch.softmax(values, dim=-1)
                selected = int(torch.multinomial(probs, 1, generator=generator).item())
                next_id = int(indices[selected].item())
            if next_id == tokenizer.eos_id:
                break
            ids.append(next_id)
            generated.append(next_id)
    return prompt + tokenizer.decode(generated)
