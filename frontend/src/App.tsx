import { useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import { FileUploadModal } from './components/FileUploadModal';
import { AuthModal } from './components/AuthModal';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ChatPage } from './pages/ChatPage';
import { documentService } from './services/documentService';
import { useChat } from './hooks/useChat';
import type { DocumentItem } from './types';

function MainApp() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const { user } = useAuth();

  const {
    conversations,
    currentConversationId,
    messages,
    isLoading: isChatLoading,
    sendMessage,
    startNewConversation,
    selectConversation,
    renameConversation,
    deleteConversation,
    retryLastQuestion,
    loadConversations,
  } = useChat();

  const fetchDocuments = async () => {
    try {
      const data = await documentService.listDocuments();
      setDocuments(data);
    } catch (err) {
      console.error('Failed to load documents:', err);
    }
  };

  // Re-fetch documents and conversation history whenever active user changes
  useEffect(() => {
    fetchDocuments();
    loadConversations();
  }, [user]);

  const handleToggleDocFilter = (docId: string) => {
    setSelectedDocIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  };

  const handleNewChatClick = () => {
    startNewConversation();
  };

  const handleSelectThread = (id: string) => {
    selectConversation(id);
  };

  return (
    <div className="flex flex-col h-screen w-screen bg-[#090d16] text-slate-100 overflow-hidden select-none">
      {/* Top Navigation */}
      <Navbar onOpenUpload={() => setIsUploadModalOpen(true)} />

      {/* Main App Workspace */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Context & Thread History Sidebar */}
        <Sidebar
          conversations={conversations}
          currentConversationId={currentConversationId}
          onSelectConversation={handleSelectThread}
          onNewChat={handleNewChatClick}
          onRenameConversation={renameConversation}
          onDeleteConversation={deleteConversation}
          documents={documents}
          selectedDocIds={selectedDocIds}
          onToggleDocFilter={handleToggleDocFilter}
        />

        {/* Unified Chat Workspace */}
        <main className="flex-1 flex flex-col min-w-0 overflow-hidden relative">
          <ChatPage
            messages={messages}
            isLoading={isChatLoading}
            onSendMessage={(q) => sendMessage(q, selectedDocIds)}
            onNewChat={handleNewChatClick}
            onRetry={() => retryLastQuestion(selectedDocIds)}
            selectedDocIds={selectedDocIds}
            onOpenUploadModal={() => setIsUploadModalOpen(true)}
          />
        </main>
      </div>

      {/* Multi-Format File Upload Modal */}
      <FileUploadModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onUploadSuccess={fetchDocuments}
      />

      {/* Auth Modal */}
      <AuthModal />
    </div>
  );
}

export function App() {
  return (
    <AuthProvider>
      <MainApp />
    </AuthProvider>
  );
}

export default App;
