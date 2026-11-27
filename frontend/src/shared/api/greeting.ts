import { z } from "zod";

const GreetingResponseSchema = z.object({
  message: z.string(),
});

type GreetingResponse = z.infer<typeof GreetingResponseSchema>;

async function fetchGreeting(): Promise<GreetingResponse> {
  const response = await fetch("/api/greeting");
  if (!response.ok) {
    throw new Error(`Greeting request failed with status ${response.status}.`);
  }
  return GreetingResponseSchema.parse(await response.json());
}

export { GreetingResponseSchema, fetchGreeting, type GreetingResponse };
