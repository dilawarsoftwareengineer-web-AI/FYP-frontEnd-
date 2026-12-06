import { Notification } from "@/types/domain";

export const mockNotifications: Notification[] = [
  {
    id: "notif-1",
    userId: "user-1",
    type: "message",
    title: "New message from Sarah Ahmed",
    message: "Thank you for the detailed information. I'd like to schedule a call to discuss further.",
    read: false,
    createdAt: new Date("2024-10-15T10:30:00"),
  },
  {
    id: "notif-2",
    userId: "user-1",
    type: "verification",
    title: "Document verification complete",
    message: "Your business registration certificate has been verified successfully.",
    read: true,
    createdAt: new Date("2024-10-14T14:00:00"),
  },
  {
    id: "notif-3",
    userId: "user-2",
    type: "match",
    title: "New recommendation available",
    message: "AgriTech Solutions matches your investment preferences with a 85% compatibility score.",
    read: false,
    createdAt: new Date("2024-10-15T09:00:00"),
  },
  {
    id: "notif-4",
    userId: "user-2",
    type: "review",
    title: "Review submitted",
    message: "Your review for FinFlow has been submitted and is pending moderation.",
    read: true,
    createdAt: new Date("2024-10-13T16:30:00"),
  },
];
