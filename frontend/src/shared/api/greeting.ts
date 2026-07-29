import { z } from "zod";

export const GreetingResponseSchema = z.object({
  message: z.string(),
});

export type GreetingResponse = z.infer<typeof GreetingResponseSchema>;

export async function fetchGreeting(): Promise<GreetingResponse> {
  const response = await fetch("/api/greeting");
  if (!response.ok) {
    throw new Error(`Greeting request failed with status ${response.status}.`);
  }
  return GreetingResponseSchema.parse(await response.json());
}
