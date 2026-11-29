from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.embeddings.dashscope import DashScopeEmbedding
from llama_index.vector_stores.milvus import MilvusVectorStore


def save_documents(
    documents,
    *,
    api_key: str,
    embedding_model: str,
    milvus_uri: str,
    collection_name: str,
    embedding_dimension: int,
) -> int:
    """Embed section documents with DashScope and persist them in Milvus."""
    if not api_key:
        raise ValueError(
            "DASHSCOPE_API_KEY is missing. Set it in your local .env file."
        )

    if not documents:
        return 0

    embed_model = DashScopeEmbedding(
        model_name=embedding_model,
        api_key=api_key,
        text_type="document",
    )

    vector_store = MilvusVectorStore(
        uri=milvus_uri,
        collection_name=collection_name,
        dim=embedding_dimension,
        overwrite=False,
    )

    # Remove old chunks for these stable section document IDs first.
    # This makes re-running the crawler replace the same page's vectors.
    for document in documents:
        vector_store.delete(document.id_)

    storage_context = StorageContext.from_defaults(
        vector_store=vector_store
    )

    VectorStoreIndex.from_documents(
        documents,
        storage_context=storage_context,
        embed_model=embed_model,
        show_progress=True,
    )

    return len(documents)
