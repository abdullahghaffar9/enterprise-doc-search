"""Makes the Pinecone index if it isn't there yet. Run it from the backend folder: python -m scripts.create_pinecone_index"""
from pinecone import Pinecone, ServerlessSpec

from app.config import get_settings

s = get_settings()
pinecone = Pinecone(api_key=s.pinecone_api_key)
if s.pinecone_index_name in [i.name for i in pinecone.list_indexes()]:
    print("Already there.")
else:
    pinecone.create_index(name=s.pinecone_index_name, dimension=384, metric="cosine", spec=ServerlessSpec(cloud="aws", region="us-east-1"))
    print("Made.")
