"use client";

import { useEffect, useState, Suspense } from "react";
import { useRouter, useParams } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { MessagingService } from "@/features/messaging/services/messaging.service";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { formatRelativeTime } from "@/lib/utils";
import { Send, ArrowLeft } from "lucide-react";
import { toast } from "sonner";
import Link from "next/link";

function ConversationContent() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const params = useParams();
  const conversationId = params.conversationId as string;
  const [conversation, setConversation] = useState<any>(null);
  const [messageText, setMessageText] = useState("");

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }

    if (conversationId) {
      const conv = MessagingService.getConversationById(conversationId);
      if (conv) {
        setConversation(conv);
        MessagingService.markConversationAsRead(conversationId, user?.id || "");
      }
    }
  }, [isAuthenticated, conversationId, user, router]);

  const handleSendMessage = () => {
    if (!messageText.trim() || !conversation || !user) return;

    MessagingService.sendMessage(
      conversationId,
      user.id,
      user.name,
      user.role as any,
      messageText
    );

    const updatedConv = MessagingService.getConversationById(conversationId);
    setConversation(updatedConv);
    setMessageText("");
    toast.success("Message sent");
  };

  if (!conversation) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-primary-text mb-2">
          Conversation not found
        </h2>
        <Link href="/dashboard/messages">
          <Button>Back to Messages</Button>
        </Link>
      </div>
    );
  }

  const otherPartyName =
    user?.role === "business"
      ? conversation.investorName
      : conversation.businessName;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link href="/dashboard/messages">
          <Button variant="ghost" size="sm">
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back
          </Button>
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-primary-text">
            {otherPartyName}
          </h1>
          <p className="text-secondary-text">
            {user?.role === "business" ? "Investor" : "Business"}
          </p>
        </div>
      </div>

      <Card>
        <CardContent className="p-6">
          <div className="space-y-4 max-h-[500px] overflow-y-auto mb-4">
            {conversation.messages.map((msg: any) => (
              <div
                key={msg.id}
                className={`flex ${
                  msg.senderId === user?.id ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[70%] rounded-lg p-3 ${
                    msg.senderId === user?.id
                      ? "bg-primary-emerald text-white"
                      : "bg-primary-background text-primary-text"
                  }`}
                >
                  <p className="text-sm mb-1">{msg.content}</p>
                  <p className="text-xs opacity-70">
                    {formatRelativeTime(msg.timestamp)}
                  </p>
                </div>
              </div>
            ))}
          </div>

          <div className="flex gap-2">
            <Input
              value={messageText}
              onChange={(e) => setMessageText(e.target.value)}
              placeholder="Type a message..."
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
    </div>
  );
}

export default function ConversationPage() {
  return (
    <Suspense fallback={<div>Loading...</div>}>
      <ConversationContent />
    </Suspense>
  );
}
