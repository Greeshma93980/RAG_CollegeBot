import { useEffect, useState } from 'react'
import axios from 'axios'
import {
  ArrowRight,
  BookOpen,
  Briefcase,
  Building2,
  FileText,
  LogOut,
  MessageSquareText,
  Shield,
  User,
} from 'lucide-react'
import { BrowserRouter, Navigate, NavLink, Route, Routes, useNavigate } from 'react-router-dom'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

const API_BASE = 'http://localhost:8001'
const api = axios.create({ baseURL: API_BASE })

function getToken() {
  return localStorage.getItem('college_chat_token')
}

function persistToken(token) {
  if (token) localStorage.setItem('college_chat_token', token)
  else localStorage.removeItem('college_chat_token')
}

function App() {
  const [token, setTokenState] = useState(getToken())
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const saved = getToken()
    if (!saved) {
      setLoading(false)
      return
    }
    api.defaults.headers.common.Authorization = `Bearer ${saved}`
    api.get('/api/auth/me')
      .then(({ data }) => setUser(data))
      .catch(() => {
        persistToken('')
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  const logout = () => {
    persistToken('')
    setUser(null)
    delete api.defaults.headers.common.Authorization
  }

  if (loading) {
    return <div className="page-shell"><div className="loading-card">Loading campus assistant...</div></div>
  }

  return (
    <BrowserRouter>
      <AppShell user={user} logout={logout} token={token} setUser={setUser} setTokenState={setTokenState} />
    </BrowserRouter>
  )
}

function AppShell({ user, logout, token, setUser, setTokenState }) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-box">
          <div className="brand-icon"><Building2 size={20} /></div>
          <div>
            <div className="brand-name">CampusAI</div>
            <div className="brand-subtitle">College Assistant</div>
          </div>
        </div>

        {token && user ? (
          <>
            <nav className="nav-list">
              <NavLink to="/chat" className="nav-link"><MessageSquareText size={18} /> Chat</NavLink>
              <NavLink to="/documents" className="nav-link"><FileText size={18} /> Documents</NavLink>
              {user.role === 'admin' && <NavLink to="/admin" className="nav-link"><Shield size={18} /> Admin</NavLink>}
              <NavLink to="/settings" className="nav-link"><User size={18} /> Settings</NavLink>
            </nav>

            <div className="profile-box">
              <div className="profile-name">{user.full_name}</div>
              <div className="profile-role">{user.role}</div>
              <button className="logout-button" onClick={logout}><LogOut size={16} /> Logout</button>
            </div>
          </>
        ) : (
          <nav className="nav-list">
            <NavLink to="/login" className="nav-link"><User size={18} /> Login</NavLink>
            <NavLink to="/register" className="nav-link"><BookOpen size={18} /> Register</NavLink>
          </nav>
        )}
      </aside>

      <main className="main-panel">
        <Routes>
          <Route path="/" element={token && user ? <Navigate to="/chat" replace /> : <Navigate to="/login" replace />} />
          <Route path="/login" element={<AuthPage mode="login" setUser={setUser} setTokenState={setTokenState} />} />
          <Route path="/register" element={<AuthPage mode="register" setUser={setUser} setTokenState={setTokenState} />} />
          <Route path="/chat" element={token && user ? <ChatPage user={user} /> : <Navigate to="/login" replace />} />
          <Route path="/documents" element={token && user ? <DocumentsPage user={user} /> : <Navigate to="/login" replace />} />
          <Route path="/admin" element={token && user && user.role === 'admin' ? <AdminPage /> : <Navigate to="/login" replace />} />
          <Route path="/settings" element={token && user ? <SettingsPage user={user} logout={logout} /> : <Navigate to="/login" replace />} />
        </Routes>
      </main>
    </div>
  )
}

