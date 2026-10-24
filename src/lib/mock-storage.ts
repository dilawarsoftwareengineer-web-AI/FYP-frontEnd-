// Simple storage wrapper for data persistence
const STORAGE_KEY = "venture-bridge-data";

interface StorageData {
  currentUser: { id: string; email: string; role: string; name: string } | null;
  savedRecommendations: string[];
  editedProfiles: Record<string, any>;
  newMessages: Record<string, any>;
  newReviews: Record<string, any>;
  readNotifications: string[];
}

const defaultData: StorageData = {
  currentUser: null,
  savedRecommendations: [],
  editedProfiles: {},
  newMessages: {},
  newReviews: {},
  readNotifications: [],
};

export const mockStorage = {
  get: (): StorageData => {
    if (typeof window === "undefined") return defaultData;
    try {
      // Try sessionStorage first (for immediate availability)
      const sessionStored = sessionStorage.getItem(STORAGE_KEY);
      if (sessionStored) {
        return { ...defaultData, ...JSON.parse(sessionStored) };
      }
      
      // Fallback to localStorage
      const stored = localStorage.getItem(STORAGE_KEY);
      return stored ? { ...defaultData, ...JSON.parse(stored) } : defaultData;
    } catch {
      return defaultData;
    }
  },

  set: (data: Partial<StorageData>): void => {
    if (typeof window === "undefined") return;
    try {
      const current = mockStorage.get();
      const dataToStore = { ...current, ...data };
      
      // Store in both for reliability
      localStorage.setItem(STORAGE_KEY, JSON.stringify(dataToStore));
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify(dataToStore));
    } catch (error) {
      console.error("Failed to save to storage:", error);
    }
  },

  clear: (): void => {
    if (typeof window === "undefined") return;
    try {
      localStorage.removeItem(STORAGE_KEY);
      sessionStorage.removeItem(STORAGE_KEY);
    } catch (error) {
      console.error("Failed to clear storage:", error);
    }
  },

  // Convenience methods
  setCurrentUser: (user: StorageData["currentUser"]): void => {
    mockStorage.set({ currentUser: user });
  },

  getCurrentUser: (): StorageData["currentUser"] => {
    return mockStorage.get().currentUser;
  },

  addSavedRecommendation: (businessId: string): void => {
    const current = mockStorage.get();
    if (!current.savedRecommendations.includes(businessId)) {
      mockStorage.set({
        savedRecommendations: [...current.savedRecommendations, businessId],
      });
    }
  },

  removeSavedRecommendation: (businessId: string): void => {
    const current = mockStorage.get();
    mockStorage.set({
      savedRecommendations: current.savedRecommendations.filter((id) => id !== businessId),
    });
  },

  isSavedRecommendation: (businessId: string): boolean => {
    return mockStorage.get().savedRecommendations.includes(businessId);
  },

  markNotificationAsRead: (notificationId: string): void => {
    const current = mockStorage.get();
    if (!current.readNotifications.includes(notificationId)) {
      mockStorage.set({
        readNotifications: [...current.readNotifications, notificationId],
      });
    }
  },
};
