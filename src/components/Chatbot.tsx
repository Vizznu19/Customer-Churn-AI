import React, { useState, useRef, useEffect } from 'react';
import { Bot, MessageCircle, Send, X, Minimize2 } from 'lucide-react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import chatbotService from '@/services/chatbotService';
import ReactMarkdown from 'react-markdown';

interface Message {
  id: string;
  content: string;
  sender: 'user' | 'bot';
  isLoading?: boolean;
}

const Chatbot: React.FC = () => {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sampleCustomerId, setSampleCustomerId] = useState('123');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (open && messages.length === 0) {
      setMessages([
        {
          id: 'welcome',
          content: "Hello! I'm your AI assistant. Ask me anything about customer churn, reasons, or retention strategies!",
          sender: 'bot',
        },
      ]);
    }
  }, [open]);

  useEffect(() => {
    // Fetch a sample customer ID when component mounts
    const fetchSampleCustomer = async () => {
      try {
        const response = await fetch('http://localhost:5000/api/customers/sample');
        const data = await response.json();
        if (data.customers && data.customers.length > 0) {
          setSampleCustomerId(data.customers[0]);
        }
      } catch (error) {
        console.error('Failed to fetch sample customer:', error);
      }
    };
    fetchSampleCustomer();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, open]);

  const sendMessage = async () => {
    if (!input.trim() || loading) return;
    const userMsg: Message = { id: Date.now() + '', content: input, sender: 'user' };
    setMessages((msgs) => [...msgs, userMsg, { id: 'loading', content: '', sender: 'bot', isLoading: true }]);
    setInput('');
    setLoading(true);
    try {
      const response = await chatbotService.sendMessage(userMsg.content);
      setMessages((msgs) => [
        ...msgs.filter((m) => !m.isLoading),
        { id: Date.now() + 'bot', content: response, sender: 'bot' },
      ]);
    } catch {
      setMessages((msgs) => [
        ...msgs.filter((m) => !m.isLoading),
        { id: Date.now() + 'bot', content: "Sorry, I couldn't process your request.", sender: 'bot' },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const quickPrompts = [
    "Why are customers churning?",
    "What are the top risk factors?",
    "How can we retain high-value customers?",
    `Analyze customer ID ${sampleCustomerId}`,
    "Give me actionable retention strategies",
    "Show me risk segments in our customer base"
  ];

  return (
    <>
      {!open && (
        <button
          className="fixed bottom-6 right-6 z-50 flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-full shadow-lg hover:bg-blue-700 transition-all"
          onClick={() => setOpen(true)}
        >
          <Bot className="w-5 h-5" />
          Chat with AI
        </button>
      )}
      {open && (
        <div className="fixed bottom-6 right-6 z-50 w-[480px] max-w-full bg-white rounded-xl shadow-2xl flex flex-col border border-gray-200">
          <div className="flex items-center justify-between px-4 py-2 border-b bg-blue-600 text-white rounded-t-xl flex-shrink-0 z-10">
            <div className="flex items-center gap-2 font-semibold">
              <Bot className="w-5 h-5" /> AI Chat
            </div>
          </div>
          <div className="flex-1 overflow-y-auto px-3 py-2" style={{ maxHeight: 500 }}>
            {messages.map((msg) => (
              <div key={msg.id} className={`my-1 flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`px-3 py-2 rounded-lg text-sm ${msg.sender === 'user' ? 'bg-blue-100 text-blue-900' : 'bg-gray-100 text-gray-900'}`}>
                  {msg.isLoading ? <span className="italic text-gray-400">Thinking...</span> :
                    msg.sender === 'bot' ? (
                      <div className="chatbot-markdown">
                        <ReactMarkdown
                          components={{
                            h1: ({children}) => <h1 className="text-xl font-bold text-gray-900 mb-2 mt-3">{children}</h1>,
                            h2: ({children}) => <h2 className="text-lg font-bold text-gray-900 mb-2 mt-3">{children}</h2>,
                            h3: ({children}) => <h3 className="text-base font-bold text-gray-900 mb-2 mt-2">{children}</h3>,
                            h4: ({children}) => <h4 className="text-sm font-bold text-gray-900 mb-1 mt-2">{children}</h4>,
                            p: ({children}) => <p className="text-gray-700 mb-2">{children}</p>,
                            ul: ({children}) => <ul className="list-disc list-inside text-gray-700 mb-2 space-y-1">{children}</ul>,
                            ol: ({children}) => <ol className="list-decimal list-inside text-gray-700 mb-2 space-y-1">{children}</ol>,
                            li: ({children}) => <li className="text-gray-700">{children}</li>,
                            strong: ({children}) => <strong className="font-bold text-gray-900">{children}</strong>,
                            em: ({children}) => <em className="italic text-gray-700">{children}</em>,
                          }}
                        >
                          {msg.content}
                        </ReactMarkdown>
                      </div>
                    ) : msg.content}
                </div>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>
          <div className="flex flex-wrap gap-2 px-3 pb-2">
            {quickPrompts.map((prompt, idx) => (
              <button
                key={idx}
                type="button"
                className="text-xs bg-blue-100 text-blue-700 rounded-full px-3 py-1 hover:bg-blue-200 transition"
                disabled={loading}
                onClick={() => {
                  setInput("");
                  if (!loading) {
                    const userMsg = { id: Date.now() + '', content: prompt, sender: 'user' as const };
                    setMessages((msgs) => [...msgs, userMsg, { id: 'loading', content: '', sender: 'bot' as const, isLoading: true }]);
                    setLoading(true);
                    chatbotService.sendMessage(prompt).then((response) => {
                      setMessages((msgs) => [
                        ...msgs.filter((m) => !m.isLoading),
                        { id: Date.now() + 'bot', content: response, sender: 'bot' as const },
                      ]);
                      setLoading(false);
                    }).catch(() => {
                      setMessages((msgs) => [
                        ...msgs.filter((m) => !m.isLoading),
                        { id: Date.now() + 'bot', content: "Sorry, I couldn't process your request.", sender: 'bot' as const },
                      ]);
                      setLoading(false);
                    });
                  }
                }}
              >
                {prompt}
              </button>
            ))}
          </div>
          <form className="flex items-center gap-2 p-2 border-t" onSubmit={e => { e.preventDefault(); sendMessage(); }}>
            <Input
              value={input}
              onChange={e => setInput(e.target.value)}
              placeholder="Type your message..."
              className="flex-1"
              disabled={loading}
              onKeyDown={e => { if (e.key === 'Enter') sendMessage(); }}
            />
            <Button type="submit" disabled={loading || !input.trim()} className="bg-blue-600 hover:bg-blue-700">
              <Send className="w-4 h-4" />
            </Button>
          </form>
          <div className="flex justify-end gap-2 px-3 pb-3">
            <button onClick={() => setOpen(false)} className="hover:bg-blue-700/30 rounded-full p-2" title="Minimize"><Minimize2 className="w-5 h-5" /></button>
            <button onClick={() => setOpen(false)} className="hover:bg-blue-700/30 rounded-full p-2" title="Close"><X className="w-5 h-5" /></button>
          </div>
        </div>
      )}
    </>
  );
};

export default Chatbot; 