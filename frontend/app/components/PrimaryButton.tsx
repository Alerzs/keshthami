import type { ReactNode } from "react";
import { LuArrowLeft } from "react-icons/lu";

interface PrimaryButtonProps {
  children: ReactNode;
}

function PrimaryButton({ children }: PrimaryButtonProps) {
  return (
    <button
      type="button"
      dir="rtl"
      className="flex min-h-[52px] w-full cursor-pointer items-center justify-center gap-2.5 max-[350px]:gap-2 rounded-2xl bg-[#52744F] px-[18px] max-[350px]:px-3 py-[5px] text-lg font-medium text-white transition-colors duration-200 hover:bg-[#456342] active:bg-[#3d583a] sm:min-h-14 sm:text-xl md:min-h-16 md:text-2xl"
    >
      <span className="min-w-0 text-center text-balance [overflow-wrap:anywhere]">{children}</span>

      <LuArrowLeft className="size-6 shrink-0 sm:size-7" />
    </button>
  );
}

export default PrimaryButton;
