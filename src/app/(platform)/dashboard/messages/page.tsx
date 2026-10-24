"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { MessagingService } from "@/features/messaging/services/messaging.service";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { formatRelativeTime } from "@/lib/utils";
import { Search, Send } from "lucide-react";
import Link from "next/link";

export default function MessagesPage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [conversations, setConversations] = useState<any[]>([]);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }

    if (user) {
      const convos = MessagingService.getConversationsForUser(
        user.id,
        user.role as any
      );
      setConversations(convos);
    }
  }, [isAuthenticated, user, router]);

  const filteredConversations = conversations.filter((conv) =>
    conv.businessName.toLowerCase().includes(searchQuery.toLowerCase()) ||
    conv.investorName.toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (!user) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-primary-text mb-2">
          Please log in
        </h2>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-primary-text mb-2">Messages</h1>
        <p className="text-secondary-text">
          Manage your conversations with investors or businesses
        </p>
      </div>

      <Card>
        <CardContent className="p-6">
          <div className="relative mb-4">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-text" />
            <input
              type="text"
              placeholder="Search conversations..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full h-10 pl-10 pr-4 rounded-lg border border-border bg-surface text-sm focus:outline-none focus:ring-2 focus:ring-primary-emerald"
            />
          </div>

          <div className="space-y-2">
            {filteredConversations.length === 0 ? (
              <p className="text-center text-secondary-text py-8">
                No conversations found
              </p>
            ) : (
              filteredConversations.map((conv) => (
                <Link
                  key={conv.id}
                  href={`/dashboard/messages/${conv.id}`}
                >
                  <div className="flex items-center gap-4 p-4 rounded-lg hover:bg-primary-background transition-colors cursor-pointer">
                    <div className="w-12 h-12 rounded-full bg-light-emerald flex items-center justify-center text-primary-emerald font-semibold">
                      {user.role === "business"
                        ? conv.investorName.slice(0, 2).toUpperCase()
                        : conv.businessName.slice(0, 2).toUpperCase()}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between mb-1">
                        <h3 className="font-semibold text-primary-text truncate">
                          {user.role === "business"
                            ? conv.investorName
                            : conv.businessName}
                        </h3>
                        {conv.lastMessageAt && (
                          <span className="text-xs text-secondary-text">
                            {formatRelativeTime(conv.lastMessageAt)}
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-secondary-text truncate">
                        {conv.lastMessage || "No messages yet"}
                      </p>
                    </div>
                    {conv.unreadCount > 0 && (
                      <div className="w-6 h-6 rounded-full bg-primary-emerald text-white text-xs flex items-center justify-center">
                        {conv.unreadCount}
                      </div>
                    )}
                  </div>
                </Link>
              ))
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
