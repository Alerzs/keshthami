"use client";

import { useRef, useState } from "react";
import type { FormEvent } from "react";

import { LuUserRound, LuPhone } from "react-icons/lu";

import type { ContactFormData } from "../../types/interface";
import { submitContactRequest } from "../../services/contact";

const initialFormData: ContactFormData = {
  fullName: "",
  phoneNumber: "",
  description: "",
};

const inputClassName =
  "w-full rounded-[16px] bg-[#F9F8EE] text-[#52744F] outline-none placeholder:text-[#52744F] focus:ring-2 focus:ring-[#52744F]/40 transition-shadow";

function ContactForm() {
  const [formData, setFormData] = useState<ContactFormData>(initialFormData);

  const submissionPending = useRef(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [error, setError] = useState("");

  const [success, setSuccess] = useState("");

  function handleChange(name: keyof ContactFormData, value: string) {
    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));

    setError("");
    setSuccess("");
  }

  function normalizePhoneNumber(value: string) {
    return value
      .replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
      .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)))
      .replace(/\s/g, "");
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (submissionPending.current) return;

    setError("");
    setSuccess("");

    const fullName = formData.fullName.trim();

    const phoneNumber = normalizePhoneNumber(formData.phoneNumber);

    // Validation
    if (fullName.length < 3) {
      setError("لطفاً نام و نام خانوادگی را وارد کنید.");
      return;
    }

    if (!/^09\d{9}$/.test(phoneNumber)) {
      setError("لطفاً شماره موبایل معتبر وارد کنید.");
      return;
    }

    submissionPending.current = true;
    setIsSubmitting(true);

    try {

      const response = await submitContactRequest({
        fullName,
        phoneNumber,
        description: formData.description.trim(),
      });

      if (!response.success) {
        throw new Error(response.message.trim() || "خطایی در ثبت درخواست رخ داده است.");
      }

      setSuccess(response.message);
      setFormData(initialFormData);
    } catch (error) {
      setError(error instanceof Error ? error.message : "خطایی رخ داده است.");
    } finally {
      submissionPending.current = false;
      setIsSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="relative z-10 flex w-full flex-col gap-[clamp(12px,3.5cqw,20px)]"
    >
      {/* Full Name */}
      <div className="relative">
        <LuUserRound
          aria-hidden="true"
          className="pointer-events-none absolute right-4 top-1/2 size-[clamp(22px,6cqw,32px)] -translate-y-1/2 text-[#52744F]"
        />

        <input
          type="text"
          name="fullName"
          aria-label="نام و نام خانوادگی"
          autoComplete="name"
          placeholder="نام و نام خانوادگی"
          value={formData.fullName}
          readOnly={isSubmitting}
          onChange={(event) => handleChange("fullName", event.target.value)}
          maxLength={100}
          required
          className={`${inputClassName} h-[clamp(54px,15cqw,76px)] pr-[clamp(48px,15cqw,76px)] pl-4 text-[clamp(13px,3.8cqw,20px)] font-medium`}
        />
      </div>

      {/* Phone Number */}
      <div className="relative">
        <LuPhone
          aria-hidden="true"
          className="pointer-events-none absolute right-4 top-1/2 size-[clamp(22px,6cqw,32px)] -translate-y-1/2 text-[#52744F]"
        />

        <input
          type="tel"
          name="phoneNumber"
          aria-label="شماره موبایل"
          autoComplete="tel"
          inputMode="tel"
          placeholder="شماره موبایل"
          value={formData.phoneNumber}
          readOnly={isSubmitting}
          onChange={(event) => handleChange("phoneNumber", event.target.value)}
          maxLength={15}
          required
          className={`${inputClassName} h-[clamp(54px,15cqw,76px)] pr-[clamp(48px,15cqw,76px)] pl-4 text-right text-[clamp(13px,3.8cqw,20px)] font-medium`}
        />
      </div>

      {/* Description */}
      <textarea
        name="description"
        aria-label="توضیحات اختیاری"
        placeholder="توضیحات (اختیاری)"
        value={formData.description}
        readOnly={isSubmitting}
        onChange={(event) => handleChange("description", event.target.value)}
        maxLength={1000}
        className={`${inputClassName} resize-none min-h-[clamp(140px,35cqw,220px)] resize-y p-4 text-[clamp(13px,3.8cqw,20px)] font-medium`}
      />

      {/* Error Message */}
      {error && (
        <p
          role="alert"
          className="rounded-xl bg-red-50 p-3 text-sm text-red-700"
        >
          {error}
        </p>
      )}

      {/* Success Message */}
      {success && (
        <p
          role="status"
          className="rounded-xl bg-green-50 p-3 text-sm text-green-700"
        >
          {success}
        </p>
      )}

      {/* Submit Button */}
      <button
        type="submit"
        disabled={isSubmitting}
        className="mx-auto mt-[clamp(20px,6cqw,36px)] flex h-[clamp(48px,12cqw,64px)] w-[84%] cursor-pointer items-center justify-center rounded-2xl bg-[#52744F] px-4 text-[clamp(13px,3.6cqw,19px)] font-medium text-white transition-colors enabled:hover:bg-[#456342] disabled:cursor-not-allowed"
      >
        {isSubmitting ? "در حال ثبت درخواست..." : "ثبت درخواست"}
      </button>
    </form>
  );
}

export default ContactForm;
