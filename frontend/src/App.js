import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from 'react-query';
import { Toaster } from 'react-hot-toast';
import { AuthProvider } from './contexts/AuthContext';
import Layout from './components/Layout';
import ProtectedRoute from './components/ProtectedRoute';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import Content from './pages/Content';
import DatabasePage from './pages/Database';
import DatabaseChat from './pages/DatabaseChat';
import ChatList from './pages/ChatList';
import Chat from './pages/Chat';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <Router>
          <div className="App">
            <Routes>
              {/* Public Routes */}
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              
              {/* Protected Routes */}
              <Route path="/" element={
                <ProtectedRoute>
                  <Layout>
                    <Dashboard />
                  </Layout>
                </ProtectedRoute>
              } />
              
              <Route path="/content" element={
                <ProtectedRoute>
                  <Layout>
                    <Content />
                  </Layout>
                </ProtectedRoute>
              } />
              
              <Route path="/content/:id" element={
                <ProtectedRoute>
                  <Layout>
                    <Content />
                  </Layout>
                </ProtectedRoute>
              } />
              
              <Route path="/database" element={
                <ProtectedRoute>
                  <Layout>
                    <DatabasePage />
                  </Layout>
                </ProtectedRoute>
              } />
              
              <Route path="/database/:id" element={
                <ProtectedRoute>
                  <Layout>
                    <DatabasePage />
                  </Layout>
                </ProtectedRoute>
              } />
              
              <Route path="/database/:connectionId/chat" element={
                <ProtectedRoute>
                  <Layout>
                    <DatabaseChat />
                  </Layout>
                </ProtectedRoute>
              } />
              
              <Route path="/database/:connectionId/chat/:chatId" element={
                <ProtectedRoute>
                  <Layout>
                    <DatabaseChat />
                  </Layout>
                </ProtectedRoute>
              } />
              
              <Route path="/chat" element={
                <ProtectedRoute>
                  <Layout>
                    <ChatList />
                  </Layout>
                </ProtectedRoute>
              } />
              
              <Route path="/chat/:sessionId" element={
                <ProtectedRoute>
                  <Layout>
                    <Chat />
                  </Layout>
                </ProtectedRoute>
              } />
              
              {/* Redirect to dashboard for unknown routes */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
            
            <Toaster
              position="top-right"
              toastOptions={{
                duration: 4000,
                style: {
                  background: '#363636',
                  color: '#fff',
                },
                success: {
                  duration: 3000,
                  iconTheme: {
                    primary: '#10B981',
                    secondary: '#fff',
                  },
                },
                error: {
                  duration: 5000,
                  iconTheme: {
                    primary: '#EF4444',
                    secondary: '#fff',
                  },
                },
              }}
            />
          </div>
        </Router>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;

