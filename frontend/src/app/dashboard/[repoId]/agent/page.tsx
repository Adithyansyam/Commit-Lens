"use client";

import { useState, useRef, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Send, Bot, User } from "lucide-react";
import { Badge } from "@/components/ui/badge";

interface Message {
  role: "user" | "assistant";
  content: string;
  evidence?: any[];
  confidence?: string;
  timestamp?: string;
}

export default function AgentChatPage() {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repoId as string;

  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const endOfMessagesRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    endOfMessagesRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage: Message = { role: "user", content: input };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    try {
      const response = await api.post("/agent/chat", {
        question: userMessage.content,
        repository_id: repoId,
        conversation_id: conversationId,
      });

      setConversationId(response.data.conversation_id);
      
      const assistantMessage: Message = {
        role: "assistant",
        content: response.data.answer,
        evidence: response.data.evidence,
        confidence: response.data.confidence,
      };
      
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error: any) {
      if (error.response?.status === 401) {
        router.push("/login");
      }
      setMessages((prev) => [...prev, { 
        role: "assistant", 
        content: "Sorry, I encountered an error while processing your request. Please try again." 
      }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-10rem)]">
      <div className="mb-4">
        <h2 className="text-3xl font-bold tracking-tight">AI Agent</h2>
        <p className="text-muted-foreground mt-1">
          Chat with the repository intelligence agent to investigate risks.
        </p>
      </div>

      <Card className="flex-1 flex flex-col overflow-hidden">
        <CardHeader className="border-b bg-muted/20 py-4">
          <CardTitle className="text-lg flex items-center gap-2">
            <Bot className="h-5 w-5 text-primary" />
            CommitLens Assistant
          </CardTitle>
        </CardHeader>
        
        <CardContent className="flex-1 overflow-auto p-4 space-y-6">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-center space-y-4 text-muted-foreground">
              <Bot className="h-12 w-12 opacity-20" />
              <p>Ask me anything about the repository's health, risky commits, or developer activity.</p>
              <div className="flex flex-wrap justify-center gap-2 max-w-lg mt-4">
                <Badge variant="outline" className="cursor-pointer hover:bg-muted" onClick={() => setInput("What are the most risky commits recently?")}>
                  Risky Commits
                </Badge>
                <Badge variant="outline" className="cursor-pointer hover:bg-muted" onClick={() => setInput("Which files have the most code smells?")}>
                  Code Smells
                </Badge>
                <Badge variant="outline" className="cursor-pointer hover:bg-muted" onClick={() => setInput("Show me the latest merge conflicts")}>
                  Merge Conflicts
                </Badge>
              </div>
            </div>
          ) : (
            messages.map((msg, idx) => (
              <div key={idx} className={`flex gap-4 ${msg.role === "user" ? "flex-row-reverse" : ""}`}>
                <div className={`flex-shrink-0 h-8 w-8 rounded-full flex items-center justify-center ${msg.role === "user" ? "bg-primary text-primary-foreground" : "bg-muted"}`}>
                  {msg.role === "user" ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
                </div>
                <div className={`max-w-[80%] rounded-lg p-4 ${msg.role === "user" ? "bg-primary text-primary-foreground" : "bg-muted/50"}`}>
                  <div className="whitespace-pre-wrap">{msg.content}</div>
                  
                  {msg.evidence && msg.evidence.length > 0 && (
                    <div className="mt-4 pt-4 border-t border-border/50 space-y-2">
                      <p className="text-sm font-semibold">Evidence:</p>
                      {msg.evidence.map((ev, i) => (
                        <div key={i} className="bg-background rounded-md p-2 text-xs border">
                          <span className="font-mono">{ev.sha?.substring(0,7) || ev.file_path}</span>
                          <span className="ml-2 text-muted-foreground">{ev.message || ev.description}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
          {loading && (
            <div className="flex gap-4">
              <div className="flex-shrink-0 h-8 w-8 rounded-full bg-muted flex items-center justify-center">
                <Bot className="h-4 w-4 animate-pulse" />
              </div>
              <div className="bg-muted/50 rounded-lg p-4">
                <div className="flex gap-1">
                  <div className="h-2 w-2 rounded-full bg-primary/50 animate-bounce" />
                  <div className="h-2 w-2 rounded-full bg-primary/50 animate-bounce [animation-delay:0.2s]" />
                  <div className="h-2 w-2 rounded-full bg-primary/50 animate-bounce [animation-delay:0.4s]" />
                </div>
              </div>
            </div>
          )}
          <div ref={endOfMessagesRef} />
        </CardContent>
        
        <CardFooter className="p-4 border-t bg-background">
          <form onSubmit={handleSend} className="flex w-full gap-2">
            <Input 
              placeholder="Ask about this repository..." 
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={loading}
              className="flex-1"
            />
            <Button type="submit" disabled={!input.trim() || loading}>
              <Send className="h-4 w-4" />
            </Button>
          </form>
        </CardFooter>
      </Card>
    </div>
  );
}
