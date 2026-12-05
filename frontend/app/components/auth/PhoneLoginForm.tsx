import type { FormEvent } from "react";
import { LuPhone } from "react-icons/lu";

interface PhoneLoginFormProps {
  phoneNumber: string;
  isSubmitting: boolean;
  error: string;
  onChange: (value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
}

function PhoneLoginForm({
  phoneNumber,
  isSubmitting,
  error,
  onChange,
  onSubmit,
}: PhoneLoginFormProps) {
  return (
    <form onSubmit={onSubmit} className="flex flex-col items-center">
      <p className="text-center text-[clamp(13px,3.8cqw,20px)] font-medium text-[#52744F]">
        شماره موبایل خود را وارد کنید
      </p>

      {/* Phone Input */}
      <div className="relative mt-[clamp(20px,6cqw,32px)] w-full">
        <LuPhone
          aria-hidden="true"
          className="pointer-events-none absolute right-[8%] top-1/2 size-[clamp(24px,6.5cqw,34px)] -translate-y-1/2 text-[#52744F]"
        />

        <input
          type="tel"
          name="phoneNumber"
          aria-label="شماره موبایل"
          autoComplete="tel"
          inputMode="tel"
          placeholder="شماره موبایل"
          value={phoneNumber}
          disabled={isSubmitting}
          onChange={(event) => onChange(event.target.value)}
          maxLength={11}
          required
          className="h-[clamp(48px,14cqw,70px)] w-full rounded-[18px] border border-[#82794A] bg-[#F9F8EE] pl-4 pr-[25%] text-right text-[clamp(13px,3.8cqw,20px)] text-[#52744F] outline-none placeholder:text-[#52744F] focus:ring-2 focus:ring-[#52744F]/30"
        />
      </div>

      {error && (
        <p role="alert" className="mt-3 text-center text-sm text-red-700">
          {error}
        </p>
      )}

      {/* Submit */}
      <button
        type="submit"
        disabled={isSubmitting}
        className="mt-[clamp(20px,6cqw,32px)] flex min-h-[44px] w-[55%] items-center justify-center rounded-[18px] bg-[#52744F] px-3 py-2 text-[clamp(13px,3.7cqw,20px)] font-bold text-white transition-colors hover:bg-[#456342] disabled:opacity-60"
      >
        {isSubmitting ? "در حال ارسال..." : "دریافت کد"}
      </button>

      {/* Register */}
      <p className="mt-[clamp(22px,6cqw,34px)] text-center text-[clamp(12px,3.4cqw,18px)] leading-8 text-[#70776E]">
        آیا حساب کاربری ندارید؟ همین حالا{" "}
        <button type="button" disabled className="font-bold text-[#52744F]">
          ثبت نام
        </button>{" "}
        کنید
      </p>
    </form>
  );
}

export default PhoneLoginForm;
