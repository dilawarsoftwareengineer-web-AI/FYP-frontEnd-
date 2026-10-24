import { cn } from "@/lib/utils";

interface ScoreIndicatorProps {
  score: number;
  max?: number;
  size?: "sm" | "md" | "lg";
  showLabel?: boolean;
  className?: string;
}

export function ScoreIndicator({
  score,
  max = 100,
  size = "md",
  showLabel = true,
  className,
}: ScoreIndicatorProps) {
  const percentage = (score / max) * 100;
  const getColor = () => {
    if (percentage >= 80) return "text-success";
    if (percentage >= 60) return "text-warning";
    if (percentage >= 40) return "text-information";
    return "text-error";
  };

  const getBgColor = () => {
    if (percentage >= 80) return "bg-success";
    if (percentage >= 60) return "bg-warning";
    if (percentage >= 40) return "bg-information";
    return "bg-error";
  };

  const sizeClasses = {
    sm: "w-8 h-8 text-xs",
    md: "w-12 h-12 text-sm",
    lg: "w-16 h-16 text-base",
  };

  return (
    <div className={cn("flex items-center gap-2", className)}>
      <div
        className={cn(
          "relative flex items-center justify-center rounded-full border-2 border-border font-semibold",
          sizeClasses[size],
          getColor()
        )}
      >
        {Math.round(score)}
      </div>
      {showLabel && (
        <div className="flex flex-col">
          <span className="text-sm font-medium text-primary-text">Score</span>
          <div className="h-1.5 w-24 rounded-full bg-border overflow-hidden">
            <div
              className={cn("h-full rounded-full transition-all", getBgColor())}
              style={{ width: `${percentage}%` }}
            />
          </div>
        </div>
      )}
    </div>
  );
}
