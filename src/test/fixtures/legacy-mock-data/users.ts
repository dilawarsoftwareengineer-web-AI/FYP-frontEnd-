import { User, UserRole } from "@/types/domain";

export const mockUsers: User[] = [
  {
    id: "user-1",
    email: "business@venturebridge.com",
    name: "TechStartup Pakistan",
    role: "business",
    avatar: undefined,
    createdAt: new Date("2024-01-15"),
  },
  {
    id: "user-2",
    email: "investor@venturebridge.com",
    name: "Sarah Ahmed",
    role: "investor",
    avatar: undefined,
    createdAt: new Date("2024-02-20"),
  },
  {
    id: "user-3",
    email: "admin@venturebridge.com",
    name: "Platform Admin",
    role: "admin",
    avatar: undefined,
    createdAt: new Date("2024-01-01"),
  },
];

export const accounts = {
  business: {
    email: "business@venturebridge.com",
    password: "demo123",
    userId: "user-1",
  },
  investor: {
    email: "investor@venturebridge.com",
    password: "demo123",
    userId: "user-2",
  },
  admin: {
    email: "admin@venturebridge.com",
    password: "demo123",
    userId: "user-3",
  },
};
