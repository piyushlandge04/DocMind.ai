import { useState, useEffect } from 'react';
import { Navbar, type AppPage } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import { FileUploadModal } from './components/FileUploadModal';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { ChatPage } from './pages/ChatPage';
import { LandingPage } from './pages/LandingPage';
import { documentService } from './services/documentService';
import { useChat } from './hooks/useChat';
import type { DocumentItem } from './types';

function getPageFromPath(): AppPage {
  if (typeof window !== 'undefined' && window.location.pathname === '/workspace') {
    return 'workspace';
  }
  return 'home';
}

function MainApp() {
  const [activePage, setActivePage] = useState<AppPage>(getPageFromPath);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [deletingDocId, setDeletingDocId] = useState<string | null>(null);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const { user } = useAuth();

  const navigateTo = (page: AppPage) => {
    setActivePage(page);
    if (typeof window !== 'undefined') {
      const targetPath = page === 'workspace' ? '/workspace' : '/';
      if (window.location.pathname !== targetPath) {
        window.history.pushState({ page }, '', targetPath);
      }
    }
  };

  useEffect(() => {
    const handlePopState = () => {
      setActivePage(getPageFromPath());
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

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

  const handleDeleteDocument = async (docId: string) => {
    setDeletingDocId(docId);
    try {
      await documentService.deleteDocument(docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
      setSelectedDocIds((prev) => prev.filter((id) => id !== docId));
    } catch (err) {
      console.error('Failed to delete document:', err);
    } finally {
      setDeletingDocId(null);
    }
  };

  const handleNewChatClick = () => {
    startNewConversation();
  };

  const handleSelectThread = (id: string) => {
    selectConversation(id);
  };

  return (
    <div className="flex flex-col h-full w-full bg-slate-50 text-slate-900 dark:bg-[#090d16] dark:text-slate-100 overflow-hidden overscroll-none select-text transition-colors duration-200">
      {/* Top Navigation (2 Pages: Home & Workspace) */}
      <Navbar
        activePage={activePage}
        onNavigate={navigateTo}
        onOpenUpload={() => {
          navigateTo('workspace');
          setIsUploadModalOpen(true);
        }}
        documentCount={documents.length}
        selectedCount={selectedDocIds.length}
      />

      {activePage === 'home' ? (
        /* Page 1: Home / Landing Page */
        <LandingPage
          onEnterWorkspace={() => navigateTo('workspace')}
          onOpenUpload={() => {
            navigateTo('workspace');
            setIsUploadModalOpen(true);
          }}
          documentCount={documents.length}
        />
      ) : (
        /* Page 2: Workspace (Sidebar + ChatPage) */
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
            onDeleteDocument={handleDeleteDocument}
            deletingDocId={deletingDocId}
            onSelectAllDocs={() => setSelectedDocIds(documents.map((d) => d.id))}
            onClearDocFilters={() => setSelectedDocIds([])}
          />

          {/* Unified Chat Workspace */}
          <main className="flex-1 flex flex-col min-w-0 overflow-hidden relative">
            <ChatPage
              messages={messages}
              isLoading={isChatLoading}
              onSendMessage={(q) => sendMessage(q, selectedDocIds, documents.length > 0)}
              onNewChat={handleNewChatClick}
              onRetry={() => retryLastQuestion(selectedDocIds, documents.length > 0)}
              selectedDocIds={selectedDocIds}
              selectedFilenames={documents
                .filter((d) => selectedDocIds.includes(d.id))
                .map((d) => d.original_filename)}
              hasDocuments={documents.length > 0}
              onOpenUploadModal={() => setIsUploadModalOpen(true)}
            />
          </main>
        </div>
      )}

      {/* Multi-Format File Upload Modal */}
      <FileUploadModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onUploadSuccess={fetchDocuments}
      />
    </div>
  );
}

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <MainApp />
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
