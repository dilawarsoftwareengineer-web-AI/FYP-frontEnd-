import { accounts } from "@/lib/mock-data";
import { mockStorage } from "@/lib/mock-storage";
import { UserRole } from "@/types/domain";

export class AuthService {
  static async login(email: string, password: string): Promise<boolean> {
    const account = Object.values(accounts).find(
      (acc) => acc.email === email && acc.password === password
    );

    if (account) {
      const role: UserRole = account.userId === "user-1"
        ? "business"
        : account.userId === "user-2"
        ? "investor"
        : "admin";

      const userData = {
        id: account.userId,
        email: account.email,
        role,
        name: role === "business"
          ? "TechStartup Pakistan"
          : role === "investor"
          ? "Sarah Ahmed"
          : "Platform Admin",
      };

      mockStorage.setCurrentUser(userData);
      return true;
    }

    return false;
  }

  static loginAsRole(role: UserRole): void {
    console.log("AuthService.loginAsRole called with:", role);
    const account = accounts[role];
    console.log("Account found:", account);
    const userData = {
      id: account.userId,
      email: account.email,
      role: role as UserRole,
      name:
        role === "business"
          ? "TechStartup Pakistan"
          : role === "investor"
          ? "Sarah Ahmed"
          : "Platform Admin",
    };
    console.log("Setting user data:", userData);
    mockStorage.setCurrentUser(userData);
    console.log("User data set in storage");
  }

  static logout(): void {
    mockStorage.setCurrentUser(null);
  }

  static isAuthenticated(): boolean {
    return mockStorage.getCurrentUser() !== null;
  }

  static getCurrentUser() {
    return mockStorage.getCurrentUser();
  }
}
