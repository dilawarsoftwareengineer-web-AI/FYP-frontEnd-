"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { ReviewsService } from "@/features/reviews/services/reviews.service";
import { BusinessService } from "@/features/business-profile/services/business.service";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Star } from "lucide-react";
import { formatRelativeTime } from "@/lib/utils";

export default function ReviewsPage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [reviews, setReviews] = useState<any[]>([]);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }

    if (user?.role === "business") {
      const business = BusinessService.getBusinessByUserId(user.id);
      if (business) {
        const businessReviews = ReviewsService.getReviewsForBusiness(business.id);
        setReviews(businessReviews);
      }
    }
  }, [isAuthenticated, user, router]);

  const averageRating =
    reviews.length > 0
      ? reviews.reduce((sum, r) => sum + r.rating, 0) / reviews.length
      : 0;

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
        <h1 className="text-2xl font-bold text-primary-text mb-2">Reviews</h1>
        <p className="text-secondary-text">
          Feedback from investors about your business
        </p>
      </div>

      {/* Rating Summary */}
      <Card>
        <CardContent className="p-6">
          <div className="flex items-center gap-6">
            <div className="text-center">
              <p className="text-4xl font-bold text-primary-text">
                {averageRating.toFixed(1)}
              </p>
              <div className="flex gap-1 mt-1">
                {[1, 2, 3, 4, 5].map((star) => (
                  <Star
                    key={star}
                    className={`w-4 h-4 ${
                      star <= Math.round(averageRating)
                        ? "fill-yellow-400 text-yellow-400"
                        : "text-gray-300"
                    }`}
                  />
                ))}
              </div>
              <p className="text-sm text-secondary-text mt-1">
                {reviews.length} {reviews.length === 1 ? "review" : "reviews"}
              </p>
            </div>
            <div className="flex-1">
              {[5, 4, 3, 2, 1].map((rating) => {
                const count = reviews.filter((r) => r.rating === rating).length;
                const percentage =
                  reviews.length > 0 ? (count / reviews.length) * 100 : 0;
                return (
                  <div key={rating} className="flex items-center gap-2 mb-1">
                    <span className="text-sm text-secondary-text w-12">
                      {rating} star
                    </span>
                    <div className="flex-1 h-2 bg-border rounded-full overflow-hidden">
                      <div
                        className="h-full bg-yellow-400"
                        style={{ width: `${percentage}%` }}
                      />
                    </div>
                    <span className="text-sm text-secondary-text w-8">
                      {count}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Reviews List */}
      <div className="space-y-4">
        {reviews.length === 0 ? (
          <Card>
            <CardContent className="p-12 text-center">
              <p className="text-secondary-text">No reviews yet</p>
            </CardContent>
          </Card>
        ) : (
          reviews.map((review) => (
            <Card key={review.id}>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-light-emerald flex items-center justify-center text-primary-emerald font-semibold">
                      {review.reviewerName.slice(0, 2).toUpperCase()}
                    </div>
                    <div>
                      <p className="font-medium text-primary-text">
                        {review.reviewerName}
                      </p>
                      <p className="text-sm text-secondary-text capitalize">
                        {review.reviewerRole}
                      </p>
                    </div>
                  </div>
                  <div className="flex gap-1">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <Star
                        key={star}
                        className={`w-4 h-4 ${
                          star <= review.rating
                            ? "fill-yellow-400 text-yellow-400"
                            : "text-gray-300"
                        }`}
                      />
                    ))}
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-secondary-text mb-2">
                  {formatRelativeTime(review.createdAt)}
                </p>
                <p className="text-primary-text">{review.text}</p>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
