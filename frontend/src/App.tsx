import { useEffect, useRef, useState } from 'react'
import type { FormEvent, KeyboardEvent } from 'react'
import { Archive, BrainCircuit, LogOut, Menu, MessageSquareText, Plus, Send, Sparkles, Trash2, X } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { api, type Conversation, type Memory, type Message, type User } from './api'
import './App.css'

function App() {
  const [token, setToken] = useState(() => localStorage.getItem('amk_token'))
  const [user, setUser] = useState<User | null>(null)
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [draft, setDraft] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem('amk_token')))
  const [error, setError] = useState('')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [view, setView] = useState<'chat' | 'memories'>('chat')
  const [memories, setMemories] = useState<Memory[]>([])
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!token) return
    void bootstrap(token)
  }, [token])

  useEffect(() => {
    if (!token || !activeId) return
    api.messages(token, activeId).then(setMessages).catch(handleError)
  }, [activeId, token])

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  async function bootstrap(accessToken: string) {
    setLoading(true)
    try {
      const [currentUser, items] = await Promise.all([api.me(accessToken), api.conversations(accessToken)])
      setUser(currentUser); setConversations(items); setActiveId((current) => current ?? items[0]?.id ?? null)
    } catch { logout() } finally { setLoading(false) }
  }

  function handleError(reason: unknown) { setError(reason instanceof Error ? reason.message : '请求失败，请稍后重试。') }
  function onAuthenticated(accessToken: string) { localStorage.setItem('amk_token', accessToken); setToken(accessToken) }
  function logout() { localStorage.removeItem('amk_token'); setToken(null); setUser(null); setConversations([]); setMessages([]); setActiveId(null) }

  async function createConversation() {
    if (!token) return
    try {
      const conversation = await api.createConversation(token)
      setConversations((items) => [conversation, ...items]); setActiveId(conversation.id); setMessages([]); setSidebarOpen(false); setView('chat')
    } catch (reason) { handleError(reason) }
  }

  async function openMemories() {
    if (!token) return
    setView('memories'); setSidebarOpen(false); setError('')
    try { setMemories(await api.memories(token)) } catch (reason) { handleError(reason) }
  }

  async function removeMemory(id: string) {
    if (!token || !window.confirm('删除这条记忆？')) return
    try { await api.deleteMemory(token, id); setMemories((items) => items.filter((item) => item.id !== id)) }
    catch (reason) { handleError(reason) }
  }

  async function removeConversation(id: string) {
    if (!token || !window.confirm('删除这个会话及其全部消息？')) return
    try {
      await api.deleteConversation(token, id)
      const remaining = conversations.filter((item) => item.id !== id)
      setConversations(remaining); if (activeId === id) setActiveId(remaining[0]?.id ?? null)
    } catch (reason) { handleError(reason) }
  }

  async function archiveConversation(id: string) {
    if (!token) return
    try {
      await api.archiveConversation(token, id)
      const remaining = conversations.filter((item) => item.id !== id)
      setConversations(remaining); if (activeId === id) setActiveId(remaining[0]?.id ?? null)
    } catch (reason) { handleError(reason) }
  }

  async function sendMessage() {
    const content = draft.trim()
    if (!token || !activeId || !content || streaming) return
    setDraft(''); setError(''); setStreaming(true)
    const now = new Date().toISOString()
    const optimisticUser: Message = { id: crypto.randomUUID(), role: 'user', content, status: 'completed', created_at: now, updated_at: now }
    const optimisticAssistant: Message = { id: crypto.randomUUID(), role: 'assistant', content: '', status: 'streaming', created_at: now, updated_at: now }
    setMessages((items) => [...items, optimisticUser, optimisticAssistant])
    try {
      await api.streamMessage(token, activeId, content, {
        start: (payload) => setMessages((items) => items.map((item) => item.id === optimisticAssistant.id ? { ...item, id: payload.message_id } : item)),
        delta: (delta) => setMessages((items) => items.map((item) => item.status === 'streaming' ? { ...item, content: item.content + delta } : item)),
        done: () => setMessages((items) => items.map((item) => item.status === 'streaming' ? { ...item, status: 'completed' } : item)),
        error: (message) => { setMessages((items) => items.map((item) => item.status === 'streaming' ? { ...item, status: 'failed' } : item)); setError(message) },
      })
      setConversations(await api.conversations(token))
    } catch (reason) {
      setMessages((items) => items.map((item) => item.status === 'streaming' ? { ...item, status: 'failed' } : item)); handleError(reason)
    } finally { setStreaming(false) }
  }

  function onComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); void sendMessage() }
  }

  if (loading) return <LoadingScreen />
  if (!token) return <AuthScreen onAuthenticated={onAuthenticated} />
  const activeConversation = conversations.find((item) => item.id === activeId)

  return <div className="app-shell">
    {sidebarOpen && <button className="sidebar-backdrop" aria-label="关闭会话栏" onClick={() => setSidebarOpen(false)} />}
    <aside className={`sidebar ${sidebarOpen ? 'sidebar-open' : ''}`}>
      <div className="brand"><span className="brand-mark"><BrainCircuit size={20} /></span><span>Memory Kit</span></div>
      <button className="new-chat" onClick={() => void createConversation()}><Plus size={17} />新建会话</button>
      <button className={`memory-nav ${view === 'memories' ? 'active' : ''}`} onClick={() => void openMemories()}><BrainCircuit size={16} />记忆库</button>
      <div className="conversation-label">最近会话 <span>{conversations.length}</span></div>
      <nav className="conversation-list" aria-label="会话列表">
        {conversations.map((conversation) => <div className={`conversation-row ${activeId === conversation.id ? 'active' : ''}`} key={conversation.id}>
          <button className="conversation-main" onClick={() => { setActiveId(conversation.id); setSidebarOpen(false); setView('chat') }}><MessageSquareText size={16} /><span>{conversation.title}</span></button>
          <div className="conversation-actions"><button title="归档" onClick={() => void archiveConversation(conversation.id)}><Archive size={14} /></button><button title="删除" onClick={() => void removeConversation(conversation.id)}><Trash2 size={14} /></button></div>
        </div>)}
        {!conversations.length && <p className="empty-sidebar">还没有会话，从一个新问题开始吧。</p>}
      </nav>
      <div className="user-card"><span className="avatar">{user?.email.slice(0, 1).toUpperCase()}</span><span className="user-email">{user?.email}</span><button title="退出登录" onClick={logout}><LogOut size={16} /></button></div>
    </aside>
    {view === 'memories' ? <MemoryInspector memories={memories} conversations={conversations} error={error} onDelete={removeMemory} onMenu={() => setSidebarOpen(true)} /> : <main className="chat-panel">
      <header className="chat-header"><button className="mobile-menu" aria-label="打开会话栏" onClick={() => setSidebarOpen(true)}><Menu size={20} /></button><div><h1>{activeConversation?.title ?? '开始新对话'}</h1><p><span className="online-dot" /> Memory runtime ready</p></div><div className="header-badge"><Sparkles size={15} /> M1 Chat</div></header>
      <section className="message-area" aria-live="polite">
        {!activeId ? <EmptyState onCreate={() => void createConversation()} /> : !messages.length ? <WelcomeState onPrompt={setDraft} /> : <div className="messages">{messages.map((message) => <MessageBubble key={message.id} message={message} />)}<div ref={bottomRef} /></div>}
      </section>
      {activeId && <footer className="composer-wrap">
        {error && <div className="error-toast"><span>{error}</span><button onClick={() => setError('')}><X size={15} /></button></div>}
        <div className="composer"><textarea value={draft} onChange={(event) => setDraft(event.target.value)} onKeyDown={onComposerKeyDown} placeholder="输入消息，Enter 发送，Shift + Enter 换行" rows={1} disabled={streaming} /><button className="send-button" disabled={!draft.trim() || streaming} onClick={() => void sendMessage()} aria-label="发送消息"><Send size={18} /></button></div>
        <p className="composer-note">记忆功能将在 M2 接入。当前回答可能存在错误，请核实重要信息。</p>
      </footer>}
    </main>}
  </div>
}

