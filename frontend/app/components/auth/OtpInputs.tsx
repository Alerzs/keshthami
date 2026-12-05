"use client";

import { useRef } from "react";
import type { KeyboardEvent, ClipboardEvent } from "react";

interface OtpInputsProps {
  value: string[];
  disabled?: boolean;
  onChange: (value: string[]) => void;
}

function normalizeDigits(value: string) {
  return value
    .replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
    .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)))
    .replace(/\D/g, "");
}

function OtpInputs({ value, disabled = false, onChange }: OtpInputsProps) {
  const inputRefs = useRef<Array<HTMLInputElement | null>>([]);

  function handleChange(index: number, inputValue: string) {
    const digit = normalizeDigits(inputValue).slice(-1);
    const nextValue = [...value];

    nextValue[index] = digit;

    onChange(nextValue);

    if (digit && index < value.length - 1) {
      inputRefs.current[index + 1]?.focus();
    }
  }

  function handleKeyDown(
    index: number,
    event: KeyboardEvent<HTMLInputElement>,
  ) {
    if (event.key === "Backspace" && !value[index] && index > 0) {
      inputRefs.current[index - 1]?.focus();
    }
  }

  function handlePaste(event: ClipboardEvent<HTMLInputElement>) {
    event.preventDefault();

    const digits = normalizeDigits(event.clipboardData.getData("text")).slice(
      0,
      value.length,
    );

    if (!digits) return;

    const nextValue = Array.from(
      { length: value.length },
      (_, index) => digits[index] ?? "",
    );

    onChange(nextValue);

    inputRefs.current[Math.min(digits.length, value.length - 1)]?.focus();
  }

  return (
    <div
      dir="ltr"
      role="group"
      aria-label="کد تایید"
      className="mx-auto grid w-full max-w-[350px] grid-cols-4 gap-[clamp(8px,4cqw,24px)]"
    >
      {value.map((digit, index) => (
        <input
          key={index}
          ref={(element) => {
            inputRefs.current[index] = element;
          }}
          type="text"
          inputMode="numeric"
          aria-label={`رقم ${index + 1} کد تایید`}
          autoComplete="off"
          maxLength={1}
          value={digit}
          disabled={disabled}
          onChange={(event) => handleChange(index, event.target.value)}
          onKeyDown={(event) => handleKeyDown(index, event)}
          onPaste={handlePaste}
          className="aspect-square min-w-0 w-full rounded-[clamp(12px,4cqw,22px)] border border-[#52744F] bg-[#F9F8EE] text-center text-[clamp(20px,6cqw,32px)] font-bold text-[#52744F] outline-none focus:ring-2 focus:ring-[#52744F]/30"
        />
      ))}
    </div>
  );
}

export default OtpInputs;
