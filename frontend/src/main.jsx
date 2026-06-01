import React from 'react';
import { createRoot } from 'react-dom/client';
import { Mic, Send, Square, LogOut, Download, Volume2, Settings2 } from 'lucide-react';
import './styles.css';
import { api } from './lib/api';
import { useVoiceStream } from './hooks/useVoiceStream';

function AuthPanel({ onAuth }) {
  const [mode, setMode] = React.useState('login');
  const [email, setEmail] = React.useState('demo@example.com');
  const [username, setUsername] = React.useState('Phong');
  const [password, setPassword] = React.useState('123456');
  const [error, setError] = React.useState('');

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      const path = mode === 'login' ? '/auth/login' : '/auth/register';
      const payload = mode === 'login' ? { email, password } : { email, username, password };
      const data = await api.post(path, payload);
      localStorage.setItem('token', data.access_token);
      onAuth(data.access_token);
    } catch (err) {
      setError(err.message || 'Auth failed');
    }
  }

  return (
    <div className="auth-shell">
      <form className="auth-card" onSubmit={submit}>
        <div className="brand-dot" />
        <h1>AI Voice Tutor</h1>
        <p>Chat text + voice assistant local, Docker-first.</p>
        <div className="tabs">
          <button type="button" className={mode === 'login' ? 'active' : ''} onClick={() => setMode('login')}>Đăng nhập</button>
          <button type="button" className={mode === 'register' ? 'active' : ''} onClick={() => setMode('register')}>Đăng ký</button>
        </div>
        <label>Email</label>
        <input value={email} onChange={e => setEmail(e.target.value)} />
        {mode === 'register' && <><label>Username</label><input value={username} onChange={e => setUsername(e.target.value)} /></>}
        <label>Password</label>
        <input type="password" value={password} onChange={e => setPassword(e.target.value)} />
        {error && <div className="error">{error}</div>}
        <button className="primary" type="submit">Tiếp tục</button>
      </form>
    </div>
  );
}

