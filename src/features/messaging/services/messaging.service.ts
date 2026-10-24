import { Conversation, Message, UserRole } from "@/types/domain";
import { mockConversations } from "@/lib/mock-data";

export class MessagingService {
  static getConversationsForUser(userId: string, role: UserRole): Conversation[] {
    if (role === "business") {
      return mockConversations.filter((c) => c.businessId === userId);
    } else if (role === "investor") {
      return mockConversations.filter((c) => c.investorId === userId);
    }
    return [];
  }

  static getConversationById(id: string): Conversation | undefined {
    return mockConversations.find((c) => c.id === id);
  }

  static sendMessage(
    conversationId: string,
    senderId: string,
    senderName: string,
    senderRole: UserRole,
    content: string
  ): Message {
    const conversation = this.getConversationById(conversationId);
    if (!conversation) throw new Error("Conversation not found");

    const newMessage: Message = {
      id: `msg-${Date.now()}`,
      conversationId,
      senderId,
      senderName,
      senderRole,
      content,
      timestamp: new Date(),
      read: false,
    };

    conversation.messages.push(newMessage);
    conversation.lastMessage = content;
    conversation.lastMessageAt = new Date();

    if (senderRole !== "business") {
      conversation.unreadCount++;
    }

    return newMessage;
  }

  static markConversationAsRead(conversationId: string, userId: string): void {
    const conversation = this.getConversationById(conversationId);
    if (!conversation) return;

    conversation.messages.forEach((msg) => {
      if (msg.senderId !== userId) {
        msg.read = true;
      }
    });

    conversation.unreadCount = 0;
  }
}
