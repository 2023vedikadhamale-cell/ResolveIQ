"""Download the pinned Sentence Transformers encoder only on explicit setup."""
from pathlib import Path
from tempfile import NamedTemporaryFile
import httpx

CACHE = Path(__file__).resolve().parents[1] / "runtime/knowledge"
MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"


def download():
    CACHE.mkdir(parents=True, exist_ok=True)
    for filename, target in [("tokenizer.json","tokenizer.json"), ("onnx/model_quint8_avx2.onnx","model.onnx")]:
        url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{filename}"
        response = httpx.get(url, follow_redirects=True, timeout=90)
        response.raise_for_status()
        with NamedTemporaryFile(dir=CACHE,delete=False) as stream:
            stream.write(response.content)
        Path(stream.name).replace(CACHE / target)
        print(target, len(response.content))


if __name__ == "__main__":
    try:
        download()
    except httpx.HTTPError as exc:
        raise SystemExit(f"Download unavailable ({type(exc).__name__}). Local TF-IDF remains available.")
