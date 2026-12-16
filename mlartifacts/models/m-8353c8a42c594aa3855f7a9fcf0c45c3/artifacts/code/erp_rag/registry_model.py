"""MLflow pyfunc wrapper so the unchanged baseline can be registered and versioned.

A registered version is the configuration, the package source and an index
window: the index is rebuilt from the documents available up to index_through.
The extracted documents are not stored in MLflow (data/ is never committed);
load_context reads them from ERP_DATA or the project's data folder.
"""
import os
import tempfile
from pathlib import Path

import mlflow.pyfunc
import pandas as pd
import yaml


class DocumentAssistant(mlflow.pyfunc.PythonModel):
    def load_context(self, context):
        from erp_rag.baseline import build_pipeline
        from erp_rag.evaluation import availability

        settings = yaml.safe_load(Path(context.artifacts["config"]).read_text())
        params = yaml.safe_load(Path(context.artifacts["model_params"]).read_text())
        data_dir = Path(os.environ.get("ERP_DATA", "data"))
        full = build_pipeline(settings, data_dir)
        dates = availability(full)
        keep = full.docs[full.docs.doc_id.map(dates) <= pd.Timestamp(params["index_through"])]
        self._workdir = tempfile.mkdtemp(prefix="erp-model-")
        (Path(self._workdir) / "processed").mkdir()
        keep.to_parquet(Path(self._workdir) / "processed/northwind_docs.parquet")
        self.pipeline = build_pipeline(settings, self._workdir)
        self.retriever = self.pipeline.retrievers[params["retriever"]]

    def predict(self, context, model_input, params=None):
        rows = []
        for q in model_input.itertuples():
            answer, citation = self.pipeline.answer(q.question, q.field, self.retriever, k=1)
            rows.append({"answer": answer, "citation": citation, "refused": answer is None})
        return pd.DataFrame(rows)
