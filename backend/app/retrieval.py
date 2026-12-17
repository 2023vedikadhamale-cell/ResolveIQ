"""Local cosine retrieval. The API never downloads models on a request."""
import hashlib
import json
import logging
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from .download_encoder import CACHE, MODEL, REVISION

ARTICLES = Path(__file__).resolve().parents[1] / "knowledge/articles.json"


def load_articles(path):
    docs = json.loads(path.read_text(encoding="utf-8-sig"))
    if not docs or not isinstance(docs, list):
        raise ValueError("Missing articles")
    ids = set()
    for doc in docs:
        fields = ["id","title","category","symptoms","escalation","source"]
        if not isinstance(doc,dict) or not all(isinstance(doc.get(k),str) and doc[k].strip() for k in fields):
            raise ValueError("Invalid article metadata")
        if doc["id"] in ids or not re.fullmatch(r"KB-\d{3}",doc["id"]):
            raise ValueError("Invalid article identifier")
        ids.add(doc["id"])
        if not isinstance(doc.get("steps"),list) or not doc["steps"] or not all(
                isinstance(step,str) and step.strip() for step in doc["steps"]):
            raise ValueError("Missing troubleshooting steps")
    return docs


class Encoder:
    def __init__(self, folder):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.tokenizer = Tokenizer.from_file(str(folder/"tokenizer.json"))
        self.tokenizer = self.tokenizer.compile()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(folder/"model.onnx"), options, providers=["CPUExecutionProvider"])

    def encode(self, texts):
        tokens = self.tokenizer.encode_batch(texts)
        ids = np.array([t.ids for t in tokens],dtype=np.int64)
        mask = np.array([t.attention_mask for t in tokens],dtype=np.int64)
        inputs = {"input_ids":ids,"attention_mask":mask,"token_type_ids":np.zeros_like(ids)}
        hidden = self.session.run(None,inputs)[0]
        pooled = (hidden * mask[:,:,None]).sum(axis=1) / mask.sum(axis=1,keepdims=True)
        return normalize(pooled.astype(np.float32))


class Index:
    def __init__(self, path=ARTICLES, folder=CACHE):
        self.docs = load_articles(path)
        self.chunks = []
        for doc in self.docs:
            for section,text in [("symptoms",doc["symptoms"]),("guidance"," ".join(doc["steps"]+[doc["escalation"]]))]:
                self.chunks.append((doc,section,doc["title"]+". "+text))
        texts = [row[2] for row in self.chunks]
        self.mode = "tf-idf"
        self.lexical = TfidfVectorizer(stop_words="english",ngram_range=(1,2),sublinear_tf=True)
        self.matrix = self.lexical.fit_transform(texts)
        try:
            self.encoder = Encoder(folder)
            key = hashlib.sha256((REVISION+json.dumps(texts)).encode()).hexdigest()
            target = folder / f"{key}.npy"
            if target.exists():
                self.vectors = np.load(target,allow_pickle=False)
                if self.vectors.shape != (len(texts),384) or not np.isfinite(self.vectors).all():
                    raise ValueError("Invalid cached index")
            else:
                self.vectors = self.encoder.encode(texts)
                with NamedTemporaryFile(dir=folder,delete=False) as stream:
                    np.save(stream,self.vectors)
                Path(stream.name).replace(target)
            self.mode = "MiniLM"
        except Exception as exc:
            logging.getLogger(__name__).warning("Using TF-IDF (%s)",type(exc).__name__)

    def search(self, question, k=3):
        if self.mode=="MiniLM":
            scores = self.vectors @ self.encoder.encode([question])[0]
            threshold = .37
        else:
            scores = (self.matrix @ self.lexical.transform([question]).T).toarray().ravel()
            threshold = .15
        hits = []
        for index in np.argsort(-scores,kind="stable"):
            doc,section,_ = self.chunks[index]
            if scores[index]<threshold or len(hits)>=k:
                break
            if not any(h["id"]==doc["id"] for h in hits):
                hits.append({**doc,"section":section,"score":round(float(scores[index]),4)})
        return hits

    def status(self):
        return {"retrieval_mode":self.mode,"embedding_model":MODEL if self.mode=="MiniLM" else None,
                "documents":len(self.docs),"chunks":len(self.chunks)}


if __name__=="__main__":
    print(Index().status())
