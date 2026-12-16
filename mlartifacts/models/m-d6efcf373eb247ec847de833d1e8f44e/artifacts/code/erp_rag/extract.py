"""Document extraction copied from the supplied notebook, with explicit settings."""
import glob
import time
from pathlib import Path
import pandas as pd
import pdfplumber

RAW = None
PROCESSED = None
KAGGLE_HANDLE = None


def configure(data_dir, kaggle_handle):
    global RAW, PROCESSED, KAGGLE_HANDLE
    RAW = Path(data_dir) / "raw"
    PROCESSED = Path(data_dir) / "processed"
    KAGGLE_HANDLE = kaggle_handle
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

def get_raw_dir() -> Path:
    '''Return the local CompanyDocuments directory, downloading the dataset on first use.'''
    local = RAW / "northwind" / "CompanyDocuments"
    if local.exists():
        return local
    import kagglehub
    root = Path(kagglehub.dataset_download(KAGGLE_HANDLE))
    found = list(root.rglob("CompanyDocuments"))
    assert found, "CompanyDocuments folder not found in the download"
    return found[0]

DOC_TYPE_OF_FOLDER = {"invoices": "invoice", "PurchaseOrders": "purchase_order", "Shipping orders": "shipping_order",
                      "Inventory Report": "stock_report"}

def extract_all() -> pd.DataFrame:
    '''Extract text from every PDF with pdfplumber (≈ 1 minute for 2,676 files); cached as parquet.'''
    cache = PROCESSED / "northwind_docs.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    t = time.time()
    base = get_raw_dir()
    rows = []
    for p in sorted(glob.glob(str(base / "**" / "*.pdf"), recursive=True)):
        rel = p.split("CompanyDocuments/")[1]
        with pdfplumber.open(p) as pdf:
            text = "\n".join((pg.extract_text() or "") for pg in pdf.pages)
            n_pages = len(pdf.pages)
        rows.append({"doc_id": Path(p).stem, "path": rel, "doc_type": DOC_TYPE_OF_FOLDER[rel.split("/")[0]],
                     "pages": n_pages, "text": text})
    df = pd.DataFrame(rows)
    df.to_parquet(cache)
    print(f"extracted {len(df):,} PDFs in {time.time()-t:.0f}s")
    return df
