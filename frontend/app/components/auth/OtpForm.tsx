import type { FormEvent } from "react";
import OtpInputs from "./OtpInputs";

interface OtpFormProps {
  otp: string[];
  countdown: number;
  isSubmitting: boolean;
  error: string;
  onChange: (value: string[]) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onResend: () => void;
}

function formatTime(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  const remaining = seconds % 60;

  return `${minutes}:${String(remaining).padStart(2, "0")}`;
}

function OtpForm({
  otp,
  countdown,
  isSubmitting,
  error,
  onChange,
  onSubmit,
  onResend,
}: OtpFormProps) {
  return (
    <form onSubmit={onSubmit} className="flex flex-col items-center">
      {/* OTP Title */}
      <h1 className="text-center text-[clamp(22px,6cqw,32px)] font-bold text-[#52744F]">
        کد تایید :
      </h1>

      <p className="mt-3 text-center text-[clamp(12px,3.6cqw,19px)] leading-7 text-[#52744F]">
        کد یکبار مصرف را جهت ادامه فرایند وارد کنید
      </p>

      <div className="mt-[clamp(20px,6cqw,30px)] w-full">
        <OtpInputs value={otp} onChange={onChange} disabled={isSubmitting} />
      </div>

      {error && (
        <p role="alert" className="mt-3 text-center text-sm text-red-700">
          {error}
        </p>
      )}

      <button
        type="submit"
        disabled={isSubmitting}
        className="mt-[clamp(18px,5cqw,28px)] flex min-h-[44px] w-[55%] items-center justify-center rounded-[18px] bg-[#52744F] px-3 py-2 text-[clamp(13px,3.7cqw,20px)] font-bold text-white transition-colors hover:bg-[#456342] disabled:opacity-60"
      >
        {isSubmitting ? "در حال بررسی..." : "ورود"}
      </button>

      {/* Resend OTP */}
      <div className="mt-[clamp(18px,5cqw,28px)] text-center text-[clamp(12px,3.4cqw,18px)] text-[#70776E]">
        {countdown > 0 ? (
          <p>
            درخواست مجدد کد یکبار مصرف{" "}
            <span dir="ltr">{formatTime(countdown)}</span>
          </p>
        ) : (
          <button
            type="button"
            onClick={onResend}
            disabled={isSubmitting}
            className="font-medium text-[#52744F] underline"
          >
            درخواست مجدد کد یکبار مصرف
          </button>
        )}
      </div>
    </form>
  );
}

export default OtpForm;
