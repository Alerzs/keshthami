"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { LuChevronRight, LuHouse } from "react-icons/lu";

import AuthLayout from "./AuthLayout";
import PhoneLoginForm from "./PhoneLoginForm";
import OtpForm from "./OtpForm";

type LoginStep = "phone" | "otp";

const OTP_DURATION = 84;

const EMPTY_OTP = ["", "", "", ""];

function normalizePhoneNumber(value: string) {
  return value
    .replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
    .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)))
    .replace(/\D/g, "");
}

function LoginFlow() {
  const [step, setStep] = useState<LoginStep>("phone");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [otp, setOtp] = useState<string[]>([...EMPTY_OTP]);

  const [countdown, setCountdown] = useState(0);
  const [isSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (step !== "otp") return;

    const timer = setInterval(() => {
      setCountdown((previous) => Math.max(0, previous - 1));
    }, 1000);

    return () => clearInterval(timer);
  }, [step]);

  function handlePhoneChange(value: string) {
    setPhoneNumber(normalizePhoneNumber(value).slice(0, 11));
    setError("");
  }

  function handleRequestOtp(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (isSubmitting) return;

    setError("");

    if (!/^09\d{9}$/.test(phoneNumber)) {
      setError("لطفاً شماره موبایل معتبر وارد کنید.");
      return;
    }

    // TODO: Request OTP API
    // Move to the next step only after a successful API response.

    // Temporary UI preview — no SMS is actually sent.
    setOtp([...EMPTY_OTP]);
    setCountdown(OTP_DURATION);
    setStep("otp");
  }

  function handleVerifyOtp(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (isSubmitting) return;

    setError("");

    const code = otp.join("");

    if (!/^\d{4}$/.test(code)) {
      setError("لطفاً کد تایید را کامل وارد کنید.");
      return;
    }

    // TODO: Verify OTP API
    // Authentication must be verified by the backend.

    setError("سرویس تایید کد هنوز فعال نشده است.");
  }

  function handleResendOtp() {
    if (countdown > 0 || isSubmitting) return;

    // TODO: Resend OTP API

    setError("سرویس ارسال مجدد کد هنوز فعال نشده است.");
  }

  function handleBack() {
    setError("");
    setOtp([...EMPTY_OTP]);
    setCountdown(0);
    setStep("phone");
  }

  return (
    <AuthLayout>
      <div className="px-[clamp(20px,7cqw,38px)] pt-[clamp(20px,6cqw,32px)]">
        {/* Navigation */}
        <nav className="relative flex min-h-[44px] items-center justify-between text-white">
          {step === "otp" ? (
            <button
              type="button"
              onClick={handleBack}
              aria-label="بازگشت"
              className="flex size-11 items-center justify-center"
            >
              <LuChevronRight className="size-9" />
            </button>
          ) : (
            <Link
              href="/"
              aria-label="بازگشت به صفحه اصلی"
              className="flex size-11 items-center justify-center"
            >
              <LuChevronRight className="size-9" />
            </Link>
          )}

          {step === "otp" && (
            <Link
              href="/"
              aria-label="صفحه اصلی"
              className="flex size-11 items-center justify-center"
            >
              <LuHouse className="size-8" />
            </Link>
          )}
        </nav>

        {/* Login Title — Outside Card */}
        {step === "phone" && (
          <h1 className="mt-1 text-center text-[clamp(23px,6.8cqw,36px)] font-bold leading-relaxed text-white">
            ورود به حساب کاربری
          </h1>
        )}

        {/* Auth Card */}
        <div
          className={`
            relative
            min-h-[clamp(320px,74.8cqw,404px)]
            rounded-[clamp(16px,4.2cqw,24px)]
            border border-[#52744F]/50
            bg-[#F5F8F3]
            px-[clamp(22px,8cqw,44px)]
            pb-[clamp(38px,12cqw,64px)]
            shadow-[0_4px_8px_rgba(0,0,0,0.22)]
            ${
              step === "phone"
                ? "mt-[clamp(24px,7cqw,38px)] pt-[clamp(38px,11cqw,60px)]"
                : "mt-[clamp(12px,3cqw,18px)] pt-[clamp(48px,14cqw,76px)]"
            }
          `}
        >
          {step === "phone" ? (
            <PhoneLoginForm
              phoneNumber={phoneNumber}
              onChange={handlePhoneChange}
              onSubmit={handleRequestOtp}
              isSubmitting={isSubmitting}
              error={error}
            />
          ) : (
            <OtpForm
              otp={otp}
              countdown={countdown}
              onChange={(value) => {
                setOtp(value);
                setError("");
              }}
              onSubmit={handleVerifyOtp}
              onResend={handleResendOtp}
              isSubmitting={isSubmitting}
              error={error}
            />
          )}
        </div>
      </div>
    </AuthLayout>
  );
}

export default LoginFlow;