function AuthPage({ mode, setUser, setTokenState }) {
  const navigate = useNavigate()
  const [form, setForm] = useState({ full_name: '', email: '', password: '', role: 'student', department: '', invite_code: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const endpoint = mode === 'login' ? '/api/auth/login' : '/api/auth/register'
      const payload = mode === 'login' ? { email: form.email, password: form.password } : form
      const { data } = await api.post(endpoint, payload)
      persistToken(data.access_token)
      setTokenState(data.access_token)
      api.defaults.headers.common.Authorization = `Bearer ${data.access_token}`
      const me = await api.get('/api/auth/me')
      setUser(me.data)
      navigate('/chat')
    } catch (err) {
      setError(err.response?.data?.detail || 'Authentication failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-header">
          <div className="eyebrow">Campus Platform</div>
          <h1>{mode === 'login' ? 'Welcome back' : 'Create account'}</h1>
        </div>

        <form onSubmit={onSubmit} className="auth-form">
          {mode === 'register' && (
            <>
              <label>
                Full name
                <input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
              </label>
              <label>
                Department
                <input value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} placeholder="Computer Science" />
              </label>
            </>
          )}

          <label>
            Email
            <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
          </label>

          <label>
            Password
            <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
          </label>

          {mode === 'register' && (
            <>
              <label>
                Role
                <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                  <option value="student">Student</option>
                  <option value="admin">Admin</option>
                </select>
              </label>

              {form.role === 'admin' && (
                <label>
                  Admin invite code
                  <input value={form.invite_code} onChange={(e) => setForm({ ...form, invite_code: e.target.value })} />
                </label>
              )}
            </>
          )}

          {error && <div className="error-box">{error}</div>}

          <button className="primary-button" type="submit" disabled={loading}>
            {loading ? 'Please wait...' : mode === 'login' ? 'Login' : 'Register'}
          </button>
        </form>
      </div>
    </div>
  )
}

function ChatPage({ user }) {
  const [conversations, setConversations] = useState([])
  const [activeConversationId, setActiveConversationId] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [suggested, setSuggested] = useState([])
  const [loading, setLoading] = useState(false)

  const loadConversations = async () => {
    try {
      const { data } = await api.get('/api/chat/conversations')
      setConversations(data.conversations || [])
      if (!activeConversationId && data.conversations?.length) {
        setActiveConversationId(data.conversations[0].id)
      }
    } catch (err) {
      console.error(err)
    }
  }

  const loadSuggested = async () => {
    try {
      const { data } = await api.get('/api/chat/suggested-questions')
      setSuggested(data.questions || [])
    } catch (err) {
      console.error(err)
    }
  }

  const loadConversationMessages = async (conversationId) => {
    if (!conversationId) return
    try {
      const { data } = await api.get(`/api/chat/conversations/${conversationId}`)
      setMessages(data.messages || [])
    } catch (err) {
      console.error(err)
    }
  }

  useEffect(() => {
    loadConversations()
    loadSuggested()
  }, [])

  useEffect(() => {
    if (activeConversationId) loadConversationMessages(activeConversationId)
  }, [activeConversationId])

  const createNewConversation = async () => {
    const { data } = await api.post('/api/chat/conversations', { title: 'New chat' })
    setActiveConversationId(data.id)
    setMessages([])
    await loadConversations()
  }

  const deleteConversation = async (conversationId) => {
    await api.delete(`/api/chat/conversations/${conversationId}`)
    if (activeConversationId === conversationId) {
      setActiveConversationId(null)
      setMessages([])
    }
    loadConversations()
  }

  const submitQuestion = async (questionText) => {
    if (!questionText.trim()) return
    setLoading(true)
    try {
      const payload = { question: questionText, conversation_id: activeConversationId }
      const { data } = await api.post('/api/chat/query', payload)
      if (!activeConversationId) {
        setActiveConversationId(data.conversation_id)
      }
      await loadConversations()
      await loadConversationMessages(data.conversation_id)
      setInput('')
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="chat-layout">
      <aside className="chat-sidebar">
        <button className="primary-button full" onClick={createNewConversation}>+ New Chat</button>
        <div className="conversation-list">
          {conversations.map((conversation) => (
            <div
              key={conversation.id}
              className={conversation.id === activeConversationId ? 'conversation-item active' : 'conversation-item'}
              onClick={() => setActiveConversationId(conversation.id)}
            >
              <div className="conversation-title">{conversation.title}</div>
              <div className="conversation-preview">{conversation.last_message || 'No messages yet'}</div>
              <button className="mini-button" onClick={(e) => { e.stopPropagation(); deleteConversation(conversation.id) }}>Delete</button>
            </div>
          ))}
        </div>
      </aside>

      <section className="chat-panel">
        <div className="chat-header">
          <div>
            <div className="eyebrow">AI Assistant</div>
            <h2>College information</h2>
          </div>
          <div className="profile-pill">{user.full_name}</div>
        </div>

        <div className="message-list">
          {messages.length === 0 ? (
            <div className="empty-box">
              <MessageSquareText size={24} />
              <p>No messages yet. Ask about fees, admissions, hostel policies, placements, and more.</p>
            </div>
          ) : (
            messages.map((message) => (
              <div key={message.id} className={message.sender === 'user' ? 'message-row user' : 'message-row assistant'}>
                <div className="bubble">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
                  {message.sources?.length > 0 && (
                    <div className="source-card">
                      <strong>Sources</strong>
                      {message.sources.map((source, index) => (
                        <div key={`${source.document_name}-${index}`} className="source-item">
                          <span>📄 {source.document_name}</span>
                          <span>Page {source.page_number || 'N/A'}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
          {loading && <div className="loading-card small">Thinking...</div>}
        </div>

        <div className="suggestion-row">
          {suggested.map((question) => (
            <button key={question} className="suggestion-pill" onClick={() => submitQuestion(question)}>{question}</button>
          ))}
        </div>

        <form className="composer" onSubmit={(e) => { e.preventDefault(); submitQuestion(input); }}>
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask a college question..." />
          <button type="submit" className="primary-button" disabled={loading}><ArrowRight size={18} /></button>
        </form>
      </section>
    </div>
  )
}

function DocumentsPage({ user }) {
  const [documents, setDocuments] = useState([])
  const [uploading, setUploading] = useState(false)
  const [form, setForm] = useState({ category: 'General', department: 'All', title: '' })
  const [selectedFile, setSelectedFile] = useState(null)

  const refresh = async () => {
    try {
      const { data } = await api.get('/api/documents/')
      setDocuments(data.documents || [])
    } catch (err) {
      console.error(err)
    }
  }

  useEffect(() => { refresh() }, [])

  const uploadDocument = async (e) => {
    e.preventDefault()
    if (!selectedFile) return
    const fd = new FormData()
    fd.append('file', selectedFile)
    fd.append('category', form.category)
    fd.append('department', form.department)
    if (form.title) fd.append('title', form.title)
    setUploading(true)
    try {
      await api.post('/api/documents/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
      setSelectedFile(null)
      setForm({ category: 'General', department: 'All', title: '' })
      refresh()
    } finally {
      setUploading(false)
    }
  }

  const processDocument = async (id) => {
    await api.post(`/api/documents/${id}/process`)
    refresh()
  }

  const deleteDocument = async (id) => {
    await api.delete(`/api/documents/${id}`)
    refresh()
  }

  return (
    <div className="content-page">
      <div className="page-header">
        <div>
          <div className="eyebrow">Admin operations</div>
          <h1>Document library</h1>
        </div>
      </div>

      <form className="upload-card" onSubmit={uploadDocument}>
        <h3>Upload knowledge source</h3>
        <div className="form-grid">
          <input type="text" placeholder="Document title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
            <option>General</option>
            <option>Admissions</option>
            <option>Academics</option>
            <option>Hostels</option>
            <option>Fees & Scholarships</option>
            <option>Examinations</option>
            <option>Campus Life</option>
            <option>Placements</option>
          </select>
          <select value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })}>
            <option>All</option>
            <option>Computer Science</option>
            <option>Electrical</option>
            <option>Administration</option>
            <option>Accounts</option>
            <option>Examination Cell</option>
          </select>
          <input type="file" onChange={(e) => setSelectedFile(e.target.files[0])} />
        </div>
        <button className="primary-button" type="submit" disabled={uploading}>{uploading ? 'Uploading...' : 'Upload document'}</button>
      </form>

      <div className="table-card">
        <table>
          <thead>
            <tr>
              <th>Title</th>
              <th>Category</th>
              <th>Department</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {documents.map((document) => (
              <tr key={document.id}>
                <td>{document.title}</td>
                <td>{document.category}</td>
                <td>{document.department}</td>
                <td><span className={`status-pill ${document.status.toLowerCase()}`}>{document.status}</span></td>
                <td className="action-cell">
                  <button className="mini-button" onClick={() => processDocument(document.id)}>Process</button>
                  <button className="mini-button danger" onClick={() => deleteDocument(document.id)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function AdminPage() {
  const [metrics, setMetrics] = useState(null)
  const [users, setUsers] = useState([])

  useEffect(() => {
    async function fetchData() {
      const [{ data: metricData }, { data: userData }] = await Promise.all([
        api.get('/api/admin/metrics'),
        api.get('/api/admin/users'),
      ])
      setMetrics(metricData)
      setUsers(userData.users || [])
    }
    fetchData()
  }, [])

  if (!metrics) return <div className="page-shell"><div className="loading-card">Loading admin metrics...</div></div>

  return (
    <div className="content-page">
      <div className="page-header"><div><div className="eyebrow">Operations</div><h1>Admin dashboard</h1></div></div>
      <div className="stats-grid">
        <div className="stat-card"><span>Total documents</span><strong>{metrics.total_documents}</strong></div>
        <div className="stat-card"><span>Processed</span><strong>{metrics.processed_documents}</strong></div>
        <div className="stat-card"><span>Failed</span><strong>{metrics.failed_documents}</strong></div>
        <div className="stat-card"><span>Students</span><strong>{metrics.total_students}</strong></div>
        <div className="stat-card"><span>Conversations</span><strong>{metrics.total_conversations}</strong></div>
        <div className="stat-card"><span>Questions</span><strong>{metrics.total_questions}</strong></div>
      </div>

      <div className="table-card">
        <h3>Registered users</h3>
        <table>
          <thead>
            <tr><th>Name</th><th>Email</th><th>Role</th></tr>
          </thead>
          <tbody>
            {users.map((item) => (
              <tr key={item.id}><td>{item.full_name}</td><td>{item.email}</td><td>{item.role}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function SettingsPage({ user, logout }) {
  return (
    <div className="content-page narrow">
      <div className="page-header"><div><div className="eyebrow">Profile</div><h1>Settings</h1></div></div>
      <div className="settings-card">
        <div><strong>Name</strong><p>{user.full_name}</p></div>
        <div><strong>Email</strong><p>{user.email}</p></div>
        <div><strong>Role</strong><p>{user.role}</p></div>
        <div><strong>Department</strong><p>{user.department || 'N/A'}</p></div>
        <button className="primary-button danger" onClick={logout}>Logout</button>
      </div>
    </div>
  )
}

function applyToken(token) {
  if (token) {
    localStorage.setItem('college_chat_token', token)
    api.defaults.headers.common.Authorization = `Bearer ${token}`
  } else {
    localStorage.removeItem('college_chat_token')
    delete api.defaults.headers.common.Authorization
  }
}

export default App
