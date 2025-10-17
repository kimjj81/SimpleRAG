import os
import unittest
from unittest.mock import patch, MagicMock
from api.rag import get_opensearch_vector_store

class RagGetOpensearchVectorStoreTest(unittest.TestCase):

    @patch.dict(os.environ, {}, clear=True)
    def test_get_opensearch_vector_store_no_password(self):
        with self.assertRaises(ValueError):
            get_opensearch_vector_store()

    @patch.dict(os.environ, {"OPENSEARCH_INITIAL_ADMIN_PASSWORD": ""}, clear=True)
    def test_get_opensearch_vector_store_empty_password(self):
        with self.assertRaises(ValueError):
            get_opensearch_vector_store()

    @patch.dict(os.environ, {"OPENSEARCH_INITIAL_ADMIN_PASSWORD": "password", "OPENAI_API_KEY": "test_key"}, clear=True)
    @patch('api.rag.OpenAIEmbeddings')
    @patch('api.rag.OpenSearchVectorSearch')
    def test_get_opensearch_vector_store_with_password(self, mock_opensearch_vector_search, mock_openai_embeddings):
        mock_embedding_instance = MagicMock()
        mock_openai_embeddings.return_value = mock_embedding_instance

        get_opensearch_vector_store()

        mock_openai_embeddings.assert_called_once()
        mock_opensearch_vector_search.assert_called_once_with(
            opensearch_url="https://admin:password@opensearch:9200",
            index_name="rag-index",
            embedding_function=mock_embedding_instance,
            engine="lucene",
            http_auth=("admin", "password"),
            use_ssl=True,
            verify_certs=False,
            ssl_assert_hostname=False,
            ssl_show_warn=False,
        )

if __name__ == '__main__':
    unittest.main()