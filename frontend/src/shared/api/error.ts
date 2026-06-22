export type ApiErrorDetail = {
  code?: string;
  detail: string;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function getStringField(value: Record<string, unknown>, field: string) {
  const fieldValue = value[field];
  return typeof fieldValue === "string" ? fieldValue : undefined;
}

function parseErrorDetail(detail: unknown, statusText: string): ApiErrorDetail | null {
  if (typeof detail === "string") return { detail };
  if (!isRecord(detail)) return null;
  const code = getStringField(detail, "code");
  return {
    ...(code ? { code } : {}),
    detail: getStringField(detail, "message") ?? statusText,
  };
}

export async function readApiError(res: Response): Promise<ApiErrorDetail> {
  try {
    const body: unknown = await res.json();
    if (!isRecord(body)) return { detail: res.statusText };
    return parseErrorDetail(body.detail, res.statusText) ?? { detail: res.statusText };
  } catch {
    return { detail: res.statusText };
  }
}
