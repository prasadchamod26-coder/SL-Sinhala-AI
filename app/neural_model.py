"""Optional character-level GRU language-model training."""
import json, math, random
from pathlib import Path
from app.language_model import read_texts
from app.tokenizer import SinhalaTokenizer

def train_neural_model(data_dir,output_dir,epochs=3,batch_size=16,sequence_length=64,embedding_dim=48,hidden_size=64,learning_rate=0.003,seed=42):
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
    tokenizer=SinhalaTokenizer.train(train); pad=tokenizer.pad_id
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
    def evaluate(rows):
        model.eval(); total=0.; count=0; summed=nn.CrossEntropyLoss(ignore_index=pad,reduction="sum")
        with torch.no_grad():
            for x,y in batches(rows):
                y=y.to(device); logits=model(x.to(device))
                total+=float(summed(logits.reshape(-1,logits.size(-1)),y.reshape(-1)).item()); count+=int((y!=pad).sum().item())
        if not count: raise ValueError("evaluation split contains no tokens")
        avg=total/count
        return {"tokens":count,"negative_log_likelihood":total,"average_nll":avg,"perplexity":math.exp(min(avg,700))}
    history=[]
    for epoch in range(epochs):
        model.train(); order=list(range(len(train_rows))); random.Random(seed+epoch).shuffle(order); total=0.; count=0
        for x,y in batches(train_rows,order):
            x,y=x.to(device),y.to(device); optimizer.zero_grad(set_to_none=True)
            logits=model(x); loss=loss_fn(logits.reshape(-1,logits.size(-1)),y.reshape(-1))
            loss.backward(); nn.utils.clip_grad_norm_(model.parameters(),1.0); optimizer.step()
            n=int((y!=pad).sum().item()); total+=float(loss.item())*n; count+=n
        history.append({"epoch":epoch+1,"training_average_nll":total/max(count,1),"validation":evaluate(val_rows)})
    test_metrics=evaluate(test_rows); output_dir.mkdir(parents=True,exist_ok=True); tokenizer.save(output_dir/"vocab.json")
    config={"format_version":1,"model_type":"character_gru","vocabulary_size":len(tokenizer.tokens),"embedding_dim":embedding_dim,"hidden_size":hidden_size,"sequence_length":sequence_length,"pad_id":pad,"device_used":str(device)}
    torch.save({"config":config,"state_dict":model.cpu().state_dict()},output_dir/"neural_model.pt")
    metrics={"model_type":"character_gru","training_records":len(train),"validation_records":len(validation),"test_records":len(test),"training_examples":len(train_rows),"vocabulary_size":len(tokenizer.tokens),"epochs":epochs,"batch_size":batch_size,"learning_rate":learning_rate,"seed":seed,"history":history,"test":test_metrics,"warning":"Small GRU research baseline; not a production conversational LLM."}
    (output_dir/"neural_metrics.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return metrics
