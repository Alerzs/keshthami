import type { ContactFormData, ContactResponse } from "../types/interface";

function isContactResponse(value: unknown): value is ContactResponse {
  return (
    typeof value === "object" &&
    value !== null &&
    "success" in value &&
    typeof value.success === "boolean" &&
    "message" in value &&
    typeof value.message === "string"
  );
}

export async function submitContactRequest(
  data: ContactFormData,
): Promise<ContactResponse> {
  const apiUrl = process.env.NEXT_PUBLIC_CONTACT_API_URL;

  if (!apiUrl) {
    throw new Error("سرویس ثبت درخواست هنوز فعال نشده است.");
  }

  let response: Response;
  try {
    response = await fetch(apiUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    });
  } catch {
    throw new Error("ارتباط با سرویس برقرار نشد. لطفاً دوباره تلاش کنید.");
  }

  if (!response.ok) {
    throw new Error("خطایی در ثبت درخواست رخ داده است.");
  }

  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    throw new Error("خواندن پاسخ سرویس ممکن نبود. لطفاً دوباره تلاش کنید.");
  }

  if (!isContactResponse(payload)) {
    throw new Error("پاسخ سرویس معتبر نیست. لطفاً دوباره تلاش کنید.");
  }

  return payload;
}
