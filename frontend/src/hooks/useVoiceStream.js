import React from 'react';

function makeWsUrl({ token, mode, model, voice, conversationId }) {
  const base = import.meta.env.VITE_WS_BASE || '/ws';
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const host = window.location.host;
  const root = base.startsWith('ws') ? base : `${protocol}//${host}${base}`;
  const params = new URLSearchParams({ token, mode, model, voice });
  if (conversationId) params.set('conversation_id', conversationId);
  return `${root}/voice?${params.toString()}`;
}

export function useVoiceStream({ token, mode, model, voice, conversationId, onStatus, onUserText, onAssistantText, onAudio }) {
  const [enabled, setEnabled] = React.useState(false);
  const [partial, setPartial] = React.useState('');
  const wsRef = React.useRef(null);
  const audioContextRef = React.useRef(null);
  const streamRef = React.useRef(null);
  const nodeRef = React.useRef(null);

  const stop = React.useCallback(async () => {
    setEnabled(false);
    setPartial('');
    try { wsRef.current?.close(); } catch {}
    try { nodeRef.current?.disconnect(); } catch {}
    try { streamRef.current?.getTracks().forEach(t => t.stop()); } catch {}
    try { await audioContextRef.current?.close(); } catch {}
    wsRef.current = null;
    nodeRef.current = null;
    streamRef.current = null;
    audioContextRef.current = null;
    onStatus?.('idle');
  }, [onStatus]);

  const start = React.useCallback(async () => {
    if (!token) return;
    setEnabled(true);
    setPartial('');
    onStatus?.('Đang xin quyền mic...');

    const ws = new WebSocket(makeWsUrl({ token, mode, model, voice, conversationId }));
    ws.binaryType = 'arraybuffer';
    wsRef.current = ws;

    ws.onopen = async () => {
      onStatus?.('Đang nghe liên tục...');
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      streamRef.current = stream;
      const audioContext = new AudioContext();
      audioContextRef.current = audioContext;
      await audioContext.audioWorklet.addModule('/pcm-worklet.js');
      const source = audioContext.createMediaStreamSource(stream);
      const node = new AudioWorkletNode(audioContext, 'pcm-worklet-processor');
      nodeRef.current = node;
      node.port.onmessage = (event) => {
        if (ws.readyState === WebSocket.OPEN) ws.send(event.data);
      };
      source.connect(node);
      // Do not connect to destination, otherwise mic echoes to speaker.
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === 'ready') onStatus?.('Đang nghe liên tục...');
        if (msg.type === 'speech_start') onStatus?.('Đang nghe m nói...');
        if (msg.type === 'partial_transcript') setPartial(msg.text);
        if (msg.type === 'speech_end') {
          setPartial('');
          onUserText?.(msg.text);
          onStatus?.('AI đang nghĩ...');
        }
        if (msg.type === 'assistant_reply') {
          onAssistantText?.(msg.text);
          onStatus?.('Đang tạo giọng nói...');
        }
        if (msg.type === 'tts_audio') {
          onAudio?.(msg.audio_url);
          onStatus?.('Đang nghe liên tục...');
        }
        if (msg.type === 'tts_error') onStatus?.(`TTS lỗi: ${msg.message}`);
        if (msg.type === 'speech_cancelled') onStatus?.('Không nghe rõ, đang nghe tiếp...');
      } catch {}
    };

    ws.onerror = () => onStatus?.('WebSocket lỗi');
    ws.onclose = () => {
      if (enabled) onStatus?.('Đã ngắt mic');
    };
  }, [token, mode, model, voice, conversationId, onStatus, onUserText, onAssistantText, onAudio, enabled]);

  const toggle = React.useCallback(() => {
    if (enabled) stop(); else start();
  }, [enabled, start, stop]);

  React.useEffect(() => () => { stop(); }, [stop]);

  return { enabled, partial, toggle, start, stop };
}
