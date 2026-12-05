import { Suspense } from "react";
import { LuArrowDown } from "react-icons/lu";
import CreditSlider from "./CreditSlider";

function CreditMethods() {
  return (
    <section
      dir="rtl"
      className="mx-auto w-full max-w-5xl overflow-hidden py-6 sm:py-10"
    >
      {/* Section Header */}
      <div className="mx-auto mb-2 flex w-full max-w-162.5 flex-col items-center gap-3 px-4 text-center">
        <div className="flex size-11 items-center justify-center rounded-xl bg-[#52744F] text-white sm:size-14">
          <LuArrowDown className="size-6 sm:size-8" />
        </div>

        <h2 className="text-[clamp(20px,5vw,32px)] font-bold leading-relaxed text-[#52744F]">
          روش های گرفتن اعتبار خرید
        </h2>

        <p className="text-[clamp(12px,3.2vw,18px)] leading-[1.9] text-copy-muted">
          حامی کشت برای هر مرحله از فصل، یک راه تامین مالی دارد
        </p>
      </div>

      {/* Cards */}
      <Suspense fallback={<CreditSliderSkeleton />}>
        <CreditSlider />
      </Suspense>
    </section>
  );
}

function CreditSliderSkeleton() {
  return (
    <div className="flex w-full justify-center py-10">
      <div className="h-100 w-[70%] max-w-95 animate-pulse rounded-2xl bg-[#F5F8F3]" />
    </div>
  );
}

export default CreditMethods;
