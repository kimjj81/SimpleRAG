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

from django.test import TestCase
from django.contrib.auth.models import User
from api.models import ChatSession, ChatMessage
from api.views import ChatMessageListCreateView
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory
from unittest.mock import patch, MagicMock
from django.utils import timezone
import datetime

class ChatMessageListCreateViewTest(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.user = User.objects.create_user(username='testuser', password='testpassword')
        self.session = ChatSession.objects.create(user=self.user)

    @patch('api.views.get_opensearch_vector_store')
    @patch('api.views.ChatOpenAI')
    @patch('api.views.ConversationalRetrievalChain')
    def test_perform_create_orders_messages_correctly(self, mock_qa, mock_llm, mock_vector_store):
        # Create messages out of order
        now = timezone.now()
        msg1 = ChatMessage.objects.create(session=self.session, role='user', content='First message')
        msg2 = ChatMessage.objects.create(session=self.session, role='assistant', content='First response')
        msg3 = ChatMessage.objects.create(session=self.session, role='user', content='Third message')
        msg4 = ChatMessage.objects.create(session=self.session, role='user', content='Second message')

        # Manually update created_at to simulate out-of-order arrival
        ChatMessage.objects.filter(pk=msg1.pk).update(created_at=now - datetime.timedelta(minutes=2))
        ChatMessage.objects.filter(pk=msg2.pk).update(created_at=now - datetime.timedelta(minutes=2))
        ChatMessage.objects.filter(pk=msg3.pk).update(created_at=now)
        ChatMessage.objects.filter(pk=msg4.pk).update(created_at=now - datetime.timedelta(minutes=1))


        view = ChatMessageListCreateView()
        serializer = MagicMock()
        serializer.validated_data = {'session': self.session}

        # Mock the chain
        mock_chain_instance = MagicMock()
        mock_chain_instance.return_value = {'answer': 'This is a test response.'}
        mock_qa.from_llm.return_value = mock_chain_instance

        # The user message that triggers the creation
        user_message = ChatMessage(session=self.session, role='user', content='Fourth message')
        serializer.save.return_value = user_message

        view.perform_create(serializer)

        # Assert that the chat_history passed to the chain is correctly ordered
        args, kwargs = mock_chain_instance.call_args
        self.assertEqual(len(args), 1)
        self.assertIn('question', args[0])
        self.assertIn('chat_history', args[0])
        chat_history = args[0]['chat_history']

        self.assertEqual(len(chat_history), 3)
        self.assertEqual(chat_history[0][0], 'First message')
        self.assertEqual(chat_history[1][0], 'Second message')
        self.assertEqual(chat_history[2][0], 'Third message')

if __name__ == '__main__':
    unittest.main()