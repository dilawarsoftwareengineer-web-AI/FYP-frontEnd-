import { Review, ReviewStatus } from "@/types/domain";
import { mockReviews } from "@/lib/mock-data";
import { mockStorage } from "@/lib/mock-storage";

export class ReviewsService {
  static getReviewsForBusiness(businessId: string): Review[] {
    const storage = mockStorage.get();
    const customReviews = Object.values(storage.newReviews || {}).filter(
      (r: any) => r.businessId === businessId
    );

    const allReviews = [...mockReviews, ...customReviews];
    return allReviews.filter((r) => r.businessId === businessId && r.status === "published");
  }

  static getAllReviews(): Review[] {
    const storage = mockStorage.get();
    const customReviews = Object.values(storage.newReviews || {});
    return [...mockReviews, ...customReviews];
  }

  static getPendingReviews(): Review[] {
    const storage = mockStorage.get();
    const customReviews = Object.values(storage.newReviews || {});
    const allReviews = [...mockReviews, ...customReviews];
    return allReviews.filter((r) => r.status === "pending");
  }

  static submitReview(review: Omit<Review, "id" | "createdAt">): Review {
    const newReview: Review = {
      ...review,
      id: `rev-${Date.now()}`,
      createdAt: new Date(),
    };

    const storage = mockStorage.get();
    if (!storage.newReviews) storage.newReviews = {};
    storage.newReviews[newReview.id] = newReview;
    mockStorage.set(storage);

    return newReview;
  }

  static moderateReview(reviewId: string, status: ReviewStatus): Review | null {
    const storage = mockStorage.get();
    const customReviews = storage.newReviews || {};

    if (customReviews[reviewId]) {
      customReviews[reviewId].status = status;
      mockStorage.set(storage);
      return customReviews[reviewId];
    }

    const review = mockReviews.find((r) => r.id === reviewId);
    if (!review) return null;

    review.status = status;
    return review;
  }

  static getAverageRating(businessId: string): number {
    const reviews = this.getReviewsForBusiness(businessId);
    if (reviews.length === 0) return 0;

    const sum = reviews.reduce((acc, r) => acc + r.rating, 0);
    return Math.round(sum / reviews.length);
  }
}