function MemoryInspector({ memories, conversations, error, onDelete, onMenu }: { memories: Memory[]; conversations: Conversation[]; error: string; onDelete: (id: string) => void; onMenu: () => void }) {
  const labels = { profile: '档案', preference: '偏好', goal: '目标', episodic: '事件' }
  return <main className="chat-panel"><header className="chat-header"><button className="mobile-menu" aria-label="打开会话栏" onClick={onMenu}><Menu size={20} /></button><div><h1>记忆库</h1><p>查看系统为你保存的长期信息</p></div><div className="header-badge"><BrainCircuit size={15} /> M2 Memory</div></header><section className="memory-inspector">{error && <div className="error-toast">{error}</div>}<div className="memory-heading"><div><h2>长期记忆</h2><p>提取任务会在对话结束后延迟处理。</p></div><span>{memories.length} 条</span></div>{!memories.length ? <div className="memory-empty"><BrainCircuit size={30} /><h3>还没有提取到记忆</h3><p>在对话中表达长期偏好、目标或个人信息后，后台 Worker 会进行提取。</p></div> : <div className="memory-grid">{memories.map((memory) => <article className="memory-card" key={memory.id}><div className="memory-card-top"><span className={`memory-type ${memory.type}`}>{labels[memory.type]}</span><button title="删除记忆" onClick={() => onDelete(memory.id)}><Trash2 size={15} /></button></div><h3>{memory.subject}</h3><p>{memory.content}</p>{memory.reason && <div className="memory-reason"><strong>提取理由</strong>{memory.reason}</div>}<div className="memory-source"><span>来源：{conversations.find((item) => item.id === memory.source_conversation_id)?.title ?? '已删除的会话'}</span><span>{memory.source_message_ids?.length ?? 0} 条消息</span></div><div className="memory-scores"><span>可信度 {(memory.confidence * 100).toFixed(0)}%</span><span>重要性 {(memory.importance * 100).toFixed(0)}%</span></div><time>{new Date(memory.updated_at).toLocaleString('zh-CN')}</time></article>)}</div>}</section></main>
}

