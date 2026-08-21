const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

export interface User { id: string; email: string; created_at: string; updated_at: string }
export interface Conversation { id: string; title: string; status: 'active' | 'archived'; created_at: string; updated_at: string }
export interface Message { id: string; role: 'user' | 'assistant' | 'system'; content: string; status: 'pending' | 'streaming' | 'completed' | 'failed'; created_at: string; updated_at: string }
export interface Memory { id: string; source_conversation_id: string; extraction_job_id: string | null; source_message_ids: string[] | null; type: 'profile' | 'preference' | 'goal' | 'episodic'; subject: string; content: string; confidence: number; importance: number; reason: string | null; status: string; created_at: string; updated_at: string }
interface ApiError { error?: { message?: string } }

async function request<T>(path: string, options: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(options.headers)
  headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (!response.ok) {
    const payload = await response.json().catch(() => ({})) as ApiError
    throw new Error(payload.error?.message ?? `请求失败 (${response.status})`)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export const api = {
  register: (email: string, password: string) => request<User>('/auth/register', { method: 'POST', body: JSON.stringify({ email, password }) }),
  async login(email: string, password: string) {
    const result = await request<{ access_token: string }>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) })
    return result.access_token
  },
  me: (token: string) => request<User>('/auth/me', {}, token),
  async conversations(token: string) {
    return (await request<{ items: Conversation[] }>('/conversations?limit=100', {}, token)).items
  },
  createConversation: (token: string) => request<Conversation>('/conversations', { method: 'POST', body: '{}' }, token),
  archiveConversation: (token: string, id: string) => request<Conversation>(`/conversations/${id}`, { method: 'PATCH', body: JSON.stringify({ status: 'archived' }) }, token),
  deleteConversation: (token: string, id: string) => request<void>(`/conversations/${id}`, { method: 'DELETE' }, token),
  async messages(token: string, conversationId: string) {
    return (await request<{ items: Message[] }>(`/conversations/${conversationId}/messages?limit=100`, {}, token)).items
  },
  async memories(token: string) {
    return (await request<{ items: Memory[] }>('/memories?limit=200', {}, token)).items
  },
  deleteMemory: (token: string, id: string) => request<void>(`/memories/${id}`, { method: 'DELETE' }, token),
  async streamMessage(token: string, conversationId: string, content: string, handlers: {
    start: (data: { message_id: string }) => void
    delta: (delta: string) => void
    done: () => void
    error: (message: string) => void
  }) {
    const response = await fetch(`${API_BASE}/conversations/${conversationId}/messages`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({ content }),
    })
    if (!response.ok) {
      const payload = await response.json().catch(() => ({})) as ApiError
      throw new Error(payload.error?.message ?? `发送失败 (${response.status})`)
    }
    if (!response.body) throw new Error('浏览器不支持流式响应。')
    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    while (true) {
      const { value, done } = await reader.read()
      buffer += decoder.decode(value, { stream: !done })
      const blocks = buffer.split(/\r?\n\r?\n/)
      buffer = blocks.pop() ?? ''
      for (const block of blocks) {
        const event = block.match(/^event:\s*(.+)$/m)?.[1]
        const raw = block.match(/^data:\s*(.+)$/m)?.[1]
        if (!event || !raw) continue
        const data = JSON.parse(raw) as Record<string, string>
        if (event === 'message.start') handlers.start(data as { message_id: string })
        if (event === 'message.delta') handlers.delta(data.delta)
        if (event === 'message.done') handlers.done()
        if (event === 'message.error') handlers.error(data.message)
      }
      if (done) break
    }
  },
}
