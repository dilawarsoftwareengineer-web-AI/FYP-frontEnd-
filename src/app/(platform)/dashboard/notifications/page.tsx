"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { mockNotifications } from "@/lib/mock-data";
import { mockStorage } from "@/lib/mock-storage";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { formatRelativeTime } from "@/lib/utils";
import { Bell, Check, MessageSquare, Shield, TrendingUp, Star } from "lucide-react";

export default function NotificationsPage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [notifications, setNotifications] = useState<any[]>([]);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }

    if (user) {
      const userNotifications = mockNotifications.filter(
        (n) => n.userId === user.id
      );
      setNotifications(userNotifications);
    }
  }, [isAuthenticated, user, router]);

  const markAsRead = (notificationId: string) => {
    mockStorage.markNotificationAsRead(notificationId);
    setNotifications(
      notifications.map((n) =>
        n.id === notificationId ? { ...n, read: true } : n
      )
    );
  };

  const markAllAsRead = () => {
    notifications.forEach((n) => {
      if (!n.read) {
        mockStorage.markNotificationAsRead(n.id);
      }
    });
    setNotifications(notifications.map((n) => ({ ...n, read: true })));
  };

  const getIcon = (type: string) => {
    switch (type) {
      case "message":
        return MessageSquare;
      case "verification":
        return Shield;
      case "match":
        return TrendingUp;
      case "review":
        return Star;
      default:
        return Bell;
    }
  };

  if (!user) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-primary-text mb-2">
          Please log in
        </h2>
      </div>
    );
  }

  const unreadCount = notifications.filter((n) => !n.read).length;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-primary-text mb-2">
            Notifications
          </h1>
          <p className="text-secondary-text">
            Stay updated with your platform activity
          </p>
        </div>
        {unreadCount > 0 && (
          <Button variant="ghost" onClick={markAllAsRead}>
            Mark all as read
          </Button>
        )}
      </div>

      <Card>
        <CardContent className="p-6">
          <div className="space-y-4">
            {notifications.length === 0 ? (
              <p className="text-center text-secondary-text py-8">
                No notifications
              </p>
            ) : (
              notifications.map((notification) => {
                const Icon = getIcon(notification.type);
                return (
                  <div
                    key={notification.id}
                    className={`flex items-start gap-4 p-4 rounded-lg transition-colors ${
                      !notification.read
                        ? "bg-light-emerald"
                        : "bg-primary-background"
                    }`}
                  >
                    <div className="w-10 h-10 rounded-full bg-primary-emerald/10 flex items-center justify-center flex-shrink-0">
                      <Icon className="w-5 h-5 text-primary-emerald" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between mb-1">
                        <h3 className="font-medium text-primary-text">
                          {notification.title}
                        </h3>
                        {!notification.read && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => markAsRead(notification.id)}
                          >
                            <Check className="w-4 h-4" />
                          </Button>
                        )}
                      </div>
                      <p className="text-sm text-secondary-text mb-1">
                        {notification.message}
                      </p>
                      <p className="text-xs text-secondary-text">
                        {formatRelativeTime(notification.createdAt)}
                      </p>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
