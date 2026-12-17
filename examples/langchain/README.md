# Index Google Drive files with CloudSync Lab and LangChain

CloudSync Lab downloads files and exports from Drive into a local cache. This example reads the sync report, loads text from the cached files, splits it into chunks, and searches those chunks with LangChain.

## Run the offline demo

From the root of this repository, use Python 3.11 or later in a virtual environment.

```bash
python -m pip install -r examples/langchain/requirements.txt
python examples/langchain/index_drive.py --sample
```

The demo asks “How do I return unopened accessories?” and retrieves the section that says customers have **30 calendar days from delivery**. The bundled [fictional support guide](sample-support-guide.md) is a sample file you can share or upload to Drive. Offline mode supplies a sample report in memory and runs the same parsing, chunking, and retrieval code as report mode. It uses keyword-based vectors and an in-memory store, so it runs without Google credentials or a model API key.

## Use a real Drive source

1. Upload `sample-support-guide.md` to Drive as a regular file. Copy its file link or the link to its folder.
2. Set `GOOGLE_DRIVE_API_KEY` in your shell for a [public Drive source](../../PUBLIC_ACCESS.md). For a private source, [set up OAuth](../../README.md#google-oauth-setup) and use `--access oauth`.
3. Run both commands from the same directory. If you run the indexer elsewhere, pass `--sync-cwd` with the directory where the sync ran.

```bash
cloudsync-lab sync --access public --url "YOUR_DRIVE_URL" --cache cache/langchain-demo --output drive-sync.json
python examples/langchain/index_drive.py --report drive-sync.json --source-scope northstar-drive
```

Run both commands again with the same cache to demonstrate a warm sync. CloudSync Lab skips downloading unchanged Drive files, and LangChain still loads their existing cached copies. This example accepts UTF-8 text, Markdown, CSV, and TSV. For PDF or XLSX, plug in the corresponding document parser in `load_documents`.

## Integrate it into an existing index

Use `load_documents(report, source_scope=..., sync_cwd=...)` from [index_drive.py](index_drive.py) as the bridge into your existing LangChain splitter, embeddings, and vector store. Keep `source_scope` stable for a given connection. Each `Document` includes a stable `source_key` derived from the scope, file ID, and export representation, plus a `content_sha256` of the cached bytes.

For a persistent index, compare the hash with your last successfully indexed hash for that source key. When it changes, replace the previous chunks using the IDs your index recorded. Save the new hash after the index update succeeds. Both `download` and `skip` rows are candidates because a file can already be cached before it is indexed. The sample rejects reports with sync failures and rebuilds its own in-memory index on every run. Drive deletion tracking and access controls belong to the integrating application in CloudSync Lab 0.1.0.

## Share the demo

> Add Google Drive as a source for a LangChain pipeline with CloudSync Lab. Sync a Drive file or folder, turn the cached files into LangChain documents, and feed them into the index you already use. Try the bundled offline sample first, then point the same workflow at your Drive source.

[CloudSync Lab on PyPI](https://pypi.org/project/cloudsync-lab/) · [LangChain vector stores](https://docs.langchain.com/oss/python/integrations/vectorstores)
