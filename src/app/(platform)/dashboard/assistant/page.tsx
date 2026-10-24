"use client";

import { useState } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Bot, Send, Sparkles } from "lucide-react";
import { toast } from "sonner";

export default function AssistantPage() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "Hello! I'm your AI assistant. How can I help you today?",
    },
  ]);
  const [input, setInput] = useState("");

  const suggestedQuestions = [
    "How can I improve my funding readiness?",
    "Explain my Trust Score",
    "What does my runway mean?",
    "How do I attract more investors?",
  ];

  const predefinedResponses: Record<string, string> = {
    "funding readiness":
      "To improve your funding readiness, focus on: 1) Completing your profile with accurate financial data, 2) Getting all documents verified, 3) Maintaining consistent growth, 4) Building a strong team profile. Your current readiness score is 78%.",
    "trust score":
      "Your Trust Score of 85 is based on: Document completeness (90%), Profile consistency (85%), and Financial data quality (80%). Higher scores indicate greater credibility to investors.",
    "runway":
      "Your current runway is 8 months, meaning you have enough cash to operate for 8 months at your current burn rate. Aim for at least 12-18 months of runway when seeking funding.",
    "investors":
      "To attract more investors: 1) Update your business profile regularly, 2) Respond promptly to messages, 3) Share milestones and achievements, 4) Network through industry events. Your Tier 1 status already signals strong credibility.",
  };

  const handleSendMessage = () => {
    if (!input.trim()) return;

    const userMessage = { role: "user", content: input };
    setMessages([...messages, userMessage]);
    setInput("");

    // Simulate AI response
    setTimeout(() => {
      let response = "I'd be happy to help with that. Could you provide more specific details?";

      const lowerInput = input.toLowerCase();
      for (const [key, value] of Object.entries(predefinedResponses)) {
        if (lowerInput.includes(key)) {
          response = value;
          break;
        }
      }

      setMessages((prev) => [...prev, { role: "assistant", content: response }]);
    }, 1000);
  };

  const handleSuggestedQuestion = (question: string) => {
    setInput(question);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-primary-text mb-2">
          AI Assistant
        </h1>
        <p className="text-secondary-text">
          Get help with your business and investment questions
        </p>
      </div>

      <Card>
        <CardContent className="p-6">
          <div className="space-y-4 max-h-[500px] overflow-y-auto mb-4">
            {messages.map((msg, index) => (
              <div
                key={index}
                className={`flex ${
                  msg.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`flex items-start gap-3 max-w-[80%] ${
                    msg.role === "user" ? "flex-row-reverse" : ""
                  }`}
                >
                  <div
                    className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                      msg.role === "user"
                        ? "bg-primary-emerald text-white"
                        : "bg-light-emerald text-primary-emerald"
                    }`}
                  >
                    {msg.role === "user" ? (
                      <span className="text-sm font-semibold">U</span>
                    ) : (
                      <Bot className="w-4 h-4" />
                    )}
                  </div>
                  <div
                    className={`rounded-lg p-3 ${
                      msg.role === "user"
                        ? "bg-primary-emerald text-white"
                        : "bg-primary-background text-primary-text"
                    }`}
                  >
                    <p className="text-sm">{msg.content}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {messages.length === 1 && (
            <div className="mb-4">
              <p className="text-sm text-secondary-text mb-2">Suggested questions:</p>
              <div className="flex flex-wrap gap-2">
                {suggestedQuestions.map((question) => (
                  <Button
                    key={question}
                    variant="ghost"
                    size="sm"
                    onClick={() => handleSuggestedQuestion(question)}
                    className="text-xs"
                  >
                    <Sparkles className="w-3 h-3 mr-1" />
                    {question}
                  </Button>
                ))}
              </div>
            </div>
          )}

          <div className="flex gap-2">
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question..."
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleSendMessage();
                }
              }}
            />
            <Button onClick={handleSendMessage}>
              <Send className="w-4 h-4" />
            </Button>
          </div>
        </CardContent>
      </Card>

      <div className="text-sm text-secondary-text text-center py-4">
        * AI responses are powered by advanced machine learning models.
      </div>
    </div>
  );
}