function App() {
  const [token, setToken] = React.useState(localStorage.getItem('token'));
  const [me, setMe] = React.useState(null);
  const [messages, setMessages] = React.useState([]);
  const [input, setInput] = React.useState('');
  const [mode, setMode] = React.useState('english_tutor');
  const [models, setModels] = React.useState([]);
  const [model, setModel] = React.useState('qwen2.5:3b');
  const [pullName, setPullName] = React.useState('qwen2.5:3b');
  const [voices, setVoices] = React.useState([{ id: 'default', name: 'Default' }]);
  const [voice, setVoice] = React.useState('default');
  const [conversationId, setConversationId] = React.useState(null);
  const [status, setStatus] = React.useState('idle');
  const bottomRef = React.useRef(null);

  React.useEffect(() => {
    if (!token) return;
    api.setToken(token);
    api.get('/auth/me').then(setMe).catch(() => logout());
    refreshModels();
    refreshVoices();
  }, [token]);

  React.useEffect(() => bottomRef.current?.scrollIntoView({ behavior: 'smooth' }), [messages]);

  async function refreshModels() {
    try {
      const data = await api.get('/models');
      setModels(data.models || []);
      if (data.models?.[0] && !model) setModel(data.models[0]);
    } catch {}
  }

  async function refreshVoices() {
    try {
      const data = await api.get('/tts/voices');
      setVoices(data.voices || [{ id: 'default', name: 'Default' }]);
    } catch {}
  }

  async function pullModel() {
    const clean = pullName.trim();
    if (!clean) return;
    setStatus(`Đang kiểm tra ${clean}...`);
    try {
      const data = await api.post('/models/pull', { model: clean });
      setModel(clean);
      await refreshModels();
      setStatus(data.already_exists ? `Model đã có sẵn: ${clean}` : `Pull model xong: ${clean}`);
    } catch (err) {
      setStatus(`Pull lỗi: ${err.message}`);
    }
  }

  function logout() {
    localStorage.removeItem('token');
    setToken(null);
    setMe(null);
  }

  async function sendMessage(text = input) {
    const clean = text.trim();
    if (!clean) return;
    setInput('');
    const next = [...messages, { role: 'user', content: clean }];
    setMessages(next);
    setStatus('AI đang nghĩ...');
    try {
      const data = await api.post('/chat', {
        message: clean,
        mode,
        model,
        conversation_id: conversationId,
        history: messages.map(m => ({ role: m.role, content: m.content })),
      });
      setConversationId(data.conversation_id);

      const assistantIndex = next.length;
      setMessages([...next, { role: 'assistant', content: data.reply, audio_url: data.audio_url }]);

      // Generate speech after showing the text reply. TTS is kept as a separate
      // adapter/gateway so changing VieNeu -> F5/Fish later does not touch UI.
      setStatus('Đang tạo giọng nói...');
      try {
        const tts = await api.post('/tts', {
          text: data.reply,
          voice,
          language: 'vi',
          style: 'natural',
        });
        setMessages(prev => prev.map((m, i) => (
          i === assistantIndex ? { ...m, audio_url: tts.audio_url } : m
        )));
        const audio = new Audio(tts.audio_url);
        audio.play().catch(() => {});
        setStatus('idle');
      } catch (ttsErr) {
        setStatus(`TTS lỗi: ${ttsErr.message}`);
      }
    } catch (err) {
      setStatus(`Lỗi chat: ${err.message}`);
    }
  }

  const voiceStream = useVoiceStream({
    token,
    mode,
    model,
    voice,
    conversationId,
    onStatus: setStatus,
    onUserText: (text) => setMessages(prev => [...prev, { role: 'user', content: text, input_type: 'voice' }]),
    onAssistantText: (text) => setMessages(prev => [...prev, { role: 'assistant', content: text, input_type: 'voice' }]),
    onAudio: (url) => {
      const audio = new Audio(url);
      audio.play().catch(() => {});
    },
  });

  if (!token) return <AuthPanel onAuth={setToken} />;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="side-title"><div className="brand-dot small" /> Voice Tutor</div>
        <div className="user-box">{me?.username || 'User'}<span>{me?.email}</span></div>

        <section>
          <div className="section-title"><Settings2 size={16}/> Chế độ</div>
          <select value={mode} onChange={e => setMode(e.target.value)}>
            <option value="english_tutor">English Tutor</option>
            <option value="english_friend">English Friend</option>
            <option value="assistant">Assistant</option>
          </select>
        </section>

        <section>
          <div className="section-title">Ollama model</div>
          <select value={model} onChange={e => setModel(e.target.value)}>
            <option value={model}>{model}</option>
            {models.filter(m => m !== model).map(m => <option key={m} value={m}>{m}</option>)}
          </select>
          <div className="inline">
            <input value={pullName} onChange={e => setPullName(e.target.value)} placeholder="qwen2.5:3b" />
            <button onClick={pullModel} title="ollama pull"><Download size={16}/></button>
          </div>
        </section>

        <section>
          <div className="section-title"><Volume2 size={16}/> Giọng TTS</div>
          <select value={voice} onChange={e => setVoice(e.target.value)}>
            <option value="default">Default</option>
            {voices.map(v => <option key={v.id} value={v.id}>{v.name || v.id}</option>)}
          </select>
          <button className="ghost" onClick={refreshVoices}>Tải lại giọng</button>
        </section>

        <button className="logout" onClick={logout}><LogOut size={16}/> Đăng xuất</button>
      </aside>

      <main className="chat-panel">
        <header className="topbar">
          <div>
            <h2>Chat đơn giản, local-first</h2>
            <p>{status === 'idle' ? 'Sẵn sàng' : status}</p>
          </div>
          <button className={voiceStream.enabled ? 'mic active' : 'mic'} onClick={voiceStream.toggle}>
            {voiceStream.enabled ? <Square size={18}/> : <Mic size={18}/>} {voiceStream.enabled ? 'Tắt nghe' : 'Bật mic'}
          </button>
        </header>

        <div className="messages">
          {messages.length === 0 && (
            <div className="empty">
              <div className="spark">✦</div>
              <h1>Hôm nay m muốn luyện gì?</h1>
              <p>Gõ câu hỏi, hoặc bật mic để app nghe liên tục và tự chốt câu khi im lặng.</p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`message ${m.role}`}>
              <div className="bubble">{m.content}</div>
            </div>
          ))}
          {voiceStream.partial && <div className="partial">Đang nghe: {voiceStream.partial}</div>}
          <div ref={bottomRef}/>
        </div>

        <form className="composer" onSubmit={e => { e.preventDefault(); sendMessage(); }}>
          <input value={input} onChange={e => setInput(e.target.value)} placeholder="Nhập tin nhắn..." />
          <button type="submit"><Send size={18}/></button>
        </form>
      </main>
    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);
