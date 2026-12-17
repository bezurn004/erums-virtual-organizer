import { QueryClient, QueryObserver } from "@tanstack/react-query";
import { describe, expect, it } from "vitest";
import { refreshAll } from "./live";

describe("refreshAll", () => {
  it("restarts a first load that was already under way", async () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    let stored = "old"; // what the database holds
    const pending: (() => void)[] = [];
    const observer = new QueryObserver(client, {
      queryKey: ["/state"],
      queryFn: () => {
        const answer = stored; // read when the request starts
        return new Promise<string>((resolve) => pending.push(() => resolve(answer)));
      },
    });
    const unsubscribe = observer.subscribe(() => {});
    expect(pending).toHaveLength(1);

    stored = "new"; // a docking is stored while the first load is still out
    const done = refreshAll(client);
    expect(pending).toHaveLength(2); // a second request, not the first one reused
    pending.forEach((resolve) => resolve());
    await done;

    expect(observer.getCurrentResult().data).toBe("new");
    expect(observer.getCurrentResult().error).toBeNull();
    unsubscribe();
  });
});
