import uuid
import nltk
from typing import Dict, List
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer

try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('punkt')
    nltk.download('stopwords')

from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import string


class QdrantManager:
    def __init__(self, host: str = "localhost", port: int = 6333,
                 collection_name: str = "documents",
                 embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
                 clean_text: bool = True,
                 language: str = "english"):
        self.client = QdrantClient(host=host, port=port)
        self.collection_name = collection_name
        self.model = SentenceTransformer(embedding_model_name)
        self.vector_size = self.model.get_sentence_embedding_dimension()
        self.clean_text = clean_text
        self.language = language
        self.stop_words = set(stopwords.words(language))
        self.stop_words.update(set(string.punctuation))
        self._create_collection()

    def _create_collection(self):
        try:
            self.client.get_collection(self.collection_name)
            print(f"Collection {self.collection_name} already exists")
        except Exception:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_size,
                    distance=Distance.COSINE
                )
            )
            print(f"Created new collection: {self.collection_name}")

    def _clean_text_function(self, text: str) -> str:
        tokens = word_tokenize(text.lower(), language=self.language)
        cleaned_tokens = [
            token for token in tokens
            if token not in self.stop_words and token not in string.punctuation
        ]
        cleaned_text = ' '.join(cleaned_tokens)
        return cleaned_text

    def add_document(self, text: str, title: str, url: str, snippet: str = None, date: str = "") -> str:
        if self.clean_text:
            text_for_embedding = self._clean_text_function(text)
            print(f"Text cleaned. Original size: {len(text)} characters, after cleaning: {len(text_for_embedding)} characters")
        else:
            text_for_embedding = text

        embedding = self.model.encode(text_for_embedding).tolist()
        doc_id = str(uuid.uuid4())

        if snippet is None:
            snippet = text[:300] + "..." if len(text) > 300 else text

        payload = {
            "id": doc_id,
            "title": title,
            "url": url,
            "snippet": snippet,
            "date": date,
            "text": text,
            "cleaned_text": text_for_embedding if self.clean_text else ""
        }

        point = PointStruct(
            id=doc_id,
            vector=embedding,
            payload=payload
        )

        self.client.upsert(
            collection_name=self.collection_name,
            points=[point]
        )

        print(f"Document '{title}' successfully added (ID: {doc_id})")
        return doc_id

    def search(self, query: str, limit: int = 10, score_threshold: float = 0.3, clean_query: bool = True) -> List[Dict]:
        if clean_query and self.clean_text:
            query_for_embedding = self._clean_text_function(query)
            print(f"Search query cleaned: '{query}' -> '{query_for_embedding}'")
        else:
            query_for_embedding = query

        query_embedding = self.model.encode(query_for_embedding).tolist()

        search_results = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_embedding,
            limit=limit,
            score_threshold=score_threshold
        )

        results = []

        if clean_query and self.clean_text:
            analysis_query = query_for_embedding
        else:
            analysis_query = query

        query_words = set([word for word in analysis_query.lower().split() if word.strip()])

        for result in search_results:
            payload = result.payload
            document_text = payload.get('text', '').lower()
            matching_words = [word for word in query_words if word in document_text]

            search_result = {
                'document_id': payload.get('id'),
                'title': payload.get('title', ''),
                'url': payload.get('url', ''),
                'snippet': payload.get('snippet', ''),
                'rank': round(result.score, 4),
                'date': payload.get('date', ''),
                'matching_words': matching_words,
                'matching_words_count': len(matching_words),
                'cleaned_text': payload.get('cleaned_text', '') if self.clean_text else None,
                'original_query': query,
                'analysis_query': analysis_query
            }
            results.append(search_result)

        return results

    def get_document_count(self) -> int:
        collection_info = self.client.get_collection(self.collection_name)
        return collection_info.points_count

    def get_all_documents(self, limit: int = 1000) -> List[Dict]:
        try:
            all_documents = []
            next_offset = None

            while True:
                records, next_offset = self.client.scroll(
                    collection_name=self.collection_name,
                    limit=min(100, limit - len(all_documents)),
                    offset=next_offset,
                    with_payload=True,
                    with_vectors=False
                )

                if not records:
                    break

                for record in records:
                    document = {
                        'id': record.id,
                        'title': record.payload.get('title', ''),
                        'text': record.payload.get('text', ''),
                        'url': record.payload.get('url', ''),
                        'date': record.payload.get('date', '')
                    }
                    all_documents.append(document)

                if len(all_documents) >= limit or next_offset is None:
                    break

            print(f"Retrieved {len(all_documents)} documents from database")
            return all_documents

        except Exception as e:
            print(f"Error retrieving documents: {e}")
            return []