function AuthScreen({ onAuthenticated }: { onAuthenticated: (token: string) => void }) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState(''); const [password, setPassword] = useState(''); const [busy, setBusy] = useState(false); const [error, setError] = useState('')
  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
    try { if (mode === 'register') await api.register(email, password); onAuthenticated(await api.login(email, password)) }
    catch (reason) { setError(reason instanceof Error ? reason.message : '认证失败。') } finally { setBusy(false) }
  }
  return <div className="auth-page"><section className="auth-intro"><div className="brand light"><span className="brand-mark"><BrainCircuit size={20} /></span><span>Agent Memory Kit</span></div><div className="auth-copy"><span className="eyebrow">LONG-TERM CONTEXT, CLEARLY MODELED</span><h1>让每次对话，都延续上一次的理解。</h1><p>一个可测试、可追踪的 Agent 长期记忆实验场。</p></div><div className="memory-path"><span>Extract</span><i /><span>Store</span><i /><span>Recall</span><i /><span>Respond</span></div></section>
    <section className="auth-form-panel"><form className="auth-form" onSubmit={submit}><div className="auth-icon"><Sparkles size={21} /></div><h2>{mode === 'login' ? '欢迎回来' : '创建你的账户'}</h2><p>{mode === 'login' ? '继续你的长期记忆实验' : '开始建立跨会话的上下文'}</p><label>邮箱<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" required /></label><label>密码<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="至少 8 个字符" minLength={mode === 'register' ? 8 : undefined} required /></label>{error && <div className="auth-error">{error}</div>}<button className="primary-button" disabled={busy}>{busy ? '请稍候…' : mode === 'login' ? '登录' : '注册并登录'}</button><button type="button" className="mode-switch" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>{mode === 'login' ? '还没有账户？立即注册' : '已有账户？返回登录'}</button></form></section></div>
}

function MessageBubble({ message }: { message: Message }) {
  const assistant = message.role === 'assistant'
  const content = message.content || (message.status === 'streaming' ? null : '未生成内容')
  return <article className={`message ${assistant ? 'assistant' : 'user'}`}>{assistant && <span className="message-avatar"><Sparkles size={15} /></span>}<div className="message-body"><div className="message-meta">{assistant ? 'Memory Assistant' : '你'}</div><div className={`message-content ${assistant ? 'markdown-content' : ''}`}>{content ? (assistant ? <ReactMarkdown remarkPlugins={[remarkGfm]} components={{ a: ({ children, ...props }) => <a {...props} target="_blank" rel="noreferrer">{children}</a> }}>{content}</ReactMarkdown> : content) : <span className="typing"><i /><i /><i /></span>}</div>{message.status === 'failed' && <span className="failed-label">回答未完成</span>}</div></article>
}
function WelcomeState({ onPrompt }: { onPrompt: (text: string) => void }) { return <div className="welcome-state"><span className="welcome-icon"><BrainCircuit size={30} /></span><h2>今天想聊点什么？</h2><p>当前是基础聊天阶段。完成 M2 后，我会开始从对话中提取长期记忆。</p><div className="prompt-grid">{['介绍一下这个项目的架构', '帮我规划今天的开发任务', '记住我偏好简洁的回答'].map((prompt) => <button key={prompt} onClick={() => onPrompt(prompt)}>{prompt}<Send size={14} /></button>)}</div></div> }
function EmptyState({ onCreate }: { onCreate: () => void }) { return <div className="welcome-state"><span className="welcome-icon"><Plus size={30} /></span><h2>创建第一个会话</h2><p>消息会持久化保存，并与当前用户严格隔离。</p><button className="primary-button compact" onClick={onCreate}>新建会话</button></div> }
function LoadingScreen() { return <div className="loading-screen"><span className="brand-mark"><BrainCircuit size={24} /></span><p>正在载入 Memory Kit…</p></div> }

export default App
