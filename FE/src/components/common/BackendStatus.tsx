import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/api/axios";
import { cn } from "@/lib/utils";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";

async function checkHealth(): Promise<boolean> {
  const { data } = await apiClient.get<{ status: string }>("/health", {
    timeout: 8000,
  });
  return data.status === "healthy";
}

/** Small live indicator of backend reachability (polls /health). */
export function BackendStatus() {
  const { data, isError, isLoading } = useQuery({
    queryKey: ["health"],
    queryFn: checkHealth,
    refetchInterval: 30_000,
    retry: false,
  });

  const online = data === true && !isError;
  const label = isLoading
    ? "Checking backend…"
    : online
      ? "Backend online"
      : "Backend offline";

  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <div
          className="hidden items-center gap-2 rounded-full border border-border px-2.5 py-1 sm:flex"
          aria-label={label}
        >
          <span className="relative flex h-2 w-2">
            {online && (
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-success opacity-75" />
            )}
            <span
              className={cn(
                "relative inline-flex h-2 w-2 rounded-full",
                isLoading
                  ? "bg-muted-foreground"
                  : online
                    ? "bg-success"
                    : "bg-destructive",
              )}
            />
          </span>
          <span className="text-xs font-medium text-muted-foreground">
            {online ? "Online" : isLoading ? "…" : "Offline"}
          </span>
        </div>
      </TooltipTrigger>
      <TooltipContent>{label}</TooltipContent>
    </Tooltip>
  );
}
